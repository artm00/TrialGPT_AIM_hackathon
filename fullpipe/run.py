"""End-to-end TrialGPT: keyword generation -> hybrid retrieval -> matching -> aggregation -> ranking -> evaluation.

Nothing is read from the paper's cached intermediates (id2queries.json, retrieved_trials.json) unless
--candidates given is passed, which scores the paper's candidate lists for comparison.

    python -m fullpipe.run --cohort sigir --tag sigir-baseline --topk 50
    python -m fullpipe.run --cohort sigir --tag sigir-given --candidates given

LLM answers are cached per (model, prompt version, cohort) in results/cache/, so runs that share pairs reuse them.
"""
import argparse
import fcntl
import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from . import prompts
from .data import ROOT, load_corpus, load_given_candidates, load_qrels, load_queries, numbered_patient
from .llm import chat_json
from .scoring import evaluate, retrieval_recall, trial_score

PROMPT_VERSION = "paper-v1"
_lock = threading.Lock()


def _safe(s):
    return s.replace("/", "-")


class JsonlCache:
    def __init__(self, path):
        self.path = path
        self.data = {}
        if os.path.exists(path):
            for line in open(path, encoding="utf-8"):
                try:
                    r = json.loads(line)
                    self.data[r["key"]] = r
                except Exception:
                    pass

    def get(self, key):
        return self.data.get(key)

    def put(self, key, rec):
        rec = {"key": key, **rec}
        with _lock:
            self.data[key] = rec
            with open(self.path, "a", encoding="utf-8") as f:
                fcntl.flock(f, fcntl.LOCK_EX)  # several runs may share one cache file
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
                f.flush()
                fcntl.flock(f, fcntl.LOCK_UN)


def gen_keywords(pid, note, model, cache, thinking):
    key = pid
    hit = cache.get(key)
    if hit and hit.get("conditions"):
        return hit
    msgs = prompts.get_keyword_generation_messages(note)
    obj, raw, info = chat_json(msgs, model, max_tokens=2048, thinking=thinking)
    conds = []
    summary = ""
    if isinstance(obj, dict):
        conds = [str(c) for c in obj.get("conditions", []) if str(c).strip()][:32]
        summary = obj.get("summary", "")
    rec = {"patient_id": pid, "summary": summary, "conditions": conds, "raw": None if conds else raw, **info}
    cache.put(key, rec)
    return rec


