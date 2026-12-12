"""Score a run file against the human labels: NDCG@10 and P@10, averaged over patients.

Run file: {patient_id: {trial_id: score}}, higher = more likely eligible.
Pairs without a label are ignored. Gain = label (0/1/2); P@10 counts label >= 1 as relevant.
Only patients present in the run file are scored (so a small sample can be evaluated).

    python trialgpt_ranking/evaluate.py results/run_sigir_X.json sigir
"""

import argparse
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from trialgpt_common.data import load_qrels


def ndcg_at_k(ranked_labels, all_labels, k=10):
    dcg = sum(l / math.log2(i + 2) for i, l in enumerate(ranked_labels[:k]))
    idcg = sum(l / math.log2(i + 2) for i, l in enumerate(sorted(all_labels, reverse=True)[:k]))
    return dcg / idcg if idcg > 0 else 0.0


def evaluate(run, qrels, k=10):
    ndcgs, precs = [], []
    for pid, trial2score in run.items():
        labels = qrels.get(pid, {})
        scored = {t: s for t, s in trial2score.items() if t in labels}
        if not scored:
            continue
        ranked = sorted(scored, key=lambda t: scored[t], reverse=True)
        ranked_labels = [labels[t] for t in ranked]
        # ideal ranking over the same candidate pool the system saw
        ndcgs.append(ndcg_at_k(ranked_labels, ranked_labels, k))
        precs.append(sum(1 for l in ranked_labels[:k] if l >= 1) / k)
    if not ndcgs:
        return {f"NDCG@{k}": 0.0, f"P@{k}": 0.0, "patients": 0}
    return {f"NDCG@{k}": sum(ndcgs) / len(ndcgs), f"P@{k}": sum(precs) / len(precs), "patients": len(ndcgs)}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("corpus", choices=["sigir", "trec_2021", "trec_2022"])
    args = parser.parse_args()

    with open(args.run, encoding="utf-8") as f:
        run = json.load(f)
    for key, value in evaluate(run, load_qrels(args.corpus)).items():
        print(f"{key}: {value:.4f}" if isinstance(value, float) else f"{key}: {value}")
