"""Data loading for the end-to-end pipeline: corpus, patients, qrels, given candidate lists."""
import ast
import json
import os

from nltk.tokenize import sent_tokenize

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONSENT = "The patient will provide informed consent, and will comply with the trial protocol without any practical issues."


def _as_list(v):
    """corpus metadata stores lists as strings like "['A', 'B']"; the original code joined them char by char."""
    if isinstance(v, list):
        return v
    if isinstance(v, str) and v.startswith("["):
        try:
            out = ast.literal_eval(v)
            if isinstance(out, list):
                return [str(x) for x in out]
        except Exception:
            pass
    return [v] if v else []


def load_corpus(cohort):
    """{nct_id: trial_info dict with the fields TrialGPT prompts use}, plus the raw title/text for retrieval."""
    trials = {}
    with open(os.path.join(ROOT, "dataset", cohort, "corpus.jsonl"), encoding="utf-8") as f:
        for line in f:
            e = json.loads(line)
            m = dict(e["metadata"])
            m["NCTID"] = e["_id"]
            m["diseases_list"] = _as_list(m.get("diseases_list"))
            m["drugs_list"] = _as_list(m.get("drugs_list"))
            for k in ("brief_title", "brief_summary", "inclusion_criteria", "exclusion_criteria"):
                m[k] = m.get(k) or ""
            m["_title"] = e["title"]
            m["_text"] = e["text"]
            trials[e["_id"]] = m
    return trials


def load_queries(cohort):
    out = {}
    with open(os.path.join(ROOT, "dataset", cohort, "queries.jsonl"), encoding="utf-8") as f:
        for line in f:
            e = json.loads(line)
            out[e["_id"]] = e["text"]
    return out


def load_qrels(cohort):
    q = {}
    with open(os.path.join(ROOT, "dataset", cohort, "qrels", "test.tsv")) as f:
        next(f)
        for line in f:
            a, b, s = line.split()
            q.setdefault(a, {})[b] = int(s)
    return q


def load_given_candidates(cohort):
    """The paper's cached candidate lists, merged over label groups (labels are dropped)."""
    data = json.load(open(os.path.join(ROOT, "dataset", cohort, "retrieved_trials.json")))
    out = {}
    for inst in data:
        ids = [t["NCTID"] for k in ("0", "1", "2") for t in inst.get(k, [])]
        out[inst["patient_id"]] = sorted(set(ids))
    return out


def numbered_patient(note):
    sents = sent_tokenize(note)
    sents.append(CONSENT)
    return "\n".join(f"{i}. {s}" for i, s in enumerate(sents))
