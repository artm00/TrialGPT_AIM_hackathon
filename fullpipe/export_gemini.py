"""Plain-text exports of a run for reading in Gemini / Excel (no .gz, no JSONL).

    python -m fullpipe.export_gemini <tag> <cohort> <out_dir>

Writes:
  README.md          what each file is, metrics, label meanings
  patients.md        per patient: note, generated search conditions, top-10 ranking with ground truth and the model's
                     explanations, plus eligible trials the system ranked below 10 (misses)
  pairs.csv          one row per patient-trial pair: rank, score, ground truth, R/E scores, label counts, explanations
  criteria_N.csv     one row per criterion (top-10 and eligible trials): criterion text, model reasoning, evidence
                     sentence ids, model label (split into parts under ~2 MB)
"""
import csv
import json
import os
import sys

from . import prompts
from .data import ROOT, load_corpus, load_qrels, load_queries, numbered_patient
from .scoring import agg_score, matching_score

GT = {2: "2 eligible", 1: "1 excluded (relevant condition)", 0: "0 not relevant", None: "not judged"}
MAX_BYTES = 1_800_000  # ~0.5M tokens per file, so each fits in one Gemini chat


def criteria_list(trial, part):
    out, idx = {}, 0
    for c in (trial[part + "_criteria"] or "").split("\n\n"):
        c = c.strip()
        if "inclusion criteria" in c.lower() or "exclusion criteria" in c.lower() or len(c) < 5:
            continue
        out[str(idx)] = c
        idx += 1
    return out


