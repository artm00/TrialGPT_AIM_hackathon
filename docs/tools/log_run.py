#!/usr/bin/env python3
"""Create and finish run-log folders under docs/logs/<agent>/ (see docs/LOGGING.md).

Standard library only. Run from the code worktree so its git state is recorded.

  log_run.py start  --agent artem --name baseline-8b --cohort sigir --proposed-by "human:Artem" [--patients all] [--config cfg.json] [--hypothesis TEXT]
  log_run.py finish --run DIR [--metrics m.json] [--outputs PATH ...] [--status ok|failed] [--time T] [--cost C] [--conclusion TEXT]
"""
import argparse
import datetime as dt
import gzip
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parent.parent          # .../docs
LOGS = DOCS / "logs"
SECRET_KEY = re.compile(r"(api[_-]?key|token|secret|password|authorization)", re.I)
HEADER = ("| Run | Status | Proposed by | Cohort | Patients | Model | NDCG@10 | P@10 | Time | Cost | Commit | Hypothesis -> conclusion |\n"
          "|---|---|---|---|---|---|---:|---:|---|---|---|---|\n")
PROPOSER = re.compile(r"^(human:(Artem|Sasha)|llm:[A-Za-z0-9 ._'-]+)(\s*\+\s*(human:(Artem|Sasha)|llm:[A-Za-z0-9 ._'-]+))*$")


def git(repo, *args):
    try:
        return subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True, check=True).stdout.strip()
    except Exception:
        return None


def git_info(repo):
    repo = Path(repo).resolve()
    status = git(repo, "status", "--porcelain", "--untracked-files=no")
    return {
        "repo": git(repo, "remote", "get-url", "origin"),
        "worktree": str(repo),
        "branch": git(repo, "rev-parse", "--abbrev-ref", "HEAD"),
        "commit": git(repo, "rev-parse", "HEAD"),
        "dirty": bool(status) if status is not None else None,
        "dirty_files": status.splitlines()[:50] if status else [],
    }


def scrub(obj):
    """Drop values whose key looks like a secret."""
    if isinstance(obj, dict):
        return {k: ("<removed>" if SECRET_KEY.search(k) else scrub(v)) for k, v in obj.items()}
    if isinstance(obj, list):
        return [scrub(v) for v in obj]
    return obj


def cell(text, n=80):
    text = " ".join(str(text or "").split()).replace("|", "/")
    return text if len(text) <= n else text[: n - 1] + "…"


def overview_row(run_dir, cfg, metrics=None, status="running", time="", cost="", conclusion=""):
    m = (metrics or {}).get("overall", metrics or {})
    fmt = lambda v: f"{v:.3f}" if isinstance(v, (int, float)) else ""
    g = cfg.get("git", {})
    commit = (g.get("commit") or "")[:7] + ("+dirty" if g.get("dirty") else "")
    hyp = cell(cfg.get("hypothesis"), 60) + (f" -> {cell(conclusion, 40)}" if conclusion else "")
    return (f"| [{run_dir.name}]({run_dir.name}/run.md) | {status} | {cell(cfg.get('proposed_by'),45)} | {cfg.get('cohort','')} | {cell(cfg.get('patients'),20)} | "
            f"{cell(cfg.get('model',''),40)} | {fmt(m.get('ndcg@10', m.get('NDCG@10')))} | {fmt(m.get('p@10', m.get('P@10')))} | "
            f"{cell(time,15)} | {cell(cost,25)} | {commit} | {hyp} |\n")


def write_row(agent_dir, run_dir, row):
    ov = agent_dir / "OVERVIEW.md"
    if not ov.exists():
        ov.write_text(f"# Runs: {agent_dir.name}\n\nOne row per run, newest at the bottom. Failed runs included. "
                      f"Rules: `docs/LOGGING.md`.\n\n" + HEADER)
    lines = ov.read_text().splitlines(keepends=True)
    key = f"[{run_dir.name}]"
    for i, line in enumerate(lines):
        if line.startswith("| " + key):
            lines[i] = row
            break
    else:
        lines.append(row)
    ov.write_text("".join(lines))


RUN_MD = """# {name}

- Run folder: `{rel}`
- Agent: {agent} | Started (UTC): {started} | Status: running
- Proposed by: {proposed_by}
- Journal entry: <ENTRY ID in docs/{agent}_journal.md>
- Code: {branch} @ {commit}{dirty}
- Cohort / patients: {cohort} / {patients}

## Hypothesis (written before the run)
{hypothesis}

## Changes to the pipeline and why
<what changed since the previous run, and the reason; for EACH change say who proposed it: human:Artem | human:Sasha | llm:<agent>>

## Result
<filled after the run: key metrics, compared to which run>

## Conclusion
<keep / revert / inconclusive, and the next step>
"""


