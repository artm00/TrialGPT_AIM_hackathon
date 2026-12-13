# Runs: sasha

One row per run, newest at the bottom. Failed runs included. Rules: `docs/LOGGING.md`.

| Run | Status | Proposed by | Cohort | Patients | Model | NDCG@10 | P@10 | Time | Cost | Commit | Hypothesis -> conclusion |
|---|---|---|---|---|---|---:|---:|---|---|---|---|
| [2026-12-12_2305_sigir-full-baseline](2026-12-12_2305_sigir-full-baseline/run.md) | ok | llm:Sasha's Claude + human:Sasha | sigir | all | Qwen/Qwen2.5-14B-Instruct-AWQ | 0.567 | 0.560 | prefilter 22 m… | ~2.3 GPU-h A10G, ~2.5 USD | 30ed8c8 | Full-cohort baseline of the TrialGPT pipeline with Qwen2.5-… -> baseline 0.568; aggregation E + prefilt… |
| [2026-12-13_0948_trec2021-p30-baseline](2026-12-13_0948_trec2021-p30-baseline/run.md) | ok | llm:Sasha's Claude + human:Sasha | trec_2021 | first 30 | Qwen/Qwen2.5-14B-Instruct-AWQ | 0.750 | 0.837 | ~65 min (1 -> … | ~5 GPU-h A10G, ~5.5 USD | 43fffaf | Same pipeline as the sigir baseline on trec_2021 (first 30 … -> TrialGPT 0.745; sigir-tuned weights 0.7… |
