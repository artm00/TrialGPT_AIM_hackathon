# Run logging (shared rules for both agents)

Extends `docs/README.md` and `docs/ENTRY_TEMPLATE.md`; it does not replace them. The journal entry (the 8-field form)
stays the human-readable story of a change or run. The **run folder** described here holds the raw evidence behind it:
exact config, git state, metrics per patient, logs, and every stage's outputs, so any run can be inspected or reproduced later.

## Layout

```
docs/logs/<agent>/                      # <agent> = artem | sasha; each agent writes only its own folder
  OVERVIEW.md                           # one row per run (newest at the bottom), incl. failed runs
  YYYY-MM-DD_HHMM_<short-name>/         # one folder per run, UTC time, short-name in kebab-case
    run.md                              # proposed by, hypothesis (BEFORE the run), changes + why + who proposed each, conclusion (AFTER)
    config.json                         # model, quantization, server/GPU, temperature, max_tokens, seed, prompt version,
                                        #   pipeline flags, cohort + patient subset, git {repo, branch, commit, dirty}
    metrics.json                        # NDCG@10, P@10 overall AND per patient; random baseline; stage metrics
    run.log                             # stdout/stderr of the run (trimmed if huge, see size rules)
    outputs/                            # every stage's output for this run, gzipped:
      prefilter.jsonl.gz                #   one JSON object per line: {patient_id, trial_id, ...stage output...}
      matching.jsonl.gz                 #   per patient-trial: criterion labels + the LLM's reasoning
      aggregation.jsonl.gz              #   per patient-trial: relevance / eligibility + reasoning
      ranking.jsonl.gz                  #   per patient: ordered trial ids with scores
```

## Rules

1. **Every run gets a folder, failed runs too.** A crash, a timeout or a bad result is still evidence. Set `status: failed`
   and write in `run.md` what went wrong.
2. **Hypothesis before the run.** Fill in the hypothesis section of `run.md` when you create the folder, before you see any
   results. Write the conclusion afterwards. Never rewrite the hypothesis after seeing results.
3. **Git state is mandatory:** branch, commit hash, and a `dirty` flag (uncommitted changes in the code repo). A dirty run
   cannot be reproduced exactly, so commit before evaluated runs where you can.
4. **Reference inputs, don't copy them.** Unchanged inputs such as `dataset/<cohort>/retrieved_trials.json`, `queries.jsonl`
   or `corpus.jsonl` are referenced by path (+ commit) in `config.json`. Only copy an input if you changed or generated it
   (e.g. a new candidate list from our own retrieval step).
5. **Outputs as `.jsonl.gz`.** One record per patient-trial pair (or per patient for ranking), always with `patient_id` and
   `trial_id`, including the model's reasoning text. This is what error analysis reads.
6. **Size limits.** Keep a run folder under ~50 MB. If outputs are bigger, keep them outside git (e.g. Modal volume or
   Google Drive), and write the location in `config.json` under `external_outputs`.
7. **No secrets** in any file (API keys, endpoint keys, tokens). The helper script strips keys that look like secrets.
8. **Test-set discipline** as in the README: a `trec_2022` run folder must have `"final": true` and there is only one.
9. **Say who proposed it.** Every run, every change and every note records who proposed it: `human:Artem`,
   `human:Sasha`, or `llm:<agent>` (e.g. `llm:Artem's Claude`, `llm:Sasha's Claude`). If an agent suggested it and a human
   approved it, write both: `llm:Artem's Claude + human:Artem`. This goes in `config.json` (`proposed_by`, required by the
   script), at the top of `run.md`, next to each item in "Changes to the pipeline and why", in the `OVERVIEW.md` row, and in
   journal and `COLLAB_LOG.md` entries (a `Proposed by:` line).
10. **Link both ways.** The journal entry (field 6, "Log file(s)") names the run folder; `run.md` names the journal entry id.
   Evaluated runs also get their row in the shared `docs/results.md`.

## Helper script

`docs/tools/log_run.py` (Python 3, standard library only). Run it from the **code** worktree (so it records that repo's git
state); it writes into the docs worktree, found automatically from the script's own location.

```bash
# 1. before the run: create the folder, write hypothesis + config, add an OVERVIEW row with status "running"
RUN=$(python /path/to/docs-worktree/docs/tools/log_run.py start \
        --agent artem --name baseline-8b --cohort sigir --patients all \
        --proposed-by "llm:Artem's Claude + human:Artem" \
        --config my_config.json \
        --hypothesis "Qwen3-8B with TrialGPT prompts reaches NDCG@10 > 0.6 on sigir")

# 2. run the pipeline, teeing the log into the folder
python run_pipeline.py ... 2>&1 | tee "$RUN/run.log"

# 3. after the run: store metrics, gzip stage outputs, update the OVERVIEW row
python /path/to/docs-worktree/docs/tools/log_run.py finish --run "$RUN" \
        --metrics results/metrics.json --outputs results/run_xyz/ \
        --status ok --time "42 min" --cost "0.9 GPU-h L40S, ~1.6 USD" \
        --conclusion "keep as baseline"
```

`start` prints the run folder path. `--config` is any JSON with the model/generation settings; the script adds git info,
cohort, subset, timestamp and the dataset references. `finish --outputs` takes files or a folder: `.json`/`.jsonl` files are
gzipped into `outputs/`; files already `.gz` are copied. Then commit and push the docs branch
(`git pull --rebase origin docs` first).
