| Scoring | sigir NDCG@10 | trec_2021 NDCG@10 | weights |
|---|---:|---:|---|
| TrialGPT formula | 0.5682 | 0.7450 | {'m': 1, 'r': 1, 'e': 1, 'p': 0, 'noinfo': 0, 'excl': 1, 'inc': 1, 'age': 0, 'sex': 0, 'lp': 0, 'mc': 0, 'tier': 1} |
| tuned on sigir | 0.6149 | 0.7797 | {'m': 0.5, 'r': 1, 'e': 1, 'p': 1, 'noinfo': 0, 'excl': 1, 'inc': 1, 'age': 0, 'sex': 0, 'lp': 1, 'mc': 0.25, 'tier': 1} |
| tuned on trec_2021 | 0.5894 | 0.8071 | {'m': 0, 'r': 0.5, 'e': 0, 'p': 0, 'noinfo': 0, 'excl': 1, 'inc': 0.5, 'age': 1, 'sex': 0, 'lp': 1, 'mc': 0, 'tier': 1} |
| probability prefilter only | 0.5759 | 0.8060 | {'m': 0, 'r': 0, 'e': 0, 'p': 0, 'noinfo': 0, 'excl': 1, 'inc': 1, 'age': 0, 'sex': 0, 'lp': 1, 'mc': 0, 'tier': 0} |
| MedCPT only | 0.3740 | 0.5805 | {'m': 0, 'r': 0, 'e': 0, 'p': 0, 'noinfo': 0, 'excl': 1, 'inc': 1, 'age': 0, 'sex': 0, 'lp': 0, 'mc': 1, 'tier': 0} |

Transfer = the off-diagonal cells: weights tuned on one cohort, scored on the other.
