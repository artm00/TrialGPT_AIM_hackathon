"""Bar chart of the overnight NDCG@10 results (challenge evaluator) vs. the paper values from the challenge README."""
import sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
C = {"8B": "#257de0", "14B": "#f47230", "Sasha": "#00b894"}
TXT, SEC, GRID = "#191919", "#666666", "#e6e6e6"
groups = [("SIGIR\npaper's candidate lists", [("8B", 0.543, ""), ("14B", 0.580, ""), ("Sasha", 0.548, "")]),
          ("SIGIR\nour own retrieval (full pipeline)", [("8B", 0.502, ""), ("14B", 0.539, "")]),
          ("TREC 2021\nour own retrieval (full pipeline)", [("8B", 0.779, "all 75 patients"), ("14B", 0.761, "first 30 patients*")]),
          ("TREC 2022 (final test, run once)\nour own retrieval (full pipeline)", [("8B", 0.715, "")])]
fig, ax = plt.subplots(figsize=(12, 6.6), dpi=200)
w, x, ticks = 0.26, 0, []
for gname, bars in groups:
    start = x - (len(bars) - 1) * w / 2
    for i, (k, v, note) in enumerate(bars):
        xi = start + i * w
        ax.bar(xi, v, width=w - 0.03, color=C[k], zorder=3)
        ax.text(xi, v + 0.012, f"{v:.3f}", ha="center", va="bottom", fontsize=10, color=TXT, zorder=4)
        if note:
            ax.text(xi, 0.03, note, ha="center", va="bottom", fontsize=8, color="white", rotation=90, zorder=4)
    ticks.append((x, gname))
    x += 1.25
ax.axhline(0.73, color=TXT, lw=1.2, ls="--", zorder=2)
ax.text(3.16, 0.738, "TrialGPT paper\n(GPT-4): 0.73", ha="center", va="bottom", fontsize=9, color=TXT)
ax.axhline(0.48, color=SEC, lw=1.2, ls=":", zorder=2)
ax.text(1.85, 0.488, "best method\nbefore TrialGPT: 0.48", ha="center", va="bottom", fontsize=9, color=SEC)
ax.set_xticks([t for t, _ in ticks]); ax.set_xticklabels([g for _, g in ticks], fontsize=9.5, color=TXT)
ax.set_ylim(0, 1.0); ax.set_xlim(-0.6, x - 0.65)
ax.set_ylabel("NDCG@10 (challenge evaluator)", color=TXT)
ax.yaxis.grid(True, color=GRID, zorder=0); ax.set_axisbelow(True)
for s in ["top", "right"]: ax.spines[s].set_visible(False)
for s in ["left", "bottom"]: ax.spines[s].set_color("#bbbbbb")
ax.tick_params(colors=SEC)
ax.legend(handles=[Patch(color=C["8B"], label="Qwen3-8B, bf16, no quantization (baseline)"),
                   Patch(color=C["14B"], label="Qwen3-14B-FP8 (fits 24 GB)"),
                   Patch(color=C["Sasha"], label="Sasha's agent: Qwen2.5-14B-AWQ + prefilter")],
          loc="upper left", frameon=False, fontsize=9.5)
ax.set_title("Patient-to-trial ranking, NDCG@10: overnight runs vs. the TrialGPT paper", loc="left", fontsize=13, color=TXT, pad=12)
fig.text(0.01, 0.005,
         "Scored like oneaim-challenge-2/evaluate.py: unlabeled trials left out, ideal ranking from all labels of the patient, averaged over patients.\n"
         "Paper values come from the challenge description, which says they are not directly comparable (the paper ranked its own top 500 retrieved trials per patient).\n"
         "Our retrieval sends the top 50 trials per patient to the model.   * TREC 2021, 14B: first 30 patients only (budget); the 8B on the same 30 patients scores 0.748.",
         fontsize=7.5, color=SEC, va="bottom")
plt.tight_layout(rect=(0, 0.08, 1, 1))
fig.savefig(sys.argv[1], facecolor="white")
