# trec2021-e2e-14b-fp8-p30

- Run folder: `docs/logs/artem/2026-12-13_0140_trec2021-e2e-14b-fp8-p30`
- Agent: artem | Started (UTC): 2026-12-13T01:40:18+00:00 | Status: ok
- Proposed by: llm:Artem's Claude + human:Artem
- Journal entry: see docs/artem_journal.md (entry id = ARTEM-<run folder date+time>)
- Code: artems-branch @ 301f044
- Cohort / patients: trec_2021 / first 30

## Hypothesis (written before the run)
Qwen3-14B-FP8 end to end beats the 8B e2e baseline on the same first 30 trec_2021 patients by about 0.03 NDCG@10.

## Changes to the pipeline and why
Compared with `2026-12-13_0024_trec2021-e2e-baseline`: Qwen3-14B-FP8 for every LLM stage; only the first 30 patients, to stay within the €20 budget (llm:Artem's Claude + human:Artem).

## Result
Same 30 patients, 8B baseline values taken from its per-patient metrics:

| metric | 14B-FP8 | 8B bf16 |
|---|---:|---:|
| NDCG@10 end to end | 0.627 | 0.622 |
| P@10 | 0.683 | 0.680 |
| NDCG@10 pool | 0.761 | 0.748 |
| retrieval recall@50 | 0.209 | 0.211 |

Random order of the same top-50: 0.449. 1,500 pairs, 0 failures.

## Conclusion
inconclusive: 0.627 vs 8B 0.622 on same 30 patients (noise)
