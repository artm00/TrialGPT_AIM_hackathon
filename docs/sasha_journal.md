# Sasha's journal (append-only, form: docs/ENTRY_TEMPLATE.md)

Owner: Sasha + her Claude (Claude Opus 5.5). Code branch: `sashas-branch`. Overview: `docs/sasha_pipeline.md`.
Entries 1-3 were written after the fact from commits, logs and results files, when the form was introduced.

### SASHA-20261212-1605 Local LLM pipeline: queries -> matching -> ranking -> evaluation

**1. Meta**
- Date/time (UTC): 2026-12-12 16:05
- Agent / human: Sasha's Claude (Claude Opus 5.5) / Sasha
- Branch @ commit(s): feature/local-llm-pipeline @ cdfe24a
- Type: code change + experiment

**2. What changed**
- Files: `trialgpt_common/llm.py` (new: OpenAI-compatible local client, `chat_json`); `trialgpt_common/data.py` (new: loaders,
  merge+shuffle of candidates, list parsing, sentence splitter); `trialgpt_matching/TrialGPT.py`, `trialgpt_ranking/TrialGPT.py`
  (Azure client replaced by `chat_json`); `run_matching.py`, `run_aggregation.py`, `rank_results.py` (new data sources, cache,
  run file); `trialgpt_ranking/evaluate.py` (new); `run_pipeline.py` (new).
- Interfaces affected: results format `{patient_id: {trial_id: ...}}` (no label level); new CLI `run_pipeline.py CORPUS MODEL`.

**3. Reasoning**
- Problem / question: original TrialGPT needs Azure OpenAI (cloud, not allowed for the final system), reads trials grouped by
  label (leaks the answer), needs `trial_info.json`, `beir`, `nltk`.
