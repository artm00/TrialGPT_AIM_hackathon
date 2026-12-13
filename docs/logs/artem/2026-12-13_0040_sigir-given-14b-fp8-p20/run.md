# sigir-given-14b-fp8-p20

- Run folder: `docs/logs/artem/2026-12-13_0040_sigir-given-14b-fp8-p20`
- Agent: artem | Started (UTC): 2026-12-13T00:40:47+00:00 | Status: ok
- Proposed by: llm:Artem's Claude + human:Artem
- Journal entry: see docs/artem_journal.md (entry id = ARTEM-<run folder date+time>)
- Code: artems-branch @ 301f044
- Cohort / patients: sigir / first 20

## Hypothesis (written before the run)
Qwen3-14B-FP8 (fits 24 GB) beats Qwen3-8B bf16 on the paper candidates: pool NDCG@10 +0.05 or more on the first 20 sigir patients, and reaches Sasha's 0.858 on her 6x20 subset.

## Changes to the pipeline and why
Model only: Qwen3-14B-FP8 (official FP8 checkpoint, ~15 GB of weights, fits the 24 GB limit) instead of Qwen3-8B bf16. Same prompts, caps and code. Second Modal app `trialgpt-vllm-14b`, L40S, up to 2 containers (llm:Artem's Claude + human:Artem, within the overnight brief to try to beat Sasha's agent).

## Result
Paper candidates, first 20 sigir patients (1,130 pairs, 0 failures). Compared with `2026-12-13_0016_sigir-given-baseline` (8B) on exactly the same pairs:

| subset | 14B paper formula | 8B paper formula | 14B aggregation only | 8B aggregation only | Sasha |
|---|---:|---:|---:|---:|---:|
| first 20 patients | **0.621** | 0.582 | 0.644 | 0.578 | n/a |
| Sasha 6x20 | **0.812** | 0.722 | 0.757 | 0.697 | 0.858 |
| Sasha 3x20 | 0.756 | 0.799 | 0.753 | 0.759 | 0.845 |

14B writes ~30% fewer output tokens per pair (1,225 vs 1,580). Throughput 1.0 pairs/s on 2 GPUs.

## Conclusion
keep 14B-FP8: +0.04 pool NDCG@10 vs 8B on same 20 patients; 6x20 0.812 vs Sasha 0.858