def match_pair(pid, patient, trial, model, cache, thinking, max_tokens):
    key = f"{pid}|{trial['NCTID']}"
    hit = cache.get(key)
    if hit and hit.get("ok"):
        return hit
    rec = {"patient_id": pid, "trial_id": trial["NCTID"], "matching": {}, "raw": {}, "tokens_in": 0, "tokens_out": 0}
    ok = True
    for part in ("inclusion", "exclusion"):
        sys_p, user_p = prompts.get_matching_prompt(trial, part, patient)
        try:
            obj, raw, info = chat_json([{"role": "system", "content": sys_p}, {"role": "user", "content": user_p}],
                                       model, max_tokens=max_tokens, thinking=thinking)
        except Exception as e:  # context overflow etc.
            obj, raw, info = None, f"ERROR: {e}", {"tokens_in": 0, "tokens_out": 0}
        rec["tokens_in"] += info.get("tokens_in", 0)
        rec["tokens_out"] += info.get("tokens_out", 0)
        if isinstance(obj, dict):
            rec["matching"][part] = obj
        else:
            rec["matching"][part] = {}
            rec["raw"][part] = raw
            ok = ok and raw is not None and raw.startswith("ERROR: ") and "context length" in raw  # overflow = permanent
    # aggregation
    pred = {p: {k: v for k, v in rec["matching"][p].items() if isinstance(v, list) and len(v) == 3
                and isinstance(v[1], list)} for p in ("inclusion", "exclusion")}
    try:
        sys_p, user_p = prompts.convert_pred_to_prompt(patient, pred, trial)
        obj, raw, info = chat_json([{"role": "system", "content": sys_p}, {"role": "user", "content": user_p}],
                                   model, max_tokens=2048, thinking=thinking)
    except Exception as e:
        obj, raw, info = None, f"ERROR: {e}", {"tokens_in": 0, "tokens_out": 0}
    rec["tokens_in"] += info.get("tokens_in", 0)
    rec["tokens_out"] += info.get("tokens_out", 0)
    rec["aggregation"] = obj if isinstance(obj, dict) else {}
    if not isinstance(obj, dict):
        rec["raw"]["aggregation"] = raw
        ok = False
    rec["ok"] = ok
    cache.put(key, rec)
    return rec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cohort", required=True, choices=["sigir", "trec_2021", "trec_2022"])
    ap.add_argument("--model", default="Qwen/Qwen3-8B")
    ap.add_argument("--tag", required=True)
    ap.add_argument("--candidates", default="retrieval", choices=["retrieval", "given"])
    ap.add_argument("--topk", type=int, default=50, help="retrieved trials per patient sent to matching")
    ap.add_argument("--patients", type=int, default=0, help="first N patients only (0 = all)")
    ap.add_argument("--workers", type=int, default=128)
    ap.add_argument("--thinking", action="store_true")
    ap.add_argument("--match-max-tokens", type=int, default=4096)
    ap.add_argument("--i-know-this-is-the-test-set", action="store_true")
    a = ap.parse_args()
    if a.cohort == "trec_2022" and not a.i_know_this_is_the_test_set:
        raise SystemExit("trec_2022 is the final test set; pass --i-know-this-is-the-test-set for the single allowed run")

    out = os.path.join(ROOT, "results", "full", a.tag)
    cdir = os.path.join(ROOT, "results", "cache")
    os.makedirs(out, exist_ok=True)
    os.makedirs(cdir, exist_ok=True)
    mtag = f"{_safe(a.model)}_{PROMPT_VERSION}{'_think' if a.thinking else ''}"
    t_start = time.time()
    timings = {}

    trials = load_corpus(a.cohort)
    queries = load_queries(a.cohort)
    qrels = load_qrels(a.cohort)
    pids = [p for p in queries if p in qrels]
    if a.patients:
        pids = pids[: a.patients]
    print(f"{a.cohort}: {len(pids)} patients, {len(trials)} trials in corpus", flush=True)

    # 1) keyword generation + 2) hybrid retrieval
    if a.candidates == "retrieval":
        t = time.time()
        kcache = JsonlCache(os.path.join(cdir, f"keywords_{a.cohort}_{mtag}.jsonl"))
        with ThreadPoolExecutor(min(a.workers, 64)) as ex:
            kw = dict(zip(pids, ex.map(lambda p: gen_keywords(p, queries[p], a.model, kcache, a.thinking), pids)))
        timings["keywords_s"] = round(time.time() - t)
        n_empty = sum(1 for v in kw.values() if not v["conditions"])
        print(f"keywords done in {timings['keywords_s']}s, {n_empty} patients without conditions", flush=True)
        json.dump({p: {"summary": kw[p]["summary"], "conditions": kw[p]["conditions"]} for p in pids},
                  open(os.path.join(out, "keywords.json"), "w"), indent=1)

        t = time.time()
        from .retrieval import QueryEncoder, bm25_index, hybrid_retrieve, medcpt_corpus
        emb, emb_ids = medcpt_corpus(a.cohort, trials)
        bm25, bm25_ids = bm25_index(a.cohort, trials)
        qenc = QueryEncoder()
        retrieved = {}
        for p in pids:
            retrieved[p] = [t_ for t_, _ in hybrid_retrieve(kw[p]["conditions"], bm25, bm25_ids, emb, emb_ids, qenc)]
        timings["retrieval_s"] = round(time.time() - t)
        rmet = retrieval_recall(retrieved, {p: qrels[p] for p in pids})
        json.dump(rmet, open(os.path.join(out, "retrieval_metrics.json"), "w"), indent=1)
        json.dump({p: retrieved[p][:2000] for p in pids}, open(os.path.join(out, "retrieval.json"), "w"))
        print("retrieval:", json.dumps({k: round(v, 3) for k, v in rmet.items() if v is not None}), flush=True)
        cands = {p: retrieved[p][: a.topk] for p in pids}
    else:
        given = load_given_candidates(a.cohort)
        cands = {p: given.get(p, []) for p in pids}
        rmet = None

    # 3) matching + 4) aggregation, one task per patient-trial pair
    t = time.time()
    pcache = JsonlCache(os.path.join(cdir, f"pairs_{a.cohort}_{mtag}_mt{a.match_max_tokens}.jsonl"))
    patients = {p: numbered_patient(queries[p]) for p in pids}
    jobs = [(p, tid) for p in pids for tid in cands[p]]
    todo = [j for j in jobs if not (pcache.get(f"{j[0]}|{j[1]}") or {}).get("ok")]
    print(f"pairs: {len(jobs)} total, {len(todo)} to compute", flush=True)
    done = 0
    with ThreadPoolExecutor(a.workers) as ex:
        futs = [ex.submit(match_pair, p, patients[p], trials[tid], a.model, pcache, a.thinking, a.match_max_tokens)
                for p, tid in todo]
        for f in as_completed(futs):
            f.result()
            done += 1
            if done % 100 == 0 or done == len(todo):
                el = time.time() - t
                print(f"  {done}/{len(todo)} pairs, {el / 60:.1f} min, {done / el:.2f} pairs/s", flush=True)
    timings["matching_aggregation_s"] = round(time.time() - t)

    # 5) ranking + 6) evaluation
    run, n_fail, tok_in, tok_out = {}, 0, 0, 0
    with open(os.path.join(out, "pairs.jsonl"), "w", encoding="utf-8") as f:
        for p, tid in jobs:
            r = pcache.get(f"{p}|{tid}")
            if not r:
                n_fail += 1
                continue
            n_fail += 0 if r.get("ok") else 1
            tok_in += r.get("tokens_in", 0)
            tok_out += r.get("tokens_out", 0)
            run.setdefault(p, {})[tid] = trial_score(r["matching"], r["aggregation"])
            f.write(json.dumps({k: v for k, v in r.items() if k != "key"}, ensure_ascii=False) + "\n")
    if a.candidates == "retrieval":  # trials beyond top-k keep their retrieval order, below every matched trial
        for p in pids:
            for i, tid in enumerate(retrieved[p][a.topk: 1000]):
                run.setdefault(p, {})[tid] = -10 - i / 1000
    json.dump({p: sorted(d.items(), key=lambda x: -x[1])[:100] for p, d in run.items()},
              open(os.path.join(out, "ranking.json"), "w"))
    met = evaluate(run, qrels)
    met["retrieval"] = rmet
    met["stage"] = {"pairs": len(jobs), "failed_pairs": n_fail, "tokens_in": tok_in, "tokens_out": tok_out,
                    **timings, "total_s": round(time.time() - t_start)}
    json.dump(met, open(os.path.join(out, "metrics.json"), "w"), indent=1)
    json.dump(vars(a) | {"prompt_version": PROMPT_VERSION, "server": "vLLM 0.35 on Modal, bf16"},
              open(os.path.join(out, "config_run.json"), "w"), indent=1)
    print("RESULT", json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in met["overall"].items()}),
          json.dumps(met["stage"]), flush=True)


if __name__ == "__main__":
    main()
