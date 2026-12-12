# VIEW-001_REPORT — Viewer shows the two-date advice

| Field | Value |
|---|---|
| Spec | `VIEW-001_SPEC.md` v0.2 |
| Branch | `viewer/advice` |
| Dates | 2026-12-12 – |
| Status | complete |

_(The coding session writes and updates this report at the end of every step, in that step's commit. The docs session reviews it before each commit.)_

---

## Build steps

_(The step list as approved in the plan, kept current. Status: `done`, `next`, `pending`.)_

| Step | Content (as approved in the plan) | Criteria | Status | Commit |
|---|---|---|---|---|
| 1 | Export script `viewer/tools/export_pack.py` and pack format 2 (V-01 to V-03) | AC-01, AC-02 | done | `4a1c3aa` |
| 2 | Engine and tests (V-04, V-08 tests) | AC-03, AC-04 | done | `eb8d5aa` |
| 3 | Screens, stored data, README (V-05 to V-07, V-08) | AC-07, AC-08 (AC-05, AC-06 by the docs session) | done | step 3 commit |

---

## Acceptance criteria

_(Results: `PASS`, `FAIL`, `awaiting docs session`, `not run`.)_

| ID | Title | Result | Deviation | Evidence |
|---|---|---|---|---|
| AC-01 | Export | PASS | — | `python viewer/tools/export_pack.py` exit 0; relative paths only; both pack files written, format 2; no absolute path or name in either file |
| AC-02 | Model proven | PASS | — | V-02: 1000 of 1000 test predictions equal EXP-002's at 6 decimals; plan-for table 380 rows, 0 differ from EXP-003; 620 test cases (20 errors, 600 answers); nothing under sandbox/ changed |
| AC-03 | Engine parity | PASS | — | `node viewer/tests/run-tests.js`: 620/620 cases match (600 answers + 20 lead-0 errors), ALL TESTS PASSED, exit 0. Sabotage check: a changed message and a risk off by 1e-6 are both caught |
| AC-04 | Behaviour checks | PASS | — | Same run: low-risk in-range messages carry no date; all 120 deadlines outside 3-21 (82 flagged) get A-02; High/one-off/2 days gets A-02; lead 0 and earlier dates, unknown priority and recurrence are errors; format-1 pack rejected (also by selfTest) |
| AC-05 | Viewer opens (checked by the docs session) | PASS | — | Checked by the docs session: page served from `.claude/launch.json` loads, no console errors, badge '✓ Matches Python on 620/620 checks' |
| AC-06 | Screens (checked by the docs session) | PASS | — | Checked by the docs session (today 2026-01-05): Medium/one-off/12 days gives the A-04 message with 'Plan for 2026-01-23', 82% Very high, likely finish 19 Jan, plan for 23 Jan, labelled as how similar tasks went; Urgent/weekly/4 days gives 'Your date looks realistic.', 1%, no dates; High/one-off/2 days gives the A-02 message and no percentage; no Rule A/B text; a task moved to 22 Jan is marked 'original date missed (original Jan 17)' with days left counting to the moved date; completed 20 Jan: 'Missed original date by 3 day(s)', prediction right, stats 1/1 |
| AC-07 | Old data | PASS | — | Old-style tasks (open with a move, completed) plus a stored format-1 pack were put in browser storage and the page reloaded: no error, tasks re-scored (old snapshot replaced), pack dropped, banner 'A saved model pack in an old format was dropped; the built-in model is in use.' Loading a format-1 file is refused by `checkPack` (test in run-tests.js) |
| AC-08 | No personal data | PASS | — | Search of every file under `viewer/` for drive letters, `/Users/`, the owner's name, email domains and `OneDrive`: no hits. `node viewer/tests/run-tests.js` still ALL TESTS PASSED |

### Notes

_(A note only for a criterion that failed, deviated or ran more than once. Write "None." if there are none.)_

---

## Observations beyond the spec

- The old sample-data check showed an old task whose stored snapshot said 'not flagged' (old model) but which the new model flags at 96% (and a completed old task from 10% to 32%): old tasks' 'predictions right' now reflect the new model, as decided (V-07).
- A flagged task with no later plan-for date shows only its risk, no dates (decision 1). 64 lead/priority/recurrence combinations have no plan-for date at all.

---

## Deviations beyond the criteria

_(Write "None." if there are none.)_

| Sr No. | Location | Old | New | Reason |
|---|---|---|---|---|
| 1 | Step 1 commit `4a1c3aa` | Coding session commits its own step | Docs session made the commit | The coding session had hit its usage limit after step 1 |
| 2 | `viewer/app.js` | — | Not changed in step 2 | The app still expected the old engine API until step 3, so the page did not load between steps 2 and 3 (as planned) |
| 3 | Move deadline form | Reason dropdown (shift reasons) | Date only | The new pack has no shift reasons and the move is not re-scored; stored old reasons are kept untouched |
| 4 | Task cards | Stored `outcome` fields used | Completed tasks read `completed` and `due` | Judging against the original date needs no stored outcome, so old completed tasks work without migration |

---

## Outcome

_(Written at the end. The coding session drafts it; the docs session reviews it.)_

- **Ready:** all criteria PASS (AC-01 to AC-08). AC-05 and AC-06 were checked by the docs session.
- **Carried forward:** none.
