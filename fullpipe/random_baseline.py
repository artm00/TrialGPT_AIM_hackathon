"""Mean NDCG@10 of 200 random orderings of the same scored trials (both definitions). Usage: python -m fullpipe.random_baseline <tag> <cohort>"""
import json, random, sys
from .data import ROOT, load_qrels
from .scoring import evaluate
tag, cohort = sys.argv[1], sys.argv[2]
q = load_qrels(cohort)
run = {}
for line in open(f"{ROOT}/results/full/{tag}/pairs.jsonl"):
    r = json.loads(line); run.setdefault(r["patient_id"], []).append(r["trial_id"])
rng = random.Random(0); acc = {"ndcg@10": 0, "ndcg@10_pool": 0, "p@10": 0}
for _ in range(200):
    o = evaluate({p: {t: rng.random() for t in ts} for p, ts in run.items()}, q)["overall"]
    for k in acc: acc[k] += o[k] / 200
print(json.dumps({k: round(v, 4) for k, v in acc.items()}))
