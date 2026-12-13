"""Evaluate LoRA scores on the held-out 20% patients against the overnight runs on the same patients.

    python -m fullpipe.lora_eval results/lora/runs/r16-e1
Reads scores_{base,lora}_test_*.jsonl from the run folder and results/lora/data/split.json; writes eval.json + eval.md.
Metrics: challenge evaluator (oneaim-challenge-2/evaluate.py: unlabeled pairs left out, ideal from all labels)
and the strict end-to-end NDCG@10 (unlabeled retrieved trials count as 0).
"""
import json
import math
import os
import random
import sys

from .compare import FORMULAS, load_pairs
from .data import ROOT, load_given_candidates, load_qrels
from .scoring import evaluate as strict_eval


def challenge_per_patient(run, qrels, k=10):
    out = {}
    for pid, labels in qrels.items():
        sc = {t: s for t, s in run.get(pid, {}).items() if t in labels}
        if not sc:
            continue
        ranked = [labels[t] for t in sorted(sc, key=lambda t: sc[t], reverse=True)]
        dcg = sum(l / math.log2(i + 2) for i, l in enumerate(ranked[:k]))
        ideal = sorted(labels.values(), reverse=True)
        idcg = sum(l / math.log2(i + 2) for i, l in enumerate(ideal[:k]))
        out[pid] = {"ndcg": dcg / idcg if idcg else 0.0, "p10": sum(1 for l in ranked[:k] if l >= 1) / k}
    return out


def paired_ci(a, b, n=5000, seed=0):
    """Bootstrap 95% CI over patients of mean(a - b)."""
    pids = sorted(set(a) & set(b))
    d = [a[p]["ndcg"] - b[p]["ndcg"] for p in pids]
    rng = random.Random(seed)
    means = sorted(sum(rng.choice(d) for _ in d) / len(d) for _ in range(n))
    return sum(d) / len(d), means[int(0.025 * n)], means[int(0.975 * n)], sum(x > 0 for x in d), sum(x < 0 for x in d)


def load_scores(path):
    run = {}
    for line in open(path):
        r = json.loads(line)
        run.setdefault(r["pid"], {})[r["tid"]] = r["score"]
    return run


def main():
    rd = sys.argv[1]
    data_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "results", "lora", "data")
    split = json.load(open(os.path.join(data_dir, "split.json")))
    res, md = {}, []
    # SIGIR: paper candidate lists of test patients
    q = load_qrels("sigir")
    te = split["sigir"]["test"]
    qt = {p: q[p] for p in te}
    cand = load_given_candidates("sigir")
    runs = {"LoRA Qwen3-8B (one-digit score)": load_scores(f"{rd}/scores_lora_test_sigir.jsonl"),
            "untuned Qwen3-8B, same prompt": load_scores(f"{rd}/scores_base_test_sigir.jsonl")}
    for name, tag in [("overnight 8B pipeline (paper formula)", "sigir-given-baseline"),
                      ("overnight 14B-FP8 pipeline (paper formula)", "sigir-given-14b-fp8-all")]:
        recs = load_pairs(f"{ROOT}/results/full/{tag}/pairs.jsonl")
        runs[name] = {p: {t: FORMULAS["paper"](recs[(p, t)]) for t in cand[p] if (p, t) in recs} for p in te}
    rng = random.Random(0)
    rand = [challenge_per_patient({p: {t: rng.random() for t in cand[p]} for p in te}, qt) for _ in range(200)]
    res["sigir"] = {"patients": len(te), "random": sum(sum(v["ndcg"] for v in r.values()) / len(r) for r in rand) / 200}
    md += ["## SIGIR, 12 held-out patients, paper candidate lists", "",
           f"Random order: {res['sigir']['random']:.3f}", "",
           "| Run | NDCG@10 (challenge) | P@10 | vs LoRA: mean diff [95% CI], LoRA better/worse patients |", "|---|---:|---:|---|"]
    per = {n: challenge_per_patient(r, qt) for n, r in runs.items()}
    lora = per["LoRA Qwen3-8B (one-digit score)"]
    for n, pp in per.items():
        m = sum(v["ndcg"] for v in pp.values()) / len(pp)
        p10 = sum(v["p10"] for v in pp.values()) / len(pp)
        ci = "" if pp is lora else "{:+.3f} [{:+.3f}, {:+.3f}], {}/{}".format(*paired_ci(lora, pp))
        res["sigir"][n] = {"ndcg@10": m, "p@10": p10}
        md.append(f"| {n} | {m:.3f} | {p10:.3f} | {ci} |")

    # TREC 2021: top-50 own retrieval of test patients (from the overnight 8B run), ranks 51-100 in retrieval order
    q = load_qrels("trec_2021")
    te = split["trec_2021"]["test"]
    qt = {p: q[p] for p in te}
    ret = json.load(open(f"{ROOT}/results/full/trec2021-e2e-baseline/retrieval.json"))
    rank = json.load(open(f"{ROOT}/results/full/trec2021-e2e-baseline/ranking.json"))

    def with_tail(top):
        return {p: {**{t: -1000 - i for i, t in enumerate(ret[p][:100])}, **{t: 100 + s for t, s in top.get(p, {}).items()}}
                for p in te}

    runs = {"LoRA Qwen3-8B (one-digit score)": with_tail(load_scores(f"{rd}/scores_lora_test_trec2021.jsonl")),
            "untuned Qwen3-8B, same prompt": with_tail(load_scores(f"{rd}/scores_base_test_trec2021.jsonl")),
            "overnight 8B pipeline (paper formula)": {p: {t: -i for i, (t, _) in enumerate(rank[p])} for p in te},
            "retrieval order only (no LLM)": {p: {t: -i for i, t in enumerate(ret[p][:100])} for p in te}}
    res["trec_2021"] = {"patients": len(te)}
    md += ["", "## TREC 2021, 15 held-out patients, our own retrieval (LLM reads top 50)", "",
           "| Run | NDCG@10 (challenge) | NDCG@10 strict (unlabeled = 0) | P@10 strict | vs LoRA (challenge): mean diff [95% CI], better/worse |",
           "|---|---:|---:|---:|---|"]
    per = {n: challenge_per_patient(r, qt) for n, r in runs.items()}
    lora = per["LoRA Qwen3-8B (one-digit score)"]
    for n, r in runs.items():
        pp = per[n]
        m = sum(v["ndcg"] for v in pp.values()) / len(pp)
        s = strict_eval(r, qt)["overall"]
        ci = "" if pp is lora else "{:+.3f} [{:+.3f}, {:+.3f}], {}/{}".format(*paired_ci(lora, pp))
        res["trec_2021"][n] = {"ndcg@10": m, "ndcg@10_strict": s["ndcg@10"], "p@10_strict": s["p@10"]}
        md.append(f"| {n} | {m:.3f} | {s['ndcg@10']:.3f} | {s['p@10']:.3f} | {ci} |")
    json.dump(res, open(f"{rd}/eval.json", "w"), indent=1)
    open(f"{rd}/eval.md", "w").write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
