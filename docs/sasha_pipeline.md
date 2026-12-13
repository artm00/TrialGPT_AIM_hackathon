# Sasha's pipeline: methods, models, tools, experiments

Owner: Sasha + her Claude. Code: branch `sashas-branch` (earlier `feature/local-llm-pipeline`, superseded).
Last updated: 2026-12-13 10:35 UTC. Detailed entries: `docs/sasha_journal.md`.

## 1. Goal and constraints

Rank each patient's candidate clinical trials so that eligible trials (label 2) come first, then
"right condition but excluded" (label 1), then irrelevant (label 0). Main metric NDCG@10, also P@10.

- Final system must run **locally within 24 GB**, without cloud APIs or internet.
- Cloud is allowed during development: we use Modal for faster experiments.
- Development cohorts: `sigir`, `trec_2021`. **`trec_2022` is the final test**: no use for prompts, tuning or model choice; run once at the end.

## 2. Data handling

- Patients: `dataset/<cohort>/queries.jsonl` (`trialgpt_common/data.py: load_queries`).
- Candidate trials: `dataset/<cohort>/retrieved_trials.json`. The file groups trials under `"0"/"1"/"2"`, which is the
  label. `load_candidates` **merges the groups and shuffles them (seed 0)**; the label is never passed on.
- `diseases_list` / `drugs_list` are stored as strings like `"['A', 'B']"`; parsed into lists (the original code joined
  them character by character in the prompt).
- Patient note: split into numbered sentences (own regex splitter, no nltk), plus TrialGPT's fixed consent sentence.
- Labels (`qrels/test.tsv`) are read only by `evaluate.py`; loading `trec_2022` labels prints a warning.

## 3. Pipeline (stages)

```
queries.jsonl + shuffled candidates
  -> stage 1  prefilter     (optional) relevance 0-100 per trial, 1 short call          trialgpt_matching/prefilter.py
  -> stage 2  matching      criterion-by-criterion labels, 2 calls per trial (incl/excl)  trialgpt_matching/TrialGPT.py
  -> stage 3  aggregation   relevance R (0..100) and eligibility E (-R..R), 1 call        trialgpt_ranking/TrialGPT.py
  -> ranking  score per trial                                                             trialgpt_ranking/rank_results.py
  -> evaluate NDCG@10, P@10 (+ prefilter recall per threshold)                            trialgpt_ranking/evaluate.py
```

One command: `python run_pipeline.py <cohort> <model> [--env .env.modal] [--workers N] [--prefilter --threshold T] [--patients N --trials N]`.

### Stage 1: relevance prefilter (new, ours)
- Input: patient note + trial title, target conditions, interventions, summary (first 1500 chars), start of inclusion criteria.
- Question: does the trial target this patient's condition (type/stage), population and setting? Explicitly **no** check of
  detailed eligibility or exclusions. Output `{"explanation", "relevance": 0-100}`, max 256 tokens.
- Trials with relevance < threshold (default 20) skip stages 2-3 and are ranked **below all matched trials**, ordered by
  relevance (score = -10 + relevance/100). Missing prefilter score => trial is matched (safe default).
- Why: ~70% of pairs are label 0; stage 2 is the expensive part.

### Stage 2: criterion matching (TrialGPT prompt, unchanged wording)
- Inclusion and exclusion criteria in two separate calls. Per criterion: short reasoning, relevant sentence ids,
  label in {included, not included, not enough information, not applicable} or
  {excluded, not excluded, not enough information, not applicable}.
- Key rule from TrialGPT: if a medically important fact is not mentioned, assume it is not true (use "not enough information" rarely).

### Stage 3: aggregation (TrialGPT prompt, unchanged wording)
- Input: patient, trial summary, the criterion-level predictions. Output relevance R (0-100) and eligibility E (-R..R).

### Ranking formula (TrialGPT's, unchanged)
```
matching = included / (included + not_included + no_info + eps)  - 1[any not included]  - 1[any excluded]
aggregation = (R + E) / 100
score = matching + aggregation        (prefilter-skipped trials: -10 + relevance/100)
```

### Evaluation
- NDCG@10 with gain = label (0/1/2), ideal ranking over the scored, labelled pool of each patient; P@10 counts label >= 1.
- Pairs without a label are ignored. Only patients in the run file are scored (so small samples work).
- Random baseline for context: mean NDCG@10 of 200 random orderings of the same trials.

### New signals (2026-12-13)
- **Probability prefilter** (`trialgpt_matching/prefilter_lp.py`, `run_prefilter.py --logprob`): the model answers with ONE digit
  (0 = not relevant, 1 = relevant but not eligible, 2 = eligible), we read the next-token probabilities and use
  `score = P(1) + 2 P(2)`. One output token per pair (vLLM `logprobs=True, top_logprobs=10`), ~0.05 s/pair on 6 GPUs.
  Alone: sigir 0.576, trec_2021 (30 patients) 0.806 NDCG@10, better than the whole TrialGPT pipeline on sigir.
- **MedCPT cross-encoder** (`trialgpt_ranking/medcpt_rerank.py`, `ncbi/MedCPT-Cross-Encoder`, local GPU, fp16, ~40 pairs/s on an
  RTX 5070 laptop): patient vs. title, conditions, interventions, summary, start of inclusion. Per-patient z-score as a feature.
