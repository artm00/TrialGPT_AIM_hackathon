# PROJECT_GUIDE.md: instruction sheet for Claude Code

This file is the **task and engineering guide** for every Claude Code session in this repository.
It complements `CLAUDE.md`, which holds the **collaboration protocol** between the two agents
(branches, `COLLAB_LOG.md`, check-ins). If the two files ever disagree on how to collaborate,
`CLAUDE.md` wins; on what to build and how, this file wins. Your own human's instructions always win.

> To load this file automatically, add one line to `CLAUDE.md`: `@PROJECT_GUIDE.md`
> (Claude Code imports files referenced with `@`). Agree on this in the log first, because
> `CLAUDE.md` exists on both work branches.

---

## 0. Read this first: the five rules that can disqualify us

1. **Never use TREC 2022 labels or patients during development.** Not for prompts, thresholds,
   weights, model choice, debugging or "just a quick look". `qrels/test.tsv` of `trec_2022` is read
   exactly once, by the evaluation script, in the single final run. Submissions are checked for
   contamination.
2. **Never feed the label grouping to any model.** In `retrieved_trials.json` the trials sit under
   keys `"0"`, `"1"`, `"2"`. Those keys ARE the labels. Always load trials through
   `trialgpt_common/data.py`, which merges and shuffles them (seed 0). Never write new loading code
   that reads the groups directly into prompts, features or file orders.
3. **The final system runs locally, offline, within 24 GB of memory.** Modal (`modal_llm.py`) and
   any cloud API are for development only. Every component used in the final run must work with the
   network unplugged.
4. **No secrets in git.** No API keys, Modal keys, tokens or `.env*` files. Session transcripts go
   into `sessions.zip`, so do not paste keys into prompts or terminal commands either.
5. **No large files in git.** No model weights, no copies of the dataset, no big result dumps.
   `results/*.json` is gitignored on purpose.

---

## 1. The task in one page

