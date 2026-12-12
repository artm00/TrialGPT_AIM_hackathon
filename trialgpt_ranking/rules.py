"""Cheap rule features without an LLM (PROJECT_GUIDE idea 7): patient age/sex vs. limits in the inclusion criteria.

Conservative on purpose: a conflict is only reported when both sides are stated clearly. Used as a score
penalty, never to delete a trial, because regex misreads happen.

    python trialgpt_ranking/rules.py sigir      # prints coverage and how often conflicts hit each label
"""

import re

_NUM = r"(\d{1,3})"
_PAT_AGE = re.compile(r"\b(\d{1,3})[- ](?:year|yr)s?[- ]old\b|\b(\d{1,3})\s*(?:yo|y/o|y\.o\.)\b", re.I)
_PAT_MONTH = re.compile(r"\b(\d{1,2})[- ](?:month|week|day)s?[- ]old\b", re.I)
_FEMALE = re.compile(r"\b(woman|female|girl|lady|she|her|mother|pregnant)\b", re.I)
_MALE = re.compile(r"\b(man|male|boy|gentleman|he|his)\b", re.I)

# age ranges in inclusion criteria
_RANGE = [
    re.compile(rf"(?:aged?|age[sd]?\s+(?:of|between|from)?)\s*(?:between\s*)?{_NUM}\s*(?:years?)?\s*(?:-|–|to|and)\s*{_NUM}\s*(?:years?|yrs?)", re.I),
    re.compile(rf"\b{_NUM}\s*(?:-|–|to)\s*{_NUM}\s*years?\s*(?:of\s*age|old)", re.I),
    re.compile(rf"between\s*(?:the\s*ages?\s*of\s*)?{_NUM}\s*and\s*{_NUM}\s*years", re.I),
]
_MIN = [
    re.compile(rf"(?:age[sd]?|aged)\s*(?:>=|≥|>|over|above|older than|at least|of at least)\s*{_NUM}", re.I),
    re.compile(rf"\b{_NUM}\s*(?:years?|yrs?)\s*(?:of age\s*)?(?:or|and)\s*(?:older|over|above)", re.I),
    re.compile(rf"(?:>=|≥)\s*{_NUM}\s*(?:years?|yrs?)", re.I),
]
_MAX = [
    re.compile(rf"(?:age[sd]?|aged)\s*(?:<=|≤|<|under|below|younger than|less than)\s*{_NUM}", re.I),
    re.compile(rf"\b{_NUM}\s*(?:years?|yrs?)\s*(?:of age\s*)?(?:or|and)\s*(?:younger|under|below|less)", re.I),
]
_ONLY_FEMALE = re.compile(r"\b(women|female|females|girls|postmenopausal|pre-?menopausal|pregnant)\b", re.I)
_ONLY_MALE = re.compile(r"\b(men|male|males|boys)\b", re.I)
_BOTH = re.compile(r"\b(both sexes|men and women|women and men|male and female|female and male|males and females|"
                   r"females and males|either sex|any sex|all genders|male or female|female or male)\b", re.I)


def patient_age_sex(text):
    """(age in years or None, 'F' / 'M' / None) from a patient note."""
    m = _PAT_AGE.search(text)
    age = float(m.group(1) or m.group(2)) if m else (0.5 if _PAT_MONTH.search(text) else None)
    head = text[:300]  # sex words appear early ("A 58-year-old woman ...")
    f, ma = len(_FEMALE.findall(head)), len(_MALE.findall(head))
    sex = "F" if f > ma else "M" if ma > f else None
    return age, sex


def trial_limits(inclusion):
    """(min_age, max_age, sex_only) from the inclusion criteria text; None where not stated clearly."""
    text = inclusion[:3000]
    lo = hi = None
    for r in _RANGE:
        m = r.search(text)
        if m:
            a, b = int(m.group(1)), int(m.group(2))
            if 0 <= a < b <= 120:
                lo, hi = a, b
                break
    if lo is None:
        for r in _MIN:
            m = r.search(text)
            if m and 0 < int(m.group(1)) <= 100:
                lo = int(m.group(1))
                break
    if hi is None:
        for r in _MAX:
            m = r.search(text)
            if m and 1 < int(m.group(1)) <= 120:
                hi = int(m.group(1))
                break
    sex = None
    if not _BOTH.search(text):
        f, m = bool(_ONLY_FEMALE.search(text)), bool(_ONLY_MALE.search(text))
        sex = "F" if f and not m else "M" if m and not f else None
    return lo, hi, sex


def conflicts(patient_text, inclusion):
    """{'age': bool, 'sex': bool} clear conflicts between a patient and a trial's inclusion criteria."""
    age, psex = patient_age_sex(patient_text)
    lo, hi, tsex = trial_limits(inclusion or "")
    age_c = age is not None and ((lo is not None and age < lo) or (hi is not None and age > hi))
    sex_c = psex is not None and tsex is not None and psex != tsex
    return {"age": bool(age_c), "sex": bool(sex_c)}


if __name__ == "__main__":
    import os
    import sys
    from collections import Counter
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from trialgpt_common.data import load_candidates, load_qrels, load_queries

    corpus = sys.argv[1]
    if corpus == "trec_2022":
        sys.exit("not on the final test cohort")
    queries, qrels = load_queries(corpus), load_qrels(corpus)
    stats = Counter()
    for pid, trials in load_candidates(corpus).items():
        for t in trials:
            lab = qrels.get(pid, {}).get(t["NCTID"])
            if lab is None:
                continue
            c = conflicts(queries[pid], t.get("inclusion_criteria", ""))
            stats[("pairs", lab)] += 1
            for k in ("age", "sex"):
                if c[k]:
                    stats[(k, lab)] += 1
    for k in ("age", "sex"):
        print(k, "conflict share per label:",
              {lab: f"{stats[(k, lab)]}/{stats[('pairs', lab)]}" for lab in (0, 1, 2)})
