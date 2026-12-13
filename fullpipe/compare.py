"""Score cached pair results on Sasha's evaluation subsets and with alternative score formulas (no LLM calls).

    python -m fullpipe.compare results/full/<tag>/pairs.jsonl sigir
Subsets follow sashas-branch trialgpt_common/data.py: first N patients of retrieved_trials.json, trials shuffled with
random.Random(0) in file order, first T trials. Evaluation = Sasha's evaluate.py (judged trials only, ideal over pool).
"""
import json
import os
import random
import sys

from .data import ROOT, load_qrels
from .scoring import agg_score, evaluate, matching_score


def sasha_subset(cohort, n_pat=None, n_trial=None):
    data = json.load(open(os.path.join(ROOT, "dataset", cohort, "retrieved_trials.json")))
    rng = random.Random(0)
    out = {}
    for e in data:
        ids = [t["NCTID"] for k in ("0", "1", "2") for t in e.get(k, [])]
        rng.shuffle(ids)
        out[e["patient_id"]] = ids
    pids = list(out)[: n_pat] if n_pat else list(out)
    return {p: out[p][: n_trial] if n_trial else out[p] for p in pids}


def load_pairs(path):
    recs = {}
    for line in open(path):
        r = json.loads(line)
        recs[(r["patient_id"], r["trial_id"])] = r
    return recs


def run_from(recs, subset, fn):
    run = {}
    for p, ids in subset.items():
        for t in ids:
            r = recs.get((p, t))
            if r is not None:
                run.setdefault(p, {})[t] = fn(r)
    return run


FORMULAS = {
    "paper": lambda r: matching_score(r["matching"]) + agg_score(r["aggregation"]),
    "matching_only": lambda r: matching_score(r["matching"]),
    "aggregation_only": lambda r: agg_score(r["aggregation"]),
}


if __name__ == "__main__":
    path, cohort = sys.argv[1], sys.argv[2]
    recs = load_pairs(path)
    qrels = load_qrels(cohort)
    subsets = {"full": sasha_subset(cohort)}
    if cohort == "sigir":
        subsets["6x20 (Sasha 0.858)"] = sasha_subset(cohort, 6, 20)
        subsets["3x20 (Sasha 0.845)"] = sasha_subset(cohort, 3, 20)
    for name, sub in subsets.items():
        n = sum(1 for p, ids in sub.items() for t in ids if (p, t) in recs)
        tot = sum(len(v) for v in sub.values())
        for fname, fn in FORMULAS.items():
            o = evaluate(run_from(recs, sub, fn), qrels)["overall"]
            print(f"{name:22s} {fname:17s} pairs {n}/{tot}  NDCG@10(pool) {o['ndcg@10_pool']:.4f}  P@10 {o['p@10_pool']:.4f}")
