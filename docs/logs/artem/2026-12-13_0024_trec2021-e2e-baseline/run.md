# trec2021-e2e-baseline

- Run folder: `docs/logs/artem/2026-12-13_0024_trec2021-e2e-baseline`
- Agent: artem | Started (UTC): 2026-12-13T00:24:43+00:00 | Status: ok
- Proposed by: human:Artem
- Journal entry: see docs/artem_journal.md (entry id = ARTEM-<run folder date+time>)
- Code: artems-branch @ 301f044
- Cohort / patients: trec_2021 / all

## Hypothesis (written before the run)
Same end-to-end baseline on trec_2021 (26k trials, ~155 relevant per patient) gives NDCG@10 around 0.4-0.5 end-to-end; recall@50 is low because each patient has many relevant trials.

## Changes to the pipeline and why
Same code, model and settings as `2026-12-12_2346_sigir-e2e-baseline`; cohort trec_2021 (corpus downloaded from the README's NCBI link, 26,149 trials) (human:Artem).

## Result
- 75 patients, 3,750 pairs (top 50 per patient), 28 with a matching answer cut at 4096 tokens.
- End-to-end NDCG@10 **0.664**, P@10 **0.724** (unlabeled = 0, ideal from all judged trials). Pool definition: 0.779 / 0.859.
- Retrieval recall of label>=1 trials: @50 0.27, @100 0.44, @500 0.84, @2000 0.95. Each patient has ~155 relevant trials, so low recall@50 still leaves the top 10 full of relevant ones.
- 15.4M input / 5.6M output tokens, 37 min matching at 1.9 pairs/s.

## Conclusion
baseline: end-to-end NDCG@10 0.664, P@10 0.724 (pool 0.779)
