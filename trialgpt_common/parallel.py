"""Run many LLM calls in parallel with a shared, periodically saved result cache.

Results live in a nested dict {patient_id: {trial_id: result}} that is saved as JSON,
so an interrupted run continues where it stopped.
"""

import json
import os
import threading
import time
from concurrent.futures import ThreadPoolExecutor, as_completed


def load_cache(path):
    if path and os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return {}


def save_cache(cache, path):
    tmp = f"{path}.tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(cache, f, indent=1)
    os.replace(tmp, path)


def run_cached(tasks, fn, cache, path, workers=1, label="llm", save_every=20):
    """Run fn(*args) for every (patient_id, trial_id, args) not yet in cache.

    workers: number of requests in flight at once. Use 1 for a single local GPU (Ollama),
    8-32 for a vLLM server (Modal), which batches parallel requests.
    Failed calls are reported and left out of the cache, so a rerun retries them.
    """
    todo = [(pid, tid, args) for pid, tid, args in tasks if tid not in cache.get(pid, {})]
    total = len(todo)
    if total == 0:
        print(f"[{label}] nothing to do ({len(tasks)} cached)", flush=True)
        return cache

    lock = threading.Lock()
    done = errors = 0
    start = time.time()

    def record(pid, tid, result):
        nonlocal done
        with lock:
            cache.setdefault(pid, {})[tid] = result
            done += 1
            if done % save_every == 0 or done == total:
                save_cache(cache, path)
            if done % max(1, total // 20) == 0 or done == total:
                rate = (time.time() - start) / done
                print(f"[{label}] {done}/{total} done, {rate:.1f} s/pair effective, "
                      f"~{rate * (total - done) / 60:.0f} min left, {errors} errors", flush=True)

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        futures = {pool.submit(fn, *args): (pid, tid) for pid, tid, args in todo}
        for future in as_completed(futures):
            pid, tid = futures[future]
            try:
                record(pid, tid, future.result())
            except Exception as e:
                with lock:
                    errors += 1
                msg = str(e)[:200].encode("ascii", "replace").decode()  # Windows consoles choke on some characters
                print(f"[{label}] error {pid} {tid}: {msg}", flush=True)

    with lock:
        save_cache(cache, path)
    print(f"[{label}] finished: {done} new, {errors} errors, {time.time() - start:.0f} s", flush=True)
    max_rate = float(os.getenv("MAX_ERROR_RATE", "0.05"))
    if total and errors / total > max_rate:
        # stop the pipeline instead of building the next stage on missing results; a rerun resumes from the cache
        raise SystemExit(f"[{label}] {errors}/{total} pairs failed (> {max_rate:.0%}); stopping. "
                         f"Rerun the same command to retry only the failed pairs.")
    return cache
