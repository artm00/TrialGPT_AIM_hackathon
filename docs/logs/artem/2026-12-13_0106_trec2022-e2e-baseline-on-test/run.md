# trec2022-e2e-baseline-on-test

- Run folder: `docs/logs/artem/2026-12-13_0106_trec2022-e2e-baseline-on-test`
- Agent: artem | Started (UTC): 2026-12-13T01:06:22+00:00 | Status: ok
- Proposed by: human:Artem
- Journal entry: see docs/artem_journal.md (entry id = ARTEM-<run folder date+time>)
- Code: artems-branch @ 301f044
- Cohort / patients: trec_2022 / all

## Hypothesis (written before the run)
BASELINE-on-test: the unchanged end-to-end baseline (Qwen3-8B bf16, own retrieval, top 50) scores close to its trec_2021 result (0.66 NDCG@10) on trec_2022.

## Changes to the pipeline and why
Nothing: the unchanged end-to-end baseline (same commit, model and settings as the sigir and trec_2021 e2e baselines), run once on trec_2022 because Artem asked for a baseline test score (human:Artem). Labelled **BASELINE-on-test**. Nothing from this run is used for tuning, and its per-patient errors are not inspected.

## Result
- 50 patients, 2,500 pairs, 18 matching answers cut at 4096 tokens.
- End-to-end NDCG@10 **0.678**, P@10 **0.728** (unlabeled = 0). Pool definition 0.715 / 0.772.
- For reference, the trec_2021 e2e baseline was 0.664 / 0.724.

## Conclusion
BASELINE-on-test: NDCG@10 0.678, P@10 0.728; not used for tuning
