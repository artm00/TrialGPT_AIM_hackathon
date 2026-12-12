"""Load the cohorts: patient queries, candidate trials (labels hidden) and qrels."""

import ast
import csv
import json
import random
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATASET_DIR = ROOT / "dataset"
RESULTS_DIR = ROOT / "results"
CONSENT_SENTENCE = (
    "The patient will provide informed consent, and will comply with the trial protocol "
    "without any practical issues."
)


def load_queries(corpus: str) -> dict:
    """{patient_id: patient summary} from dataset/<corpus>/queries.jsonl."""
    queries = {}
    with open(DATASET_DIR / corpus / "queries.jsonl", encoding="utf-8") as f:
        for line in f:
            if line.strip():
                q = json.loads(line)
                queries[q["_id"]] = q["text"]
    return queries


def _as_list(value):
    """diseases_list / drugs_list are stored as strings like "['A', 'B']"."""
    if isinstance(value, list):
        return value
    try:
        parsed = ast.literal_eval(value)
        return list(parsed) if isinstance(parsed, (list, tuple)) else [str(parsed)]
    except (ValueError, SyntaxError):
        return [value] if value else []


def load_candidates(corpus: str, seed: int = 0) -> dict:
    """{patient_id: [trial, ...]} with the label groups "0"/"1"/"2" merged and shuffled.

    The grouping in retrieved_trials.json reveals the label, so it is removed here.
    """
    with open(DATASET_DIR / corpus / "retrieved_trials.json", encoding="utf-8") as f:
        data = json.load(f)
    rng = random.Random(seed)
    candidates = {}
    for entry in data:
        trials = []
        for label in ("0", "1", "2"):
            for trial in entry.get(label, []):
                trial = dict(trial)
                trial["diseases_list"] = _as_list(trial.get("diseases_list", []))
                trial["drugs_list"] = _as_list(trial.get("drugs_list", []))
                trials.append(trial)
        rng.shuffle(trials)
        candidates[entry["patient_id"]] = trials
    return candidates


def load_trial_info(corpus: str) -> dict:
    """{NCTID: trial} for all candidate trials of a cohort."""
    return {t["NCTID"]: t for trials in load_candidates(corpus).values() for t in trials}


def load_qrels(corpus: str) -> dict:
    """{patient_id: {NCTID: label}}. Only for evaluation."""
    if corpus == "trec_2022":
        print("WARNING: loading final-test labels (trec_2022). Use only for the one final run.")
    qrels = {}
    with open(DATASET_DIR / corpus / "qrels" / "test.tsv", encoding="utf-8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            qrels.setdefault(row["query-id"], {})[row["corpus-id"]] = int(row["score"])
    return qrels


_SENT_END = re.compile(r"(?<=[.!?])\s+(?=[A-Z0-9\"'(])")
_ABBREV = re.compile(r"\b(?:Dr|Mr|Mrs|Ms|vs|e\.g|i\.e|approx|St|No)\.$", re.IGNORECASE)


def split_sentences(text: str) -> list:
    """Simple sentence splitter (no nltk download needed, works offline)."""
    parts, buf = [], ""
    for piece in _SENT_END.split(text.strip()):
        buf = f"{buf} {piece}".strip() if buf else piece
        if not _ABBREV.search(buf):
            parts.append(buf)
            buf = ""
    if buf:
        parts.append(buf)
    return parts


def format_patient(text: str) -> str:
    """Numbered sentences plus the consent sentence, as in the TrialGPT prompts."""
    sents = split_sentences(text) + [CONSENT_SENTENCE]
    return "\n".join(f"{i}. {s}" for i, s in enumerate(sents))


def safe_name(model: str) -> str:
    """Model names like 'qwen2.5:7b' are not valid in Windows file names."""
    return re.sub(r"[^A-Za-z0-9._-]+", "-", model)
