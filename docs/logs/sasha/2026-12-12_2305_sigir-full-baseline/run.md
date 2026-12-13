# sigir-full-baseline

- Run folder: `docs\logs\sasha\2026-12-12_2305_sigir-full-baseline`
- Agent: sasha | Started (UTC): 2026-12-12T23:05:56+00:00 | Status: ok
- Proposed by: llm:Sasha's Claude + human:Sasha
- Journal entry: <ENTRY ID in docs/sasha_journal.md>
- Code: sashas-branch @ 30ed8c8
- Cohort / patients: sigir / all

## Hypothesis (written before the run)
Full-cohort baseline of the TrialGPT pipeline with Qwen2.5-14B-AWQ and prefilter>=20: NDCG@10 between 0.60 and 0.75 on sigir; needed as reference for all improvements

## Changes to the pipeline and why
<what changed since the previous run, and the reason; for EACH change say who proposed it: human:Artem | human:Sasha | llm:<agent>>

## Result
<filled after the run: key metrics, compared to which run>

## Conclusion
baseline 0.568; aggregation E + prefilter relevance + age rule ranks best
