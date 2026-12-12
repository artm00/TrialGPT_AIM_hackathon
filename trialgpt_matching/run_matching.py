__author__ = "qiao"

"""
Running the TrialGPT matching for three cohorts (sigir, TREC 2021, TREC 2022) with a local LLM.

Patients come from dataset/<corpus>/queries.jsonl, candidate trials from retrieved_trials.json
with the label groups merged and shuffled (the grouping would reveal the answer).

    python trialgpt_matching/run_matching.py sigir qwen2.5:7b --patients 5 --trials 10
    python trialgpt_matching/run_matching.py sigir MODEL --workers 16 \
        --prefilter results/prefilter_results_sigir_X.json --threshold 20
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from trialgpt_common.data import RESULTS_DIR, format_patient, load_candidates, load_queries, safe_name
from trialgpt_common.parallel import load_cache, run_cached

from TrialGPT import trialgpt_matching


if __name__ == "__main__":
	parser = argparse.ArgumentParser()
	parser.add_argument("corpus", choices=["sigir", "trec_2021", "trec_2022"])
	parser.add_argument("model", help="model name on the LLM server, e.g. qwen2.5:7b")
	parser.add_argument("--patients", type=int, default=None, help="only the first N patients")
	parser.add_argument("--trials", type=int, default=None, help="only the first N (shuffled) trials per patient")
	parser.add_argument("--workers", type=int, default=1, help="parallel requests (1 for Ollama, 8-32 for vLLM/Modal)")
	parser.add_argument("--prefilter", default=None, help="prefilter results; skip trials scored below --threshold")
	parser.add_argument("--threshold", type=float, default=20, help="minimum prefilter relevance (0-100) to run matching")
	parser.add_argument("--output", default=None)
	args = parser.parse_args()

	queries = load_queries(args.corpus)
	candidates = load_candidates(args.corpus)

	prefilter = {}
	if args.prefilter:
		with open(args.prefilter, encoding="utf-8") as f:
			prefilter = json.load(f)

	RESULTS_DIR.mkdir(exist_ok=True)
	output_path = args.output or str(RESULTS_DIR / f"matching_results_{args.corpus}_{safe_name(args.model)}.json")

	# Dict{Str(patient_id): Dict{Str(trial_id): Dict{"inclusion": ..., "exclusion": ...}}}
	output = load_cache(output_path)

	tasks, skipped = [], 0
	for patient_id in [pid for pid in queries if pid in candidates][: args.patients]:
		patient = format_patient(queries[patient_id])
		for trial in candidates[patient_id][: args.trials]:
			if args.prefilter:
				pre = prefilter.get(patient_id, {}).get(trial["NCTID"])
				# trials without a prefilter score are matched (safe default)
				if isinstance(pre, dict) and float(pre.get("relevance", 100)) < args.threshold:
					skipped += 1
					continue
			tasks.append((patient_id, trial["NCTID"], (trial, patient, args.model)))

	if args.prefilter:
		print(f"[matching] prefilter: {len(tasks)} pairs to match, {skipped} skipped (relevance < {args.threshold})")

	run_cached(tasks, trialgpt_matching, output, output_path, workers=args.workers, label="matching")
	print(f"matching results: {output_path}")