def main():
    tag, cohort, out = sys.argv[1], sys.argv[2], sys.argv[3]
    os.makedirs(out, exist_ok=True)
    src = os.path.join(ROOT, "results", "full", tag)
    trials, queries, qrels = load_corpus(cohort), load_queries(cohort), load_qrels(cohort)
    met = json.load(open(os.path.join(src, "metrics.json")))
    kw = json.load(open(os.path.join(src, "keywords.json"))) if os.path.exists(os.path.join(src, "keywords.json")) else {}
    recs = [json.loads(l) for l in open(os.path.join(src, "pairs.jsonl"))]
    by_p = {}
    for r in recs:
        r["score"] = matching_score(r["matching"]) + agg_score(r["aggregation"])
        by_p.setdefault(r["patient_id"], []).append(r)
    for p in by_p:
        by_p[p].sort(key=lambda r: -r["score"])
        for i, r in enumerate(by_p[p]):
            r["rank"] = i + 1

    # pairs.csv
    with open(os.path.join(out, "pairs.csv"), "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["patient_id", "rank", "trial_id", "trial_title", "ground_truth", "final_score", "matching_score",
                    "relevance_R", "eligibility_E", "n_included", "n_not_included", "n_no_info_inclusion", "n_excluded",
                    "n_not_excluded", "answer_parsed_ok"])
        for p, rs in by_p.items():
            for r in rs:
                m, a = r["matching"], r.get("aggregation") or {}
                labs = lambda part: [v[2] for v in (m.get(part) or {}).values() if isinstance(v, list) and len(v) == 3]
                inc, exc = labs("inclusion"), labs("exclusion")
                w.writerow([p, r["rank"], r["trial_id"], trials[r["trial_id"]]["brief_title"],
                            GT[qrels.get(p, {}).get(r["trial_id"])], round(r["score"], 3),
                            round(matching_score(m), 3), a.get("relevance_score_R"), a.get("eligibility_score_E"),
                            inc.count("included"), inc.count("not included"), inc.count("not enough information"),
                            exc.count("excluded"), exc.count("not excluded"), r.get("ok")])

    # criteria_N.csv
    part_no, f, w = 0, None, None
    header = ["patient_id", "trial_id", "ground_truth", "trial_rank", "criterion_type", "criterion_number",
              "criterion_text", "model_reasoning", "evidence_sentence_ids", "model_label"]

    def new_file():
        nonlocal part_no, f, w
        if f:
            f.close()
        part_no += 1
        f = open(os.path.join(out, f"criteria_{part_no}.csv"), "w", newline="", encoding="utf-8-sig")
        w = csv.writer(f)
        w.writerow(header)

    new_file()
    for p, rs in by_p.items():
        if f.tell() > MAX_BYTES:
            new_file()
        f.flush()
        for r in rs:
            # focus on what matters for NDCG@10: the system's top 10 and every eligible trial
            if r["rank"] > 10 and qrels.get(p, {}).get(r["trial_id"]) != 2:
                continue
            t = trials[r["trial_id"]]
            for part in ("inclusion", "exclusion"):
                texts = criteria_list(t, part)
                for num, v in (r["matching"].get(part) or {}).items():
                    if not (isinstance(v, list) and len(v) == 3):
                        continue
                    w.writerow([p, r["trial_id"], GT[qrels.get(p, {}).get(r["trial_id"])], r["rank"], part, num,
                                texts.get(num, "(criterion number not in the trial text: invented by the model)"),
                                v[0], " ".join(map(str, v[1])) if isinstance(v[1], list) else v[1], v[2]])
    f.close()

    # patients.md
    with open(os.path.join(out, "patients.md"), "w", encoding="utf-8") as f:
        f.write(f"# Run {tag} ({cohort}): per-patient view\n\n")
        for p, rs in by_p.items():
            pm = met["per_patient"].get(p, {})
            f.write(f"## Patient {p}\n\nNDCG@10 = {pm.get('ndcg@10', float('nan')):.3f}, P@10 = {pm.get('p@10', float('nan')):.2f}\n\n")
            f.write("### Patient note (numbered sentences, as given to the model)\n\n" + numbered_patient(queries[p]) + "\n\n")
            if p in kw:
                f.write("### Model summary and search conditions\n\n" + str(kw[p].get("summary", "")) + "\n\nConditions: "
                        + "; ".join(kw[p].get("conditions", [])) + "\n\n")
            f.write("### Top 10 trials as ranked by the system\n\n")
            for r in rs[:10]:
                a = r.get("aggregation") or {}
                f.write(f"**{r['rank']}. {r['trial_id']}: {trials[r['trial_id']]['brief_title']}**  \n"
                        f"Ground truth: {GT[qrels.get(p, {}).get(r['trial_id'])]} | score {r['score']:.2f} | "
                        f"R {a.get('relevance_score_R')} | E {a.get('eligibility_score_E')}  \n"
                        f"Relevance: {a.get('relevance_explanation', '')}  \nEligibility: {a.get('eligibility_explanation', '')}\n\n")
            miss = [r for r in rs[10:] if qrels.get(p, {}).get(r["trial_id"]) == 2]
            if miss:
                f.write("### Eligible trials (ground truth 2) the system ranked below 10\n\n")
                for r in miss[:10]:
                    a = r.get("aggregation") or {}
                    f.write(f"- rank {r['rank']}, {r['trial_id']}: {trials[r['trial_id']]['brief_title']} (score {r['score']:.2f}). "
                            f"Eligibility explanation: {a.get('eligibility_explanation', '')}\n")
                f.write("\n")
            f.write("---\n\n")

    o = met["overall"]
    files = sorted(os.listdir(out))
    with open(os.path.join(out, "README.md"), "w", encoding="utf-8") as f:
        f.write(f"""# Run {tag} ({cohort}): readable export

Model: {json.load(open(os.path.join(src, 'config_run.json'))).get('model')} (thinking mode off). Paper prompts.
Overall: NDCG@10 = {o['ndcg@10']:.3f}, P@10 = {o['p@10']:.3f}, patients = {o['patients']}.

Ground truth labels (from the TREC/SIGIR physicians): 2 = eligible, 1 = excluded but has the target condition,
0 = not relevant, "not judged" = retrieved by our system but never labelled (counted as 0 in the score).

Files ({', '.join(files)}):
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
""")


if __name__ == "__main__":
    main()
