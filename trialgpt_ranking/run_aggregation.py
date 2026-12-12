__author__ = "qiao"

"""
Using the local LLM to aggregate the criterion-level matching results into
a relevance score R and an eligibility score E per patient-trial pair.

    python trialgpt_ranking/run_aggregation.py sigir qwen2.5:7b results/matching_results_sigir_qwen2.5-7b.json
"""

import argparse
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from trialgpt_common.data import RESULTS_DIR, format_patient, load_queries, load_trial_info, safe_name

from TrialGPT import trialgpt_aggregation


def save(output, path):
	tmp = f"{path}.tmp"
	with open(tmp, "w", encoding="utf-8") as f:
		json.dump(output, f, indent=4)
	os.replace(tmp, path)


if __name__ == "__main__":
	parser = argparse.ArgumentParser()
	parser.add_argument("corpus", choices=["sigir", "trec_2021", "trec_2022"])
	parser.add_argument("model")
	parser.add_argument("matching_results_path")
	parser.add_argument("--output", default=None)
	args = parser.parse_args()

	with open(args.matching_results_path, encoding="utf-8") as f:
		results = json.load(f)

	# trial info and patient notes come from the local dataset (no trial_info.json download needed)
	trial2info = load_trial_info(args.corpus)
	queries = load_queries(args.corpus)

	RESULTS_DIR.mkdir(exist_ok=True)
	output_path = args.output or str(RESULTS_DIR / f"aggregation_results_{args.corpus}_{safe_name(args.model)}.json")

	if os.path.exists(output_path):
		with open(output_path, encoding="utf-8") as f:
			output = json.load(f)
	else:
		output = {}

	# patient-level
	for p_idx, (patient_id, trials) in enumerate(results.items(), 1):
		patient = format_patient(queries[patient_id])
		output.setdefault(patient_id, {})

		# trial-level
		for t_idx, (trial_id, trial_results) in enumerate(trials.items(), 1):
			# already cached results
			if trial_id in output[patient_id]:
				continue

			if not isinstance(trial_results, dict):
				output[patient_id][trial_id] = "matching result error"
				save(output, output_path)
				continue

			print(f"[aggregation] patient {p_idx}/{len(results)} {patient_id}  trial {t_idx}/{len(trials)} {trial_id}", flush=True)

			try:
				output[patient_id][trial_id] = trialgpt_aggregation(patient, trial_results, trial2info[trial_id], args.model)
				save(output, output_path)
			except Exception as e:
				print(f"  error: {e}", flush=True)
				continue

	print(f"aggregation results: {output_path}")
