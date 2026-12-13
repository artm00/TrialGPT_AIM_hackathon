# trec2021-p30-baseline

- Run folder: `docs\logs\sasha\2026-12-13_0948_trec2021-p30-baseline`
- Agent: sasha | Started (UTC): 2026-12-13T09:48:17+00:00 | Status: ok
- Proposed by: llm:Sasha's Claude + human:Sasha
- Journal entry: <ENTRY ID in docs/sasha_journal.md>
- Code: sashas-branch @ 43fffaf
- Cohort / patients: trec_2021 / first 30

## Hypothesis (written before the run)
Same pipeline as the sigir baseline on trec_2021 (first 30 patients): NDCG@10 0.65-0.75; the sigir-tuned scoring (E + prefilter + age penalty) also beats the TrialGPT formula here

## Changes to the pipeline and why
<what changed since the previous run, and the reason; for EACH change say who proposed it: human:Artem | human:Sasha | llm:<agent>>

## Result
<filled after the run: key metrics, compared to which run>

## Conclusion
TrialGPT 0.745; sigir-tuned weights 0.780; probability prefilter alone 0.806
