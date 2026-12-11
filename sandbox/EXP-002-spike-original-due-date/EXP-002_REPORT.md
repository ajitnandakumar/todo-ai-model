# EXP-002_REPORT — Delay against the original due date

| Field | Value |
|---|---|
| Template | v0.1 |
| Type | spike |
| Spec | `EXP-002_SPEC.md` v0.1 |
| Iterations | 1 (Iteration 1 in progress: step 1 of 3 done) |
| Branch | `exp/exp-002` |
| Dates | 2026-12-12 – {end} |
| Status | in progress (step 1 of 3) |
| Commits | Step 1: the commit named "EXP-002 step 1" in `git log` |

_(The coding agent writes and updates this report at the end of every step, in that step's commit. The Human and the docs session review it against the outputs before each commit.)_

---

## Summary

_(List every hypothesis from the start; mark one not yet run as "not run", with "—" for Deviation.)_

| ID | Hypothesis | Deviation | Result |
|---|---|---|---|
| H-01 | The new target can be computed from the dates and is consistent with the existing columns | — | PASS |
| H-02 | The same three columns drive the new target | — | PASS |
| H-03 | Logistic regression with EXP-001's inputs predicts the new target well | — | not run |
| H-04 | The predicted probabilities can be shown to users as they are | — | not run |
| H-05 | A model trained on the new target predicts it better than EXP-001's model | — | not run |
| H-06 | The model catches the tasks whose deadline was later moved | — | not run |

## Key numbers

_(The few numbers a reader needs, each with the output file it comes from.)_

| Measure | Value | Source |
|---|---|---|
| Test Task IDs equal EXP-001's (R-01) | yes, 1,000 of 1,000, same order | `outputs/r01_check.csv` |
| Late vs original, all tasks | 48.4% | `outputs/h01_target_check.csv` |
| Late vs original, never shifted | 32.3% (equals `is_delayed` in every row) | `outputs/h01_target_check.csv` |
| Late vs original, shifted | 92.6% | `outputs/h01_target_check.csv` |
| Cramér's V: lead band / recurrence / priority | 0.58 / 0.53 / 0.41 | `outputs/h02_tests.csv` |
| Cramér's V: category / creation month / due weekday | 0.04 / 0.05 / 0.02 | `outputs/h02_tests.csv` |

---

## Experiment details

_(Add a hypothesis's section when it is run, in ID order. If run more than once, label each run in Observation (Run 1, Run 2, …); the Result names the run that counts and why.)_

### H-01 — The new target can be computed from the dates and is consistent with the existing columns

- **Procedure:** `src/01_target_check.py` computes `late_vs_original` (1 when `Date Completed` is after `Due Date`) for all 5,000 tasks and compares it with `is_delayed` and `is_shifted`. The same script runs the R-01 split and Task ID check, and prints package versions against `requirements.txt` (all six match; Python 3.14.0).
- **Observation** (source `outputs/h01_target_check.csv`, `outputs/r01_check.csv`):
    - 3,663 tasks never shifted, 1,337 shifted.
    - Never-shifted tasks where the new target differs from `is_delayed`: 0.
    - Rows where the new target is lower than `is_delayed`: 0.
    - 597 shifted tasks are late against the original date but not delayed against the final deadline.
    - Late share: overall 48.4%, never shifted 32.3%, shifted 92.6%. `is_delayed` share: overall 36.5%, shifted 47.9%.
    - R-01: the 1,000 test Task IDs equal EXP-001's, as a set and in the same order.
    - Note: R-01 stratifies on `is_delayed`, not on the new target, so the late share differs slightly between train (48.1%) and test (49.6%).
- **Result: PASS.** Both pass conditions hold.

### H-02 — The same three columns drive the new target

- **Procedure:** `src/02_drivers.py`, on all 5,000 tasks (agreed: description, not model choice). Chi-square test (no continuity correction) and Cramér's V per column; significance limit 0.05 / 6 = 0.0083.
- **Observation** (source `outputs/h02_tests.csv`, group rates in `outputs/h02_group_rates.csv`, chart `outputs/fig_late_by_lead_priority.png`):

| Column | Levels | Cramér's V | p-value | Significant | Rule |
|---|---|---|---|---|---|
| Priority | 4 | 0.408 | 3e-180 | yes | V ≥ 0.30: met |
| Repeated Task | 5 | 0.533 | 2e-306 | yes | V ≥ 0.30: met |
| Lead band | 4 | 0.584 | ~0 | yes | V ≥ 0.30: met |
| Category | 8 | 0.042 | 0.26 | no | V < 0.10: met |
| Creation month | 12 | 0.054 | 0.20 | no | V < 0.10: met |
| Due-date weekday | 7 | 0.018 | 0.96 | no | V < 0.10: met |

- Late rate by lead band: 3–5 days 7.9%, 6–9 days 34.3%, 10–14 days 69.6%, 15+ days 97.0%.
- Late rate by priority: Urgent 13.0%, High 30.1%, Medium 46.0%, Low 79.6%.
- Late rate by recurrence: Daily 11.5%, Weekly 15.2%, Bi-weekly 33.3%, Monthly 34.0%, not repeated 72.0%.
- The chart shows that within every priority the late rate rises with lead time. It has no Urgent point in the 15+ band.
- **Result: PASS.** All six columns meet their rule.

---

## Observations beyond the hypotheses

_(Anything found that is not part of a hypothesis. State its inference and what it means for the model or the viewer. Write "None." if there are none.)_

- **Step 1 only; more may be added in steps 2 and 3.** Priority, recurrence and lead time are strongly tied to each other in this data (the chart shows priority gaps shrinking within a lead band, and Urgent tasks have no 15+ day lead). Their separate effects are not isolated here; the model in step 2 weighs them together. This is a description, not a finding about causes.

---

## Deviations beyond the hypotheses

_(Deviations from the spec outside its hypotheses. Write "None." if there are none.)_

| Sr No. | Location | Old | New | Reason |
|---|---|---|---|---|

---

## Verdict

_(Written at the end. The coding agent drafts it; the Human and the docs session review it.)_
