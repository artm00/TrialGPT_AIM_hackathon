# Results (append-only)

NDCG@10 and P@10 per patient, averaged; computed by `trialgpt_ranking/evaluate.py` (`sashas-branch`) on the
shuffled candidate lists. "Random" = mean NDCG@10 of 200 random orderings of the same scored trials.
Small samples (few patients or trials) only check the wiring; compare full cohorts.

| Date (UTC) | Who | Cohort | Patients x trials | Model / server | Settings | NDCG@10 | Random | P@10 | Errors | Time | Branch @ commit |
|---|---|---|---|---|---|---:|---:|---:|---:|---|---|
| 2026-12-12 16:05 | Sasha | sigir | 3 x 5 | qwen2.5:7b, Ollama, RTX 5070 laptop 8 GB | sequential, no prefilter | 0.788 | 0.697 | 0.233 | 0 | 13.4 min | feature/local-llm-pipeline @ cdfe24a |
| 2026-12-12 16:30 | Sasha | sigir | 3 x 5 | Qwen2.5-14B-Instruct-AWQ, vLLM, Modal A10G | sequential, no prefilter | 1.000 | 0.697 | 0.233 | 0 | 4.0 min | feature/local-llm-pipeline @ 885779e |
| 2026-12-12 17:00 | Sasha | sigir | 3 x 20 | Qwen2.5-14B-Instruct-AWQ, vLLM V1, Modal A10G | 16 workers, prefilter >= 20 | 0.845 | 0.407 | 0.667 | 4 of 28 aggregations | 1.1 min (cached) | sashas-branch (pre-331701c) |
| 2026-12-12 17:05 | Sasha | sigir | 6 x 20 | Qwen2.5-14B-Instruct-AWQ, vLLM V0, Modal A10G | 16 workers, prefilter >= 20 | 0.858 | 0.388 | 0.617 | 0 | 6.8 min | sashas-branch @ 331701c |