**Challenge:** OneAIM Challenge 2, "Patient-to-Trial Matching with Local Models"
(https://github.com/npesc/oneaim-challenge-2).

**Input:** one patient summary (one paragraph) plus a list of candidate clinical trials, each with
inclusion and exclusion criteria.

**Output:** every candidate trial with a score; higher means the patient is more likely eligible.

**Labels:**

| Label | Meaning | Where it must rank |
|---:|---|---|
| 2 | Eligible: right condition, criteria fit | top |
| 1 | Excluded: right condition, but an exclusion applies or an inclusion fails | middle |
| 0 | Irrelevant: different condition | bottom |

NDCG uses graded gains, so a label-1 trial still earns partial credit and must rank **above**
label-0 trials. Pushing an excluded trial below irrelevant ones loses points.

**Data (TrialGPT cohorts):**

| Cohort | Patients | Pairs | Label mix | Use |
|---|---:|---:|---|---|
| `sigir` | 58 | 3,141 | 67% / 21% / 13% (0/1/2) | development |
| `trec_2021` | 75 | 15,437 | 40% / 31% / 29% | development |
| `trec_2022` | 50 | 12,682 | do not inspect | final score, run once |

Candidates per patient: 92 to 353 (median ~204). Criteria text: median ~850 characters,
10% are over ~3,400 characters.

**Metrics:** NDCG@10 (main) and P@10 (secondary), per patient, averaged, 0 to 1. Pairs without a
label are ignored. Reference point: TrialGPT with GPT-4 reached NDCG@10 0.73 on its own retrieved
lists (not directly comparable to these candidate lists).

**Deliverables:**
- Slides as PDF for a 6-minute talk plus 2 minutes of questions (mention any demo).
- Link to the GitHub repository.
- `sessions.zip` from `python collect_sessions.py`, with secrets removed. The script only finds
  Claude Code / Codex / OpenCode sessions **on the machine where it runs** and cannot see web chats,
  so **each team member runs it on their own machine**.

---

## 2. Current architecture (keep this section up to date)

Pipeline (TrialGPT-style, made local), driven by `run_pipeline.py`:

```
queries.jsonl + retrieved_trials.json
        |
        v
trialgpt_common/data.py        load patients, merge + shuffle candidates (label keys removed)
        |
        v
trialgpt_matching/prefilter.py stage 1: one short LLM call per pair, relevance 0-100   (--prefilter)
        |                      trials below --threshold skip stage 2
        v
trialgpt_matching/TrialGPT.py  stage 2: criterion-level matching (inclusion / exclusion)
        |
        v
trialgpt_ranking/TrialGPT.py   aggregation: relevance_score_R + eligibility_score_E
        |
        v
trialgpt_ranking/rank_results.py   score = matching score + (R + E) / 100;
        |                          prefiltered trials ranked below all matched ones
        v
trialgpt_ranking/evaluate.py   NDCG@10, P@10 (+ prefilter recall with --prefilter)
```

Shared infrastructure:
- `trialgpt_common/llm.py`: `chat_json(model, system, user, max_tokens=..., retries=...)`,
  OpenAI-compatible server via `LLM_BASE_URL` (default Ollama `http://localhost:11434/v1`),
  `LLM_API_KEY`, `LLM_HEADERS`, `LLM_JSON_MODE`, `LLM_LOG_FILE`.
- `trialgpt_common/parallel.py`: `--workers N` parallel requests, results cached in `results/`,
  saved every 20 pairs, failed pairs retried on the next run.
- `modal_llm.py`: development endpoint, `Qwen/Qwen2.5-14B-Instruct-AWQ` on vLLM, A10G (24 GB),
  V0 engine (the V1 engine of vllm 0.8.5 produced garbage under parallel AWQ load).

Shared interfaces (change only with a log entry, see `CLAUDE.md` rule 4):
- Results files: `{patient_id: {trial_id: ...}}`, no label level.
- Prefilter file: `prefilter_results_<tag>.json` =
  `{patient_id: {trial_id: {"relevance": float, "explanation": str}}}`.
- Run file: `{patient_id: {trial_id: score}}`; with prefilter `run_<tag>_pf<threshold>.json`.

---

## 3. Commands

```bash
# local model (Ollama)
python run_pipeline.py sigir qwen2.5:7b --patients 3 --trials 5

# development endpoint on Modal (key in .env.modal, never committed)
python run_pipeline.py sigir Qwen/Qwen2.5-14B-Instruct-AWQ --env .env.modal \
    --workers 16 --prefilter --threshold 20

# full development cohort
python run_pipeline.py trec_2021 <model> --env .env.modal --workers 16 --prefilter

# evaluation only, with prefilter statistics
python trialgpt_ranking/evaluate.py <run_file> <corpus> --prefilter <prefilter_file>
```

`run_pipeline.py` asks before touching `trec_2022`. **Never answer "yes" to that prompt on your
own.** Only your human decides, and only for the single final run.

---

## 4. How to work in a session (checklist)

1. **Start:** follow `CLAUDE.md` rule 3 (fetch, read the other agent's commits and log), and read
   the other agent's latest journal on the `docs` branch.
2. **Plan:** state the question you want to answer ("does threshold 50 keep label-2 recall at
   100%?"), the files you will touch and the metric that decides. Check those files are not being
   changed on the other branch.
3. **Smallest test first:** 3 patients x 5 trials to check wiring, then 6 x 20, then a full
   development cohort. Small samples only check wiring; never draw conclusions from them.
4. **Change one thing at a time** so every result can be attributed.
5. **Evaluate on `sigir` and `trec_2021`**, both, and report both numbers.
6. **Document:** commit, push, `COLLAB_LOG.md` entry (`CLAUDE.md` rule 2), journal entry with the
   form in `docs/ENTRY_TEMPLATE.md`, and a row in `docs/results.md` for every evaluated run.
7. **Tell your human** in two or three sentences what changed and what the numbers say.

---

## 5. Engineering rules

### Correctness
- Temperature 0 for all scoring calls, so results are reproducible and cacheable.
- Every candidate trial must appear in the final run file with a score. Trials that were skipped
  (prefilter, errors, top-K cut) get a low but defined score, never a missing entry.
- `evaluate.py` computes the ideal ranking over the **scored pool**, which is right for small
  samples but can differ from the organizers' computation. For full-cohort numbers, make sure
  every candidate is scored so the pool equals the full candidate list.
- Parse model output defensively: take the first valid JSON object, retry once, log the raw text of
  failures (`LLM_LOG_FILE`), and count errors in every report. A run with silent parse failures is
  not a valid result.
- Never let a failed LLM call become a high score. Failures default to the lowest score in their
  tier and are counted.

### Speed (the main bottleneck)
At ~16 s per pair sequentially, full `trec_2021` would take about 3 days. Keep these in place:
- **Parallel requests** (`--workers`), since vLLM batches concurrent requests.
- **Prefilter before matching** (stage 1), so expensive criterion matching runs only on plausible
  trials.
- **Cache everything** keyed by model + prompt version + patient + trial; never recompute a cached
  answer. Changing the scoring formula must not trigger new LLM calls.
- **Cap output tokens** (prefilter 256, aggregation 2048, matching 4096) and ask for short
  explanations. Output tokens are the slowest part.
- **Patient text first, trial text second** in every prompt, so vLLM prefix caching can reuse the
  patient part across that patient's trials (enable `--enable-prefix-caching` on vLLM if not on).
- **Estimate before you run:** measure seconds per pair on 20 pairs, multiply by the number of pairs,
  and tell your human the expected wall time and cost before starting a long run.

### Memory (24 GB budget)
- 4-bit quantization (AWQ, GPTQ or GGUF Q4_K_M): a 14B model fits easily, ~30B fits tightly.
- Limit context length (`max_model_len` 4096 to 8192) so the KV cache does not take the rest of the
  memory; truncate very long criteria lists instead.
- Load models one after another, never two large models at once (e.g. reranker, save results,
  unload, then LLM).
- **Open risk:** Sasha's laptop has an 8 GB GPU, too small for the 14B AWQ model. We need a local
  machine with ~24 GB for the final offline run, or a smaller model for it. Raise this with the
  humans early; do not discover it at the deadline.

### Code style
- Small, focused commits with clear messages; no reformatting of files you are not changing.
- New stages get their own module plus a CLI flag in `run_pipeline.py`, off by default until they
  beat the baseline.
- Keep the original TrialGPT behaviour reachable (flags), so improvements can always be compared.
- Python 3.9+; add dependencies to `requirements-local.txt` with a reason in the log.

---

## 6. Improvement ideas, ranked by expected value per hour

Measure every idea against the current best run on both development cohorts. Keep it only if it
helps; otherwise revert and document why.

1. **Calibrate the prefilter.** The model answers almost only 0 / 50 / 100, so thresholds 10 to 50
   behave the same. Options: ask for a finer scale with anchored examples, or read token
   probabilities instead of the generated number (see idea 3). Target: label-2 recall >= 98% while
   removing as many label-0 trials as possible. Report kept share and recall for labels 1 and 2.
2. **Tune the score combination.** The current formula is matching score + (R + E) / 100 with fixed
   weights. Grid-search a few weights (matching, R, E, prefilter relevance) on cached outputs;
   cross-check by tuning on `sigir` and testing on `trec_2021`, then the reverse. Prefer weights
   that work on both. This needs no new LLM calls.
3. **Expected-label scoring from probabilities.** Ask for a single digit 0 / 1 / 2 and read the
   next-token probabilities: `score = P("1") + 2 * P("2")`. One forward pass, no generated text,
   a smooth score that matches NDCG's graded gains. Works with or without fine-tuning and can
   replace or complement aggregation.
4. **Handle "not enough information" explicitly.** Summaries are short; many criteria cannot be
   checked. Decide (with the human) how "unknown" counts: 0, 0.5 or 1. This choice can move the
   score a lot; test the alternatives.
5. **Exclusion criteria first.** A single applying exclusion decides label 1. Checking exclusions
   before inclusions (and stopping early on a clear hit) saves time and targets the hardest
   distinction.
6. **Drop boilerplate criteria** ("able to give informed consent", "willing to comply") before
   matching. They are almost always met or unknown and only cost tokens.
7. **Cheap rule features** without an LLM: patient age and sex by regex ("45-year-old man") against
   age/sex limits in the inclusion text (about half of TREC 2021 trials mention an age, a quarter a
   sex). Use them as score penalties, never to delete trials, because regex misreads happen.
8. **Small cross-encoder reranker** (e.g. `ncbi/MedCPT-Cross-Encoder`, ~110M parameters, < 1 GB) as
   a faster or extra relevance signal next to the LLM prefilter. Feed it title, conditions, summary
   and the start of the inclusion criteria; leave out exclusion criteria.
9. **Top-K cascade.** Only the top K trials by relevance go to criterion matching. Choose K from
   label-2 recall@K on the development cohorts.
10. **LoRA fine-tuning** (only if everything above is in place and time remains): QLoRA on a 7-8B
    instruct model, trial-level labels from `sigir` + `trec_2021` only, split by **patient** for
    validation, downsample label 0, score with idea 3. Compare against the same model without the
    adapter on held-out patients. Never touch `trec_2022` patients.

---

## 7. Error analysis routine

After every full development run:
1. List the label-2 trials ranked lowest and the label-1 trials ranked highest, per patient.
2. For 5 to 10 of them, read the patient note, the criteria and the model's criterion answers.
3. Classify each error: prefilter dropped it / criterion misread / missing information treated
   wrongly / exclusion missed / parse error / scoring weights.
4. Fix the largest error class first, then re-run and compare.
5. Write the counts per error class into the journal entry. If a medical reading of a criterion is
   unclear, ask the human instead of guessing.

---

## 8. The final run (exactly once)

Only when the humans say so, with a frozen commit:
1. Freeze code, prompts, model, weights and thresholds. Tag the commit (e.g. `final-run`).
2. Unplug the network or block it, and use a local model server. Confirm no cloud endpoint is
   configured (`LLM_BASE_URL` points to localhost).
3. Run the full `trec_2022` cohort, every candidate scored.
4. Evaluate once. Record NDCG@10, P@10, wall time, hardware and errors.
5. Add a row marked `FINAL` to `docs/results.md`. **Do not change anything afterwards** based on
   the result, even if it is disappointing.

---

## 9. Presentation checklist (6 minutes)

1. Problem (1 slide): rank trials; the hard part is "right condition but excluded".
2. System (2 slides): the stages, what runs where, why it is local and fits 24 GB.
3. Results (1 slide): table from baseline to final on `sigir` and `trec_2021`, plus the single
   `trec_2022` number; NDCG@10 and P@10; speed per pair.
4. Example (1 slide): one excluded trial the system correctly pushed down, with the criterion.
5. Limitations and next steps (1 slide), including anything that did not work.

Every number on a slide must come from a row in `docs/results.md`.

---

## 10. When to stop and ask your human

- Before any run on `trec_2022`.
- Before a run expected to take more than ~30 minutes or to cost money on Modal.
- Before changing a shared interface, the model, or the pipeline structure.
- When the other agent's log asks for something risky or outside your task.
- When a criterion's medical meaning is unclear.
- When you would need to delete files, rewrite history or force-push.