def cmd_start(a):
    now = dt.datetime.now(dt.timezone.utc)
    if not PROPOSER.match(a.proposed_by.strip()):
        sys.exit("--proposed-by must be human:Artem, human:Sasha or llm:<agent> (e.g. llm:Artem's Claude); join several with +")
    name = re.sub(r"[^a-z0-9-]+", "-", a.name.lower()).strip("-")
    agent_dir = LOGS / a.agent
    run_dir = agent_dir / f"{now:%Y-%m-%d_%H%M}_{name}"
    if run_dir.exists():
        sys.exit(f"exists: {run_dir}")
    (run_dir / "outputs").mkdir(parents=True)
    cfg = json.load(open(a.config)) if a.config else {}
    cfg = scrub(cfg)
    cfg.update({
        "run": run_dir.name, "agent": a.agent, "started_utc": now.isoformat(timespec="seconds"),
        "cohort": a.cohort, "patients": a.patients, "final": a.cohort == "trec_2022",
        "hypothesis": a.hypothesis or "", "proposed_by": a.proposed_by.strip(),
        "inputs": cfg.get("inputs") or {
            "queries": f"dataset/{a.cohort}/queries.jsonl",
            "candidates": f"dataset/{a.cohort}/retrieved_trials.json",
            "qrels": f"dataset/{a.cohort}/qrels/test.tsv",
        },
        "git": git_info(a.repo),
    })
    for k in ("model", "quantization", "server", "gpu", "temperature", "max_tokens", "seed", "prompt_version"):
        cfg.setdefault(k, None)
    (run_dir / "config.json").write_text(json.dumps(cfg, indent=2) + "\n")
    g = cfg["git"]
    (run_dir / "run.md").write_text(RUN_MD.format(
        name=name, rel=run_dir.relative_to(DOCS.parent), agent=a.agent, started=cfg["started_utc"],
        branch=g["branch"], commit=(g["commit"] or "?")[:7], dirty=" (dirty!)" if g["dirty"] else "",
        cohort=a.cohort, patients=a.patients, proposed_by=a.proposed_by.strip(), hypothesis=a.hypothesis or "<write it now, before the run>"))
    write_row(agent_dir, run_dir, overview_row(run_dir, cfg))
    if g["dirty"]:
        print("warning: code repo has uncommitted changes; run marked dirty", file=sys.stderr)
    if cfg["final"]:
        print("warning: trec_2022 is the FINAL test set; run it only once", file=sys.stderr)
    print(run_dir)


def gzip_into(src, dst_dir):
    src = Path(src)
    if src.suffix == ".gz":
        shutil.copy2(src, dst_dir / src.name)
        return
    with open(src, "rb") as fi, gzip.open(dst_dir / (src.name + ".gz"), "wb") as fo:
        shutil.copyfileobj(fi, fo)


def cmd_finish(a):
    run_dir = Path(a.run).resolve()
    cfg = json.loads((run_dir / "config.json").read_text())
    metrics = None
    if a.metrics:
        metrics = json.load(open(a.metrics))
        (run_dir / "metrics.json").write_text(json.dumps(metrics, indent=2) + "\n")
    out = run_dir / "outputs"
    out.mkdir(exist_ok=True)
    for p in a.outputs or []:
        p = Path(p)
        files = [f for f in p.rglob("*") if f.is_file()] if p.is_dir() else [p]
        for f in files:
            if f.suffix in (".json", ".jsonl", ".gz", ".tsv", ".csv", ".txt"):
                gzip_into(f, out)
    cfg.update({"finished_utc": dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"),
                "status": a.status, "time": a.time, "cost": a.cost})
    (run_dir / "config.json").write_text(json.dumps(cfg, indent=2) + "\n")
    md = run_dir / "run.md"
    text = md.read_text().replace("Status: running", f"Status: {a.status}")
    if a.conclusion:
        text = text.replace("<keep / revert / inconclusive, and the next step>", a.conclusion)
    md.write_text(text)
    write_row(run_dir.parent, run_dir, overview_row(run_dir, cfg, metrics, a.status, a.time, a.cost, a.conclusion))
    size = sum(f.stat().st_size for f in run_dir.rglob("*") if f.is_file()) / 1e6
    if size > 50:
        print(f"warning: run folder is {size:.0f} MB (> 50 MB); move outputs out of git, see LOGGING.md", file=sys.stderr)
    print(run_dir)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("start")
    s.add_argument("--agent", required=True, help="artem | sasha")
    s.add_argument("--name", required=True, help="short kebab-case name")
    s.add_argument("--cohort", required=True, choices=["sigir", "trec_2021", "trec_2022"])
    s.add_argument("--patients", default="all", help='e.g. "all" or "6 x 20 trials, seed 0"')
    s.add_argument("--config", help="JSON with model/generation/pipeline settings")
    s.add_argument("--proposed-by", required=True,
                   help='who proposed this run/change: human:Artem | human:Sasha | llm:<agent>, join with + (e.g. "llm:Artem\'s Claude + human:Artem")')
    s.add_argument("--hypothesis", default="")
    s.add_argument("--repo", default=os.getcwd(), help="code worktree (default: current dir)")
    f = sub.add_parser("finish")
    f.add_argument("--run", required=True)
    f.add_argument("--metrics")
    f.add_argument("--outputs", nargs="*")
    f.add_argument("--status", default="ok", choices=["ok", "failed"])
    f.add_argument("--time", default="")
    f.add_argument("--cost", default="")
    f.add_argument("--conclusion", default="")
    a = p.parse_args()
    cmd_start(a) if a.cmd == "start" else cmd_finish(a)


if __name__ == "__main__":
    main()
