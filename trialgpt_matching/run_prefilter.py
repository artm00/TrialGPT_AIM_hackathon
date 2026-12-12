"""Run the stage-1 relevance pre-filter for all candidate trials of a cohort.

Output: results/prefilter_results_<corpus>_<model>.json
    {patient_id: {trial_id: {"relevance": 0-100, "explanation": str}}}

    python trialgpt_matching/run_prefilter.py sigir MODEL --workers 16
"""

import argparse
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from trialgpt_common.data import RESULTS_DIR, format_patient, load_candidates, load_queries, safe_name
from trialgpt_common.parallel import load_cache, run_cached

from prefilter import trialgpt_prefilter


if __name__ == "__main__":
	parser = argparse.ArgumentParser()
	parser.add_argument("corpus", choices=["sigir", "trec_2021", "trec_2022"])
	parser.add_argument("model")
	parser.add_argument("--patients", type=int, default=None)
	parser.add_argument("--trials", type=int, default=None)
	parser.add_argument("--workers", type=int, default=1)
	parser.add_argument("--output", default=None)
	args = parser.parse_args()

	queries = load_queries(args.corpus)
	candidates = load_candidates(args.corpus)

	RESULTS_DIR.mkdir(exist_ok=True)
	output_path = args.output or str(RESULTS_DIR / f"prefilter_results_{args.corpus}_{safe_name(args.model)}.json")
	output = load_cache(output_path)

	tasks = []
	for patient_id in [pid for pid in queries if pid in candidates][: args.patients]:
		patient = format_patient(queries[patient_id])
		for trial in candidates[patient_id][: args.trials]:
			tasks.append((patient_id, trial["NCTID"], (trial, patient, args.model)))

	run_cached(tasks, trialgpt_prefilter, output, output_path, workers=args.workers, label="prefilter")
	print(f"prefilter results: {output_path}")
