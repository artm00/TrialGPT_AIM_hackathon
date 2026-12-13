# sigir-given-14b-fp8-all

- Run folder: `docs/logs/artem/2026-12-13_0101_sigir-given-14b-fp8-all`
- Agent: artem | Started (UTC): 2026-12-13T01:01:59+00:00 | Status: ok
- Proposed by: llm:Artem's Claude + human:Artem
- Journal entry: see docs/artem_journal.md (entry id = ARTEM-<run folder date+time>)
- Code: artems-branch @ 301f044
- Cohort / patients: sigir / all

## Hypothesis (written before the run)
On all 58 sigir patients, Qwen3-14B-FP8 beats the 8B baseline (0.563 pool NDCG@10) by about 0.04.

## Changes to the pipeline and why
Same as `2026-12-13_0040_sigir-given-14b-fp8-p20`, extended to all 58 patients (the first 20 patients' pairs reused from cache) (llm:Artem's Claude + human:Artem).

## Result
- All sigir, 3,141 pairs, 2 with a matching answer cut off: pool NDCG@10 **0.600** (8B baseline 0.563, +0.037), P@10 0.553 (8B 0.528).
- Aggregation score alone 0.618 (8B 0.569); matching score alone 0.519 (8B 0.442).
- Sasha subsets unchanged from the p20 run (6x20 0.812, 3x20 0.756); Sasha has not published her full-sigir number yet, so there is no all-patient comparison.

## Conclusion
keep 14B-FP8: pool NDCG@10 0.599 vs 8B 0.563 on all sigir
