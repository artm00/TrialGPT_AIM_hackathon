# sigir-e2e-14b-fp8

- Run folder: `docs/logs/artem/2026-12-13_0131_sigir-e2e-14b-fp8`
- Agent: artem | Started (UTC): 2026-12-13T01:31:21+00:00 | Status: ok
- Proposed by: llm:Artem's Claude + human:Artem
- Journal entry: see docs/artem_journal.md (entry id = ARTEM-<run folder date+time>)
- Code: artems-branch @ 301f044
- Cohort / patients: sigir / all

## Hypothesis (written before the run)
End to end with Qwen3-14B-FP8 for keywords, matching and aggregation beats the 8B e2e baseline (0.342) by about 0.03 on sigir.

## Changes to the pipeline and why
Compared with `2026-12-12_2346_sigir-e2e-baseline`: Qwen3-14B-FP8 for every LLM stage (keyword generation, matching, aggregation) instead of Qwen3-8B bf16. Same retrieval method, top 50, prompts and caps (llm:Artem's Claude + human:Artem).

## Result
- End-to-end NDCG@10 **0.390** (8B: 0.342, +0.048), P@10 0.393 (8B: 0.348). Pool definition 0.545 (8B 0.514).
- 14B keywords improve retrieval: recall@50 0.586 (8B 0.557), recall@10 0.239 (8B 0.191).
- Random order of the same top-50: 0.168. Retrieval order alone (8B keywords, no LLM ranking): 0.276.
- 2,900 pairs, 2 matching answers cut off; 1,482 pairs reused from the 14B paper-candidates run.

## Conclusion
keep: e2e NDCG@10 0.390 vs 8B 0.342 (+0.048)
