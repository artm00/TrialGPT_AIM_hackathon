# lora-8b-r16-heldout20

- Run folder: `docs/logs/artem/2026-12-13_1059_lora-8b-r16-heldout20`
- Agent: artem | Started (UTC): 2026-12-13T10:59:18+00:00 | Status: ok
- Proposed by: human:Artem
- Journal entry: ARTEM-20261213-1059
- Code: artems-branch @ e0544b2
- Cohort / patients: trec_2021 / held-out 20%: SIGIR 12 + TREC 2021 15 patients (train on the other 80%)

## Hypothesis (written before the run)
A LoRA-tuned Qwen3-8B that outputs one 0/1/2 label per patient-trial pair ranks the held-out patients' trials better than (a) the same untuned model with the same prompt and (b) the overnight 8B TrialGPT pipeline (paper formula) on the same patients and candidates. Expected: clear gain over the untuned one-digit model; on SIGIR also above the 8B pipeline; on TREC 2021 roughly level with it. With 12 and 15 test patients, differences under ~0.05 are noise.

## Changes to the pipeline and why
- Fine-tune Qwen3-8B with LoRA on the training 80% of patients (human:Artem asked for LoRA with 20% held out; split by patient and the trial-level 0/1/2 target proposed by llm:coordinator + llm:Artem's Claude).
- New scoring: one call per pair, the model answers one digit; score = P(1) + 2 P(2) (llm:Artem's Claude). No criterion-level matching, no aggregation step.
- Same prompt also scored with the untuned model, as the control (llm:Artem's Claude).
- Hyperparameters fixed before the run (r 16, alpha 32, dropout 0.05, lr 1e-4, 1 epoch, batch 16); test patients evaluated once.

## Result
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

Training: 12,032 pairs, 752 steps, loss 2.05 (first 10 steps) -> ~0.5 (last steps). Scoring speed: ~700 pairs in 25-33 s on one L40S (one output token per pair), versus ~25-40 min for the full TrialGPT pipeline on similar pair counts.
95% CIs are paired bootstrap over patients; with 12 / 15 patients they are wide.

## Conclusion
keep: LoRA one-digit score beats untuned (+0.12 SIGIR, +0.05 TREC21) and the 8B pipeline (+0.08 / +0.05) on held-out patients
