# To-do AI Model — Progress (v0.1)

Plan and status only. Objective, working style and session rules: root `CLAUDE.md`. Decisions: `decisions.md`, referred to here by ID only.

## Current Status

_(AI agent instruction: update Active Phase and Current Focus at the end of every work session.)_

**Active Phase:** Phase 2 — Viewer (complete)
**Current Focus:** all planned work done. Branches waiting for the Human to push and merge, in order: `exp/exp-002`, `exp/exp-003`, `viewer/advice` (each built on the one before). Open: licence (RP-01). The final course report is `COURSE_REPORT.md` (branch `docs/course-report`, after `viewer/advice`).

---

## Roadmap

_(AI agent instruction: update the checkboxes `[ ]` pending, `[~]` active, `[x]` done.)_

### Phase 0 — Repo setup

- [x] Git repo, `.gitignore`, first commit of the work as it was (`6bd8781`), pushed to GitHub (RP-01)
- [x] Root `CLAUDE.md`, `README.md`, `docs/decisions.md` (back-filled), `docs/progress.md`, report template (RP-02, RP-03)
- [x] EXP-001 spec, written after the fact
- [x] Restructure (`setup/SETUP_SPEC.md` v0.2): files into the layout, relative paths only, every check re-run (RP-02). Step 1 `b6233db`, step 2 `41e75cd`; AC-01 to AC-09 PASS

#### Phase 0 gate
> **AI agent:** this checklist is updated by the Human only.

- [x] Restructure merged (PR #1, `3dd9bc8`); every check passes in the new layout

### Phase 1 — Experiments

- [x] EXP-001 spike — what drives delay; predict delay vs the final deadline at creation; deadline suggestions (DA-01 to DA-05, ML-01 to ML-06, DL-01 to DL-03, DL-05, DL-06, VW-02)
- [x] EXP-002 spike — delay measured against the original due date. Result FAIL on pass bars (H-01, H-02, H-04 pass; H-03 AUC 0.895 vs 0.90, H-05 no ranking gain, H-06 81% of extended tasks caught). Target adopted anyway: only the retrained model's percentages match it (ML-07, ML-08)
- [x] EXP-003 spike — "will I finish by my date? if not, when". H-01, H-03, H-05, H-06 pass; H-02 (85.4% vs ≤ 85%) and H-04 (counting 2.3% behind an ML model, 0.014 days) fail narrowly. Two-date advice adopted (DL-04, DL-07); counting kept (DL-05)

### Phase 2 — Viewer

- [x] VIEW-001 — viewer shows the two-date advice (EXP-002 model, EXP-003 rules, pack format 2). AC-01 to AC-08 PASS; 620/620 parity with Python (`4a1c3aa`, `eb8d5aa`, `48329c5`)

---

## Open Questions

- Licence for the public repo (RP-01)

## Known Issues

- Commits in this public repo carry the Human's own git email (chosen by the Human, 2026-12-11)
- EXP-001's `07_export_model_pack.py` prints the absolute path of the pack it wrote (screen only, never saved to a file). Left as is: EXP-001 is frozen; later experiments print relative paths (setup report, carried forward)

## Recent Activity Log

_(AI agent instruction: add a 1–2 sentence entry at the end of every work session, newest first.)_

- [2026-12-12] Course report rewritten as `COURSE_REPORT.md` at the repo root (1–2 pages) from EXP-001 to EXP-003 and VIEW-001: delay against the original date, the two-date advice, where it can mislead, recommendations. `EXP-001_REPORT.md` left unchanged (EXP-001 is frozen); the README points to the new report.
- [2026-12-12] VIEW-001 built by a Sonnet coding session in 3 steps, each checked by the docs session (re-ran the export and tests, a planted-fault test, and AC-05/AC-06 in the browser). Docs-session choices: spec v0.2 after plan review (dates only for flagged tasks; name-based similar tasks dropped; old tasks re-scored; after a move, days left follow the moved date; test metrics in the pack); committed step 1 for the coding session when it hit its usage limit. VW-03 Decided, VW-02 revised (`decisions.md` v0.4).
- [2026-12-12] EXP-003 built by a Sonnet coding session in 3 steps, each checked and approved by the docs session under the Human's standing instruction. Docs-session choices: spec v0.2 before build (R-02 compares at stored precision; lead ≤ 0 is an error; the low-risk message carries no date; assumption IDs renamed); kept H-02 and H-04 FAIL as set in advance, with context added (rounding adds ~1.6 points; the model's gain is 0.014 days); decided DL-04 (two-date advice), DL-07 (no estimate outside 3–21 days), kept counting over the ML model (DL-05); DL-01 and DL-02 superseded; VW-03 set to Proposed for the viewer phase. `decisions.md` v0.3.
- [2026-12-12] EXP-002 built by a Sonnet coding session (high effort) in 3 steps; the docs session checked and approved each step under the Human's standing instruction ("don't wait for my approval; stop only for potential harm"). Docs-session choices: accepted the plan's 10 gap handlings (approved by the Human); kept H-03 FAIL (rule set before the run) and added a report-only bootstrap interval; added the observation that EXP-001's probabilities understate risk on the new target (0.365 vs 0.496); decided ML-07 (target = original due date) and ML-08 (EXP-002 model, its limits), `decisions.md` v0.2.
- [2026-12-12] Setup merged by the Human (PR #1). EXP-002 spec v0.1 written on `exp/exp-002`: target = completed after the original due date (48.4% of tasks); same split as EXP-001 so the two models are compared on the same test tasks; H-01 to H-06.
- [2026-12-12] Restructure built by a Sonnet coding session from `setup/SETUP_SPEC.md` v0.2 (spec changed in place after plan review: report pointer line, regenerated pack committed, the Human's first name replaced by "the Human" in the docs, all chosen by the Human). Two files the coding session could not edit were fixed by the docs session (`.claude/launch.json`, a `.gitignore` comment). The docs session re-ran the checks: outputs unchanged, `--verify` and 240/240 parity pass, the viewer opens with its self-test passing.
- [2026-12-11] Repo set up: git, first commit `6bd8781` pushed by the Human. On `build/setup` the docs session wrote root `CLAUDE.md`, `README.md`, `decisions.md` v0.1 (back-filled from the first session), this file, the report template, the EXP-001 spec (after the fact) and the setup spec with its empty report.
- [2026-11-14 to 2026-12-11] First session (before this repo): EXP-001 phases 1–6, the course report, and the browser viewer with a JavaScript model engine (240/240 parity with Python). Later discussions: delay vs the original due date (ML-07), target date and plan-for date (DL-04), repo layout (RP-02).
