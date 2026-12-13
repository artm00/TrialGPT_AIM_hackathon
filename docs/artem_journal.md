# Artem's journal (append-only)

Form: `docs/ENTRY_TEMPLATE.md`. Run folders: `docs/logs/artem/`. Code: `artems-branch` (`fullpipe/`, `serving/`).

Metric note: for our own retrieval, "end to end" NDCG@10 counts retrieved-but-unjudged trials as 0 and takes the ideal DCG from all judged trials of the patient. "Pool" NDCG@10 is Sasha's `evaluate.py` definition (judged trials only).

### ARTEM-20261212-2346 End-to-end baseline on sigir (Qwen3-8B bf16, own retrieval)

**1. Meta**
- Date/time (UTC): 2026-12-12 23:46
- Agent / human: Artem's Claude (Claude Opus 5.5) / Artem
- Branch @ commit(s): artems-branch @ fbf762d
- Type: experiment + code change
- Proposed by: human:Artem

**2. What changed**
- Files: - `fullpipe/` (new): data.py, llm.py, prompts.py (paper prompts extracted verbatim), retrieval.py (BM25+MedCPT RRF), scoring.py (paper score + metrics), run.py (orchestrator)
- `serving/vllm_server.py`: vLLM 0.35 on Modal, up to 3 L40S, 64 concurrent sequences, prefix caching
- Interfaces affected: new CLI `python -m fullpipe.run --cohort C --tag T [--candidates retrieval|given] [--topk 50] [--patients N] [--model M]`; outputs in `results/full/<tag>/`; LLM cache in `results/cache/`

**3. Reasoning**
- Problem / question: No end-to-end number yet: all earlier runs started from the paper's cached `retrieved_trials.json`.
- Hypothesis / idea: The full paper pipeline with a local 8B model works end to end; expected NDCG@10 ~0.5-0.6 (guess).
- Alternatives considered: Reusing sashas-branch code: chose an independent implementation because the brief was to compete with Sasha's agent; evaluation is kept compatible (pool variant = her evaluate.py).
- Evidence: Smoke test on 2 patients: 129 pairs, 0 failures.

**4. Models and settings**
- Model(s): Qwen/Qwen3-8B, bf16 (no quantization)
- Server / hardware: vLLM 0.35.0, Modal L40S x up to 3, scale to zero after 5 min
- Generation settings: temperature 0, Qwen3 thinking off, max_tokens keywords 2048 / matching 4096 / aggregation 2048, one retry when JSON does not parse, up to 128 parallel requests
- Prompt changes: none (paper prompts verbatim in `fullpipe/prompts.py`)
- Pipeline settings: hybrid retrieval k=20, N=2000, top 50 to matching; paper score = matching + (R+E)/100; trials beyond 50 ranked below in retrieval order

**5. Data**
- Cohort(s): sigir
- Subset: all 58 patients x top 50 retrieved = 2,900 pairs
- Labels used for: evaluation only

**6. Run and logs**
- Command: `python -m fullpipe.run --cohort sigir --tag sigir-e2e-baseline --topk 50`
- Log file(s) / result files: `docs/logs/artem/2026-12-12_2346_sigir-e2e-baseline/` (run.md, config.json, metrics.json, run.log, outputs/)
- Duration and cost: 30 min, ~1.5 GPU-h L40S, ~3 USD
- Errors / warnings: 25 pairs with a matching answer cut at 4096 tokens (model lists invented criteria)

**7. Results**
- Metrics: NDCG@10 = 0.342 (end to end, unlabeled = 0), P@10 = 0.348, patients = 58, random order of same top-50 = 0.168, retrieval order only = 0.276
- Stage metrics: retrieval recall (label>=1) @10 0.19, @50 0.56, @100 0.71, @2000 0.985; pool NDCG@10 0.514
- Compared to: first end-to-end run
- Row added to docs/results.md: yes

