# To-do AI Model — Progress (v0.1)

Plan and status only. Objective, working style and session rules: root `CLAUDE.md`. Decisions: `decisions.md`, referred to here by ID only.

## Current Status

_(AI agent instruction: update Active Phase and Current Focus at the end of every work session.)_

**Active Phase:** Phase 1 — Experiments
**Current Focus:** EXP-002 on branch `exp/exp-002`. The docs session has written `EXP-002_SPEC.md` v0.1, the folder `CLAUDE.md` and the empty report. Next: a coding session (Sonnet, high effort), started inside `sandbox/EXP-002-spike-original-due-date/`, submits the plan.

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
- [~] EXP-002 spike — delay measured against the original due date (ML-07). Spec v0.1, H-01 to H-06
- [ ] EXP-003 spike — "will I finish by my date? if not, when": target date and plan-for date (DL-04)

### Phase 2 — Viewer

- [ ] Viewer follows DL-04 and loads EXP-002 / EXP-003 model packs (VW-01, VW-03)

---

## Open Questions

- Licence for the public repo (RP-01)
- Whether EXP-002's target (ML-07) replaces ML-02 → decided from EXP-002's report

## Known Issues

- The viewer's advice pushes later dates even when the person's date is low-risk (VW-03) → Phase 2
- Commits in this public repo carry the Human's own git email (chosen by the Human, 2026-12-11)
- EXP-001's `07_export_model_pack.py` prints the absolute path of the pack it wrote (screen only, never saved to a file). Left as is: EXP-001 is frozen; later experiments print relative paths (setup report, carried forward)

## Recent Activity Log

_(AI agent instruction: add a 1–2 sentence entry at the end of every work session, newest first.)_

- [2026-12-12] Setup merged by the Human (PR #1). EXP-002 spec v0.1 written on `exp/exp-002`: target = completed after the original due date (48.4% of tasks); same split as EXP-001 so the two models are compared on the same test tasks; H-01 to H-06.
- [2026-12-12] Restructure built by a Sonnet coding session from `setup/SETUP_SPEC.md` v0.2 (spec changed in place after plan review: report pointer line, regenerated pack committed, the Human's first name replaced by "the Human" in the docs, all chosen by the Human). Two files the coding session could not edit were fixed by the docs session (`.claude/launch.json`, a `.gitignore` comment). The docs session re-ran the checks: outputs unchanged, `--verify` and 240/240 parity pass, the viewer opens with its self-test passing.
- [2026-12-11] Repo set up: git, first commit `6bd8781` pushed by the Human. On `build/setup` the docs session wrote root `CLAUDE.md`, `README.md`, `decisions.md` v0.1 (back-filled from the first session), this file, the report template, the EXP-001 spec (after the fact) and the setup spec with its empty report.
- [2026-11-14 to 2026-12-11] First session (before this repo): EXP-001 phases 1–6, the course report, and the browser viewer with a JavaScript model engine (240/240 parity with Python). Later discussions: delay vs the original due date (ML-07), target date and plan-for date (DL-04), repo layout (RP-02).
