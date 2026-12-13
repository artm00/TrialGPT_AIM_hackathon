"""Build LoRA fine-tuning data: patient-level 80/20 split of SIGIR and TREC 2021 (TREC 2022 is never read).

Task the model learns: patient note + trial -> one digit label (TREC definition):
  0 = not relevant, 1 = relevant but excluded / not eligible, 2 = eligible.
At inference the score is the expected label P(1) + 2 P(2) from the next-token probabilities.

    python -m fullpipe.lora_data --out results/lora/data
Writes split.json, train.jsonl, test_sigir.jsonl (paper candidates of test patients),
test_trec2021.jsonl (top-50 own retrieval of test patients, from the overnight 8B run), stats.json.
"""
import argparse
import json
import os
import random

from .data import ROOT, load_corpus, load_given_candidates, load_qrels, load_queries

COHORTS = ("sigir", "trec_2021")  # trec_2022 is the final test: never used here
SYSTEM = ("You are a clinical trial recruitment expert. You read a patient note and a clinical trial "
          "and judge whether the patient should be referred to the trial.")
LABELS = ("Answer with one digit:\n"
          "0 = not relevant: the patient does not have the condition or situation the trial is about.\n"
          "1 = relevant but not eligible: the trial fits the patient's condition, but the patient fails "
          "an inclusion criterion or meets an exclusion criterion.\n"
          "2 = eligible: the trial fits and the patient meets the criteria as far as the note tells.")


def _cut(s, n):
    s = (s or "").strip()
    return s if len(s) <= n else s[:n] + " [...]"


def trial_text(t):
    parts = [f"Title: {t.get('brief_title') or t.get('_title', '')}"]
    if t.get("diseases_list"):
        parts.append("Conditions: " + ", ".join(t["diseases_list"][:15]))
    if t.get("brief_summary"):
        parts.append("Summary: " + _cut(t["brief_summary"], 800))
    parts.append("Inclusion criteria:\n" + _cut(t.get("inclusion_criteria"), 4000))
    parts.append("Exclusion criteria:\n" + _cut(t.get("exclusion_criteria"), 4000))
    return "\n\n".join(parts)


def messages(note, trial):
    user = (f"Patient note:\n{_cut(note, 4000)}\n\nClinical trial:\n{trial_text(trial)}\n\n{LABELS}")
    return [{"role": "system", "content": SYSTEM}, {"role": "user", "content": user}]


def split_patients(pids, seed, test_frac=0.2):
    pids = sorted(pids)
    random.Random(seed).shuffle(pids)
    n_test = round(len(pids) * test_frac)
    return sorted(pids[n_test:]), sorted(pids[:n_test])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "lora", "data"))
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--trec-max-per-patient", type=int, default=150,
                    help="cap TREC 2021 training pairs per patient (all 1/2 labels kept first, then 0s)")
    ap.add_argument("--trec-run", default=os.path.join(ROOT, "results", "full", "trec2021-e2e-baseline"))
    ap.add_argument("--topk", type=int, default=50)
    ap.add_argument("--validation", action="store_true",
                    help="split the TRAINING patients again 80/20: write train on the inner 80%% and 'test' files for the "
                         "validation 20%%; the outer test patients are not used at all (for choosing hyperparameters)")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    rng = random.Random(a.seed)
    split, stats, train = {}, {}, []
    for c in COHORTS:
        qrels, notes, corpus = load_qrels(c), load_queries(c), load_corpus(c)
        tr, te = split_patients([p for p in qrels if p in notes], a.seed)
        if a.validation:
            tr, te = split_patients(tr, a.seed)
        split[c] = {"train": tr, "test": te}
        n = {0: 0, 1: 0, 2: 0}
        for pid in tr:
            items = [(t, l) for t, l in qrels[pid].items() if t in corpus]
            if c == "trec_2021":
                pos = [x for x in items if x[1] > 0]
                neg = [x for x in items if x[1] == 0]
                rng.shuffle(pos), rng.shuffle(neg)
                k_pos = min(len(pos), a.trec_max_per_patient // 2 + max(0, a.trec_max_per_patient // 2 - len(neg)))
                items = pos[:k_pos] + neg[:a.trec_max_per_patient - k_pos]
            for t, l in items:
                train.append({"cohort": c, "pid": pid, "tid": t, "label": l, "messages": messages(notes[pid], corpus[t])})
                n[l] += 1
        stats[c] = {"train_patients": len(tr), "test_patients": len(te), "train_pairs_by_label": n}
        # test sets
        test = []
        if c == "sigir":
            cand = load_given_candidates(c)
            for pid in te:
                for t in cand.get(pid, []):
                    if t in corpus:
                        test.append({"cohort": c, "pid": pid, "tid": t, "label": qrels[pid].get(t),
                                     "messages": messages(notes[pid], corpus[t])})
            name = "test_sigir.jsonl"
        else:
            ret = json.load(open(os.path.join(a.trec_run, "retrieval.json")))
            for pid in te:
                for t in ret[pid][:a.topk]:
                    test.append({"cohort": c, "pid": pid, "tid": t, "label": qrels[pid].get(t),
                                 "messages": messages(notes[pid], corpus[t])})
            name = "test_trec2021.jsonl"
        with open(os.path.join(a.out, name), "w") as f:
            for r in test:
                f.write(json.dumps(r) + "\n")
        stats[c]["test_pairs"] = len(test)
    rng.shuffle(train)
    with open(os.path.join(a.out, "train.jsonl"), "w") as f:
        for r in train:
            f.write(json.dumps(r) + "\n")
    stats["train_pairs"] = len(train)
    stats["seed"] = a.seed
    json.dump(split, open(os.path.join(a.out, "split.json"), "w"), indent=1)
    json.dump(stats, open(os.path.join(a.out, "stats.json"), "w"), indent=1)
    print(json.dumps(stats, indent=1))


if __name__ == "__main__":
    main()