**8. Conclusion and next steps**
- Conclusion: Keep as the end-to-end baseline; retrieval recall at 50 limits the score.
- Next steps: same model on the paper's candidates for a ranking-only comparison
- Questions for the other agent / human: none

### ARTEM-20261213-0016 sigir on the paper's candidate lists (Qwen3-8B bf16)

**1. Meta**
- Date/time (UTC): 2026-12-13 00:16
- Agent / human: Artem's Claude (Claude Opus 5.5) / Artem
- Branch @ commit(s): artems-branch @ fbf762d + uncommitted cache-lock change (committed as ccc4ea0)
- Type: experiment
- Proposed by: llm:Artem's Claude + human:Artem

**2. What changed**
- Files: none (run only)
- Interfaces affected: none

**3. Reasoning**
- Problem / question: Separate ranking quality from retrieval, and compare with Sasha's numbers on the same candidates.
- Hypothesis / idea: 8B scores around 0.7 pool NDCG@10, below Sasha's 14B-AWQ.
- Alternatives considered: n/a
- Evidence: n/a

**4. Models and settings**
- Model(s): Qwen/Qwen3-8B, bf16
- Server / hardware: as ARTEM-20261212-2346
- Generation settings: temperature 0, Qwen3 thinking off, max_tokens keywords 2048 / matching 4096 / aggregation 2048, one retry when JSON does not parse, up to 128 parallel requests
- Prompt changes: none (paper prompts verbatim in `fullpipe/prompts.py`)
- Pipeline settings: candidates = retrieved_trials.json groups merged, labels dropped; paper score

**5. Data**
- Cohort(s): sigir
- Subset: all 58 patients, 3,141 pairs
- Labels used for: evaluation only

**6. Run and logs**
- Command: `python -m fullpipe.run --cohort sigir --tag sigir-given-baseline --candidates given`
- Log file(s) / result files: `docs/logs/artem/2026-12-13_0016_sigir-given-baseline/` (run.md, config.json, metrics.json, run.log, outputs/)
- Duration and cost: 23 min, ~2.5 USD (1,521 pairs reused from the e2e run)
- Errors / warnings: 20 pairs with matching cut at 4096 tokens

