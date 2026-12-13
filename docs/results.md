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
| 2026-12-12 23:46 | Artem | sigir | 58 x top-50 own retrieval (end to end) | Qwen3-8B bf16, vLLM 0.35, Modal L40S | fullpipe, paper prompts, no cached intermediates | 0.342 (e2e; pool 0.514) | 0.168 | 0.348 | 25 of 2,900 | 30 min | artems-branch @ fbf762d |
| 2026-12-13 00:16 | Artem | sigir | 58 x all paper candidates (3,141) | Qwen3-8B bf16, vLLM 0.35, Modal L40S | fullpipe, --candidates given | 0.563 (pool) | 0.271 | 0.528 | 20 of 3,141 | 23 min | artems-branch @ fbf762d+dirty |
| 2026-12-13 00:24 | Artem | trec_2021 | 75 x top-50 own retrieval (end to end) | Qwen3-8B bf16, vLLM 0.35, Modal L40S | fullpipe | 0.664 (e2e; pool 0.779) | 0.453 | 0.724 | 28 of 3,750 | 40 min | artems-branch @ 301f044 |
| 2026-12-13 00:40 | Artem | sigir | first 20 x all paper candidates (1,130) | Qwen3-14B-FP8, vLLM 0.35, Modal L40S | fullpipe, --candidates given; Sasha 6x20 subset: 0.812 | 0.621 (pool) | 0.265 | 0.560 | 0 | 18 min | artems-branch @ 301f044 |
| 2026-12-13 01:01 | Artem | sigir | 58 x all paper candidates (3,141) | Qwen3-14B-FP8, vLLM 0.35, Modal L40S | fullpipe, --candidates given | 0.600 (pool) | 0.271 | 0.553 | 2 of 3,141 | 28 min | artems-branch @ 301f044 |
| 2026-12-13 01:06 | Artem | trec_2022 BASELINE-on-test | 50 x top-50 own retrieval (end to end) | Qwen3-8B bf16, vLLM 0.35, Modal L40S | unchanged e2e baseline, run once on Artem's request, not used for tuning | 0.678 (e2e; pool 0.715) | n/a | 0.728 | 18 of 2,500 | 25 min | artems-branch @ 301f044 |
| 2026-12-13 01:31 | Artem | sigir | 58 x top-50 own retrieval (end to end) | Qwen3-14B-FP8, vLLM 0.35, Modal L40S | fullpipe, 14B for keywords + matching + aggregation | 0.390 (e2e; pool 0.545) | 0.178 | 0.393 | 2 of 2,900 | 30 min | artems-branch @ 301f044 |
| 2026-12-13 01:40 | Artem | trec_2021 | first 30 x top-50 own retrieval (end to end) | Qwen3-14B-FP8, vLLM 0.35, Modal L40S | fullpipe; 8B on same 30 patients: 0.622 | 0.627 (e2e; pool 0.761) | 0.449 | 0.683 | 0 | 37 min | artems-branch @ 301f044 |
| 2026-12-13 09:50 | Sasha | sigir | 58 x all (3,141) | Qwen2.5-14B-Instruct-AWQ, vLLM 0.8.5 V0 + prefix caching, Modal A10G | 24 workers, prefilter >= 20, TrialGPT scoring | 0.567 | 0.269 | 0.560 | 0 | ~2.3 GPU-h, ~2.5 USD | sashas-branch @ 2099862 |
| 2026-12-13 10:52 | Sasha | trec_2021 | first 30 x all (6,755) | Qwen2.5-14B-Instruct-AWQ, vLLM 0.8.5 V0, Modal A10G x1-10 | prefilter >= 20, TrialGPT scoring | 0.750 | 0.456 | 0.837 | 0 | ~65 min, ~5.5 USD | sashas-branch @ 2062038 |
| 2026-12-13 10:55 | Sasha | sigir | 58 x all (3,141) | same + probability prefilter + MedCPT (local) | scoring tuned on sigir (cross_check.py) | 0.615 | 0.269 | n/a | 0 | +3 min LLM, ~0.3 USD | sashas-branch @ 2062038 |
| 2026-12-13 10:55 | Sasha | trec_2021 | first 30 x all (6,755) | same | weights tuned on sigir, transferred (no trec tuning) | 0.780 | 0.456 | n/a | 0 | +5 min LLM, ~0.5 USD | sashas-branch @ 2062038 |
| 2026-12-13 10:55 | Sasha | sigir / trec_2021 | 58 x all / first 30 x all | Qwen2.5-14B-AWQ, one-token probability prefilter only | score = P(1) + 2 P(2), no matching | 0.576 / 0.806 | 0.269 / 0.456 | 0.569 / 0.883 | 0 | 3 / 5 min | sashas-branch @ 2062038 |
| 2026-12-13 11:10 | Sasha | trec_2021 | 75 x all (15,437) | Qwen2.5-14B-Instruct-AWQ, one-token probability prefilter only | score = P(1) + 2 P(2), no matching, nothing tuned on patients 31-75 (those alone: 0.846) | 0.830 | n/a | 0.901 | 0 | 6 min, ~1 USD | sashas-branch @ 939b949 |
| 2026-12-13 11:10 | Sasha | trec_2021 | 75 x all (15,437) | MedCPT cross-encoder only (local RTX 5070) | raw logit | 0.632 | n/a | 0.808 | 0 | 70 s, 0 USD | sashas-branch @ 939b949 |
| 2026-12-13 10:59 | Artem | sigir | held-out 12 patients (20%) x all paper candidates (654) | Qwen3-8B bf16 + LoRA r16 (trained on other 80% of SIGIR + TREC 2021 patients), vLLM 0.35, Modal L40S | one-digit 0/1/2 score P(1)+2P(2); untuned same prompt 0.549; 8B pipeline same patients 0.590; challenge evaluator | 0.668 | 0.213 | 0.625 | 0 | 36 min train H100 + 1 min score, ~3 USD | artems-branch @ e0544b2 |
| 2026-12-13 10:59 | Artem | trec_2021 | held-out 15 patients (20%) x top-50 own retrieval (750) | Qwen3-8B bf16 + LoRA r16 (same adapter) | as above; untuned 0.752; 8B pipeline same patients 0.756; challenge evaluator (strict e2e 0.668) | 0.803 | n/a | 0.727 (strict) | 0 | 1 min score | artems-branch @ e0544b2 |
| 2026-12-13 12:50 | Sasha | trec_2021 | first 5 x all (1,145) | **local**: qwen2.5:7b Q4_K_M, Ollama, RTX 5070 Laptop 8 GB | one-token probability prefilter only; same pairs with Modal 14B: 0.852 / P@10 0.90 | 0.792 | n/a | 0.880 | 0 | ~25 min on AC power (2.5 s/pair; ~30 s/pair on battery) | sashas-branch @ 939b949 |
