"""Analyse a finished run on a development cohort, without new LLM calls (PROJECT_GUIDE sections 6.2, 6.4, 7).

1. Error analysis: per patient, the label-2 trials ranked lowest and the label-1 trials ranked highest,
   classified automatically (prefilter dropped / parse error / inclusion failed / exclusion flagged /
   exclusion missed / scoring).
2. Score tuning: grid search over the weights of matching score, R, E, prefilter relevance and how
   "not enough information" counts, with a patient-split check (tune on one half, test on the other).

    python trialgpt_ranking/analyze.py sigir Qwen/Qwen2.5-14B-Instruct-AWQ --threshold 20 [--out runs/x/analysis.md]

Never run this on trec_2022.
"""

import argparse
import itertools
import json
import os
import random
import sys
from collections import Counter

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from trialgpt_common.data import RESULTS_DIR, load_candidates, load_qrels, load_queries, safe_name
from trialgpt_ranking.evaluate import evaluate
from trialgpt_ranking.rules import conflicts

FILTERED_OFFSET = -10


def criterion_counts(matching):
    c = Counter()
    if not isinstance(matching, dict):
        return None
    ok = False
    for part in ("inclusion", "exclusion"):
        d = matching.get(part)
        if not isinstance(d, dict):
            continue
        for info in d.values():
            if isinstance(info, list) and len(info) == 3:
                c[f"{part}:{info[2]}"] += 1
                ok = True
    return c if ok else None


def _zscore(d):
    """Per-patient z-score of {pid: {tid: value}} so scores are comparable across patients."""
    out = {}
    for pid, t2v in (d or {}).items():
        vals = list(t2v.values())
        mu = sum(vals) / len(vals)
        sd = (sum((v - mu) ** 2 for v in vals) / len(vals)) ** 0.5 or 1.0
        out[pid] = {t: (v - mu) / sd for t, v in t2v.items()}
    return out


def features(match, agg, pre, threshold, rule_hits=None, lp=None, medcpt=None):
    """One dict per (patient, trial) with everything the scoring needs."""
    rows = {}
    rule_hits = rule_hits or {}
    lp = lp or {}
    mc = _zscore(medcpt)
    for pid, t2p in pre.items():
        for tid, p in t2p.items():
            rel = float(p.get("relevance", 0)) if isinstance(p, dict) else 0.0
            m = match.get(pid, {}).get(tid)
            a = agg.get(pid, {}).get(tid)
            skipped = rel < threshold or m is None
            counts = None if skipped else criterion_counts(m)
            try:
                R, E = float(a["relevance_score_R"]), float(a["eligibility_score_E"])
                agg_ok = True
            except (TypeError, KeyError, ValueError):
                R, E, agg_ok = 0.0, 0.0, False
            rh = rule_hits.get(pid, {}).get(tid, {})
            rows.setdefault(pid, {})[tid] = dict(pre=rel, skipped=skipped, counts=counts, R=R, E=E,
                                                 agg_ok=agg_ok and not skipped,
                                                 age=rh.get("age", False), sex=rh.get("sex", False),
                                                 lp=float((lp.get(pid, {}).get(tid) or {}).get("score", 0.0)),
                                                 mc=mc.get(pid, {}).get(tid, 0.0))
    return rows


def matching_score(c, noinfo_weight, excl_penalty, inc_penalty):
    if c is None:
        return -1.0  # parse error: lowest score of its tier
    inc, no, ni = c["inclusion:included"], c["inclusion:not included"], c["inclusion:not enough information"]
    s = (inc + noinfo_weight * ni) / (inc + no + ni + 1e-9)
    if no > 0:
        s -= inc_penalty
    if c["exclusion:excluded"] > 0:
        s -= excl_penalty
    return s


def make_run(rows, w):
    run = {}
    for pid, t2f in rows.items():
        for tid, f in t2f.items():
            rule = w.get("age", 0) * f["age"] + w.get("sex", 0) * f["sex"]
            extra = w.get("lp", 0) * f["lp"] + w.get("mc", 0) * f["mc"]
            if f["skipped"] and w.get("tier", 1):
                s = FILTERED_OFFSET + f["pre"] / 100 + (extra - rule) / 10
            elif f["skipped"]:  # no tiers: skipped trials keep only their cheap signals (no matching / R / E)
                s = w["p"] * f["pre"] / 100 + extra - rule
            else:
                s = (w["m"] * matching_score(f["counts"], w["noinfo"], w["excl"], w["inc"])
                     + w["r"] * f["R"] / 100 + w["e"] * f["E"] / 100 + w["p"] * f["pre"] / 100 + extra - rule)
            run.setdefault(pid, {})[tid] = s
    return run


