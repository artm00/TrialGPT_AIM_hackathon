"""TrialGPT-Retrieval: hybrid BM25 + MedCPT with reciprocal-rank fusion over LLM-generated conditions.

Same method as trialgpt_retrieval/hybrid_fusion_retrieval.py (k=20, weights 1/1, N=2000 per retriever,
condition weight 1/(idx+1)), but encodes on Apple MPS / CUDA / CPU and caches indexes under results/cache/.
"""
import json
import os

import numpy as np
from nltk import word_tokenize
from rank_bm25 import BM25Okapi

from .data import ROOT

CACHE = os.path.join(ROOT, "results", "cache")


def _device():
    import torch
    if torch.cuda.is_available():
        return "cuda"
    if torch.backends.mps.is_available():
        return "mps"
    return "cpu"


def bm25_index(cohort, trials):
    ids = list(trials)
    toks = []
    for t in ids:
        info = trials[t]
        tk = word_tokenize(info["_title"].lower()) * 3
        for d in info["diseases_list"]:
            tk += word_tokenize(d.lower()) * 2
        tk += word_tokenize(info["_text"].lower())
        toks.append(tk)
    return BM25Okapi(toks), ids


def medcpt_corpus(cohort, trials, batch=32):
    os.makedirs(CACHE, exist_ok=True)
    ep, ip = os.path.join(CACHE, f"{cohort}_medcpt.npy"), os.path.join(CACHE, f"{cohort}_medcpt_ids.json")
    ids = list(trials)
    if os.path.exists(ep) and json.load(open(ip)) == ids:
        return np.load(ep), ids
    import torch
    from transformers import AutoModel, AutoTokenizer
    dev = _device()
    tok = AutoTokenizer.from_pretrained("ncbi/MedCPT-Article-Encoder")
    model = AutoModel.from_pretrained("ncbi/MedCPT-Article-Encoder").to(dev).eval()
    out = []
    for i in range(0, len(ids), batch):
        chunk = [[trials[t]["_title"], trials[t]["_text"]] for t in ids[i:i + batch]]
        with torch.no_grad():
            enc = tok(chunk, truncation=True, padding=True, return_tensors="pt", max_length=512).to(dev)
            out.append(model(**enc).last_hidden_state[:, 0, :].float().cpu().numpy())
        if (i // batch) % 50 == 0:
            print(f"  medcpt {cohort}: {i + len(chunk)}/{len(ids)}", flush=True)
    emb = np.concatenate(out).astype("float32")
    np.save(ep, emb)
    json.dump(ids, open(ip, "w"))
    return emb, ids


class QueryEncoder:
    def __init__(self):
        import torch
        from transformers import AutoModel, AutoTokenizer
        self.torch = torch
        self.dev = _device()
        self.tok = AutoTokenizer.from_pretrained("ncbi/MedCPT-Query-Encoder")
        self.model = AutoModel.from_pretrained("ncbi/MedCPT-Query-Encoder").to(self.dev).eval()

    def __call__(self, texts):
        with self.torch.no_grad():
            enc = self.tok(texts, truncation=True, padding=True, return_tensors="pt", max_length=256).to(self.dev)
            return self.model(**enc).last_hidden_state[:, 0, :].float().cpu().numpy()


def hybrid_retrieve(conditions, bm25, bm25_ids, emb, emb_ids, qenc, k=20, N=2000, bm25_wt=1, medcpt_wt=1):
    """Returns [(nct_id, fused_score)] sorted, best first (up to N)."""
    if not conditions:
        return []
    scores = {}
    q = qenc(conditions)
    sims = q @ emb.T
    for ci, cond in enumerate(conditions):
        w = 1.0 / (ci + 1)
        if bm25_wt > 0:
            s = bm25.get_scores(word_tokenize(cond.lower()))
            top = np.argsort(-s)[:N]
            for r, idx in enumerate(top):
                scores[bm25_ids[idx]] = scores.get(bm25_ids[idx], 0) + bm25_wt * w / (r + k)
        if medcpt_wt > 0:
            top = np.argsort(-sims[ci])[:N]
            for r, idx in enumerate(top):
                scores[emb_ids[idx]] = scores.get(emb_ids[idx], 0) + medcpt_wt * w / (r + k)
    return sorted(scores.items(), key=lambda x: -x[1])[:N]
