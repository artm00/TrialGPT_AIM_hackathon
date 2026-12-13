# Analysis: sigir_Qwen-Qwen2.5-14B-Instruct-AWQ, prefilter threshold 20

Default (TrialGPT formula): NDCG@10 0.5682, P@10 0.5603, patients 58

Pairs 3141, skipped by prefilter 1282 (41%), parse errors / missing 0

## Error analysis (default formula)

| Error | Class | Count |
|---|---|---:|
| label 0 in top 10 | irrelevant trial ranked high | 255 |
| label 1 in top 10 over a label 2 | exclusion missed (no failing criterion found) | 109 |
| label 1 in top 10 over a label 2 | scoring (failing criterion found, still ranked high) | 4 |
| label 2 below top 10 | scoring / low R or E | 136 |
| label 2 below top 10 | inclusion marked failed on eligible trial | 39 |
| label 2 below top 10 | exclusion flagged on eligible trial | 31 |
| label 2 below top 10 | prefilter dropped | 26 |

## Score tuning (all patients; optimistic)

Weights: m matching, r R/100, e E/100, p prefilter/100, noinfo = credit for 'not enough information' in inclusion, inc = penalty for a failed inclusion, excl = penalty for an applying exclusion, age / sex = penalty for a clear age / sex conflict found by rules.py.

| NDCG@10 | weights |
|---:|---|
| 0.6086 | {'m': 0, 'r': 0, 'e': 0.5, 'p': 1, 'noinfo': 0, 'excl': 1, 'inc': 0.5, 'age': 1, 'sex': 0} |
| 0.6086 | {'m': 0, 'r': 0, 'e': 0.5, 'p': 1, 'noinfo': 0, 'excl': 1, 'inc': 1, 'age': 1, 'sex': 0} |
| 0.6086 | {'m': 0, 'r': 0, 'e': 0.5, 'p': 1, 'noinfo': 0.5, 'excl': 1, 'inc': 0.5, 'age': 1, 'sex': 0} |
| 0.6086 | {'m': 0, 'r': 0, 'e': 0.5, 'p': 1, 'noinfo': 0.5, 'excl': 1, 'inc': 1, 'age': 1, 'sex': 0} |
| 0.6086 | {'m': 0, 'r': 0, 'e': 0.5, 'p': 1, 'noinfo': 1, 'excl': 1, 'inc': 0.5, 'age': 1, 'sex': 0} |
| 0.6086 | {'m': 0, 'r': 0, 'e': 0.5, 'p': 1, 'noinfo': 1, 'excl': 1, 'inc': 1, 'age': 1, 'sex': 0} |
| 0.6081 | {'m': 0.5, 'r': 0.5, 'e': 0.5, 'p': 1, 'noinfo': 0.5, 'excl': 1, 'inc': 1, 'age': 1, 'sex': 0} |
| 0.6078 | {'m': 0, 'r': 0, 'e': 1, 'p': 1, 'noinfo': 0, 'excl': 1, 'inc': 0.5, 'age': 1, 'sex': 0} |
| 0.6078 | {'m': 0, 'r': 0, 'e': 1, 'p': 1, 'noinfo': 0, 'excl': 1, 'inc': 1, 'age': 1, 'sex': 0} |
| 0.6078 | {'m': 0, 'r': 0, 'e': 1, 'p': 1, 'noinfo': 0.5, 'excl': 1, 'inc': 0.5, 'age': 1, 'sex': 0} |

## Patient-split check (tune on one half, test on the other)

| Fold | tuned on half A -> test B | default on B | best weights on A |
|---|---:|---:|---|
| 1 | 0.6329 | 0.5978 | {'m': 0, 'r': 0, 'e': 0.5, 'p': 1, 'noinfo': 0, 'excl': 1, 'inc': 0.5, 'age': 0, 'sex': 0} |
| 2 | 0.5389 | 0.5386 | {'m': 0.5, 'r': 2, 'e': 0, 'p': 1, 'noinfo': 0, 'excl': 1, 'inc': 0.5, 'age': 1, 'sex': 0} |