DEFAULT = dict(m=1, r=1, e=1, p=0, noinfo=0, excl=1, inc=1, age=0, sex=0, lp=0, mc=0, tier=1)  # TrialGPT's formula
GRID = dict(m=[0, 0.5, 1, 2], r=[0, 0.5, 1, 2], e=[0, 0.5, 1, 2], p=[0, 0.5, 1],
            noinfo=[0, 0.5, 1], excl=[1], inc=[0.5, 1], age=[0, 1], sex=[0, 1])
# smaller grid once the new signals are in (noinfo and sex never helped on sigir)
GRID2 = dict(m=[0, 0.5, 1], r=[0, 0.5, 1], e=[0, 0.5, 1], p=[0, 0.5, 1], noinfo=[0], excl=[1], inc=[0.5, 1],
             age=[0, 1], sex=[0], lp=[0, 0.5, 1, 2], mc=[0, 0.25, 0.5], tier=[1, 0])


def grid_search(rows, qrels, grid=None):
    grid = grid or GRID
    keys = list(grid)
    results = []
    for values in itertools.product(*(grid[k] for k in keys)):
        w = dict(zip(keys, values))
        if w["m"] == w["r"] == w["e"] == w.get("lp", 0) == w.get("mc", 0) == 0:
            continue
        results.append((evaluate(make_run(rows, w), qrels)["NDCG@10"], w))
    results.sort(key=lambda x: -x[0])
    return results


