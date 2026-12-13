# Runs: artem

One row per run, newest at the bottom. Failed runs included. Rules: `docs/LOGGING.md`.

| Run | Status | Proposed by | Cohort | Patients | Model | NDCG@10 | P@10 | Time | Cost | Commit | Hypothesis -> conclusion |
|---|---|---|---|---|---|---:|---:|---|---|---|---|
| [2026-12-12_2346_sigir-e2e-baseline](2026-12-12_2346_sigir-e2e-baseline/run.md) | ok | human:Artem | sigir | all | Qwen/Qwen3-8B | 0.342 | 0.348 | 30 min | ~1.5 GPU-h L40S (3 conta… | fbf762d | Full paper pipeline with Qwen3-8B bf16 and our own retrieva… -> baseline: end-to-end NDCG@10 0.342 (poo… |
| [2026-12-13_0016_sigir-given-baseline](2026-12-13_0016_sigir-given-baseline/run.md) | ok | llm:Artem's Claude + human:Artem | sigir | all | Qwen/Qwen3-8B | 0.543 | 0.528 | 23 min | ~2.5 USD (1,620 new pair… | fbf762d+dirty | Same Qwen3-8B paper pipeline on the paper's candidate lists… -> pool NDCG@10 0.563; on Sasha's 6x20 sub… |
| [2026-12-13_0024_trec2021-e2e-baseline](2026-12-13_0024_trec2021-e2e-baseline/run.md) | ok | human:Artem | trec_2021 | all | Qwen/Qwen3-8B | 0.664 | 0.724 | 40 min | ~1.9 GPU-h L40S, ~3.8 USD | 301f044 | Same end-to-end baseline on trec_2021 (26k trials, ~155 rel… -> baseline: end-to-end NDCG@10 0.664, P@1… |
| [2026-12-13_0040_sigir-given-14b-fp8-p20](2026-12-13_0040_sigir-given-14b-fp8-p20/run.md) | ok | llm:Artem's Claude + human:Artem | sigir | first 20 | Qwen/Qwen3-14B-FP8 | 0.585 | 0.560 | 18 min | ~0.6 GPU-h L40S, ~1.2 USD | 301f044 | Qwen3-14B-FP8 (fits 24 GB) beats Qwen3-8B bf16 on the paper… -> keep 14B-FP8: +0.04 pool NDCG@10 vs 8B … |
| [2026-12-13_0101_sigir-given-14b-fp8-all](2026-12-13_0101_sigir-given-14b-fp8-all/run.md) | ok | llm:Artem's Claude + human:Artem | sigir | all | Qwen/Qwen3-14B-FP8 | 0.580 | 0.553 | 28 min | ~1.1 GPU-h L40S, ~2.2 USD | 301f044 | On all 58 sigir patients, Qwen3-14B-FP8 beats the 8B baseli… -> keep 14B-FP8: pool NDCG@10 0.599 vs 8B … |
| [2026-12-13_0106_trec2022-e2e-baseline-on-test](2026-12-13_0106_trec2022-e2e-baseline-on-test/run.md) | ok | human:Artem | trec_2022 | all | Qwen/Qwen3-8B | 0.678 | 0.728 | 25 min | ~1.3 GPU-h L40S, ~2.5 USD | 301f044 | BASELINE-on-test: the unchanged end-to-end baseline (Qwen3-… -> BASELINE-on-test: NDCG@10 0.678, P@10 0… |
| [2026-12-13_0131_sigir-e2e-14b-fp8](2026-12-13_0131_sigir-e2e-14b-fp8/run.md) | running | llm:Artem's Claude + human:Artem | sigir | all | Qwen/Qwen3-14B-FP8 |  |  |  |  | 301f044 | End to end with Qwen3-14B-FP8 for keywords, matching and ag… |
