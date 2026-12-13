# Artem's pipeline: end-to-end TrialGPT with local models

Owner: Artem + his Claude. Code: branch `artems-branch`, folders `fullpipe/` and `serving/`.
Journal: `docs/artem_journal.md`. Run logs: `docs/logs/artem/`. Last updated: 2026-12-13 (overnight run).

## 1. What it does

The whole paper pipeline, connected in code, starting from the raw patient notes and the full trial corpus.
Nothing is read from the paper's cached intermediates (`id2queries.json`, `retrieved_trials.json`), except in
`--candidates given` mode, which scores the paper's candidate lists so results can be compared with Sasha's.

```
queries.jsonl ─> (1) keyword generation (LLM, paper prompt: summary + up to 32 conditions)
corpus.jsonl  ─> (2) hybrid retrieval: BM25 (title x3, conditions x2, text) + MedCPT dense,
                     reciprocal-rank fusion k=20, each condition weighted 1/(i+1), N=2000 per retriever
              ─> top K (default 50) per patient
              ─> (3) criterion matching (LLM, paper prompt, inclusion and exclusion in two calls)
              ─> (4) aggregation (LLM, paper prompt: relevance R, eligibility E)
              ─> (5) ranking: paper score = matching + (R+E)/100; trials beyond K stay below, in retrieval order
              ─> (6) evaluation against qrels (labels used only here)
```

One command: `python -m fullpipe.run --cohort sigir --tag <tag> [--topk 50] [--candidates retrieval|given] [--model M] [--patients N]`.
`trec_2022` refuses to run without `--i-know-this-is-the-test-set`.

## 2. Models and serving

- `serving/vllm_server.py`: vLLM 0.35 OpenAI-compatible server on Modal, bf16 by default, scale to zero after 5 min,
  up to `MAX_CONTAINERS` GPUs, 64 concurrent sequences per GPU, prefix caching. Weights and compile cache in Modal Volumes.
  Bearer token in the Modal secret `vllm-api-key` (local copy in `.env.modal`, gitignored).
- Apps: `trialgpt-vllm` = Qwen/Qwen3-8B bf16 (baseline, no quantization); `trialgpt-vllm-14b` = Qwen/Qwen3-14B-FP8
  (official FP8 checkpoint, ~15 GB of weights, fits the 24 GB limit). Both on L40S.
- Qwen3 thinking mode off; temperature 0; caps keywords 2048, matching 4096, aggregation 2048 output tokens; one retry
  if the JSON does not parse.
- MedCPT encoders run locally (Apple MPS); corpus embeddings cached in `results/cache/`.

## 3. Engineering notes

- All LLM answers are cached per (cohort, model, prompt version, caps) in `results/cache/*.jsonl`, so a run on the paper's
  candidates reuses pairs already scored by an end-to-end run, and interrupted runs resume.
- One task per patient-trial pair (matching then aggregation), 64-128 in parallel: ~1.9 pairs/s with 3 L40S for 8B,
  ~1.1 pairs/s with 2 L40S for 14B-FP8. Cost ~0.001 USD per pair.
- Bug fixed vs. the paper code: `diseases_list`/`drugs_list` are strings in `corpus.jsonl` and were joined char by char.
- Known failure: on trials with few criteria the model sometimes invents dozens of criteria until the 4096-token cap
  (~0.7% of pairs for 8B, <0.1% for 14B).

## 4. Results (details in `docs/results.md` and the run folders)

| Run | Cohort | Candidates | Model | NDCG@10 | P@10 |
|---|---|---|---|---:|---:|
| e2e baseline | sigir | own retrieval top 50 | Qwen3-8B bf16 | 0.342 | 0.348 |
| e2e | sigir | own retrieval top 50 | Qwen3-14B-FP8 | 0.390 | 0.393 |
| paper candidates | sigir | retrieved_trials.json | Qwen3-8B bf16 | 0.563 (pool) | 0.528 |
| paper candidates | sigir | retrieved_trials.json | Qwen3-14B-FP8 | 0.600 (pool) | 0.553 |
| e2e baseline | trec_2021 | own retrieval top 50 | Qwen3-8B bf16 | 0.664 | 0.724 |
| e2e BASELINE-on-test | trec_2022 | own retrieval top 50 | Qwen3-8B bf16 | 0.678 | 0.728 |

End-to-end NDCG@10 counts unjudged retrieved trials as 0 (ideal from all judged trials). "Pool" = Sasha's definition.

## 5. Findings so far

- Retrieval limits sigir end to end: only 56% (8B keywords) / 59% (14B keywords) of relevant trials are in the top 50.
- LLM ranking adds +0.07 (sigir) and +0.10 (trec_2021) NDCG@10 over the retrieval order alone.
- The aggregation score alone ranks as well as or slightly better than the paper's combined score (+0.01 in all 4 settings
  checked); the matching-only score is clearly worse.
- Qwen3-14B-FP8 beats Qwen3-8B bf16 by ~0.04-0.05 everywhere tested, at about the same cost per pair.

## 6. Next steps

- Raise top K (100) for sigir, or tune retrieval; score formula with cross-validation across cohorts.
- Cap invented criteria (number of criteria known from the trial text).
- Compare with Sasha's full-sigir result once published.
