"""Summary chart of the LoRA experiment on the held-out 20% patients: one group per run, one bar per cohort.
Usage: python fullpipe/plot_lora.py results/lora/runs/r16-e1/eval.json out.png"""
import json
import sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

TXT, SEC, GRID = "#191919", "#666666", "#e6e6e6"
ev = json.load(open(sys.argv[1]))
COH = [("sigir", f"SIGIR: {ev['sigir']['patients']} held-out patients, paper's candidate lists", "#257de0"),
       ("trec_2021", f"TREC 2021: {ev['trec_2021']['patients']} held-out patients, top 50 of our own retrieval", "#00b894")]
RUNS = [("retrieval order only (no LLM)", "Search order only\n(no LLM)"),
        ("untuned Qwen3-8B, same prompt", "Qwen3-8B untuned\none-digit prompt"),
        ("overnight 8B pipeline (paper formula)", "Qwen3-8B\nTrialGPT pipeline (paper)"),
        ("overnight 14B-FP8 pipeline (paper formula)", "Qwen3-14B-FP8\nTrialGPT pipeline (paper)"),
        ("LoRA Qwen3-8B (one-digit score)", "Qwen3-8B + LoRA\n(trained on other 80%)")]
fig, ax = plt.subplots(figsize=(12, 6.4), dpi=200)
w, gap = 0.34, 1.0
for gi, (key, label) in enumerate(RUNS):
    lora = key.startswith("LoRA")
    for i, (ck, _, col) in enumerate(COH):
        xi = gi * gap + (i - 0.5) * w
        if key not in ev[ck]:
            ax.text(xi, 0.03, "not run on\nthese patients", ha="center", va="bottom", fontsize=8, color=SEC)
            continue
        v = ev[ck][key]["ndcg@10"]
        ax.bar(xi, v, width=w - 0.03, color=col, zorder=3, edgecolor=TXT if lora else "none", linewidth=1.8 if lora else 0)
        ax.text(xi, v + 0.012, f"{v:.3f}", ha="center", va="bottom", fontsize=10, color=TXT,
                fontweight="bold" if lora else "normal", zorder=4)
ax.axhline(0.73, color=TXT, lw=1.2, ls="--", zorder=2)
ax.text(-0.5, 0.738, "TrialGPT paper (GPT-4), all patients: 0.73", ha="left", va="bottom", fontsize=9, color=TXT)
ax.set_xticks([i * gap for i in range(len(RUNS))])
ax.set_xticklabels([l for _, l in RUNS], fontsize=10, color=TXT)
for t in ax.get_xticklabels()[-1:]:
    t.set_fontweight("bold")
ax.set_ylim(0, 1.0); ax.set_xlim(-0.55, len(RUNS) * gap - 0.45)
ax.set_ylabel("NDCG@10 (challenge evaluator)", color=TXT)
ax.yaxis.grid(True, color=GRID, zorder=0); ax.set_axisbelow(True)
for s in ["top", "right"]: ax.spines[s].set_visible(False)
for s in ["left", "bottom"]: ax.spines[s].set_color("#bbbbbb")
ax.tick_params(colors=SEC)
ax.legend(handles=[Patch(color=c, label=l) for _, l, c in COH], loc="upper left", frameon=False, fontsize=9.5)
ax.set_title("LoRA fine-tuning: NDCG@10 on the 20% of patients the model never saw", loc="left", fontsize=13, color=TXT, pad=12)
s, t = ev["sigir"]["LoRA Qwen3-8B (one-digit score)"]["ndcg@10"], ev["trec_2021"]["LoRA Qwen3-8B (one-digit score)"]["ndcg@10"]
fig.text(0.01, 0.005,
         "All runs scored on the same held-out patients and the same candidate trials (patient-level 80/20 split, seed 42). TREC 2022 not used. "
         f"Random order: SIGIR {ev['sigir']['random']:.3f}.\n"
         "LoRA vs. untuned: +0.119 SIGIR [95% CI +0.04, +0.20], +0.051 TREC [+0.005, +0.10]. LoRA vs. 8B pipeline: +0.078 [-0.01, +0.16], +0.047 [-0.00, +0.10]; small test set.\n"
         "Scored like oneaim-challenge-2/evaluate.py (unlabeled trials left out). The paper line is an average over all three cohorts and all patients, for orientation only.",
         fontsize=7.5, color=SEC, va="bottom")
plt.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(sys.argv[2], facecolor="white")
