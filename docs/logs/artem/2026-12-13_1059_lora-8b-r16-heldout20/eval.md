## SIGIR, 12 held-out patients, paper candidate lists

Random order: 0.213

| Run | NDCG@10 (challenge) | P@10 | vs LoRA: mean diff [95% CI], LoRA better/worse patients |
|---|---:|---:|---|
| LoRA Qwen3-8B (one-digit score) | 0.668 | 0.625 |  |
| untuned Qwen3-8B, same prompt | 0.549 | 0.525 | +0.119 [+0.039, +0.203], 10/1 |
| overnight 8B pipeline (paper formula) | 0.590 | 0.558 | +0.078 [-0.009, +0.163], 8/3 |
| overnight 14B-FP8 pipeline (paper formula) | 0.621 | 0.550 | +0.047 [-0.061, +0.147], 7/4 |

## TREC 2021, 15 held-out patients, our own retrieval (LLM reads top 50)

| Run | NDCG@10 (challenge) | NDCG@10 strict (unlabeled = 0) | P@10 strict | vs LoRA (challenge): mean diff [95% CI], better/worse |
|---|---:|---:|---:|---|
| LoRA Qwen3-8B (one-digit score) | 0.803 | 0.668 | 0.727 |  |
| untuned Qwen3-8B, same prompt | 0.752 | 0.648 | 0.720 | +0.051 [+0.005, +0.100], 11/3 |
| overnight 8B pipeline (paper formula) | 0.756 | 0.640 | 0.693 | +0.047 [-0.001, +0.100], 10/5 |
| retrieval order only (no LLM) | 0.590 | 0.496 | 0.580 | +0.214 [+0.118, +0.316], 14/1 |
