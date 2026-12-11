# SETUP_REPORT — Repo restructure

| Field | Value |
|---|---|
| Spec | `SETUP_SPEC.md` v0.2 |
| Branch | `build/setup` |
| Dates | 2026-12-12 – {end} |
| Status | step 1 done; step 2 next |

_(The coding session writes and updates this report at the end of every step, in that step's commit. The Human and the docs session review it before each commit.)_

---

## Build steps

_(The step list as approved in the plan, kept current. Status: `done`, `next`, `pending`.)_

| Step | Content (as approved in the plan) | Criteria | Status | Commit |
|---|---|---|---|---|
| 1 | `git mv` of the four items (§3.1); fixes P-01 to P-07 | AC-01, AC-07, AC-09 | done (approved by the Human). P-04 applied by the docs session (see Notes) | this commit |
| 2 | Rerun scripts 01-06 and `--table`; restore changed `.png`/`.joblib`; then `--verify`, script 07, viewer tests, link check | AC-02 to AC-05, AC-08 | pending | — |

---

## Acceptance criteria

_(Results: `PASS`, `FAIL`, `awaiting docs session`, `not run`.)_

| ID | Title | Result | Deviation | Evidence |
|---|---|---|---|---|
| AC-01 | Layout | PASS before commit; `git log --follow` after commit: not run | — | `git diff --cached -M --name-status`: every moved file is an `R` line (48 at R100, the 10 edited files R072-R099); no file shows as delete plus add. The four old items no longer exist. |
| AC-02 | Scripts rerun, outputs unchanged | not run | — | — |
| AC-03 | Scoring check | not run | — | — |
| AC-04 | Export | not run | — | — |
| AC-05 | Viewer engine tests | not run | — | — |
| AC-06 | Viewer opens (checked by the docs session) | not run | — | P-04 is applied (`.claude/launch.json` serves `viewer`). Awaiting docs session |
| AC-07 | Relative paths only, no personal data | PASS | — | Final pattern (see Notes) on the working tree and with `--cached`, excluding the spec, plan and report: no hit. No hit in the binary `.png`/`.joblib` files. An earlier run had one hit, `.gitignore` line 15 ("OneDrive" in a comment); the docs session reworded it to "sync-folder leftovers". |
| AC-08 | Links resolve | not run | — | — |
| AC-09 | Requirements | PASS | — | `pip install -r requirements.txt`: 18 "already satisfied" lines (the 6 pinned packages and their dependencies), nothing collected or installed. |

### Notes

- **P-04 applied by the docs session.** A hook blocked the coding session from editing `.claude/launch.json` (the `.claude` folder belongs to another session). The docs session changed line 7 to `"--directory", "viewer"` and staged it.
- **`.gitignore` reworded by the docs session.** Line 15 "OS and OneDrive leftovers" is now "OS and sync-folder leftovers", which cleared the only AC-07 hit.
- **AC-07 search.** My first search pattern gave false hits (three `.png` files and `viewer/app.js` line 156, where the text `Conflict:` followed by `\s` looks like a drive path). I tightened the drive-letter part to require a non-letter before the letter, and searched binary files separately for the name and path words only. The final pattern: `(^|[^A-Za-z0-9])[A-Za-z]:\\|(^|[^A-Za-z0-9_])/c/|Users[\\/]|OneDrive|Ajit|Nandakumar|Mannargudi|ajitnandakumar|live\.in|Samagra`, run on the working tree and with `--cached`, excluding the spec, plan and report.
- **AC-01 line endings.** Git warns that `setup/SETUP_PLAN.md` and the new README will be converted from LF to CRLF (`core.autocrlf`). Harmless.

---

## Observations beyond the spec

- Script 07 prints an absolute machine path on its last line (suggestion only; not changed, per the Human's decision).
- `viewer/README.md` still shows the test command in a `bash` code fence. Left as is.

---

## Deviations beyond the criteria

None.

| Sr No. | Location | Old | New | Reason |
|---|---|---|---|---|

---

## Outcome

_(Written at the end. The coding session drafts it; the Human and the docs session review it.)_

- **Gate readiness:** step 1 criteria (AC-01 before commit, AC-07, AC-09) PASS; step 2 criteria not run
- **Carried forward:** step 2
