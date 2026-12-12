# EXP-003_REPORT — Will I finish by my date? If not, when?

| Field | Value |
|---|---|
| Template | v0.1 |
| Type | spike |
| Spec | `EXP-003_SPEC.md` v0.2 |
| Iterations | 1 (all steps done) |
| Branch | `exp/exp-003` |
| Dates | 2026-12-12 – 2026-12-12 |
| Status | complete (step 3 awaiting check) |
| Commits | — |

_(The coding agent writes and updates this report at the end of every step, in that step's commit. The Human and the docs session review it against the outputs before each commit.)_

---

## Summary

_(List every hypothesis from the start; mark one not yet run as "not run", with "—" for Deviation.)_

| ID | Hypothesis | Deviation | Result |
|---|---|---|---|
| H-01 | Enough similar tasks exist to give most tasks a plan-for date | None | PASS |
| H-02 | The plan-for date is met by about 80% of tasks | None | FAIL (overall 0.854, just above the 0.85 limit) |
| H-03 | The likely finish is closer to what happens than the person's own due date | None | PASS |
| H-04 | Counting is as good as a machine-learning quantile model (DL-05) | None | FAIL (+2.28% vs the 2% limit) |
| H-05 | The advice never pushes a later date when the risk is low, and handles out-of-range dates | None | PASS |
| H-06 | For tasks the model flags, the plan-for date is a useful backstop | None | PASS |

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
| Mean absolute error, likely finish vs due date (days) | 1.70 vs 2.62 | `outputs/h03_error.csv` |
| H-05: non-flagged in-range cases with a date in the message / out-of-range cases without A-02 | 0 / 0 (of 174 / 220) | `outputs/h05_summary.csv` |
| H-06: flagged tasks that missed their date and finished by plan-for | 339 of 437 (0.776) | `outputs/h06_flagged.csv` |
| P80 pinball loss in CV: counting (rounded) / counting (raw) / quantile model | 0.6305 / 0.6288 / 0.6165 | `outputs/h04_pinball_cv.csv` |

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

### H-03 — The likely finish is closer to what happens than the person's own due date

**Deviation:** None.

**Observation:**
- Test, 1,000 tasks (none excluded): likely finish (P50) mean absolute error 1.70 days, median 1.0; due date mean 2.62 days, median 2.0 — `outputs/h03_error.csv`
- Mean signed error (estimate − actual): likely finish −0.33 days, due date −1.36 days — `outputs/h03_error.csv`

**Inference:**
- The likely finish is about a day closer on average. Both are on the early side, the due date more so.
- Unconfirmed: whether the gain is large enough to matter to a user; not tested.

**Result:** PASS — likely finish has the lower mean absolute error (1.70 < 2.62).

### H-04 — Counting is as good as a machine-learning quantile model (DL-05)

**Deviation:** None.

**Observation:**
- 5-fold CV on the 4,000 training tasks, P80 pinball loss: counting rounded up 0.6305, counting raw 0.6288, quantile model 0.6165 — `outputs/h04_pinball_cv.csv`
- Counting rounded is +2.28% above the model; raw is +2.00% — `outputs/h04_pinball_cv.csv`
- Per fold, rounded vs model: +1.37%, +0.30%, +2.92%, +3.15%, +3.82% — `outputs/h04_pinball_cv.csv`
- No held-out row lacked a plan-for date (0 excluded) — `outputs/h04_pinball_cv.csv`

**Inference:**
- Counting is close to the quantile model but consistently a little worse (every fold), and the shipped, rounded version misses the 2% limit by 0.28 points.
- Part of the gap is rounding up to whole days (about 0.3 points).
- The gap is 0.014 days of pinball loss per task (0.6305 vs 0.6165), a small practical difference.
- The model wins in every fold, so the gap is real.
- Unconfirmed: whether a +2.3% loss difference changes any advice a user would see; not tested.

**Result:** FAIL — rounded counting is +2.28% above the model (limit +2%). Reported as run; the threshold is not changed.

### H-05 — The advice never pushes a later date when the risk is low, and handles out-of-range dates

**Deviation:** None.

**Observation:**
- 600 cases (4 priorities × 5 recurrences × leads 1–30, created 2026-01-01): 380 in range (174 not flagged, 206 flagged), 220 out of range — `outputs/h05_cases.csv`
- All 174 non-flagged in-range messages are the fixed sentence "Your date looks realistic.", with no date — `outputs/h05_summary.csv`
- All 220 out-of-range cases (leads 1–2 and 22–30) get the A-02 message and `extrapolated = True`, including 182 that the model flags — `outputs/h05_summary.csv`, `outputs/h05_cases.csv`
- The Human's case (High, one-off, 2 days): risk 0.129, not flagged, `extrapolated = True`, A-02 message — script 03 printed output
- A lead of 0 raises the A-00 error — script 03 printed output
- Of 206 flagged in-range cases, 156 give a plan-for date and 50 say only that the risk is high; the A-05 note is present in every case — script 03 printed output

**Inference:**
- Low-risk tasks never receive a date in the message, and no case suggests a longer deadline: a plan-for date appears only in flagged cases, and the text says to keep working to the person's own date.
- Out of range, the model's risk is not meaningful: for leads 1–2 only 5% are flagged and for 22+ all are, so extrapolation is unreliable and A-02 is needed.
- Unconfirmed: whether the wording of the messages is clear to a user; not tested.

**Result:** PASS — 0 violations on every check in the spec's pass rule.

### H-06 — For tasks the model flags, the plan-for date is a useful backstop

**Deviation:** None.

**Observation:**
- Test: 591 of 1,000 tasks flagged (cut-off 0.337942); 437 of them missed their due date (0.739) — `outputs/h06_flagged.csv`
- Of those 437, 339 finished by the plan-for date: 0.776 — `outputs/h06_flagged.csv`
- Of all 591 flagged tasks, 0.834 finished by the plan-for date; the flag catches 437 of the 496 tasks that missed their date — `outputs/h06_flagged.csv`
- Every flagged test task has a plan-for date after its due date, so each gets the dated message — `outputs/h06_flagged.csv`

**Inference:**
- For flagged tasks that go late, the plan-for date holds for about 78%, above the 70% needed.
- The flag is broad (59% of tasks) because the cut-off was set for 90% recall in EXP-002; 26% of flagged tasks (154 of 591) did not miss their date.
- Unconfirmed: how a user reacts to a "likely to miss" message that turns out wrong for about a quarter of flagged tasks.

**Result:** PASS — 0.776 of flagged tasks that missed their date finished by plan-for (needs ≥ 0.70).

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
3. **Model risk is unreliable outside leads 3–21**
   - Observation: for leads 1–2 only 5% of cases are flagged; for leads 22–30 all are — `outputs/h05_cases.csv`. The Human's 2-day case has risk 0.129.
   - Inference: the model extrapolates its lead terms outside the data; a very short deadline looks safe to it.
   - Implication: the viewer must show the A-02 message for these leads and must not show the risk as a reliable number.
   - Found during: H-05

---

## Deviations beyond the hypotheses

_(Deviations from the spec outside its hypotheses. Write "None." if there are none.)_

| Sr No. | Location | Old | New | Reason |
|---|---|---|---|---|
| — | None. | — | — | — |

---

## Verdict

_(Written at the end. The coding agent drafts it; the Human and the docs session review it.)_

**Will I finish by my date?** Yes, the delay model answers this well for deadlines of 3–21 days: the rebuilt EXP-002 model matches its stored predictions exactly (R-02), and among the 591 test tasks it flags, 74% missed their date (H-06). It flags 437 of the 496 tasks that missed. Outside 3–21 days the risk is not reliable and `advise()` says so (H-05).

**If not, when?** A plan-for date from counting similar past tasks works: every test task gets one (H-01), 85.4% finished by it overall against the 80% aimed for, with each priority group between 83% and 88% (H-02, which fails only because it is slightly generous: 0.854 against a 0.85 limit; 0.838 unrounded). For flagged tasks that went late, 78% finished by the plan-for date (H-06). The likely finish is closer to the real finish than the person's own date: 1.7 days off on average against 2.6 (H-03).

**Counting versus a machine-learning model.** Counting is slightly worse than a quantile model in every fold: +2.28% pinball loss against a 2% limit (H-04, fail), a gap of 0.014 days per task.

**Safety of the advice.** The advice never shows a date to a task that is not flagged, never suggests a longer deadline, and refuses to estimate outside the data or when the due date is not after creation (H-05).

**Limits.** The data is probably synthetic, and 64 of 380 priority × recurrence × lead combinations have no plan-for date. Per spec O-01, this report does not decide DL-04; the docs session and the Human do.