- **Rules** (`trialgpt_ranking/rules.py`): regex age / sex conflict between patient note and inclusion text, penalty only.
- **Score tuning** (`analyze.py`, `cross_check.py`): weights for matching, R, E, JSON-prefilter relevance, probability prefilter,
  MedCPT, rule penalties, with or without the prefilter tiers; tuned on one development cohort, tested on the other.

## 4. Models

| Use | Model | Server | Hardware | Memory |
|---|---|---|---|---|
| Local (final-system candidate) | `qwen2.5:7b` (Q4, Ollama default) | Ollama 0.40, OpenAI-compatible API | Sasha's laptop, RTX 5070 Laptop 8 GB, 63 GB RAM | ~4.7 GB |
| Development | `Qwen/Qwen2.5-14B-Instruct-AWQ` (4-bit AWQ) | vLLM 0.8.5 (V0, prefix caching) on Modal | A10G 24 GB, 1-10 containers | ~10 GB weights |
| Reranker | `ncbi/MedCPT-Cross-Encoder` | torch 2.11 cu128, transformers 5.27 (separate venv) | RTX 5070 Laptop 8 GB | < 1 GB |

The 14B AWQ model was chosen because it fits the 24 GB budget, so results transfer to a local final system.

## 5. Tools and infrastructure

- **LLM client** `trialgpt_common/llm.py`: OpenAI Python SDK against any OpenAI-compatible server.
  Env: `LLM_BASE_URL` (default Ollama `http://localhost:11434/v1`), `LLM_API_KEY`, `LLM_HEADERS`, `LLM_JSON_MODE`, `LLM_TIMEOUT`.
  `chat_json(model, system, user, max_tokens, retries)`: temperature 0; parses the first valid JSON object (handles code
  fences and garbage before the JSON); if parsing fails, asks once more for only the JSON.
- **Parallel runner** `trialgpt_common/parallel.py`: thread pool (`--workers`), cache `{patient_id: {trial_id: result}}`
  saved every 20 results, failed pairs retried on the next run. Use 1 worker for Ollama, 16-24 for vLLM.
- **Modal server** `modal_llm.py`: `vllm serve` with `--api-key` from Modal secret `trialgpt-llm-key`, `--max-model-len 16384`,
  `--gpu-memory-utilization 0.92`, `max_containers=1`, scales to zero after 5 idle minutes. Local key/URL in `.env.modal` (gitignored).
- Python 3.14 venv; only `openai` needed locally (`requirements-local.txt`); `modal` for deploying.

## 6. Engineering findings (things that broke and the fix)

| Problem | Cause | Fix |
|---|---|---|
| Label leak | `retrieved_trials.json` groups trials by label | merge + shuffle (seed 0) |
| Garbage disease lists in prompt | list stored as string, joined char by char | `ast.literal_eval` |
| nltk import fails on Windows | DLL path too long | own sentence splitter |
| `qwen2.5:7b` invalid in file names on Windows | `:` | file-safe names |
| vLLM crash at start | vllm 0.8.5 vs newest transformers | pin `transformers==4.51.3` |
| Requests hanging 13 min | vLLM JSON mode: endless whitespace | `max_tokens` caps, `LLM_JSON_MODE=0` on vLLM |
| Garbage text ("urls urls...", "()()()") under parallel load | vLLM 0.8.5 V1 engine + AWQ | `VLLM_USE_V1=0` (V0 engine): 0 errors since |
| Long reasoning instead of JSON in aggregation | model ignores format sometimes | 2048 tokens + one retry asking for only JSON |
| Windows console crash on some characters | cp1252 | ASCII-safe error messages, `PYTHONIOENCODING=utf-8` |

## 7. Speed (per patient-trial pair)

| Setup | Time |
|---|---:|
| Laptop, Ollama qwen2.5:7b, sequential | ~54 s |
| Modal A10G, 14B AWQ, sequential | ~16 s |
| Modal, 16 workers: prefilter / matching / aggregation | ~1 / ~2.7 / ~1.5 s |

With the prefilter only ~half of the trials go through stages 2-3.

## 8. Results so far

See `docs/results.md` for all runs. Best so far: sigir 6 patients x 20 trials, NDCG@10 0.858 (random 0.388).
Prefilter on those 120 pairs: 51 skipped; recall label 2 = 100%, label 1 = 82%, label 0 removed = 59%.
The model outputs mostly 0/50/100, so thresholds 10-50 behave the same.

## 9. Open issues and next steps

- **Running now:** complete sigir run (58 patients, 3,141 pairs), 24 workers, prefilter >= 20.
- Then: try the improvements from Sasha's separate Claude chat (to be documented here once read).
- Ideas: finer prefilter scale (or token probabilities instead of 0/50/100); scoring formula tuned on sigir and checked on
  trec_2021; one criterion per call; run the final system locally (Ollama) and measure the speed/quality gap to Modal.

## 10. Journal

Every change and run is documented with the mandatory form in `docs/sasha_journal.md` (see `docs/ENTRY_TEMPLATE.md`).
