# SETUP — Repo restructure — Spec

| Field | Value |
|---|---|
| Version | v0.2 |
| Date | 2026-12-12 |
| Status | **Ready to build** |
| Owner | The Human (decides) |
| Branch | `build/setup` |
| Tests decisions | RP-02 (`docs/decisions.md`; the coding session does not read it) |
| Coding session | Sonnet, medium effort, started at the repo root |

---

## 1. Objective

Move the existing files into the repo layout with **no change in behaviour**: every script, output, model and viewer check gives the same result as before, and every path in code and docs is relative.

---

## 2. Context

- Today everything sits in the repo root: the dataset, `analysis/` (scripts 01–07, their CSV outputs, `figures/`, `models/`), `Task_Delay_Report.md`, `todo_app/` (the browser model viewer) and `.claude/launch.json` (starts a local web server for the viewer).
- The docs session has already added: `CLAUDE.md`, `README.md`, `docs/`, `setup/` (this spec and its report) and `sandbox/EXP-001-spike-delay-final-deadline/` (its `EXP-001_SPEC.md` and `CLAUDE.md`). Do not edit these, except where this spec says so.
- The experiment in `analysis/` is frozen. Only the path fixes below are allowed in its code.

---

## 3. Scope

### 3.1 Moves

Use `git mv` for every move, so the files' history follows them.

| From | To |
|---|---|
| `To-Do List DataSet - Sheet1.csv` | `data/raw/To-Do List DataSet - Sheet1.csv` |
| `analysis/` (whole folder) | `sandbox/EXP-001-spike-delay-final-deadline/analysis/` |
| `Task_Delay_Report.md` | `sandbox/EXP-001-spike-delay-final-deadline/EXP-001_REPORT.md` |
| `todo_app/` (whole folder) | `viewer/` |

### 3.2 Path and text fixes

| ID | File | Change |
|---|---|---|
| P-01 | `analysis/01_data_audit.py` | Read the dataset from `data/raw/`, found relative to the script's own location (no absolute path, no dependence on the folder the command is run from) |
| P-02 | `analysis/07_export_model_pack.py` | Write the model pack to `viewer/`, found the same way |
| P-03 | Docstrings of scripts 01–07, `viewer/README.md`, `viewer/model-engine.js` (header comment), `viewer/tests/run-tests.js` (usage comment), the generated-by line written by `07_export_model_pack.py` | Paths and "run from" lines updated to the new layout; commands run from the repo root |
| P-04 | `.claude/launch.json` | The web server serves `viewer` instead of `todo_app` |
| P-05 | `EXP-001_REPORT.md` | Image links still resolve from the report's new location. Add one sentence to the end of the "How to reproduce" line: "Commands, run from the repo root: see `README.md` in this folder." Change nothing else in the report (decided by the Human) |
| P-06 | New `requirements.txt` at the root | The Python packages the scripts import (pandas, numpy, scipy, matplotlib, scikit-learn, joblib) at the exact versions installed, as `name==version` |
| P-07 | New `sandbox/EXP-001-spike-delay-final-deadline/README.md` | The scripts in run order, with the PowerShell command for each, run from the repo root |

### 3.3 Out of scope (do NOT do)

- Any change to model logic, features, thresholds, outputs or the viewer's behaviour.
- Renaming files inside `analysis/` or splitting scripts from outputs (EXP-001 keeps its layout: its spec §5).
- A licence, CI, or packaging.
- Anything not in §3.1 and §3.2. **If something seems missing, ask; do not add.**

---

## 4. Acceptance criteria

All are **tested** unless marked. Commands run from the repo root in PowerShell.

| ID | Title | Pass when |
|---|---|---|
| AC-01 | Layout | The tree matches §3.1; `analysis/`, `todo_app/`, `Task_Delay_Report.md` and the root CSV no longer exist. Before the commit: `git diff --cached -M --name-status` shows every move as a rename (`R`). After the commit: `git log --follow` on a moved script shows the initial commit |
| AC-02 | Scripts rerun, outputs unchanged | Scripts 01 to 06 run in order, plus `06_score_task.py --table`, each with exit code 0. Afterwards `git status` shows no change to any `.csv` file in EXP-001. A changed `.png` or `.joblib` file is reported with the reason found, and restored with `git restore`; it is never committed |
| AC-03 | Scoring check | `06_score_task.py --verify` reports a maximum difference ≤ 0.0005 over 200 tasks and 20/20 segments matching |
| AC-04 | Export | `07_export_model_pack.py` writes `viewer/model-pack.json` and `viewer/model-pack.js`; compared with the committed files, only the `version` value and the generated-by comment line differ. The regenerated files are committed (decided by the Human) |
| AC-05 | Viewer engine tests | `node viewer/tests/run-tests.js` prints 240/240 cases matching and `ALL TESTS PASSED` |
| AC-06 | Viewer opens (checked by the docs session) | Started from `.claude/launch.json`, the viewer page loads, its self-test badge shows 240/240, and the browser console has no error |
| AC-07 | Relative paths only, no personal data | A search of every tracked file finds no drive letter path (`C:\`, `/c/`), no `Users\` or `OneDrive` path, and no personal name or email address. The patterns written in this criterion, the plan and the report are not a hit |
| AC-08 | Links resolve | Every relative link and image in every tracked `.md` file points to a file that exists (list the links checked in the report) |
| AC-09 | Requirements | `requirements.txt` exists as in P-06, and `pip install -r requirements.txt` reports every requirement already satisfied |

---

## 5. Build steps

Proposed order. The plan may change it, with a reason.

0. **Plan:** submit a plan before any change: the exact edits for P-01 to P-07, how AC-07 and AC-08 are checked, and any gap found in this spec. Stop for approval. On approval, save it as `setup/SETUP_PLAN.md` with `Status: active` and the line "The spec governs on any conflict. In case of conflict stop and raise it with the human." at the top.
1. **Moves and fixes:** §3.1 and §3.2; AC-01, AC-07, AC-09. Stop with evidence.
2. **Checks:** AC-02 to AC-05, AC-08. Stop with evidence. The docs session then runs AC-06.

Fill `setup/SETUP_REPORT.md` at the end of every step. Commit only after the Human approves.

---

## 6. Assumptions

| # | Item |
|---|---|
| A-01 | Re-running the scripts is deterministic (fixed random seeds), so the CSV outputs come out byte-identical. If not, stop and report. |
| A-02 | Python with the six packages and Node.js are installed on the Human's machine (they ran before). |

---

## Change history

| Version | Date | Change |
|---|---|---|
| v0.2 | 2026-12-12 | Changed in place before any build, after plan review: P-05 adds one sentence to the report (the Human's choice); AC-01 checks renames before the commit and history after; AC-04 commits the regenerated pack (the Human's choice); AC-07 excludes the plan and report. The Human's first name replaced by "the Human" in the docs (the Human's choice) |
| v0.1 | 2026-12-11 | Initial spec |
