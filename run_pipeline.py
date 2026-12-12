"""Run the whole local pipeline: queries -> matching -> aggregation -> ranking -> evaluation.

    python run_pipeline.py sigir qwen2.5:7b --patients 3 --trials 5     # quick test
    python run_pipeline.py trec_2021 qwen2.5:7b                         # full cohort

Results are cached in results/, so an interrupted run continues where it stopped.
"""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from trialgpt_common.data import RESULTS_DIR, safe_name


def step(*cmd):
    print(f"\n$ {' '.join(map(str, cmd))}", flush=True)
    subprocess.run([sys.executable, *map(str, cmd)], cwd=ROOT, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("corpus", choices=["sigir", "trec_2021", "trec_2022"])
    parser.add_argument("model")
    parser.add_argument("--patients", type=int)
    parser.add_argument("--trials", type=int)
    parser.add_argument("--no-eval", action="store_true")
    args = parser.parse_args()

    if args.corpus == "trec_2022":
        answer = input("trec_2022 is the final test cohort. Run it now (only once, at the end)? [y/N] ")
        if answer.strip().lower() != "y":
            sys.exit("aborted")

    tag = f"{args.corpus}_{safe_name(args.model)}"
    if args.patients or args.trials:
        tag += f"_p{args.patients or 'all'}_t{args.trials or 'all'}"
    matching = RESULTS_DIR / f"matching_results_{tag}.json"
    aggregation = RESULTS_DIR / f"aggregation_results_{tag}.json"
    run = RESULTS_DIR / f"run_{tag}.json"

    limits = []
    if args.patients:
        limits += ["--patients", args.patients]
    if args.trials:
        limits += ["--trials", args.trials]

    step("trialgpt_matching/run_matching.py", args.corpus, args.model, *limits, "--output", matching)
    step("trialgpt_ranking/run_aggregation.py", args.corpus, args.model, matching, "--output", aggregation)
    step("trialgpt_ranking/rank_results.py", matching, aggregation, "--output", run, "--quiet")
    if not args.no_eval:
        step("trialgpt_ranking/evaluate.py", run, args.corpus)
