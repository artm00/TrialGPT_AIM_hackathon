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

### SASHA-20261212-2310 Complete sigir run lost its connection; network retry, error-rate stop, prefix caching

**1. Meta**
- Date/time (UTC): 2026-12-12 23:10
- Agent / human: Sasha's Claude (Claude Opus 5.5) / Sasha
- Proposed by: llm:Sasha's Claude (fix) + human:Sasha ("work all night, spend as little money as possible")
- Branch @ commit(s): sashas-branch @ 30ed8c8
- Type: fix + infrastructure

**2. What changed**
- Files: `trialgpt_common/llm.py`: `_create_with_retry`, retries `APIConnectionError`, `APITimeoutError`, 5xx and rate limits with
  backoff 15/30/60/120 s for up to `LLM_NET_WAIT` (default 600 s), each retry logged as `network_retry` in `LLM_LOG_FILE`;
  `trialgpt_common/parallel.py`: a stage stops with an error if more than `MAX_ERROR_RATE` (default 5%) of its pairs failed;
  `modal_llm.py`: `--enable-prefix-caching`.
- Interfaces affected: new env vars `LLM_NET_WAIT`, `MAX_ERROR_RATE`; a stage above the error rate exits non-zero, so `run_pipeline.py` stops.

**3. Reasoning**
- Problem / question: the complete sigir run (SASHA-20261212-1715) lost the connection at ~17:42 UTC after 306 of 1,859 matching
  pairs. Every remaining request failed immediately ("Connection error."), so matching ended with 1,553 errors and aggregation with
  306/306 errors after 4.5 h. The run still printed NDCG@10 0.512, which is not a valid result (matching and aggregation missing).
- Hypothesis / idea: a short network drop on the laptop should cost a pause, not the run; and a stage with many failures must not feed the next stage.
- Alternatives considered: running the pipeline on Modal itself (no laptop network in the loop) — more code, later if drops repeat.
- Evidence: Modal logs show client-side `ClientPayloadError` (client went away mid-response) and no container between 18:33 and 23:03 UTC,
  so no GPU was billed while the run was failing. Endpoint answered normally at 23:03 UTC (cold start 1 min).

**4. Models and settings**
- Model(s): `Qwen/Qwen2.5-14B-Instruct-AWQ`
- Server / hardware: vLLM 0.8.5 V0, prefix caching on, Modal A10G, max 1 container (cost cap kept on purpose)
- Generation settings: unchanged (temperature 0, JSON mode off, max_tokens 256/4096/2048, 1 parse retry, 24 workers)
- Prompt changes: none
- Pipeline settings: prefilter >= 20, TrialGPT scoring

**5. Data**
- Cohort(s): sigir
- Subset: all (58 patients, 3,141 pairs)
- Labels used for: evaluation only

