"""Stage 1: cheap relevance pre-filter, one short LLM call per patient-trial pair.

Separates irrelevant trials (label 0: wrong condition / population) from potentially
relevant ones (labels 1 and 2) before the expensive criterion-by-criterion matching.
Eligibility details are deliberately NOT judged here: that is stage 2's job.
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from trialgpt_common.llm import chat_json

SYSTEM_PROMPT = (
	"You are a helpful assistant for clinical trial recruitment. You will be given a patient note "
	"and a short description of a clinical trial. Judge only whether the trial targets this patient's "
	"medical situation: the condition or disease (including its type and stage), the patient population "
	"(e.g. adult/child, sex), and the clinical setting the trial is about. "
	"Do NOT check detailed eligibility criteria such as lab values, prior treatments or exclusions; "
	"a trial is still relevant even if the patient might later be excluded.\n"
	"Output the relevance R from 0 to 100: 0 = the trial is about a different condition or population, "
	"50 = related but uncertain (e.g. the condition is plausible but not stated), "
	"100 = the trial targets exactly the patient's condition and population.\n"
	'Output only a JSON dict formatted as {"explanation": "<one short sentence>", "relevance": <int 0-100>}.'
)


def _trial_summary(trial: dict, max_chars: int = 1500) -> str:
	text = f"Title: {trial.get('brief_title', '')}\n"
	text += f"Target conditions: {', '.join(trial.get('diseases_list', []))}\n"
	text += f"Interventions: {', '.join(trial.get('drugs_list', []))}\n"
	text += f"Summary: {trial.get('brief_summary', '')[:max_chars]}\n"
	inclusion = " ".join(trial.get("inclusion_criteria", "").split())
	text += f"Inclusion criteria (start): {inclusion[:max_chars]}\n"
	return text


def trialgpt_prefilter(trial: dict, patient: str, model: str) -> dict:
	user_prompt = f"Here is the patient note:\n{patient}\n\n"
	user_prompt += f"Here is the clinical trial:\n{_trial_summary(trial)}\n"
	user_prompt += "Plain JSON output:"

	result = chat_json(model, SYSTEM_PROMPT, user_prompt, max_tokens=256)
	try:
		relevance = float(result.get("relevance"))
	except (TypeError, ValueError, AttributeError):
		raise ValueError(f"no numeric relevance in {result!r}")
	return {"relevance": max(0.0, min(100.0, relevance)), "explanation": str(result.get("explanation", ""))}
