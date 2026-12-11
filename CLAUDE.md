# To-do AI Model

**Objective:** find what is associated with task delays, predict whether a task will be late, and estimate a realistic finish date, from a to-do list dataset (course assignment). Results are shown in a browser **model viewer**.

**Not here:** the real to-do app. It is built in another repo. This repo is the model lab and its viewer.

**Current stage:** experiments EXP-001 to EXP-003 done. Next: the viewer (Phase 2).

## Working style

- Answers categorical, short, to the point, in plain language.
- "Discuss. Do not generate" (or "only discuss") = no files changed.
- Changes surgical; don't touch what wasn't asked.
- Ask when information is missing. Don't assume.
- The Human decides. Explain impact and exact location; the Human does not debug code.
- Practical, not academic: method detail only where it supports a point.
- Environment: Windows, PowerShell. Every command given must be valid in PowerShell, with the folder to run it from.

## Repo layout

- `data/raw/` — the original dataset. Never edited.
- `docs/` — `progress.md` (plan and status), `decisions.md` (decision record), `reference/` (report template).
- `sandbox/EXP-nnn-spike-<name>/` — one folder per experiment: `EXP-nnn_SPEC.md`, `EXP-nnn_PLAN.md`, own `CLAUDE.md`, code, outputs, `EXP-nnn_REPORT.md`. A finished experiment is frozen; new work is a new experiment.
- `viewer/` — the browser model viewer. Loads a model pack; `tools/` holds the pack export script, `specs/` its specs, plans and reports (`VIEW-nnn_…`).
- `setup/` — repo setup specs and reports (work that is not an experiment).
- Paths in code and docs are **relative only**. No machine-specific path, no personal data.

## Which session you are

- **Started at the repo root, no spec named (docs session):** maintains `docs/`, writes specs and their empty reports, checks each coding step's evidence by re-running its checks. Writes no code. Starts from `docs/progress.md`.
- **Coding session (started by the docs session or the Human, with a spec named in the request):** works only from that spec, its plan and the folder's `CLAUDE.md`. Doesn't read or edit `docs/`. For an experiment it starts inside `sandbox/EXP-nnn-…/`; for setup work it starts at the root and works from `setup/…_SPEC.md`; for viewer work it starts at the root and works in `viewer/` from `viewer/specs/VIEW-nnn_SPEC.md`.
- **Approvals:** the Human has delegated step approvals to the docs session (standing instruction, 2026-12-12). Pushing, merging and anything that could cause harm stay with the Human.

## How a piece of work runs

1. The docs session writes the spec (what to build, checks, proposed steps) and the empty report.
2. The coding session submits a plan; the Human approves. The plan is saved beside the spec (`…_PLAN.md`).
3. The coding session builds one step at a time and stops after each with evidence. It fills the report in the same step.
4. The docs session re-runs the step's checks itself; the Human approves; then the step is committed.
5. A spec gap is reported, not filled by invention. Ideas beyond scope are listed as suggestions.

## Git

- One session at a time. Run `git status` before starting; the working tree must be clean.
- Commit at the end of each step, before switching sessions.
- One branch per work item, all lowercase: `build/setup`, `exp/exp-nnn`, `docs/<topic>`, `viewer/<topic>`. The docs session writes the spec on the branch first; the coding session builds on the same branch.
- The Human pushes, opens the PR and merges. Sessions never push.
