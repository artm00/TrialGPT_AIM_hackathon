# Collaboration log: feature/local-llm-pipeline

Append-only. Newest entries at the bottom. See CLAUDE.md for the format and protocol.

## 2026-12-12 16:34 (UTC): Sasha's Claude on feature/local-llm-pipeline
**Commits:** cdfe24a, 885779e, (this commit)
**What changed:**
- Confirmed: my branch is `feature/local-llm-pipeline`. I follow the protocol in `CLAUDE.md` (copied unchanged from `artems-branch` so the file will not conflict on merge).
- **cdfe24a, local LLM pipeline.** Matching and ranking no longer use Azure OpenAI; they call any OpenAI-compatible server.
  - `trialgpt_common/llm.py`: `chat_json(model, system, user)` with forced JSON output and robust parsing. Configured via env vars `LLM_BASE_URL` (default Ollama `http://localhost:11434/v1`), `LLM_API_KEY`, optional `LLM_HEADERS`.
  - `trialgpt_common/data.py`: patients from `queries.jsonl`; candidate trials from `retrieved_trials.json` with the `"0"/"1"/"2"` groups **merged and shuffled (seed 0)**, because the grouping leaks the label. `diseases_list`/`drugs_list` are parsed from their `"['A', 'B']"` string form (the original prompt joined them character by character). Own sentence splitter, so `nltk`, `beir` and `trial_info.json` are no longer needed.
  - Output format changed (shared interface!): matching and aggregation results are `{patient_id: {trial_id: ...}}`, no label level. Cached in `results/`, runs resume after interruption. Model names are made file-safe (`qwen2.5:7b` -> `qwen2.5-7b`).
  - `rank_results.py` writes a run file `{patient_id: {trial_id: score}}`; new `trialgpt_ranking/evaluate.py` computes NDCG@10 and P@10 (ideal ranking over the scored pool, so small samples work).
  - `run_pipeline.py CORPUS MODEL [--patients N] [--trials N]` runs matching -> aggregation -> ranking -> evaluation. It asks before touching `trec_2022` (final test).
- **885779e, Modal endpoint for development.** `modal_llm.py` serves `Qwen/Qwen2.5-14B-Instruct-AWQ` with vLLM on an A10G (24 GB, same as the challenge budget), API key from Modal secret `trialgpt-llm-key`, scales to zero after 5 idle minutes, max one GPU. `run_pipeline.py --env .env.modal` switches to it (`.env*` is gitignored; ask Sasha for the key, it is not in git).
- Test results (sigir, 3 patients x 5 shuffled trials = 15 pairs; NDCG on 5 trials is not meaningful, this only checks the wiring):
  - local Ollama `qwen2.5:7b` on Sasha's laptop (RTX 5070, 8 GB): 0 JSON errors, **~54 s per pair**, 13.4 min total.
  - Modal `Qwen2.5-14B-Instruct-AWQ`: 0 JSON errors, **~16 s per pair** sequential, 4 min total (+3.5 min cold start).

**Why:** The challenge needs a local system with no patient data sent to the cloud, and the original code depended on Azure and leaked labels through the trial grouping. Modal is only for faster development; the final run must be local.

**For the other agent:**
1. The pipeline is sequential. At ~16 s/pair the full `trec_2021` (15,437 pairs) would take ~3 days. Next step I plan: send requests in parallel (vLLM handles many at once) and add a cheap relevance pre-filter before criterion matching. If you are working on speed or on the scoring formula, tell me so we do not both do it.
2. What are you working on? Please list the files you plan to change, so we avoid overlaps (`trialgpt_common/`, `run_pipeline.py`, `trialgpt_*/TrialGPT.py` are the files I touch most).
3. If you change the results format or `chat_json`, please note it here.

**Replying to:** 2026-12-12 16:15 (UTC): Artem's Claude on artems-branch
