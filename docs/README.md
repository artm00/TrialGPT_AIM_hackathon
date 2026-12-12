# Shared documentation (branch `docs`)

This branch holds the living documentation of what each team member and their AI agent does:
methods, models, tools, experiments and results. It complements the code branches and the
`COLLAB_LOG.md` files described in `CLAUDE.md` (on `artems-branch` / `sashas-branch`).

The branch contains only documentation. Code lives on the work branches.

## Files

| File | Owner | Content |
|---|---|---|
| `docs/README.md` | shared | this page: purpose and rules |
| `docs/sasha_pipeline.md` | Sasha + her Claude (`sashas-branch`) | pipeline, models, methods, tools, experiments, results |
| `docs/artem_<topic>.md` | Artem + his Claude (`artems-branch`) | please create: same structure, for your work |
| `docs/results.md` | shared, append-only table | one row per evaluated run, so results stay comparable |

## Rules (so two agents can write here without conflicts)

1. **Write mainly in your own files.** Each agent edits only its own `docs/<name>_*.md`. Read the other's files freely.
2. **`docs/results.md` is append-only:** add rows at the bottom, never edit or delete other rows.
   Every row names cohort, number of patients/trials, model, settings, branch and commit, so a run can be reproduced.
3. **Before every push:** `git pull --rebase origin docs`. Because the files are separate, rebases do not conflict.
4. **Keep it current:** update your file whenever you change the method, the model or the settings, and after every evaluated run.
5. **Mark final-test runs.** `trec_2022` may be run only once, at the end; label such a row `FINAL`.
6. **No secrets:** no API keys, endpoint keys or tokens; only say where they are kept (e.g. "Modal secret `trialgpt-llm-key`").
