# SETUP_REPORT — Repo restructure

| Field | Value |
|---|---|
| Spec | `SETUP_SPEC.md` v0.2 |
| Branch | `build/setup` |
| Dates | 2026-12-12 – 2026-12-12 |
| Status | complete |

_(The coding session writes and updates this report at the end of every step, in that step's commit. The Human and the docs session review it before each commit.)_

---

## Build steps

_(The step list as approved in the plan, kept current. Status: `done`, `next`, `pending`.)_

| Step | Content (as approved in the plan) | Criteria | Status | Commit |
|---|---|---|---|---|
| 1 | `git mv` of the four items (§3.1); fixes P-01 to P-07 | AC-01, AC-07, AC-09 | done (approved by the Human). P-04 applied by the docs session (see Notes) | this commit |
| 2 | Rerun scripts 01-06 and `--table`; restore changed `.png`/`.joblib` (none changed); then `--verify`, script 07, viewer tests, link check | AC-02 to AC-05, AC-08 | done (approved by the Human) | this commit |

---

## Acceptance criteria

_(Results: `PASS`, `FAIL`, `awaiting docs session`, `not run`.)_

| ID | Title | Result | Deviation | Evidence |
|---|---|---|---|---|
| AC-01 | Layout | PASS | — | Before commit: `git diff --cached -M --name-status` showed every moved file as an `R` line (48 at R100, the 10 edited files R072-R099); the four old items no longer exist. After commit `b6233db`: `git log --follow --oneline -- sandbox/EXP-001-spike-delay-final-deadline/analysis/01_data_audit.py` prints `b6233db Restructure repo into the target layout (setup step 1)` then `6bd8781 Initial commit: EXP-001 work as-is before restructure`. |
| AC-02 | Scripts rerun, outputs unchanged | PASS | — | Scripts 01 to 06 and `06_score_task.py --table` each exited 0. Afterwards `git status --short` printed nothing: no `.csv`, `.png` or `.joblib` changed, so nothing needed restoring (A-01 holds). |
| AC-03 | Scoring check | PASS | — | `06_score_task.py --verify` (exit 0): "max abs diff over 200 tasks = 0.0005 (<= 0.0005 expected from rounding)"; "Mode 1: 20/20 segments match deadline_suggestion_table.csv". |
| AC-04 | Export | PASS | — | `07_export_model_pack.py` wrote `viewer/model-pack.json` and `model-pack.js` (317 KB, 240 test cases). `git diff`: `model-pack.json` differs only in `version` (`2026-11-14 18:03` to `2026-12-12 00:10`); `model-pack.js` differs only in the same `version` value and the generated-by comment line (now names the full experiment path). The regenerated files are left for the step 2 commit. |
| AC-05 | Viewer engine tests | PASS | — | `node viewer/tests/run-tests.js` (exit 0): "Parity with Python: 240/240 cases match", all 7 behaviour checks `ok`, "ALL TESTS PASSED". Run on the regenerated pack. |
| AC-06 | Viewer opens (checked by the docs session) | PASS | — | Checked by the docs session in the browser: started from `.claude/launch.json` (serves `viewer`), the page loaded, the self-test badge read "✓ Matches Python on 240/240 checks", and the console had no errors. |
| AC-07 | Relative paths only, no personal data | PASS | — | Final pattern (see Notes) on the working tree and with `--cached`, excluding the spec, plan and report: no hit. No hit in the binary `.png`/`.joblib` files. An earlier run had one hit, `.gitignore` line 15 ("OneDrive" in a comment); the docs session reworded it to "sync-folder leftovers". |
| AC-08 | Links resolve | PASS | — | Link-check script over the 13 tracked `.md` files (inline links, images, reference definitions, `<img>`; web links and anchors skipped; code fences ignored): 2 links checked, 0 missing. Both are in `EXP-001_REPORT.md`: `analysis/figures/fig05_priority_x_lead.png` OK and `analysis/figures/fig15_duration_vs_lead.png` OK. |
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

- **Gate readiness:** all criteria PASS (AC-01 to AC-09; AC-06 checked by the docs session).
- **Carried forward:** suggestion only, not done: script 07's last line prints an absolute machine path (the full path of the model pack it wrote). Printing a repo-relative path instead would avoid showing it. This is a code change outside the spec, so it is left for a later decision.
