# EXP-003_REPORT — Will I finish by my date? If not, when?

| Field | Value |
|---|---|
| Template | v0.1 |
| Type | spike |
| Spec | `EXP-003_SPEC.md` v0.2 |
| Iterations | 1 (step 1 of 3 done) |
| Branch | `exp/exp-003` |
| Dates | 2026-12-12 – in progress |
| Status | step 1 done, awaiting check |
| Commits | — |

_(The coding agent writes and updates this report at the end of every step, in that step's commit. The Human and the docs session review it against the outputs before each commit.)_

---

## Summary

_(List every hypothesis from the start; mark one not yet run as "not run", with "—" for Deviation.)_

| ID | Hypothesis | Deviation | Result |
|---|---|---|---|
| H-01 | Enough similar tasks exist to give most tasks a plan-for date | None | PASS |
| H-02 | The plan-for date is met by about 80% of tasks | None | FAIL (overall 0.854, just above the 0.85 limit) |
| H-03 | The likely finish is closer to what happens than the person's own due date | — | not run |
| H-04 | Counting is as good as a machine-learning quantile model (DL-05) | — | not run |
| H-05 | The advice never pushes a later date when the risk is low, and handles out-of-range dates | — | not run |
| H-06 | For tasks the model flags, the plan-for date is a useful backstop | — | not run |

## Key numbers

_(The few numbers a reader needs, each with the output file it comes from.)_

| Measure | Value | Source |
|---|---|---|
| R-01: test and train Task IDs equal EXP-002 `split_ids.csv`; test order equals `test_predictions.csv` | yes | `outputs/r01_r02_check.csv` |
| R-02: rebuilt `p_late` equal at 6 decimals | 1000 / 1000 | `outputs/r01_r02_check.csv` |
| R-02: largest raw difference | 4.99e-7 (limit 5e-7 + 1e-12) | `outputs/r01_r02_check.csv` |
| Cut-off used | 0.337942; same flag as stored on 1000 / 1000 | `outputs/r01_r02_check.csv` |
| Plan-for table rows by level (0 = none / 1 / 2 / 3 / 4) | 64 / 147 / 34 / 28 / 107 of 380 | `outputs/plan_for_table.csv` |
| Test tasks served at level 1 | 978 of 1,000 (0.978) | `outputs/h01_levels.csv` |
| Share finished by plan-for, overall | 0.854 | `outputs/h02_coverage.csv` |

---

## Experiment details

_(Add a hypothesis's section when it is run, in ID order. If run more than once, label each run in Observation (Run 1, Run 2, …); the Result names the run that counts and why.)_

### H-01 — Enough similar tasks exist to give most tasks a plan-for date

**Deviation:** None.

**Observation:**
- Test tasks by level: level 1 = 978, level 2 = 20, level 4 = 2, none = 0 — `outputs/h01_levels.csv`
- Smallest similar-task count among test tasks is 20; test leads span 3–21 — script 01 printed output
- In the plan-for table, 64 of 380 priority × recurrence × lead rows have no plan-for date (no level reaches 20) — `outputs/plan_for_table.csv`

**Inference:**
- Test tasks fall in common combinations, so nearly all are served at level 1.
- The table has empty rows for rare combinations (e.g. long leads with a rare recurrence); the test set does not hit them.
- Unconfirmed: how often real new tasks would hit the 64 empty rows.

**Result:** PASS — 97.8% at level 1 (needs ≥ 95%) and every test task has a plan-for date.

### H-02 — The plan-for date is met by about 80% of tasks

**Deviation:** None.

**Observation:**
- Overall share of test tasks with duration ≤ plan-for: 0.854 (n = 1,000; none excluded) — `outputs/h02_coverage.csv`
- By priority: Low 0.866, Medium 0.833, High 0.873, Urgent 0.875 — `outputs/h02_coverage.csv`
- One-off 0.835, recurring 0.878 — `outputs/h02_coverage.csv`
- Context (same split): with P80 not rounded up, level-1 tasks only, coverage is 0.838 (0.838 also when every test task uses the level-1 window); with R-05 rounding on the same level-1 tasks it is 0.854 — `outputs/h02_raw_coverage.csv`

**Inference:**
- Every group is within 0.70–0.90, but the overall share is 0.004 above the 0.85 limit.
- Durations are whole days and P80 is rounded up, so the plan-for date is slightly generous and coverage lands above 80%.
- Rounding up to whole days (R-05) adds about 1.6 points: unrounded coverage is inside the band.
- The binomial standard error at 0.80 on 1,000 tasks is about 0.013, so 0.854 is within one standard error of the limit.
- The direction is safe: the plan-for date is slightly generous, never short.

**Result:** FAIL — overall 0.854 is outside 0.75–0.85 (priority groups all pass). Reported as run; the threshold is not changed.

---

## Observations beyond the hypotheses

_(Anything found that is not part of a hypothesis. State its inference and what it means for the model or the viewer. Write "None." if there are none.)_

1. **64 table rows have no plan-for date**
   - Observation: 64 of 380 rows are empty — `outputs/plan_for_table.csv`
   - Inference: rare combinations never reach 20 similar training tasks at any level.
   - Implication: the viewer must handle a missing plan-for date (A-04 covers it).
   - Found during: H-01
2. **Rebuilt predictions differ from the stored file only by its rounding**
   - Observation: largest raw difference 4.99e-7 — `outputs/r01_r02_check.csv`
   - Implication: none for the model; the stored file is rounded to 6 decimals.
   - Found during: R-02

---

## Deviations beyond the hypotheses

_(Deviations from the spec outside its hypotheses. Write "None." if there are none.)_

| Sr No. | Location | Old | New | Reason |
|---|---|---|---|---|
| — | None. | — | — | — |

---

## Verdict

_(Written at the end. The coding agent drafts it; the Human and the docs session review it.)_

{Answer to the spec's objective, with the hypotheses that decide it.}
