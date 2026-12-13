"""Probability prefilter (PROJECT_GUIDE ideas 1 + 3): expected label from next-token probabilities.

The model answers with ONE digit (0 = irrelevant, 1 = relevant but the patient would not be eligible,
2 = eligible), and we read the probabilities of "0", "1", "2" instead of the generated text:
    score = P(1) + 2 * P(2)        (0 .. 2, smooth, matches NDCG's graded gains)
One token per pair, so it is far cheaper than a JSON answer and gives a fine-grained score
(the JSON prefilter answers almost only 0 / 50 / 100).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from trialgpt_common.llm import chat_label_probs

from prefilter import _trial_summary

SYSTEM_PROMPT = (
	"You are a helpful assistant for clinical trial recruitment. You will be given a patient note and a "
	"clinical trial. Classify the patient-trial pair with exactly one digit:\n"
	"0 = not relevant: the trial is about a different condition, disease stage or population than this patient.\n"
	"1 = relevant but not eligible: the trial targets the patient's condition, but an inclusion criterion is "
	"not met or an exclusion criterion applies.\n"
	"2 = eligible: the trial targets the patient's condition and the patient meets the criteria.\n"
	"If the note does not mention a medically important fact, assume it is not true for the patient.\n"
	"Answer with the single digit only."
)


def trialgpt_prefilter_lp(trial: dict, patient: str, model: str) -> dict:
	user_prompt = f"Here is the patient note:\n{patient}\n\n"
	user_prompt += f"Here is the clinical trial:\n{_trial_summary(trial, max_chars=2500)}\n"
	exclusion = " ".join(trial.get("exclusion_criteria", "").split())
	user_prompt += f"Exclusion criteria (start): {exclusion[:2000]}\n\n"
	user_prompt += "Answer (0, 1 or 2):"
	p = chat_label_probs(model, SYSTEM_PROMPT, user_prompt)
	return {"p0": p["0"], "p1": p["1"], "p2": p["2"], "score": p["1"] + 2 * p["2"]}
