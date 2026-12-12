"""TrialGPT-Ranking score (paper formula) and evaluation metrics."""
import math

EPS = 1e-9


def matching_score(matching):
    """Paper: included/(included+not_included+no_info) - 1[any not included] - 1[any excluded]."""
    c = {"included": 0, "not included": 0, "not enough information": 0, "excluded": 0}
    for part in ("inclusion", "exclusion"):
        d = matching.get(part) if isinstance(matching, dict) else None
        if not isinstance(d, dict):
            continue
        for info in d.values():
            if isinstance(info, list) and len(info) == 3 and isinstance(info[2], str):
                lab = info[2].strip().lower()
                if part == "inclusion" and lab in ("included", "not included", "not enough information"):
                    c[lab] += 1
                elif part == "exclusion" and lab == "excluded":
                    c["excluded"] += 1
    s = c["included"] / (c["included"] + c["not included"] + c["not enough information"] + EPS)
    if c["not included"] > 0:
        s -= 1
    if c["excluded"] > 0:
        s -= 1
    return s


def agg_score(agg):
    try:
        return (float(agg["relevance_score_R"]) + float(agg["eligibility_score_E"])) / 100
    except Exception:
        return 0.0


def trial_score(matching, agg):
    return matching_score(matching) + agg_score(agg)


def _dcg(labels, k):
    return sum(l / math.log2(i + 2) for i, l in enumerate(labels[:k]))


def evaluate(run, qrels, k=10):
    """run: {pid: {tid: score}}. Reports three NDCG@10 variants:
    - ndcg_full: unlabeled retrieved trials count as 0, ideal from ALL judged trials of the patient (end-to-end score)
    - ndcg_pool: only judged trials among the scored ones, ideal over those (Sasha's evaluate.py definition)
    - p@10 over the full ranking with unlabeled = 0, and p@10_pool on judged-only ranking."""
    per = {}
    for pid, t2s in run.items():
        lab = qrels.get(pid)
        if not lab:
            continue
        ranked = sorted(t2s, key=lambda t: -t2s[t])
        full = [lab.get(t, 0) for t in ranked]
        ideal = sorted(lab.values(), reverse=True)
        idcg = _dcg(ideal, k)
        pool = [lab[t] for t in ranked if t in lab]
        pidcg = _dcg(sorted(pool, reverse=True), k)
        per[pid] = {
            "ndcg@10": _dcg(full, k) / idcg if idcg > 0 else 0.0,
            "p@10": sum(1 for l in full[:k] if l >= 1) / k,
            "ndcg@10_pool": _dcg(pool, k) / pidcg if pidcg > 0 else 0.0,
            "p@10_pool": sum(1 for l in pool[:k] if l >= 1) / k,
            "n_scored": len(ranked), "n_judged_in_pool": len(pool),
        }
    keys = ["ndcg@10", "p@10", "ndcg@10_pool", "p@10_pool"]
    overall = {kk: (sum(v[kk] for v in per.values()) / len(per) if per else 0.0) for kk in keys}
    overall["patients"] = len(per)
    return {"overall": overall, "per_patient": per}


def retrieval_recall(retrieved, qrels, cutoffs=(10, 20, 50, 100, 200, 500, 1000, 2000)):
    """Mean recall of label>=1 and label==2 trials at each cutoff."""
    out = {}
    for K in cutoffs:
        r1, r2 = [], []
        for pid, lab in qrels.items():
            if pid not in retrieved:
                continue
            top = set(retrieved[pid][:K])
            rel = [t for t, l in lab.items() if l >= 1]
            el = [t for t, l in lab.items() if l == 2]
            if rel:
                r1.append(sum(t in top for t in rel) / len(rel))
            if el:
                r2.append(sum(t in top for t in el) / len(el))
        out[f"recall@{K}"] = sum(r1) / len(r1) if r1 else None
        out[f"recall_eligible@{K}"] = sum(r2) / len(r2) if r2 else None
    return out
