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


def prefilter_report(prefilter, qrels, thresholds=(10, 20, 30, 40, 50)):
    """How many trials the prefilter would skip, and how many relevant ones (label 1/2) it would lose."""
    pairs = [(float(v["relevance"]), qrels[pid][tid])
             for pid, d in prefilter.items() for tid, v in d.items()
             if isinstance(v, dict) and tid in qrels.get(pid, {})]
    if not pairs:
        print("prefilter: no labelled pairs")
        return
    print(f"prefilter on {len(pairs)} labelled pairs:")
    print("  threshold  kept   recall(label 2)  recall(label 1)  label-0 removed")
    for t in thresholds:
        kept = [l for r, l in pairs if r >= t]
        def recall(label):
            n = sum(1 for _, l in pairs if l == label)
            return sum(1 for l in kept if l == label) / n if n else float("nan")
        n0 = sum(1 for _, l in pairs if l == 0)
        removed0 = sum(1 for r, l in pairs if l == 0 and r < t) / n0 if n0 else float("nan")
        print(f"  {t:9.0f}  {len(kept) / len(pairs):5.0%}  {recall(2):15.0%}  {recall(1):15.0%}  {removed0:15.0%}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("run")
    parser.add_argument("corpus", choices=["sigir", "trec_2021", "trec_2022"])
    parser.add_argument("--prefilter", help="also report how well the prefilter separates label 0")
    args = parser.parse_args()

    qrels = load_qrels(args.corpus)
    with open(args.run, encoding="utf-8") as f:
        run = json.load(f)
    for key, value in evaluate(run, qrels).items():
        print(f"{key}: {value:.4f}" if isinstance(value, float) else f"{key}: {value}")
    if args.prefilter:
        with open(args.prefilter, encoding="utf-8") as f:
            prefilter_report(json.load(f), qrels)
