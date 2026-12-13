"""Bar chart of the overnight NDCG@10 results (challenge evaluator), one group per run/system, vs. the paper values."""
import sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
TXT, SEC, GRID = "#191919", "#666666", "#e6e6e6"
COH = [("sigir_given", "SIGIR, paper's candidate lists", "#257de0"),
       ("sigir_e2e", "SIGIR, our own retrieval (full pipeline)", "#f47230"),
       ("t21", "TREC 2021, our own retrieval (full pipeline)", "#00b894"),
       ("t22", "TREC 2022 final test, own retrieval (run once)", "#f2a600")]
runs = [("Qwen3-8B, bf16, no quantization\n(our baseline)", {"sigir_given": 0.543, "sigir_e2e": 0.502, "t21": 0.779, "t22": 0.715}, {}),
        ("Qwen3-14B-FP8\n(fits 24 GB)", {"sigir_given": 0.580, "sigir_e2e": 0.539, "t21": 0.761}, {"t21": "first 30 patients*"}),
        ("Sasha's agent\nQwen2.5-14B-AWQ + prefilter", {"sigir_given": 0.548}, {})]
fig, ax = plt.subplots(figsize=(12, 6.6), dpi=200)
w, gap = 0.2, 1.2
ticks = []
for gi, (name, vals, notes) in enumerate(runs):
    present = [c for c in COH if c[0] in vals]
    x0 = gi * gap - (len(present) - 1) * w / 2
    for i, (key, label, col) in enumerate(present):
        xi, v = x0 + i * w, vals[key]
        ax.bar(xi, v, width=w - 0.025, color=col, zorder=3)
        ax.text(xi, v + 0.012, f"{v:.3f}", ha="center", va="bottom", fontsize=9.5, color=TXT, zorder=4)
        if key in notes:
            ax.text(xi, 0.03, notes[key], ha="center", va="bottom", fontsize=8, color=TXT, rotation=90, zorder=4)
    ticks.append((gi * gap, name))
right = (len(runs) - 1) * gap + 0.5
ax.axhline(0.73, color=TXT, lw=1.2, ls="--", zorder=2)
ax.axhline(0.48, color=SEC, lw=1.2, ls=":", zorder=2)
ax.text(right - 0.02, 0.738, "TrialGPT paper (GPT-4): 0.73", ha="right", va="bottom", fontsize=9, color=TXT)
ax.text(0.6, 0.488, "best method\nbefore TrialGPT: 0.48", ha="center", va="bottom", fontsize=9, color=SEC)
# highlight the LLM depth on every own-retrieval bar
for gi, (name, vals, notes) in enumerate(runs):
    present = [c for c in COH if c[0] in vals]
    x0 = gi * gap - (len(present) - 1) * w / 2
    for i, (key, label, col) in enumerate(present):
        if key != "sigir_given":
            ax.text(x0 + i * w, vals[key] - 0.015, "top\n50", ha="center", va="top", fontsize=8, color="white",
                    fontweight="bold", zorder=5)
ax.text(-0.5, 0.95, "Own-retrieval bars: search keeps the top 2000 trials per patient (as in the paper),\n"
        "but the LLM reads only the top 50  →  the paper's GPT-4 ranked the top 500 (10× more).",
        ha="left", va="top", fontsize=9.5, color=TXT, zorder=6,
        bbox=dict(boxstyle="round,pad=0.5", fc="#fff4d6", ec="#f2a600", lw=1.5))
ax.set_xticks([t for t, _ in ticks]); ax.set_xticklabels([n for _, n in ticks], fontsize=10, color=TXT)
ax.set_ylim(0, 1.0); ax.set_xlim(-0.55, right)
ax.set_ylabel("NDCG@10 (challenge evaluator)", color=TXT)
ax.yaxis.grid(True, color=GRID, zorder=0); ax.set_axisbelow(True)
for s in ["top", "right"]: ax.spines[s].set_visible(False)
for s in ["left", "bottom"]: ax.spines[s].set_color("#bbbbbb")
ax.tick_params(colors=SEC)
ax.legend(handles=[Patch(color=c, label=l) for _, l, c in COH], loc="upper right", bbox_to_anchor=(1.0, 1.0), frameon=False, fontsize=9.5, ncol=1)
ax.set_title("Patient-to-trial ranking, NDCG@10 per run vs. the TrialGPT paper", loc="left", fontsize=13, color=TXT, pad=12)
fig.text(0.01, 0.005,
         "Scored like oneaim-challenge-2/evaluate.py: unlabeled trials left out, ideal ranking from all labels of the patient, averaged over patients.\n"
         "Paper values come from the challenge description, which says they are not directly comparable (the paper ranked its own top 500 retrieved trials per patient).\n"
         "Our retrieval sends the top 50 trials per patient to the model. Missing bars = not run.   * 14B on TREC 2021: first 30 patients only (budget); the 8B on the same 30 scores 0.748.",
         fontsize=7.5, color=SEC, va="bottom")
plt.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(sys.argv[1], facecolor="white")