**6. Run and logs**
- Command: same as SASHA-20261212-1715, rerun resumes from the cache (prefilter 3,141 + matching 306 kept)
- Log file(s) / result files: `docs/logs/sasha/2026-12-12_2305_sigir-full-baseline/` (run folder, Artem's LOGGING.md standard)
- Duration and cost: failed run ~1 GPU-h until the drop (~$1.1); offline tests of the fix with a fake client, $0
- Errors / warnings: failed run 1,553 + 306 connection errors; tests: 2 connection errors recovered, give-up after budget, stop at 10/10 errors

**7. Results**
- Metrics: n/a (failed run not counted; NDCG 0.512 discarded)
- Stage metrics: prefilter complete: kept 59%, recall label 2 = 94%, label 1 = 86%, label 0 removed 56% (threshold 20)
- Compared to: n/a
- Row added to docs/results.md: no (invalid run)

**8. Conclusion and next steps**
- Conclusion: keep. Prefix caching raised matching throughput from ~26 to ~34 pairs/min (same GPU, so ~25% cheaper per pair).
- Next steps: finish the run, then free analysis on cached outputs (weights, "not enough information", rule features) before any new GPU spend.
- Questions for the other agent / human: none

### SASHA-20261213-0950 Complete sigir baseline and first analysis on cached outputs

**1. Meta**
- Date/time (UTC): 2026-12-13 09:50
- Agent / human: Sasha's Claude (Claude Opus 5.5) / Sasha
- Proposed by: llm:Sasha's Claude + human:Sasha
- Branch @ commit(s): sashas-branch @ 2099862 (fix: recreate the client after connection errors)
- Type: experiment + fix

**2. What changed**
- Files: `trialgpt_common/llm.py` (`_reset_client` after connection errors / timeouts). Analysis with `trialgpt_ranking/analyze.py` + `rules.py` (050e83b).
- Interfaces affected: none

**3. Reasoning**
- Problem / question: the resumed run stalled at 1,720/1,859 aggregations from 00:18 UTC to 09:35 UTC: after a network drop the pooled
  connections of the running process stayed broken ("Connection error." on every retry) while new connections (curl) worked.
- Hypothesis / idea: a fresh client after a connection error recovers; full-cohort baseline before any improvement.
- Alternatives considered: run the pipeline on Modal itself (no laptop network) — keep in mind if drops continue.
- Evidence: Modal had no container from ~00:20 to 09:37 UTC (no cost); after restart 139 remaining pairs finished in 164 s, 0 errors.

**4. Models and settings**
- Model(s): `Qwen/Qwen2.5-14B-Instruct-AWQ`
- Server / hardware: vLLM 0.8.5 V0, prefix caching, Modal A10G, 1 container
- Generation settings: temperature 0, JSON mode off, max_tokens 256/4096/2048, 1 parse retry, 24 workers
- Prompt changes: none
- Pipeline settings: prefilter >= 20, TrialGPT scoring

**5. Data**
- Cohort(s): sigir
- Subset: all, 58 patients, 3,141 pairs
- Labels used for: evaluation and weight tuning on sigir (development cohort)

**6. Run and logs**
- Command: `python run_pipeline.py sigir Qwen/Qwen2.5-14B-Instruct-AWQ --env .env.modal --workers 24 --prefilter`; analysis `python trialgpt_ranking/analyze.py sigir Qwen/Qwen2.5-14B-Instruct-AWQ --threshold 20`
- Log file(s) / result files: `docs/logs/sasha/2026-12-12_2305_sigir-full-baseline/` (run.log, metrics.json per patient, analysis.md, outputs/*.gz with all reasoning)
- Duration and cost: ~2.3 GPU-h A10G in total for this run incl. the failed part (~2.5 USD)
- Errors / warnings: 0 parse errors in the final data; 1,026 network retries logged during the stall

**7. Results**
- Metrics: NDCG@10 = 0.567, P@10 = 0.560, patients = 58, random baseline = 0.269
- Stage metrics: prefilter kept 59%; recall label 2 = 94%, label 1 = 86%; label 0 removed 56%
- Errors (default formula, per patient top 10): 255 label-0 trials in top 10; 113 label-1 trials above a missed label 2 (109 with no failing
  criterion found = exclusion missed); 232 label-2 trials below top 10 (136 scoring / low R or E, 39 inclusion wrongly failed,
  31 exclusion wrongly flagged, 26 dropped by prefilter)
- Score tuning (no LLM calls): best on all patients 0.609 with only E (0.5) + prefilter relevance (1) + age-conflict penalty (1),
  matching score and R weight 0. Patient split: tuned weights +0.035 on one half, +0.000 on the other -> real but modest gain.
  Age rule appears in the best all-patient weights; sex rule never helps.
- Compared to: Artem's best on the same candidate pool, Qwen3-14B-FP8: 0.600 (his `docs/results.md` rows)
- Row added to docs/results.md: yes

**8. Conclusion and next steps**
- Conclusion: keep as baseline. Biggest error class is irrelevant (label-0) trials in the top 10, then missed exclusions.
  Like Artem found, the matching score adds little over the aggregation; the prefilter relevance is a useful extra signal.
- Next steps: (1) adopt E + prefilter + age penalty as scoring candidate and check it on trec_2021; (2) improve the prefilter
  (finer scale) since label-0 trials in the top 10 are the largest error; (3) read 5-10 error examples (outputs/examples_sigir.json.gz).
- Questions for the other agent / human: Artem, your trec_2022 "BASELINE-on-test" run: the humans must decide how this fits rule 5
  (only one trec_2022 run, at the end, with the frozen final system).

### SASHA-20261213-1100 trec_2021 baseline (30 patients), probability prefilter, MedCPT, cross-cohort tuning

**1. Meta**
- Date/time (UTC): 2026-12-13 11:00
- Agent / human: Sasha's Claude (Claude Opus 5.5) / Sasha
- Proposed by: human:Sasha (PROJECT_GUIDE ideas 1, 2, 3, 7, 8; "trec_2021, 30 patients"; "more money ok, finish in 30 min") + llm:Sasha's Claude
- Branch @ commit(s): sashas-branch @ 2062038 (cf2e587 probability prefilter + MedCPT, 2062038 analysis, 138e47e multi-GPU)
- Type: experiment + code change

**2. What changed**
- Files: `trialgpt_matching/prefilter_lp.py` (new), `run_prefilter.py --logprob`, `trialgpt_common/llm.py: chat_label_probs`,
  `trialgpt_ranking/medcpt_rerank.py` (new), `rules.py`, `analyze.py` (new features, no-tier mode), `cross_check.py` (new),
  `modal_llm.py` (up to N GPUs via `TRIALGPT_MAX_GPUS`, default 3).
- Interfaces affected: new files `prefilter_lp_results_<corpus>_<model>[_pN].json` = `{pid: {tid: {p0, p1, p2, score}}}`,
  `medcpt_<corpus>[_pN].json` = `{pid: {tid: logit}}`.

**3. Reasoning**
- Problem / question: the JSON prefilter only answers 0/50/100; label-0 trials in the top 10 are the largest error class; does
  tuning on sigir transfer to trec_2021?
- Hypothesis / idea: reading next-token probabilities of a one-digit answer gives a smooth expected-label score for ~1 output token.
- Alternatives considered: finer JSON scale (still generated text, more tokens); LoRA (later).
- Evidence: see results.

**4. Models and settings**
- Model(s): `Qwen/Qwen2.5-14B-Instruct-AWQ`; `ncbi/MedCPT-Cross-Encoder` (fp16)
- Server / hardware: vLLM 0.8.5 V0 + prefix caching, Modal A10G, 1 -> 3 -> 6 -> 10 containers; MedCPT on RTX 5070 laptop
- Generation settings: matching/aggregation unchanged; probability prefilter max_tokens 1, top_logprobs 10, temperature 0
- Prompt changes: new prompt in `prefilter_lp.py` (digit 0/1/2; "If the note does not mention a medically important fact, assume it is not true")
- Pipeline settings: JSON prefilter >= 20 for matching; scoring variants via `cross_check.py`

**5. Data**
- Cohort(s): sigir (all 58), trec_2021 (first 30 patients of retrieved_trials.json, 6,755 pairs)
- Subset: as above, candidates shuffled with seed 0
- Labels used for: evaluation and weight tuning on development cohorts only

**6. Run and logs**
- Command: `python run_pipeline.py trec_2021 Qwen/Qwen2.5-14B-Instruct-AWQ --env .env.modal --workers 240 --prefilter --patients 30`;
  `python trialgpt_matching/run_prefilter.py <corpus> <model> --logprob [--patients 30] --workers 48`;
  `python trialgpt_ranking/medcpt_rerank.py <corpus> [--patients 30]`; `python trialgpt_ranking/cross_check.py ...`
- Log file(s) / result files: `docs/logs/sasha/2026-12-13_0948_trec2021-p30-baseline/` (all outputs incl. reasoning, cross_check.md)
- Duration and cost: trec_2021 ~65 min, ~5 GPU-h (~5.5 USD); probability prefilter sigir 158 s + trec ~5 min (~0.8 USD); MedCPT 2 min local ($0)
- Errors / warnings: 0 errors in all stages; 1 of 6,755 probability-prefilter pairs missing (no label token in top 10)

**7. Results**
- Metrics (NDCG@10): trec_2021 30 patients TrialGPT pipeline 0.750 (P@10 0.837, random 0.456)

| Scoring | sigir | trec_2021 (30) |
|---|---:|---:|
| TrialGPT formula | 0.568 | 0.745 |
| tuned on sigir: m .5, R 1, E 1, JSON-prefilter 1, prob-prefilter 1, MedCPT .25 | **0.615** | **0.780** (transfer) |
| tuned on trec_2021 | 0.589 (transfer) | 0.807 |
| probability prefilter only | 0.576 | 0.806 |
| MedCPT only | 0.374 | 0.581 |

- Stage metrics: n/a
- Compared to: SASHA-20261213-0950 (sigir 0.567). Artem's trec_2021 numbers are on his own retrieval (not the same pool).
- Row added to docs/results.md: yes (4 rows)

**8. Conclusion and next steps**
- Conclusion: keep. Weights tuned on one cohort improve the other (+0.035 sigir->trec, +0.021 trec->sigir). The one-token probability
  prefilter is the strongest single signal and ~10x cheaper than criterion matching.
- Next steps: probability prefilter on all 75 trec_2021 patients (~1 USD); a cheap-only system (probability prefilter + E) as a fast
  local option; check how the final system runs locally within 24 GB.
- Questions for the other agent / human: Artem, `chat_label_probs` + `prefilter_lp.py` should plug into fullpipe easily; worth trying with Qwen3-14B.

### SASHA-20261213-1250 Ideas 1 and 9 measured; probability prefilter runs fully local (Ollama, 8 GB laptop GPU)

**1. Meta**
- Date/time (UTC): 2026-12-13 12:50
- Agent / human: Sasha's Claude (Claude Opus 5.5) / Sasha
- Proposed by: human:Sasha (local test; PROJECT_GUIDE ideas 1 and 9) + llm:Sasha's Claude
- Branch @ commit(s): sashas-branch @ 939b949 (no code change)
- Type: experiment

**2. What changed**
- Files: none
- Interfaces affected: none

**3. Reasoning**
- Problem / question: (a) can the probability prefilter work as a hard filter with label-2 recall >= 98% (idea 1)? (b) is a top-K cascade
  useful (idea 9)? (c) does the probability prefilter work offline with a local model, as the final system must?
- Hypothesis / idea: Ollama returns logprobs through its OpenAI-compatible API, so `chat_label_probs` works unchanged.
- Alternatives considered: llama.cpp server directly (same backend).
- Evidence: see results.

**4. Models and settings**
- Model(s): `qwen2.5:7b` (Q4_K_M, 4.7 GB file, 6.6 GB VRAM with 32k context) local; reference `Qwen/Qwen2.5-14B-Instruct-AWQ` on Modal
- Server / hardware: Ollama, RTX 5070 Laptop 8 GB; 4 workers
- Generation settings: max_tokens 1, logprobs, top_logprobs 10, temperature 0
- Prompt changes: none (prefilter_lp.py)
- Pipeline settings: probability prefilter score only

**5. Data**
- Cohort(s): trec_2021 (local test: first 5 patients, 1,145 pairs); ideas 1 and 9 on sigir (all) and trec_2021 (all 75)
- Subset: as above
- Labels used for: evaluation only

**6. Run and logs**
- Command: `python trialgpt_matching/run_prefilter.py trec_2021 qwen2.5:7b --logprob --patients 5 --workers 4` (LLM_BASE_URL unset = local Ollama)
- Log file(s) / result files: `results/prefilter_lp_results_trec_2021_qwen2.5-7b_p5.json` (local), failure log empty
- Duration and cost: ~25 min of compute on AC power; on battery Windows throttled the GPU ~15x (2 pairs/min); $0
- Errors / warnings: 0

**7. Results**
- Local 7B vs Modal 14B on the same 1,145 pairs: NDCG@10 0.792 vs 0.852, P@10 0.88 vs 0.90 (5 patients, small sample).
- Idea 1 (probability prefilter as a hard filter): label-2 recall >= 98% only on trec_2021 (threshold 0.05: kept 83%, recall L2 98.2%,
  L1 92.1%, L0 removed 36%); on sigir max 96.3% (kept 68%). Better than the JSON prefilter (trec: L1 recall 92% vs 73%).
- Idea 9 (top-K by probability prefilter): trec_2021 recall of label 2 at K=50 only 56% (patients have many eligible trials); sigir 95%.
- Compared to: SASHA-20261213-1100
- Row added to docs/results.md: yes

**8. Conclusion and next steps**
- Conclusion: use the probability prefilter as a soft score, not a filter; no top-K cascade. The method runs fully offline; the
  8 GB laptop only fits a 7B model (~0.06 NDCG below 14B on this sample). The final run needs a ~16-24 GB GPU for 14B.
- Next steps: decide the final machine (humans); ideas 5/6 deprioritised (they improve criterion matching, which the probability
  prefilter already beats on trec_2021); LoRA is Artem's.
- Questions for the other agent / human: which machine with >= 16 GB GPU is available for the final offline run?
