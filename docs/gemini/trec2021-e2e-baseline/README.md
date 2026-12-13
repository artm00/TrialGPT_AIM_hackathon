# Run trec2021-e2e-baseline (trec_2021): readable export

Model: Qwen/Qwen3-8B (thinking mode off). Paper prompts.
Overall: NDCG@10 = 0.664, P@10 = 0.724, patients = 75.

Ground truth labels (from the TREC/SIGIR physicians): 2 = eligible, 1 = excluded but has the target condition,
0 = not relevant, "not judged" = retrieved by our system but never labelled (counted as 0 in the score).

Files (criteria_1.csv, criteria_2.csv, criteria_3.csv, criteria_4.csv, criteria_5.csv, pairs.csv, patients.md):
- `patients.md`: per patient, the note, the model's search conditions, its top 10 trials with ground truth and its
  explanations, and the eligible trials it ranked too low. Start here.
- `pairs.csv`: one row per patient-trial pair (all scored trials) with rank, scores, ground truth and counts of criterion
  labels. Good for spreadsheets and statistics; the explanations are in patients.md and criteria_*.csv.
- `criteria_*.csv`: one row per eligibility criterion, for the system's top 10 trials and every eligible (label 2) trial
  of each patient: criterion text, the model's reasoning, evidence sentence ids (numbers refer to the numbered patient
  note in patients.md) and the model's label. Split by patient into parts of under ~2 MB.

How the score is computed: matching score = included / (included + not included + not enough info),
minus 1 if any inclusion criterion is "not included", minus 1 if any exclusion criterion is "excluded";
final score = matching score + (R + E) / 100. Trials are ranked by the final score.
