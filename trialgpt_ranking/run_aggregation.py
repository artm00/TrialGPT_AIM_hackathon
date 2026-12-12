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
from trialgpt_common.parallel import load_cache, run_cached, save_cache

from TrialGPT import trialgpt_aggregation


if __name__ == "__main__":
	parser = argparse.ArgumentParser()
	parser.add_argument("corpus", choices=["sigir", "trec_2021", "trec_2022"])
	parser.add_argument("model")
	parser.add_argument("matching_results_path")
	parser.add_argument("--workers", type=int, default=1, help="parallel requests (1 for Ollama, 8-32 for vLLM/Modal)")
	parser.add_argument("--output", default=None)
	args = parser.parse_args()

	with open(args.matching_results_path, encoding="utf-8") as f:
		results = json.load(f)

	# trial info and patient notes come from the local dataset (no trial_info.json download needed)
	trial2info = load_trial_info(args.corpus)
	queries = load_queries(args.corpus)

	RESULTS_DIR.mkdir(exist_ok=True)
	output_path = args.output or str(RESULTS_DIR / f"aggregation_results_{args.corpus}_{safe_name(args.model)}.json")
	output = load_cache(output_path)

	tasks = []
	for patient_id, trials in results.items():
		patient = format_patient(queries[patient_id])
		for trial_id, trial_results in trials.items():
			if not isinstance(trial_results, dict):
				output.setdefault(patient_id, {})[trial_id] = "matching result error"
				continue
			tasks.append((patient_id, trial_id, (patient, trial_results, trial2info[trial_id], args.model)))
	save_cache(output, output_path)

	run_cached(tasks, trialgpt_aggregation, output, output_path, workers=args.workers, label="aggregation")
	print(f"aggregation results: {output_path}")