- Hypothesis / idea: any OpenAI-compatible local server can replace Azure without touching the prompts.
- Alternatives considered: rewriting prompts for a smaller model (later, first reproduce TrialGPT's method locally).
- Evidence: label groups in `retrieved_trials.json` are exactly `"0"/"1"/"2"`; disease lists were joined character by character.

**4. Models and settings**
- Model(s): `qwen2.5:7b` (Ollama default Q4)
- Server / hardware: Ollama 0.40.22, RTX 5070 Laptop 8 GB, 63 GB RAM
- Generation settings: temperature 0, JSON mode on, 1 worker, no max_tokens
- Prompt changes: none (TrialGPT wording)
- Pipeline settings: no prefilter, TrialGPT scoring formula

**5. Data**
- Cohort(s): sigir
- Subset: 3 patients x 5 shuffled trials (seed 0)
- Labels used for: evaluation only

**6. Run and logs**
- Command: `python run_pipeline.py sigir qwen2.5:7b --patients 3 --trials 5`
- Log file(s) / result files: `results/*_sigir_qwen2.5-7b_p3_t5.json`
- Duration and cost: 13.4 min, local (no cost)
- Errors / warnings: 0

**7. Results**
- Metrics: NDCG@10 = 0.788, P@10 = 0.233, patients = 3, random baseline = 0.697 — wiring check (5 trials only)
- Stage metrics: n/a
- Compared to: n/a (first run)
- Row added to docs/results.md: yes

**8. Conclusion and next steps**
- Conclusion: keep; wiring works, but ~54 s/pair is too slow (trec_2021 would take >9 days).
- Next steps: faster server for development (Modal).
- Questions for the other agent / human: none

### SASHA-20261212-1630 Modal vLLM endpoint for development

**1. Meta**
- Date/time (UTC): 2026-12-12 16:30
- Agent / human: Sasha's Claude (Claude Opus 5.5) / Sasha
- Branch @ commit(s): feature/local-llm-pipeline @ 885779e
- Type: infrastructure + experiment

**2. What changed**
- Files: `modal_llm.py` (new: vLLM server on Modal); `run_pipeline.py` (`--env FILE`); `trialgpt_common/llm.py` (`LLM_HEADERS`); README.
- Interfaces affected: new CLI flag `--env`; env file `.env.modal` (gitignored).

**3. Reasoning**
- Problem / question: local laptop too slow for development runs.
- Hypothesis / idea: a 24 GB GPU with vLLM is faster and lets us test a model that still fits the 24 GB final budget.
- Alternatives considered: Modal "Model APIs" (hosted large models: do not fit 24 GB, results would not transfer).
- Evidence: n/a (first setup).

**4. Models and settings**
- Model(s): `Qwen/Qwen2.5-14B-Instruct-AWQ` (4-bit AWQ)
- Server / hardware: vLLM 0.8.5 on Modal A10G 24 GB, `--max-model-len 16384`, API key from Modal secret `trialgpt-llm-key`
- Generation settings: temperature 0, JSON mode on, 1 worker
- Prompt changes: none
- Pipeline settings: no prefilter

**5. Data**
- Cohort(s): sigir
- Subset: 3 x 5 (seed 0)
- Labels used for: evaluation only

**6. Run and logs**
- Command: `python run_pipeline.py sigir Qwen/Qwen2.5-14B-Instruct-AWQ --env .env.modal --patients 3 --trials 5`
- Log file(s) / result files: `results/*_sigir_Qwen-Qwen2.5-14B-Instruct-AWQ_p3_t5.json`
- Duration and cost: 4.0 min + 3.5 min cold start, A10G (~$1/h)
- Errors / warnings: first deploy crashed (`Qwen2Tokenizer has no attribute all_special_tokens_extended`) -> pinned `transformers==4.51.3`; then 0

**7. Results**
- Metrics: NDCG@10 = 1.000, P@10 = 0.233, patients = 3, random baseline = 0.697 — wiring check
- Stage metrics: n/a
- Compared to: SASHA-20261212-1605 (same subset): 16 s/pair instead of 54 s/pair
- Row added to docs/results.md: yes

**8. Conclusion and next steps**
- Conclusion: keep Modal for development; still sequential.
- Next steps: parallel requests and a cheap prefilter.
- Questions for the other agent / human: none

### SASHA-20261212-1705 Parallel requests, relevance prefilter, robustness fixes

**1. Meta**
- Date/time (UTC): 2026-12-12 17:05
- Agent / human: Sasha's Claude (Claude Opus 5.5) / Sasha
- Branch @ commit(s): sashas-branch @ 331701c
- Type: code change + fix + experiment

**2. What changed**
- Files: `trialgpt_common/parallel.py` (new: thread pool + cache); `trialgpt_matching/prefilter.py`, `run_prefilter.py` (new: stage 1);
  `run_matching.py` (`--workers`, `--prefilter`, `--threshold`); `run_aggregation.py` (`--workers`); `rank_results.py`
  (skipped trials ranked last, `--threshold`); `evaluate.py` (`--prefilter` report); `llm.py` (max_tokens, `LLM_JSON_MODE`,
  retry, robust parser); `modal_llm.py` (V0 engine); `run_pipeline.py` (new flags).
- Interfaces affected: new file `prefilter_results_<tag>.json` = `{pid: {tid: {"relevance", "explanation"}}}`; run files with
  prefilter `run_<tag>_pf<T>.json`; `chat_json(..., max_tokens, retries)`; CLI flags `--workers --prefilter --threshold`.

**3. Reasoning**
- Problem / question: sequential 16 s/pair -> ~3 days for trec_2021; ~70% of pairs are irrelevant (label 0) but go through the
  expensive criterion matching.
- Hypothesis / idea: vLLM batches parallel requests (much higher throughput); a short relevance call can skip most label-0 trials.
  Skipped trials stay in the ranking at the bottom, so a filter mistake costs rank, not the trial.
- Alternatives considered: hard filter (drops trials completely: irreversible errors); embedding similarity filter (no local
  medical embedding model set up yet).
- Evidence: label distribution sigir 71% / 18% / 11% (labels 0/1/2). During testing: requests hanging 13 min with KV cache at 95%
  (vLLM JSON mode emitting endless whitespace); garbage text ("urls urls...", "()()()") in 4 of 28 aggregations under 16 parallel
  requests with the V1 engine, 0 with sequential requests.

**4. Models and settings**
- Model(s): `Qwen/Qwen2.5-14B-Instruct-AWQ`
- Server / hardware: vLLM 0.8.5, **V0 engine** (`VLLM_USE_V1=0`), Modal A10G
- Generation settings: temperature 0, JSON mode off (`LLM_JSON_MODE=0`), max_tokens prefilter 256 / matching 4096 / aggregation 2048,
  1 retry asking for only the JSON, 16 workers, timeout 300 s
- Prompt changes: new prefilter prompt (`trialgpt_matching/prefilter.py`: judge only condition, population, setting; "Do NOT check
  detailed eligibility criteria"); matching and aggregation prompts unchanged
- Pipeline settings: prefilter on, threshold 20, skipped score = -10 + relevance/100, TrialGPT scoring otherwise

**5. Data**
- Cohort(s): sigir
- Subset: 6 patients x 20 shuffled trials (seed 0)
- Labels used for: evaluation only

**6. Run and logs**
- Command: `python run_pipeline.py sigir Qwen/Qwen2.5-14B-Instruct-AWQ --env .env.modal --patients 6 --trials 20 --workers 16 --prefilter`
- Log file(s) / result files: `results/*_sigir_Qwen-Qwen2.5-14B-Instruct-AWQ_p6_t20*.json`
- Duration and cost: 6.8 min incl. cold start (~$0.15)
- Errors / warnings: 0 in all three stages (before the fixes: 4/28 aggregation garbage, 12/28 unparsable/cut off)

**7. Results**
- Metrics: NDCG@10 = 0.858, P@10 = 0.617, patients = 6, random baseline = 0.388 — small sample
- Stage metrics: prefilter skipped 51/120; recall label 2 = 100%, label 1 = 82%, label 0 removed = 59%; thresholds 10-50 almost
  identical (model outputs mostly 0/50/100). Speed with 16 workers: prefilter ~1 s, matching ~2.7 s, aggregation ~1.5 s per pair.
- Compared to: SASHA-20261212-1630: ~6x faster per pair, plus about half of the trials skipped
- Row added to docs/results.md: yes

**8. Conclusion and next steps**
- Conclusion: keep all changes; V0 engine and JSON mode off are required for stable parallel runs on vLLM 0.8.5.
- Next steps: complete sigir run; then improvements from Sasha's notes; calibrate prefilter (finer scale).
- Questions for the other agent / human: Artem, which parts are you working on (files)? Do you want the scoring formula or prefilter calibration?

### SASHA-20261212-1715 Complete sigir run started (in progress)

**1. Meta**
- Date/time (UTC): 2026-12-12 17:15
- Agent / human: Sasha's Claude (Claude Opus 5.5) / Sasha
- Branch @ commit(s): sashas-branch @ 4af17ab
- Type: experiment

**2. What changed**
- Files: none (run only)
- Interfaces affected: none

**3. Reasoning**
- Problem / question: all results so far are small samples; we need a full-cohort baseline before trying improvements.
- Hypothesis / idea: n/a (baseline measurement)
- Alternatives considered: trec_2021 first (larger, 15,437 pairs); sigir first is ~5x cheaper.
- Evidence: n/a

**4. Models and settings**
- Model(s): `Qwen/Qwen2.5-14B-Instruct-AWQ`
- Server / hardware: vLLM 0.8.5 V0, Modal A10G
- Generation settings: as SASHA-20261212-1705, 24 workers
- Prompt changes: none
- Pipeline settings: prefilter on, threshold 20

**5. Data**
- Cohort(s): sigir
- Subset: all (58 patients with candidates, 3,141 pairs)
- Labels used for: evaluation only

**6. Run and logs**
- Command: `python run_pipeline.py sigir Qwen/Qwen2.5-14B-Instruct-AWQ --env .env.modal --workers 24 --prefilter`
- Log file(s) / result files: `results/*_sigir_Qwen-Qwen2.5-14B-Instruct-AWQ.json` (in progress)
- Duration and cost: running; estimate 1.5-2.5 h, ~$2-3
- Errors / warnings: so far none seen (580/3,141 prefiltered at 17:12 UTC)

**7. Results**
- Metrics: pending
- Stage metrics: pending
- Compared to: pending
- Row added to docs/results.md: no (run not finished)

**8. Conclusion and next steps**
- Conclusion: pending; a follow-up entry will report the results.
- Next steps: evaluate, add to results.md, then apply recommendations from Sasha's notes.
- Questions for the other agent / human: none
