"""Run the whole pipeline: queries -> [prefilter] -> matching -> aggregation -> ranking -> evaluation.

    python run_pipeline.py sigir qwen2.5:7b --patients 3 --trials 5     # quick local test
    python run_pipeline.py trec_2021 qwen2.5:7b                         # full cohort, local
    python run_pipeline.py sigir Qwen/Qwen2.5-14B-Instruct-AWQ --env .env.modal --workers 16 --prefilter

--workers N   parallel requests: 1 for Ollama on one GPU, 8-32 for a vLLM server (Modal)
--prefilter   stage 1: one cheap relevance call per trial; matching only runs on trials with
              relevance >= --threshold (default 20). Skipped trials stay in the ranking, at the bottom.

Results are cached in results/, so an interrupted run continues where it stopped.
"""

import argparse
import os
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
from trialgpt_common.data import RESULTS_DIR, safe_name


def step(*cmd):
    print(f"\n$ {' '.join(map(str, cmd))}", flush=True)
    env = {**os.environ, "PYTHONIOENCODING": "utf-8"}
    subprocess.run([sys.executable, *map(str, cmd)], cwd=ROOT, check=True, env=env)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("corpus", choices=["sigir", "trec_2021", "trec_2022"])
    parser.add_argument("model")
    parser.add_argument("--patients", type=int)
    parser.add_argument("--trials", type=int)
    parser.add_argument("--workers", type=int, default=1)
    parser.add_argument("--prefilter", action="store_true", help="run the stage-1 relevance filter first")
    parser.add_argument("--threshold", type=float, default=20)
    parser.add_argument("--no-eval", action="store_true")
    parser.add_argument("--env", help="file with LLM_BASE_URL / LLM_API_KEY lines, e.g. .env.modal")
    args = parser.parse_args()

    if args.env:
        with open(args.env, encoding="utf-8") as f:
            for line in f:
                if "=" in line and not line.lstrip().startswith("#"):
                    key, value = line.strip().split("=", 1)
                    os.environ[key] = value
        print(f"using LLM endpoint {os.environ.get('LLM_BASE_URL')}")

    if args.corpus == "trec_2022":
        answer = input("trec_2022 is the final test cohort. Run it now (only once, at the end)? [y/N] ")
        if answer.strip().lower() != "y":
            sys.exit("aborted")

    tag = f"{args.corpus}_{safe_name(args.model)}"
    if args.patients or args.trials:
        tag += f"_p{args.patients or 'all'}_t{args.trials or 'all'}"
    prefilter = RESULTS_DIR / f"prefilter_results_{tag}.json"
    suffix = f"_pf{args.threshold:g}" if args.prefilter else ""
    matching = RESULTS_DIR / f"matching_results_{tag}.json"
    aggregation = RESULTS_DIR / f"aggregation_results_{tag}.json"
    run = RESULTS_DIR / f"run_{tag}{suffix}.json"
    # raw text of every unparsable model answer, for error analysis
    os.environ.setdefault("LLM_LOG_FILE", str(RESULTS_DIR / "logs" / f"llm_failures_{tag}.jsonl"))

    limits = []
    if args.patients:
        limits += ["--patients", args.patients]
    if args.trials:
        limits += ["--trials", args.trials]
    workers = ["--workers", args.workers]

    pre_args = []
    if args.prefilter:
        step("trialgpt_matching/run_prefilter.py", args.corpus, args.model, *limits, *workers, "--output", prefilter)
        pre_args = ["--prefilter", prefilter]

    # matching/aggregation caches are shared: a trial matched once is never matched again,
    # so lowering the threshold later only adds the newly kept trials
    step("trialgpt_matching/run_matching.py", args.corpus, args.model, *limits, *workers,
         *pre_args, *(["--threshold", args.threshold] if args.prefilter else []), "--output", matching)
    step("trialgpt_ranking/run_aggregation.py", args.corpus, args.model, matching, *workers, "--output", aggregation)

    # rank only what this run selected: with a prefilter, use the kept trials + the skipped ones at the bottom
    rank_cmd = ["trialgpt_ranking/rank_results.py", matching, aggregation, "--output", run, "--quiet", *pre_args]
    if args.prefilter:
        rank_cmd += ["--threshold", args.threshold]
    step(*rank_cmd)
    if not args.no_eval:
        step("trialgpt_ranking/evaluate.py", run, args.corpus, *pre_args)