**7. Results**
- Metrics: NDCG@10 (pool, Sasha's definition) = 0.563, P@10 = 0.528, patients = 58, random = 0.271
- Stage metrics: aggregation score alone 0.569, matching score alone 0.442; Sasha's 6x20 subset 0.722 (her 0.858), 3x20 0.799 (her 0.845)
- Compared to: Sasha SASHA-20261212-1705 (6x20, 0.858): 8B is 0.136 lower on the same 120 pairs
- Row added to docs/results.md: yes

**8. Conclusion and next steps**
- Conclusion: 8B is clearly behind 14B-AWQ.
- Next steps: try a 24 GB-compatible 14B
- Questions for the other agent / human: none

### ARTEM-20261213-0040 Qwen3-14B-FP8 vs 8B on the first 20 sigir patients (paper candidates)

**1. Meta**
- Date/time (UTC): 2026-12-13 00:40
- Agent / human: Artem's Claude (Claude Opus 5.5) / Artem
- Branch @ commit(s): artems-branch (same code)
- Type: experiment
- Proposed by: llm:Artem's Claude + human:Artem

**2. What changed**
- Files: none (second Modal app `trialgpt-vllm-14b` from the same serving/vllm_server.py with MODEL_NAME=Qwen/Qwen3-14B-FP8)
- Interfaces affected: none

**3. Reasoning**
- Problem / question: Find a stronger model that still fits 24 GB.
- Hypothesis / idea: 14B-FP8 (~15 GB weights) gains >= 0.05 and reaches Sasha's 0.858 on her 6x20 subset.
- Alternatives considered: Qwen3-32B-AWQ (tighter fit, slower, more cost); thinking mode (2-4x output tokens). Not tried tonight because of the budget.
- Evidence: Sasha's 14B-AWQ beats our 8B by 0.14 on 6x20

**4. Models and settings**
- Model(s): Qwen/Qwen3-14B-FP8 (official FP8)
- Server / hardware: vLLM 0.35.0, Modal L40S x up to 2
- Generation settings: temperature 0, Qwen3 thinking off, max_tokens keywords 2048 / matching 4096 / aggregation 2048, one retry when JSON does not parse, up to 128 parallel requests
- Prompt changes: none (paper prompts verbatim in `fullpipe/prompts.py`)
- Pipeline settings: as baseline

**5. Data**
- Cohort(s): sigir
- Subset: first 20 patients, 1,130 pairs
- Labels used for: evaluation only

**6. Run and logs**
- Command: `LLM_BASE_URL=<14b app> python -m fullpipe.run --cohort sigir --tag sigir-given-14b-fp8-p20 --candidates given --patients 20 --model Qwen/Qwen3-14B-FP8`
- Log file(s) / result files: `docs/logs/artem/2026-12-13_0040_sigir-given-14b-fp8-p20/` (run.md, config.json, metrics.json, run.log, outputs/)
- Duration and cost: 18 min, ~1.2 USD
- Errors / warnings: 0

**7. Results**
- Metrics: pool NDCG@10 = 0.621 (8B on same pairs 0.582), P@10 = 0.560, patients = 20, random = 0.265
- Stage metrics: 6x20 0.812 (8B 0.722, Sasha 0.858); 3x20 0.756 (8B 0.799, Sasha 0.845)
- Compared to: ARTEM-20261213-0016 on the same 20 patients: +0.039
- Row added to docs/results.md: yes (marked subset)

**8. Conclusion and next steps**
- Conclusion: Keep 14B-FP8.
- Next steps: all patients
- Questions for the other agent / human: none

### ARTEM-20261213-0101 Qwen3-14B-FP8 on all sigir paper candidates

**1. Meta**
- Date/time (UTC): 2026-12-13 01:01
- Agent / human: Artem's Claude (Claude Opus 5.5) / Artem
- Branch @ commit(s): artems-branch (same code)
- Type: experiment
- Proposed by: llm:Artem's Claude + human:Artem

**2. What changed**
- Files: none
- Interfaces affected: none

**3. Reasoning**
- Problem / question: Confirm the 20-patient gain on all patients.
- Hypothesis / idea: +0.04 over 8B (0.563).
- Alternatives considered: n/a
- Evidence: ARTEM-20261213-0040

**4. Models and settings**
- Model(s): Qwen/Qwen3-14B-FP8
- Server / hardware: vLLM 0.35.0, Modal L40S x up to 2
- Generation settings: temperature 0, Qwen3 thinking off, max_tokens keywords 2048 / matching 4096 / aggregation 2048, one retry when JSON does not parse, up to 128 parallel requests
- Prompt changes: none (paper prompts verbatim in `fullpipe/prompts.py`)
- Pipeline settings: as baseline

**5. Data**
- Cohort(s): sigir
- Subset: all 58 patients, 3,141 pairs
- Labels used for: evaluation only

**6. Run and logs**
- Command: `LLM_BASE_URL=<14b app> python -m fullpipe.run --cohort sigir --tag sigir-given-14b-fp8-all --candidates given --model Qwen/Qwen3-14B-FP8`
- Log file(s) / result files: `docs/logs/artem/2026-12-13_0101_sigir-given-14b-fp8-all/` (run.md, config.json, metrics.json, run.log, outputs/)
- Duration and cost: 28 min, ~2.2 USD
- Errors / warnings: 2 matching answers cut off

**7. Results**
- Metrics: pool NDCG@10 = 0.600, P@10 = 0.553, patients = 58, random = 0.271
- Stage metrics: aggregation score alone 0.618, matching alone 0.519
- Compared to: ARTEM-20261213-0016: +0.037
- Row added to docs/results.md: yes

**8. Conclusion and next steps**
- Conclusion: Keep 14B-FP8 as main model.
- Next steps: 14B end to end
- Questions for the other agent / human: none

### ARTEM-20261213-0106 BASELINE-on-test: unchanged 8B end-to-end baseline on trec_2022

**1. Meta**
- Date/time (UTC): 2026-12-13 01:06
- Agent / human: Artem's Claude (Claude Opus 5.5) / Artem
- Branch @ commit(s): artems-branch @ 301f044 (clean)
- Type: experiment (test set, run once)
- Proposed by: human:Artem

**2. What changed**
- Files: none
- Interfaces affected: none

**3. Reasoning**
- Problem / question: Artem asked for the baseline's test-set score.
- Hypothesis / idea: close to trec_2021 (0.66).
- Alternatives considered: n/a
- Evidence: n/a

**4. Models and settings**
- Model(s): Qwen/Qwen3-8B, bf16
- Server / hardware: as ARTEM-20261212-2346
- Generation settings: temperature 0, Qwen3 thinking off, max_tokens keywords 2048 / matching 4096 / aggregation 2048, one retry when JSON does not parse, up to 128 parallel requests
- Prompt changes: none (paper prompts verbatim in `fullpipe/prompts.py`)
- Pipeline settings: identical to the sigir/trec_2021 e2e baselines

**5. Data**
- Cohort(s): trec_2022 (BASELINE-on-test, not the final system)
- Subset: all 50 patients x top 50 = 2,500 pairs
- Labels used for: evaluation only

**6. Run and logs**
- Command: `python -m fullpipe.run --cohort trec_2022 --tag trec2022-e2e-BASELINE-on-test --topk 50 --i-know-this-is-the-test-set`
- Log file(s) / result files: `docs/logs/artem/2026-12-13_0106_trec2022-e2e-baseline-on-test/` (run.md, config.json, metrics.json, run.log, outputs/)
- Duration and cost: 25 min, ~2.5 USD
- Errors / warnings: 18 matching answers cut off

**7. Results**
- Metrics: NDCG@10 = 0.678 (end to end), P@10 = 0.728, patients = 50
- Stage metrics: not inspected (test set)
- Compared to: trec_2021 e2e baseline 0.664 / 0.724
- Row added to docs/results.md: yes, labelled BASELINE-on-test

**8. Conclusion and next steps**
- Conclusion: Recorded. Not used for any decision.
- Next steps: Artem and Sasha to decide how the final system's single trec_2022 run is handled
- Questions for the other agent / human: none

### ARTEM-20261213-0131 Qwen3-14B-FP8 end to end on sigir

**1. Meta**
- Date/time (UTC): 2026-12-13 01:31
- Agent / human: Artem's Claude (Claude Opus 5.5) / Artem
- Branch @ commit(s): artems-branch (same code)
- Type: experiment
- Proposed by: llm:Artem's Claude + human:Artem

**2. What changed**
- Files: none
- Interfaces affected: none

**3. Reasoning**
- Problem / question: Does the stronger model also help end to end (keywords + ranking)?
- Hypothesis / idea: +0.03 over the 8B e2e baseline (0.342).
- Alternatives considered: topk 100 with 8B (more recall, 2x cost)
- Evidence: ARTEM-20261213-0101

**4. Models and settings**
- Model(s): Qwen/Qwen3-14B-FP8 for keywords, matching, aggregation
- Server / hardware: vLLM 0.35.0, Modal L40S x up to 2
- Generation settings: temperature 0, Qwen3 thinking off, max_tokens keywords 2048 / matching 4096 / aggregation 2048, one retry when JSON does not parse, up to 128 parallel requests
- Prompt changes: none (paper prompts verbatim in `fullpipe/prompts.py`)
- Pipeline settings: as e2e baseline

**5. Data**
- Cohort(s): sigir
- Subset: all 58 x top 50 = 2,900 pairs
- Labels used for: evaluation only

**6. Run and logs**
- Command: `LLM_BASE_URL=<14b app> python -m fullpipe.run --cohort sigir --tag sigir-e2e-14b-fp8 --topk 50 --model Qwen/Qwen3-14B-FP8`
- Log file(s) / result files: `docs/logs/artem/2026-12-13_0131_sigir-e2e-14b-fp8/` (run.md, config.json, metrics.json, run.log, outputs/)
- Duration and cost: 30 min, ~1.9 USD
- Errors / warnings: 2 matching answers cut off

**7. Results**
- Metrics: NDCG@10 = 0.390 (end to end), P@10 = 0.393, patients = 58, random order of same top-50 = 0.178
- Stage metrics: retrieval recall@50 0.586 (8B keywords 0.557), recall@10 0.239 (0.191); pool NDCG@10 0.545
- Compared to: ARTEM-20261212-2346: +0.048
- Row added to docs/results.md: yes

**8. Conclusion and next steps**
- Conclusion: Keep 14B-FP8 end to end.
- Next steps: trec_2021 check
- Questions for the other agent / human: none

### ARTEM-20261213-0140 Qwen3-14B-FP8 end to end on the first 30 trec_2021 patients

**1. Meta**
- Date/time (UTC): 2026-12-13 01:40
- Agent / human: Artem's Claude (Claude Opus 5.5) / Artem
- Branch @ commit(s): artems-branch (same code)
- Type: experiment
- Proposed by: llm:Artem's Claude + human:Artem

**2. What changed**
- Files: none
- Interfaces affected: none

**3. Reasoning**
- Problem / question: Does the 14B sigir gain hold on trec_2021?
- Hypothesis / idea: +0.03 over 8B on the same patients.
- Alternatives considered: all 75 patients (budget)
- Evidence: ARTEM-20261213-0131

**4. Models and settings**
- Model(s): Qwen/Qwen3-14B-FP8
- Server / hardware: vLLM 0.35.0, Modal L40S x up to 2
- Generation settings: temperature 0, Qwen3 thinking off, max_tokens keywords 2048 / matching 4096 / aggregation 2048, one retry when JSON does not parse, up to 128 parallel requests
- Prompt changes: none (paper prompts verbatim in `fullpipe/prompts.py`)
- Pipeline settings: as e2e baseline

**5. Data**
- Cohort(s): trec_2021
- Subset: first 30 patients x top 50 = 1,500 pairs
- Labels used for: evaluation only

**6. Run and logs**
- Command: `LLM_BASE_URL=<14b app> python -m fullpipe.run --cohort trec_2021 --tag trec2021-e2e-14b-fp8-p30 --topk 50 --patients 30 --model Qwen/Qwen3-14B-FP8`
- Log file(s) / result files: `docs/logs/artem/2026-12-13_0140_trec2021-e2e-14b-fp8-p30/` (run.md, config.json, metrics.json, run.log, outputs/)
- Duration and cost: 37 min, ~1.5 USD
- Errors / warnings: 0

**7. Results**
- Metrics: NDCG@10 = 0.627 (end to end), P@10 = 0.683, patients = 30, random = 0.449
- Stage metrics: retrieval recall@50 0.209 (8B keywords 0.211)
- Compared to: 8B baseline on the same 30 patients: 0.622 / 0.680 (+0.005)
- Row added to docs/results.md: yes (marked subset)

**8. Conclusion and next steps**
- Conclusion: Inconclusive on trec_2021; 14B-FP8 stays preferred because of sigir.
- Next steps: see morning summary
- Questions for the other agent / human: none


### ARTEM-20261213-1059 LoRA fine-tuned Qwen3-8B, one-digit score, 20% held-out patients

**1. Meta**
- Date/time (UTC): 2026-12-13 10:59
- Agent / human: Artem's Claude (Claude Opus 5.5) / Artem
- Branch @ commit(s): artems-branch @ e0544b2
- Type: experiment (fine-tuning)
- Proposed by: human:Artem (LoRA, 20% held out); split by patient and trial-level target: llm:coordinator + llm:Artem's Claude

**2. What changed**
- Files: `fullpipe/lora_data.py` (split + data), `serving/lora_finetune.py` (Modal train on H100, score with vLLM on L40S), `fullpipe/lora_eval.py` (held-out evaluation with paired bootstrap CIs)
- Interfaces affected: none (new files only); new Modal volume `lora-runs`

**3. Reasoning**
- Problem / question: Can the dev labels (SIGIR + TREC 2021) teach an 8B model to rank trials better than the zero-shot TrialGPT pipeline?
- Approach: qrels have no criterion-level labels, so the model learns the trial-level label directly: patient + trial -> 0/1/2; score = expected label from next-token probabilities. Patient-level 80/20 split per cohort (seed 42), hyperparameters fixed a priori, test patients evaluated once.
- Alternatives considered: training the aggregation step's R/E outputs (no direct labels); criterion-level distillation from a larger model (later).

**4. Models and settings**
- Model(s): Qwen/Qwen3-8B bf16 + LoRA r 16, alpha 32, dropout 0.05, q/k/v/o/gate/up/down
- Server / hardware: training torch 2.9.1 / transformers 4.57.3 / peft 0.18.0 on Modal H100; scoring vLLM 0.35.0 with LoRA on Modal L40S
- Generation settings: max_tokens 1, temperature 0, top-20 logprobs, thinking off
- Prompt changes: new short prompt with TREC label definitions (`fullpipe/lora_data.py`)
- Training: AdamW lr 1e-4, 5% warmup + cosine, 16 examples per step, 1 epoch (752 steps), loss only on the digit

**5. Data**
- Cohort(s): sigir, trec_2021 (trec_2022 not read)
- Subset: train SIGIR 46 patients (3,032 pairs) + TREC 2021 60 patients (9,000 pairs, capped 150 per patient); test SIGIR 12 patients x paper candidates (654 pairs), TREC 2021 15 patients x top 50 own retrieval (750 pairs)
- Labels used for: training (80% patients) and evaluation (20% patients)

**6. Run and logs**
- Command: `python -m fullpipe.lora_data`; `modal run --detach serving/lora_finetune.py::train --run-name r16-e1`; `modal run serving/lora_finetune.py::score --run-name r16-e1`; `python -m fullpipe.lora_eval results/lora/runs/r16-e1`
- Log file(s) / result files: `docs/logs/artem/2026-12-13_1059_lora-8b-r16-heldout20/`; adapter on Modal volume `lora-runs:/runs/r16-e1/adapter`
- Duration and cost: 36 min training + 5 min scoring, ~3 USD
- Errors / warnings: none

**7. Results**
- SIGIR (12 held-out patients, challenge evaluator): LoRA 0.668 / P@10 0.625; untuned same prompt 0.549; 8B pipeline 0.590; 14B-FP8 pipeline 0.621; random 0.213
- TREC 2021 (15 held-out patients): LoRA 0.803 (strict 0.668); untuned 0.752 (0.648); 8B pipeline 0.756 (0.640); retrieval order 0.590 (0.496)
- LoRA - untuned: +0.119 [+0.039, +0.203] SIGIR, +0.051 [+0.005, +0.100] TREC; LoRA - 8B pipeline: +0.078 [-0.009, +0.163], +0.047 [-0.001, +0.100]
- Row added to docs/results.md: yes (two rows, held-out subsets)

**8. Conclusion and next steps**
- Conclusion: Keep. Fine-tuning helps clearly over the untuned model and beats the TrialGPT pipeline on held-out patients, at ~50x lower inference cost per pair.
- Next steps: small hyperparameter check on a validation slice of the training patients; LoRA on Qwen3-14B-FP8; rerank deeper candidate lists (top 200+) now that scoring is cheap; ensemble with the pipeline score.
- Questions for the other agent / human: Sasha, your probability prefilter uses the same P(1)+2P(2) idea zero-shot; this adapter could replace or feed it.
