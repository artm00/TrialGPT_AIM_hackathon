__author__ = "qiao"

"""
Running the TrialGPT matching for three cohorts (sigir, TREC 2021, TREC 2022) with a local LLM.

Patients come from dataset/<corpus>/queries.jsonl, candidate trials from retrieved_trials.json
with the label groups merged and shuffled (the grouping would reveal the answer).

    python trialgpt_matching/run_matching.py sigir qwen2.5:7b --patients 5 --trials 10
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from trialgpt_common.data import RESULTS_DIR, format_patient, load_candidates, load_queries, safe_name

from TrialGPT import trialgpt_matching


def save(output, path):
	tmp = f"{path}.tmp"
	with open(tmp, "w", encoding="utf-8") as f:
		json.dump(output, f, indent=4)
	os.replace(tmp, path)


if __name__ == "__main__":
	parser = argparse.ArgumentParser()
	parser.add_argument("corpus", choices=["sigir", "trec_2021", "trec_2022"])
	parser.add_argument("model", help="model name on the local server, e.g. qwen2.5:7b")
	parser.add_argument("--patients", type=int, default=None, help="only the first N patients")
	parser.add_argument("--trials", type=int, default=None, help="only the first N (shuffled) trials per patient")
	parser.add_argument("--output", default=None)
	args = parser.parse_args()

	queries = load_queries(args.corpus)
	candidates = load_candidates(args.corpus)

	RESULTS_DIR.mkdir(exist_ok=True)
	output_path = args.output or str(RESULTS_DIR / f"matching_results_{args.corpus}_{safe_name(args.model)}.json")

	# Dict{Str(patient_id): Dict{Str(trial_id): Dict{"inclusion": ..., "exclusion": ...}}}
	if os.path.exists(output_path):
		with open(output_path, encoding="utf-8") as f:
			output = json.load(f)
	else:
		output = {}

	patient_ids = [pid for pid in queries if pid in candidates][: args.patients]

	for p_idx, patient_id in enumerate(patient_ids, 1):
		patient = format_patient(queries[patient_id])
		trials = candidates[patient_id][: args.trials]
		output.setdefault(patient_id, {})

		for t_idx, trial in enumerate(trials, 1):
			trial_id = trial["NCTID"]

			# already calculated and cached
			if trial_id in output[patient_id]:
				continue

			print(f"[matching] patient {p_idx}/{len(patient_ids)} {patient_id}  trial {t_idx}/{len(trials)} {trial_id}", flush=True)

			# in case anything goes wrong (e.g., server errors)
			try:
				output[patient_id][trial_id] = trialgpt_matching(trial, patient, args.model)
				save(output, output_path)
			except Exception as e:
				print(f"  error: {e}", flush=True)
				continue

	print(f"matching results: {output_path}")
