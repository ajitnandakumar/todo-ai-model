# VIEW-001_REPORT — Viewer shows the two-date advice

| Field | Value |
|---|---|
| Spec | `VIEW-001_SPEC.md` v0.2 |
| Branch | `viewer/advice` |
| Dates | 2026-12-12 – |
| Status | step 2 built, awaiting docs-session check |

_(The coding session writes and updates this report at the end of every step, in that step's commit. The docs session reviews it before each commit.)_

---

## Build steps

_(The step list as approved in the plan, kept current. Status: `done`, `next`, `pending`.)_

| Step | Content (as approved in the plan) | Criteria | Status | Commit |
|---|---|---|---|---|
| 1 | Export script `viewer/tools/export_pack.py` and pack format 2 (V-01 to V-03) | AC-01, AC-02 | done | `4a1c3aa` |
| 2 | Engine and tests (V-04, V-08 tests) | AC-03, AC-04 | built, awaiting check | — |
| 3 | Screens, stored data, README (V-05 to V-07, V-08) | AC-07, AC-08 (AC-05, AC-06 by the docs session) | pending | — |

---

## Acceptance criteria

_(Results: `PASS`, `FAIL`, `awaiting docs session`, `not run`.)_

| ID | Title | Result | Deviation | Evidence |
|---|---|---|---|---|
| AC-01 | Export | PASS (awaiting docs session) | — | `python viewer/tools/export_pack.py` exit 0; relative paths only; both pack files written, format 2; no absolute path or name in either file |
| AC-02 | Model proven | PASS (awaiting docs session) | — | V-02: 1000 of 1000 test predictions equal EXP-002's at 6 decimals; plan-for table 380 rows, 0 differ from EXP-003; 620 test cases (20 errors, 600 answers); nothing under sandbox/ changed |
| AC-03 | Engine parity | PASS (awaiting docs session) | — | `node viewer/tests/run-tests.js`: 620/620 cases match (600 answers + 20 lead-0 errors), ALL TESTS PASSED, exit 0. Sabotage check: a changed message and a risk off by 1e-6 are both caught |
| AC-04 | Behaviour checks | PASS (awaiting docs session) | — | Same run: low-risk in-range messages carry no date; all 120 deadlines outside 3-21 (82 flagged) get A-02; High/one-off/2 days gets A-02; lead 0 and earlier dates, unknown priority and recurrence are errors; format-1 pack rejected (also by selfTest) |
| AC-05 | Viewer opens (checked by the docs session) | not run | — | — |
| AC-06 | Screens (checked by the docs session) | not run | — | — |
| AC-07 | Old data | not run | — | — |
| AC-08 | No personal data | not run | — | — |

### Notes

_(A note only for a criterion that failed, deviated or ran more than once. Write "None." if there are none.)_

---

## Observations beyond the spec

_(Write "None." if there are none.)_

---

## Deviations beyond the criteria

_(Write "None." if there are none.)_

| Sr No. | Location | Old | New | Reason |
|---|---|---|---|---|
| 1 | Step 1 commit `4a1c3aa` | Coding session commits its own step | Docs session made the commit | The coding session had hit its usage limit after step 1 |
| 2 | `viewer/app.js` | — | Not changed in step 2 | The app still expects the old engine API until step 3, so the page does not load between steps 2 and 3 (as planned) |

---

## Outcome

_(Written at the end. The coding session drafts it; the docs session reviews it.)_

- **Ready:** {all criteria PASS / not ready: list}
- **Carried forward:** {open items, or none}
