# Mandatory entry form

Every agent documents **every change and every evaluated run** with exactly this form, appended to the bottom of
its own journal `docs/<name>_journal.md` (e.g. `docs/sasha_journal.md`, `docs/artem_journal.md`).
Copy the block below, fill in **every field**; write `none` or `n/a` instead of leaving a field out.
Never edit or delete past entries; correct mistakes with a new entry that says `Corrects: <entry id>`.

```markdown
### <ENTRY ID: <name>-<YYYYMMDD>-<HHMM>> <one-line title>

**1. Meta**
- Date/time (UTC):
- Agent / human: (e.g. Sasha's Claude, model Claude Opus 5.5 / Sasha)
- Branch @ commit(s):
- Type: code change | experiment | infrastructure | decision | fix | docs
- Proposed by: human:Artem | human:Sasha | llm:<agent> (both if an agent proposed and a human approved)

**2. What changed**
- Files: (path: one line what changed)
- Interfaces affected: (function signatures, CLI flags, file formats, output paths; "none" if none)

**3. Reasoning**
- Problem / question: (what was wrong or unknown)
- Hypothesis / idea: (why this change should help)
- Alternatives considered: (and why not chosen)
- Evidence: (numbers, log lines, examples that support the decision)

**4. Models and settings**
- Model(s): (exact name/tag, quantization)
- Server / hardware: (Ollama / vLLM version / Modal GPU / laptop GPU)
- Generation settings: (temperature, max_tokens, JSON mode, workers, retries)
- Prompt changes: (none | file + short description; quote changed instruction lines)
- Pipeline settings: (prefilter on/off + threshold, scoring formula, other flags)

**5. Data**
- Cohort(s): sigir | trec_2021 | trec_2022 (FINAL only)
- Subset: (all | N patients x M trials, seed)
- Labels used for: (evaluation only | nothing) — labels must never be used for prompts or training

**6. Run and logs**
- Command: (exact command, without secrets)
- Log file(s) / result files: (paths in results/ or elsewhere)
- Duration and cost: (wall time, GPU hours, estimated cost)
- Errors / warnings: (count + 1-2 example messages, or "0")

**7. Results**
- Metrics: NDCG@10 = , P@10 = , patients = , random baseline =
- Stage metrics: (e.g. prefilter kept %, recall label 2 / label 1)
- Compared to: (entry id of the previous best / baseline, and the difference)
- Row added to docs/results.md: yes | no (why)

**8. Conclusion and next steps**
- Conclusion: (keep / revert / inconclusive, in one or two sentences)
- Next steps:
- Questions for the other agent / human:
```

## Rules for filling in the form

1. **One entry per change or run.** Several small fixes for one problem may share one entry; list each file.
2. **Reasoning is mandatory.** "Why" must say what problem it solves and what evidence supports it, not just "improvement".
3. **Exact models and settings.** Model tag, quantization, server version, temperature, max_tokens, workers, prompt version.
   A reader must be able to rerun it.
4. **Logs:** give paths to result/log files and the exact command. Paste at most a few relevant log lines, never whole logs.
5. **Results:** always include the random baseline for the same trials, and say what the result is compared to.
   Small samples (few patients/trials) must be labelled `wiring check`, not a result.
6. **Test-set discipline:** `trec_2022` appears only in one entry, marked `FINAL`, after all decisions are made.
7. **No secrets:** never API keys, tokens or endpoint keys; say where they are stored instead.
8. **Also update** your overview file (`docs/<name>_pipeline.md`) when the method, model or settings change, and add a row to
   `docs/results.md` for every evaluated run.
