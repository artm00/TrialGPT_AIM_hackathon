"""Write a finished run's stage outputs in the docs/LOGGING.md layout (one record per pair / patient)."""
import json, os, sys
src, dst = sys.argv[1], sys.argv[2]
os.makedirs(dst, exist_ok=True)
with open(os.path.join(src, "pairs.jsonl")) as f, open(os.path.join(dst, "matching.jsonl"), "w") as fm, open(os.path.join(dst, "aggregation.jsonl"), "w") as fa:
    for line in f:
        r = json.loads(line)
        base = {"patient_id": r["patient_id"], "trial_id": r["trial_id"], "ok": r.get("ok")}
        fm.write(json.dumps({**base, "matching": r["matching"], "raw_unparsed": {k: v for k, v in r.get("raw", {}).items() if k != "aggregation"}}, ensure_ascii=False) + "\n")
        fa.write(json.dumps({**base, "aggregation": r.get("aggregation"), "raw_unparsed": r.get("raw", {}).get("aggregation")}, ensure_ascii=False) + "\n")
rk = json.load(open(os.path.join(src, "ranking.json")))
with open(os.path.join(dst, "ranking.jsonl"), "w") as f:
    for pid, lst in rk.items():
        f.write(json.dumps({"patient_id": pid, "trial_id": None, "ranking_top100": lst}) + "\n")
for name in ("keywords.json", "retrieval.json", "retrieval_metrics.json"):
    p = os.path.join(src, name)
    if os.path.exists(p):
        os.system(f"cp '{p}' '{dst}/'")
