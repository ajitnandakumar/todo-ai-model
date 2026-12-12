# EXP-002 — Delay against the original due date

- Source of truth: `EXP-002_SPEC.md` (version in its header). Build only the iteration named in its Status field. Items marked "superseded" no longer apply; every other item must pass or be reported.
- Plan first. Submit the plan, with the confirmations the spec asks for, before writing code. On approval, save it as `EXP-002_PLAN.md` with `Status: active` and the line "The spec governs on any conflict. In case of conflict stop and raise it with the human." at the top.
- A case the spec doesn't cover is a spec gap: report it; don't invent behaviour.
- No features beyond the spec's scope; list ideas separately as suggestions.
- If a file or information is missing, ask. Do not assume.
- One build step at a time; stop after each with PASS / FAIL / INCONCLUSIVE and the evidence. Commit only after the Human approves.
- Fill `EXP-002_REPORT.md` at the end of every step, in that step's commit. Keep its structure and the notes in italics.
- EXP-001 (`../EXP-001-spike-delay-final-deadline/`) is read only. Copy code from it; never edit it.
- Never use completion or shift columns as model inputs (spec §2).
- No absolute path or personal data in any file or printed output.
- Commands must work in PowerShell, run from the repo root. Never push.
