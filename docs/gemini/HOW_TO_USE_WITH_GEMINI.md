# Analysing the baseline runs with Gemini (for the med students)

The files under `docs/logs/` are compressed (`.gz`), and Gemini can't read them: they show up as garbled symbols.
This folder has the same results as plain text: Markdown (`.md`) and spreadsheet (`.csv`, opens in Excel too).
Every file is under 2 MB, so it fits into one Gemini chat.

## Which run is which

| Folder | What it is | NDCG@10 |
|---|---|---:|
| `sigir-e2e-baseline/` | SIGIR, full pipeline: our own trial search, then Qwen3-8B ranks the top 50 | 0.342 |
| `sigir-given-baseline/` | SIGIR, the same model ranking the paper's candidate trials (no search errors) | 0.563 |
| `trec2021-e2e-baseline/` | TREC 2021, full pipeline | 0.664 |

The TREC 2022 run is deliberately not here. It is the test set, so nobody should analyse its errors.

## Files in each folder

1. `README.md`: what the run is, the label meanings and how the score is computed. Upload this first.
2. `patients.md`: **start here.** For each patient: the note, the model's search terms, its top 10 trials with
   the ground truth and the model's explanations, and the eligible trials it ranked too low.
3. `criteria_1.csv`, `criteria_2.csv`, …: the model's reasoning for every single criterion (top-10 trials and all
   eligible trials), split by patient. Upload one part at a time.
4. `pairs.csv`: one row per patient-trial pair with rank, scores and ground truth. Best opened in Excel.

## How to upload

Download the files from GitHub (open the file, then use the download button), or ask Artem for a zip and unzip it.
In Gemini, click **+**, then **Upload files**, and attach `README.md` plus one or two other files. Don't paste the text,
and don't upload `.gz` files.

## Example prompts

- "Using README.md and patients.md: for the 5 patients with the lowest NDCG@10, explain why eligible trials were
  ranked low. Group the reasons into categories (e.g. missing information treated as 'not met', wrong age/sex
  reading, negation errors, made-up criteria, trial about a different disease stage)."
- "In criteria_1.csv, find criteria the model labelled 'not included' or 'excluded' for trials whose ground truth is
  '2 eligible'. For 15 examples, say whether the model or the label is wrong, and why, as a clinician would."
- "In criteria_1.csv, rows whose criterion_text says 'invented by the model' are criteria that don't exist in the trial.
  How often does this happen, and in which kinds of trials?"
- "In pairs.csv, compare the relevance (R) and eligibility (E) scores for ground truth 2 vs 0. Is R or E more useful
  for separating them?"

Please note findings with the patient id and trial id, so we can check them and fix the prompts.
