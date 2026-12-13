"""MedCPT cross-encoder relevance score for every (patient, candidate trial) pair (PROJECT_GUIDE idea 8).

ncbi/MedCPT-Cross-Encoder (~110M parameters, < 1 GB) runs locally (GPU if available, else CPU), no LLM and no network
after the first model download. Input: patient note + trial title, conditions, interventions, summary and the start of
the inclusion criteria (exclusion criteria left out, as the model scores topical relevance, not eligibility).

Needs torch + transformers (not in requirements-local.txt; install separately, see README).

    python trialgpt_ranking/medcpt_rerank.py sigir [--patients 30] [--batch 32]
Writes results/medcpt_<corpus>[_p<N>].json = {patient_id: {trial_id: score}} (higher = more relevant; raw logit).
"""

import argparse
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from trialgpt_common.data import RESULTS_DIR, load_candidates, load_queries

MODEL = "ncbi/MedCPT-Cross-Encoder"


def trial_text(t):
    parts = [t.get("brief_title", ""),
             "Conditions: " + ", ".join(t.get("diseases_list") or []),
             "Interventions: " + ", ".join(t.get("drugs_list") or []),
             (t.get("brief_summary") or "")[:1000],
             (t.get("inclusion_criteria") or "")[:1000]]
    return "\n".join(p for p in parts if p.strip())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("corpus", choices=["sigir", "trec_2021", "trec_2022"])
    ap.add_argument("--patients", type=int, default=None)
    ap.add_argument("--batch", type=int, default=32)
    args = ap.parse_args()
    if args.corpus == "trec_2022":
        print("NOTE: trec_2022 is the final test cohort; run this only for the single final run.")

    import torch
    from transformers import AutoModelForSequenceClassification, AutoTokenizer

    device = "cuda" if torch.cuda.is_available() else "cpu"
    tok = AutoTokenizer.from_pretrained(MODEL)
    model = AutoModelForSequenceClassification.from_pretrained(MODEL).to(device).eval()
    if device == "cuda":
        model.half()

    queries = load_queries(args.corpus)
    candidates = load_candidates(args.corpus)
    pids = [p for p in queries if p in candidates][: args.patients]
    pairs = [(p, t["NCTID"], trial_text(t)) for p in pids for t in candidates[p]]

    out, start = {}, time.time()
    with torch.no_grad():
        for i in range(0, len(pairs), args.batch):
            chunk = pairs[i: i + args.batch]
            enc = tok([queries[p] for p, _, _ in chunk], [txt for _, _, txt in chunk],
                      truncation=True, padding=True, max_length=512, return_tensors="pt").to(device)
            logits = model(**enc).logits.squeeze(-1).float().tolist()
            for (p, t, _), s in zip(chunk, logits):
                out.setdefault(p, {})[t] = s
    suffix = f"_p{args.patients}" if args.patients else ""
    path = RESULTS_DIR / f"medcpt_{args.corpus}{suffix}.json"
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f)
    print(f"{len(pairs)} pairs on {device} in {time.time() - start:.0f} s -> {path}")


if __name__ == "__main__":
    main()