def split_check(rows, qrels, seed=0):
    """Tune on half of the patients, test on the other half, both ways."""
    pids = sorted(rows)
    random.Random(seed).shuffle(pids)
    halves = [pids[: len(pids) // 2], pids[len(pids) // 2:]]
    out = []
    for a, b in [(0, 1), (1, 0)]:
        tune = {p: rows[p] for p in halves[a]}
        test = {p: rows[p] for p in halves[b]}
        best_w = grid_search(tune, qrels)[0][1]
        out.append(dict(best=best_w,
                        test_tuned=evaluate(make_run(test, best_w), qrels)["NDCG@10"],
                        test_default=evaluate(make_run(test, DEFAULT), qrels)["NDCG@10"]))
    return out


def classify(f, label):
    if f["skipped"]:
        return "prefilter dropped"
    c = f["counts"]
    if c is None or not f["agg_ok"]:
        return "parse error / missing answer"
    if label == 2:
        if c["exclusion:excluded"] > 0:
            return "exclusion flagged on eligible trial"
        if c["inclusion:not included"] > 0:
            return "inclusion marked failed on eligible trial"
        return "scoring / low R or E"
    # label 1 ranked too high
    if c["exclusion:excluded"] == 0 and c["inclusion:not included"] == 0:
        return "exclusion missed (no failing criterion found)"
    return "scoring (failing criterion found, still ranked high)"


def error_analysis(rows, run, qrels, k=10):
    classes = Counter()
    examples = []
    for pid, t2s in run.items():
        labels = qrels.get(pid, {})
        ranked = [t for t in sorted(t2s, key=lambda t: -t2s[t]) if t in labels]
        if not ranked:
            continue
        top = ranked[:k]
        n2 = sum(1 for t in ranked if labels[t] == 2)
        # label-2 trials missing from the top k although the top k is not full of label 2
        missed2 = [t for t in ranked[k:] if labels[t] == 2] if sum(labels[t] == 2 for t in top) < min(k, n2) else []
        wrong1 = [t for t in top if labels[t] == 1] if missed2 else []
        wrong0 = [t for t in top if labels[t] == 0]
        for t, lab, kind in [(t, 2, "label 2 below top 10") for t in missed2] + \
                            [(t, 1, "label 1 in top 10 over a label 2") for t in wrong1] + \
                            [(t, 0, "label 0 in top 10") for t in wrong0]:
            f = rows[pid][t]
            cls = "irrelevant trial ranked high" if lab == 0 else classify(f, lab)
            classes[(kind, cls)] += 1
            examples.append(dict(patient=pid, trial=t, label=lab, kind=kind, cls=cls,
                                 rank=ranked.index(t) + 1, score=round(t2s[t], 3), prefilter=f["pre"],
                                 R=f["R"], E=f["E"], counts=dict(f["counts"] or {})))
    return classes, examples


def build_rows(corpus, tag, threshold, patients=None):
    """Load cached outputs of one run + optional probability prefilter and MedCPT files, return (rows, qrels)."""
    load = lambda n: json.load(open(RESULTS_DIR / f"{n}_{tag}.json", encoding="utf-8"))
    def optional(path):
        return json.load(open(path, encoding="utf-8")) if os.path.exists(path) else None
    model_tag = tag.split(f"{corpus}_", 1)[1].split("_p")[0]
    sub = f"_p{patients}" if patients else ""
    lp = optional(RESULTS_DIR / f"prefilter_lp_results_{corpus}_{model_tag}{sub}.json")
    mc = optional(RESULTS_DIR / f"medcpt_{corpus}{sub}.json")
    queries = load_queries(corpus)
    rule_hits = {pid: {t["NCTID"]: conflicts(queries[pid], t.get("inclusion_criteria", "")) for t in trials}
                 for pid, trials in load_candidates(corpus).items()}
    rows = features(load("matching_results"), load("aggregation_results"), load("prefilter_results"), threshold,
                    rule_hits, lp, mc)
    print(f"{corpus}: probability prefilter {'yes' if lp else 'no'}, MedCPT {'yes' if mc else 'no'}")
    return rows, load_qrels(corpus)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("corpus", choices=["sigir", "trec_2021"])
    ap.add_argument("model")
    ap.add_argument("--tag", default=None, help="file tag (default corpus_model)")
    ap.add_argument("--threshold", type=float, default=20)
    ap.add_argument("--out", default=None, help="write a markdown report here")
    ap.add_argument("--examples", default=None, help="write error examples (JSON) here")
    args = ap.parse_args()

    tag = args.tag or f"{args.corpus}_{safe_name(args.model)}"
    load = lambda n: json.load(open(RESULTS_DIR / f"{n}_{tag}.json", encoding="utf-8"))
    queries = load_queries(args.corpus)
    rule_hits = {pid: {t["NCTID"]: conflicts(queries[pid], t.get("inclusion_criteria", "")) for t in trials}
                 for pid, trials in load_candidates(args.corpus).items()}
    rows = features(load("matching_results"), load("aggregation_results"), load("prefilter_results"), args.threshold,
                    rule_hits)
    qrels = load_qrels(args.corpus)

    lines = [f"# Analysis: {tag}, prefilter threshold {args.threshold:g}", ""]
    base = evaluate(make_run(rows, DEFAULT), qrels)
    lines += [f"Default (TrialGPT formula): NDCG@10 {base['NDCG@10']:.4f}, P@10 {base['P@10']:.4f}, "
              f"patients {base['patients']}", ""]

    n = sum(len(v) for v in rows.values())
    skipped = sum(f["skipped"] for v in rows.values() for f in v.values())
    errors = sum((not f["skipped"]) and (f["counts"] is None or not f["agg_ok"]) for v in rows.values() for f in v.values())
    lines += [f"Pairs {n}, skipped by prefilter {skipped} ({skipped / n:.0%}), parse errors / missing {errors}", ""]

    lines += ["## Error analysis (default formula)", "", "| Error | Class | Count |", "|---|---|---:|"]
    classes, examples = error_analysis(rows, make_run(rows, DEFAULT), qrels)
    for (kind, cls), cnt in sorted(classes.items(), key=lambda x: (x[0][0], -x[1])):
        lines.append(f"| {kind} | {cls} | {cnt} |")

    lines += ["", "## Score tuning (all patients; optimistic)", "",
              "Weights: m matching, r R/100, e E/100, p prefilter/100, noinfo = credit for 'not enough information' "
              "in inclusion, inc = penalty for a failed inclusion, excl = penalty for an applying exclusion, "
              "age / sex = penalty for a clear age / sex conflict found by rules.py.", "",
              "| NDCG@10 | weights |", "|---:|---|"]
    results = grid_search(rows, qrels)
    for score, w in results[:10]:
        lines.append(f"| {score:.4f} | {w} |")
    lines += ["", "## Patient-split check (tune on one half, test on the other)", "",
              "| Fold | tuned on half A -> test B | default on B | best weights on A |", "|---|---:|---:|---|"]
    for i, r in enumerate(split_check(rows, qrels)):
        lines.append(f"| {i + 1} | {r['test_tuned']:.4f} | {r['test_default']:.4f} | {r['best']} |")

    report = "\n".join(lines) + "\n"
    print(report)
    if args.out:
        os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
        open(args.out, "w", encoding="utf-8").write(report)
    if args.examples:
        json.dump(examples, open(args.examples, "w", encoding="utf-8"), indent=1)


if __name__ == "__main__":
    main()
