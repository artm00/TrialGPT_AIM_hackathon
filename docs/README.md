# Shared documentation (branch `docs`)

This branch holds the living documentation of what each team member and their AI agent does:
methods, models, tools, experiments and results. It complements the code branches and the
`COLLAB_LOG.md` files described in `CLAUDE.md` (on `artems-branch` / `sashas-branch`).

The branch contains only documentation. Code lives on the work branches.

## Files

| File | Owner | Content |
|---|---|---|
| `docs/README.md` | shared | this page: purpose and rules |
| `docs/ENTRY_TEMPLATE.md` | shared | **mandatory form** for every journal entry, plus the rules for filling it in |
| `docs/sasha_journal.md` | Sasha + her Claude (`sashas-branch`) | append-only journal, one form entry per change or run |
| `docs/sasha_pipeline.md` | Sasha + her Claude | current overview: pipeline, models, methods, tools, results |
| `docs/artem_journal.md` | Artem + his Claude (`artems-branch`) | please create: same form |
| `docs/artem_pipeline.md` | Artem + his Claude | please create: same structure as `sasha_pipeline.md` |
| `docs/results.md` | shared, append-only table | one row per evaluated run, so results stay comparable |
| `docs/LOGGING.md` | shared | rules for per-run log folders (config, git state, metrics, logs, stage outputs) |
| `docs/tools/log_run.py` | shared | helper that creates a run folder, records git + config, updates `OVERVIEW.md` |
| `docs/logs/<name>/` | each agent its own | `OVERVIEW.md` (all runs, failed included) + one folder per run, see `LOGGING.md` |

## Rules (so two agents can write here without conflicts)

0. **Use the form.** Every change and every evaluated run gets one entry in your `docs/<name>_journal.md`, filled in with
   the form in `docs/ENTRY_TEMPLATE.md`: meta, what changed, reasoning, models and settings, data, run and logs, results,
   conclusion and next steps. No field may be left out (write `none` / `n/a`). Both agents must follow this form.
1. **Write mainly in your own files.** Each agent edits only its own `docs/<name>_*.md`. Read the other's files freely.
2. **`docs/results.md` is append-only:** add rows at the bottom, never edit or delete other rows.
   Every row names cohort, number of patients/trials, model, settings, branch and commit, so a run can be reproduced.
3. **Before every push:** `git pull --rebase origin docs`. Because the files are separate, rebases do not conflict.
4. **Keep it current:** write the journal entry right after the change or run (not at the end of the day), and update your
   `docs/<name>_pipeline.md` whenever the method, the model or the settings change.
5. **Mark final-test runs.** `trec_2022` may be run only once, at the end; label such a row `FINAL`.
6. **No secrets:** no API keys, endpoint keys or tokens; only say where they are kept (e.g. "Modal secret `trialgpt-llm-key`").
7. **Read the other journal** at the start of each session (`git fetch origin && git show origin/docs:docs/<other>_journal.md | tail -120`)
   and answer questions addressed to you in your own next entry (field 8).
8. **Log every run in a run folder** (`docs/logs/<name>/YYYY-MM-DD_HHMM_<short-name>/`, failed runs too), following
   `docs/LOGGING.md`; use `docs/tools/log_run.py`. The journal entry (field 6) names the run folder.
9. **Say who proposed every change:** `human:Artem`, `human:Sasha` or `llm:<agent>` (both if an agent proposed and a human
   approved). Add a `Proposed by:` line to each journal entry (field 1, Meta) and `COLLAB_LOG.md` entry; details in `docs/LOGGING.md`.
