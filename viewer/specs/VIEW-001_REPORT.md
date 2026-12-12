# VIEW-001_REPORT — Viewer shows the two-date advice

| Field | Value |
|---|---|
| Spec | `VIEW-001_SPEC.md` v0.2 |
| Branch | `viewer/advice` |
| Dates | 2026-12-12 – |
| Status | step 1 built, awaiting docs-session check |

_(The coding session writes and updates this report at the end of every step, in that step's commit. The docs session reviews it before each commit.)_

---

## Build steps

_(The step list as approved in the plan, kept current. Status: `done`, `next`, `pending`.)_

| Step | Content (as approved in the plan) | Criteria | Status | Commit |
|---|---|---|---|---|
| 1 | Export script `viewer/tools/export_pack.py` and pack format 2 (V-01 to V-03) | AC-01, AC-02 | built, awaiting check | — |
| 2 | Engine and tests (V-04, V-08 tests) | AC-03, AC-04 | pending | — |
| 3 | Screens, stored data, README (V-05 to V-07, V-08) | AC-07, AC-08 (AC-05, AC-06 by the docs session) | pending | — |

---

## Acceptance criteria

_(Results: `PASS`, `FAIL`, `awaiting docs session`, `not run`.)_

| ID | Title | Result | Deviation | Evidence |
|---|---|---|---|---|
| AC-01 | Export | PASS (awaiting docs session) | — | `python viewer/tools/export_pack.py` exit 0; relative paths only; both pack files written, format 2; no absolute path or name in either file |
| AC-02 | Model proven | PASS (awaiting docs session) | — | V-02: 1000 of 1000 test predictions equal EXP-002's at 6 decimals; plan-for table 380 rows, 0 differ from EXP-003; 620 test cases (20 errors, 600 answers); nothing under sandbox/ changed |
| AC-03 | Engine parity | not run | — | — |
| AC-04 | Behaviour checks | not run | — | — |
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

---

## Outcome

_(Written at the end. The coding session drafts it; the docs session reviews it.)_

- **Ready:** {all criteria PASS / not ready: list}
- **Carried forward:** {open items, or none}
