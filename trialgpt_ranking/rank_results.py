__author__ = "qiao"

"""
Rank the trials given the matching and aggregation results.

Writes a run file {patient_id: {trial_id: score}} that evaluate.py can score.

    python trialgpt_ranking/rank_results.py results/matching_results_sigir_X.json results/aggregation_results_sigir_X.json
"""

import argparse
import json

eps = 1e-9


def get_matching_score(matching):
	# count only the valid ones
	included = 0
	not_inc = 0
	na_inc = 0
	no_info_inc = 0

	excluded = 0
	not_exc = 0
	na_exc = 0
	no_info_exc = 0

	inclusion = matching.get("inclusion") if isinstance(matching, dict) else None
	exclusion = matching.get("exclusion") if isinstance(matching, dict) else None

	# first count inclusions
	for criteria, info in (inclusion.items() if isinstance(inclusion, dict) else []):

		if not isinstance(info, list) or len(info) != 3:
			continue

		if info[2] == "included":
			included += 1
		elif info[2] == "not included":
			not_inc += 1
		elif info[2] == "not applicable":
			na_inc += 1
		elif info[2] == "not enough information":
			no_info_inc += 1

	# then count exclusions
	for criteria, info in (exclusion.items() if isinstance(exclusion, dict) else []):

		if not isinstance(info, list) or len(info) != 3:
			continue

		if info[2] == "excluded":
			excluded += 1
		elif info[2] == "not excluded":
			not_exc += 1
		elif info[2] == "not applicable":
			na_exc += 1
		elif info[2] == "not enough information":
			no_info_exc += 1

	# get the matching score
	score = 0

	score += included / (included + not_inc + no_info_inc + eps)

	if not_inc > 0:
		score -= 1

	if excluded > 0:
		score -= 1

	return score


def get_agg_score(assessment):
	try:
		rel_score = float(assessment["relevance_score_R"])
		eli_score = float(assessment["eligibility_score_E"])
	except (KeyError, TypeError, ValueError):
		rel_score = 0
		eli_score = 0

	score = (rel_score + eli_score) / 100

	return score


FILTERED_OFFSET = -10  # below any matched trial (matched scores are >= -3)


def rank(matching_results, agg_results, verbose=False, prefilter=None, threshold=None):
	"""Return {patient_id: {trial_id: score}}.

	Trials that the prefilter skipped (relevance < threshold, or not matched) are kept in the
	ranking below all matched trials, ordered by their prefilter relevance.
	"""
	run = {}
	for patient_id, trial2results in matching_results.items():
		trial2score = {}

		for trial_id, results in trial2results.items():
			matching_score = get_matching_score(results)

			if patient_id not in agg_results or trial_id not in agg_results[patient_id]:
				if verbose:
					print(f"Patient {patient_id} Trial {trial_id} not in the aggregation results.")
				agg_score = 0
			else:
				agg_score = get_agg_score(agg_results[patient_id][trial_id])

			trial2score[trial_id] = matching_score + agg_score

		run[patient_id] = trial2score

	for patient_id, trial2pre in (prefilter or {}).items():
		trial2score = run.setdefault(patient_id, {})
		for trial_id, pre in trial2pre.items():
			if not isinstance(pre, dict):
				continue
			below = threshold is not None and float(pre.get("relevance", 0)) < threshold
			if below or trial_id not in trial2score:
				trial2score[trial_id] = FILTERED_OFFSET + float(pre.get("relevance", 0)) / 100
	return run


if __name__ == "__main__":
	parser = argparse.ArgumentParser()
	parser.add_argument("matching_results_path")
	parser.add_argument("agg_results_path")
	parser.add_argument("--output", default=None, help="run file path (default: next to the aggregation results)")
	parser.add_argument("--prefilter", default=None, help="prefilter results: skipped trials are ranked last")
	parser.add_argument("--threshold", type=float, default=None, help="with --prefilter: rank trials below it last")
	parser.add_argument("--quiet", action="store_true")
	args = parser.parse_args()

	with open(args.matching_results_path, encoding="utf-8") as f:
		matching_results = json.load(f)
	with open(args.agg_results_path, encoding="utf-8") as f:
		agg_results = json.load(f)

	prefilter = None
	if args.prefilter:
		with open(args.prefilter, encoding="utf-8") as f:
			prefilter = json.load(f)

	run = rank(matching_results, agg_results, verbose=not args.quiet, prefilter=prefilter, threshold=args.threshold)

	if not args.quiet:
		for patient_id, trial2score in run.items():
			print()
			print(f"Patient ID: {patient_id}")
			print("Clinical trial ranking:")
			for trial, score in sorted(trial2score.items(), key=lambda x: -x[1]):
				print(trial, score)
			print("===")

	output_path = args.output or args.agg_results_path.replace("aggregation_results_", "run_")
	with open(output_path, "w", encoding="utf-8") as f:
		json.dump(run, f, indent=2)
	print(f"run file: {output_path}")
