"""Tune the score weights on one development cohort and test them on the other (PROJECT_GUIDE idea 2).

    python trialgpt_ranking/cross_check.py --sigir-tag sigir_X --trec-tag trec_2021_X_p30_tall --trec-patients 30

Prints the TrialGPT formula, the weights tuned on each cohort, and how they transfer. Uses cached outputs only.
Never pass trec_2022.
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from trialgpt_ranking.analyze import DEFAULT, GRID2, build_rows, grid_search, make_run
from trialgpt_ranking.evaluate import evaluate


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--sigir-tag", required=True)
    ap.add_argument("--trec-tag", required=True)
    ap.add_argument("--trec-patients", type=int, default=None)
    ap.add_argument("--threshold", type=float, default=20)
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    data = {"sigir": build_rows("sigir", args.sigir_tag, args.threshold),
            "trec_2021": build_rows("trec_2021", args.trec_tag, args.threshold, args.trec_patients)}
    ev = lambda c, w: evaluate(make_run(data[c][0], w), data[c][1])
    best = {c: grid_search(*data[c], grid=GRID2)[0][1] for c in data}

    lines = ["| Scoring | sigir NDCG@10 | trec_2021 NDCG@10 | weights |", "|---|---:|---:|---|"]
    def row(name, w):
        a, b = ev("sigir", w), ev("trec_2021", w)
        lines.append(f"| {name} | {a['NDCG@10']:.4f} | {b['NDCG@10']:.4f} | {w} |")
    row("TrialGPT formula", DEFAULT)
    row("tuned on sigir", best["sigir"])
    row("tuned on trec_2021", best["trec_2021"])
    for name, w in [("probability prefilter only", dict(DEFAULT, m=0, r=0, e=0, p=0, lp=1, tier=0)),
                    ("MedCPT only", dict(DEFAULT, m=0, r=0, e=0, p=0, mc=1, tier=0))]:
        row(name, w)
    report = "\n".join(lines) + "\n\nTransfer = the off-diagonal cells: weights tuned on one cohort, scored on the other.\n"
    print(report)
    if args.out:
        open(args.out, "w", encoding="utf-8").write(report)


if __name__ == "__main__":
    main()
