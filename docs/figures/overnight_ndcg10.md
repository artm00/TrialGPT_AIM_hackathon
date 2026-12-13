# Overnight NDCG@10 chart: data table

`overnight_ndcg10.png`, made by `fullpipe/plot_overnight.py` (artems-branch). All values are re-scored with the challenge's
`evaluate.py` logic (unlabeled trials left out, ideal DCG from all labels of the patient, mean over patients), so they
differ slightly from the run folders' own metrics (which count unlabeled retrieved trials as 0 or use the pool ideal).

| Cohort / candidates | Qwen3-8B bf16 | Qwen3-14B-FP8 | Sasha (Qwen2.5-14B-AWQ + prefilter) |
|---|---:|---:|---:|
| SIGIR, paper's candidate lists (58 patients) | 0.543 | 0.580 | 0.548 |
| SIGIR, own retrieval top 50 (58) | 0.502 | 0.539 | n/a |
| TREC 2021, own retrieval top 50 | 0.779 (75 patients) | 0.761 (first 30; 8B on same 30: 0.748) | n/a |
| TREC 2022 final test, own retrieval (50), BASELINE-on-test | 0.715 | n/a | n/a |

Reference from the challenge README: TrialGPT paper with GPT-4 0.73; best earlier method 0.48 (not directly comparable:
the paper ranked its own top 500 retrieved trials per patient). Sasha's value is recomputed from her run file
`docs/logs/sasha/2026-12-12_2305_sigir-full-baseline/outputs/run_*_pf20.json.gz`.
