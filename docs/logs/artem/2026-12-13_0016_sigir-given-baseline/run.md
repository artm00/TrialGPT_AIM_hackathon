# sigir-given-baseline

- Run folder: `docs/logs/artem/2026-12-13_0016_sigir-given-baseline`
- Agent: artem | Started (UTC): 2026-12-13T00:16:47+00:00 | Status: ok
- Proposed by: llm:Artem's Claude + human:Artem
- Journal entry: see docs/artem_journal.md (entry id = ARTEM-<run folder date+time>)
- Code: artems-branch @ fbf762d (dirty!)
- Cohort / patients: sigir / all

## Hypothesis (written before the run)
Same Qwen3-8B paper pipeline on the paper's candidate lists scores NDCG@10 (pool definition) around 0.7, below Sasha's Qwen2.5-14B-AWQ.

## Changes to the pipeline and why
Same code and model as `2026-12-12_2346_sigir-e2e-baseline`; only the candidates differ: the paper's `retrieved_trials.json` lists (groups merged, labels dropped) instead of our retrieval, so the score can be compared with Sasha's runs (llm:Artem's Claude + human:Artem). 1,521 of 3,141 pairs were reused from the e2e run's cache (same model, prompts and caps).

## Result
- All 58 patients, 3,141 pairs: NDCG@10 (pool, Sasha's definition) **0.563**, P@10 0.528. 20 pairs had a matching answer cut at 4096 tokens.
- Score variants on the same cached answers (`compare_sasha_subsets.txt`): paper formula 0.567, aggregation score alone 0.569, matching score alone 0.442.
- On Sasha's subsets (same shuffle as her `load_candidates`): 6x20 **0.722** vs her 0.858 (Qwen2.5-14B-AWQ); 3x20 0.799 vs her 0.845.

## Conclusion
pool NDCG@10 0.563; on Sasha's 6x20 subset 0.722 vs her 0.858: 8B is behind 14B-AWQ
