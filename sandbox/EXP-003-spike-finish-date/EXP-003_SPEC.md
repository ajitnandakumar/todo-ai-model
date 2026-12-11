# EXP-003 — Will I finish by my date? If not, when? — Spec

| Field | Value |
|---|---|
| Version | v0.2 |
| Date | 2026-12-12 |
| Status | Iteration 1: **ready to build** |
| Owner | The Human (decides) |
| Type | Spike |
| Branch | `exp/exp-003` |
| Location | `sandbox/EXP-003-spike-finish-date/` |
| Tests decisions | DL-04, DL-05, VW-03 (`docs/decisions.md`; the coding session does not read it) |
| Coding session | Sonnet, high effort, started inside this folder |

---

## 0. How to read this spec

- **Iteration** = a correction loop on this experiment. New scope is a new experiment.
- Iteration 1 is §1–§9. A later iteration is a new section at the end with only its changes. An executed iteration is frozen.
- A changed item gets a new ID; the old one is marked `→ superseded by <ID> (Iteration n)`. IDs are never reused.
- **Builder instruction:** implement the iteration named in the Status field. Every item not marked superseded must pass or be reported.

---

## 1. Objective

When a person creates a task and sets their own due date, tell them two things:

1. **Will I finish by my date?** The chance of missing it, from the EXP-002 delay model.
2. **If not, when?** A realistic **plan-for date**: the day by which 80% of similar past tasks were finished, and a **likely finish**, the day by which half were.

Their own date stays the target. The advice never pushes a later date when the risk is low.

The result decides whether this two-date answer (DL-04) replaces EXP-001's "Rule A / Rule B" deadline suggestions in the viewer.

---

## 2. Context (read first)

- **Dataset:** `data/raw/To-Do List DataSet - Sheet1.csv` (from the repo root). Dates are `DD-MM-YYYY`. The text `None` in `Repeated Task` and `Shift Reason` is a value: read with `keep_default_na=False, na_values=[""]`.
- **Duration** of a task = `Date Completed` − `Task Creation Date` in days, with same-day completion counted as 1 day (as the dataset's `actual_duration_days` does). **Lead** = `allocated_lead_days` (original due date − creation, 3 to 21 days in the data).
- **Similar tasks** = training tasks with the same `Priority`, the same `Repeated Task`, and a lead within ±1 day of the task's lead.
- **What earlier experiments found** (read-only folders `../EXP-001-…/` and `../EXP-002-…/`):
    - EXP-002's delay model: logistic regression predicting "completed after the original due date". Inputs: `Priority` and `Repeated Task` one-hot, `allocated_lead_days`, `lead_sq`, `lead_x_priority`. Cut-off 0.3379, test AUC 0.895, calibrated. Code in `../EXP-002-…/src/common.py` and `03_model_cv.py`; test predictions in `../EXP-002-…/outputs/test_predictions.csv`.
    - In this data, tasks given more time took longer: about 1.5 extra days per extra day of deadline (EXP-001). So the plan-for date describes how tasks *given this deadline* actually went. It is not a recommendation to set a longer deadline.
    - EXP-001 found counting percentiles of similar tasks as accurate as a gradient-boosting quantile model (P80 pinball loss 0.629 vs 0.630).
- **Inputs are known when the task is created:** priority, recurrence, creation date and the person's due date. Completion and shift columns are never inputs.

---

## 3. Scope

### 3.1 In scope

- Rebuild the EXP-002 delay model in this folder and prove it gives the same predictions (R-02).
- A plan-for table: P50 and P80 duration for every priority × recurrence × lead combination (lead 3–21), from training tasks only, with the fallback rule R-04.
- An `advise()` function implementing the advice rules (§4.1).
- Hypotheses H-01 to H-06 (§5), each with evidence.

### 3.2 Out of scope (do NOT build)

- The viewer, model packs, JavaScript. (The viewer is a later phase; this experiment's tables and `advise()` are its input.)
- New inputs, new delay models, clustering, notebooks.
- Any change to EXP-001 or EXP-002: their files are read only.
- Anything not in §3.1. **If something seems missing, ask; do not add.**

---

## 4. Rules

| ID | Rule |
|---|---|
| R-01 | **Split identical to EXP-001 and EXP-002:** sort rows by `Task Creation Date`, then `Task ID`; `train_test_split(test_size=0.2, stratify=is_delayed, random_state=42)`. Check that the test Task IDs equal `../EXP-002-…/outputs/split_ids.csv` (or its test predictions file); stop if they differ |
| R-02 | **Delay model rebuilt, not reinvented:** copy EXP-002's model code (never import it). Fit on the 4,000 training tasks. That file stores `p_late` rounded to 6 decimals, so the rebuilt predictions, rounded to 6 decimals, must equal it for all 1,000 tasks, and the largest raw difference must be ≤ 5e-7 + 1e-12; stop if not. The cut-off is read at full precision from `../EXP-002-…/outputs/h03_cutoff.csv` (0.337942; written 0.3379 in this spec) |
| R-03 | Every percentile, count and rate is computed from the **training tasks only**; test tasks are used only to evaluate |
| R-04 | **Fallback when few similar tasks** (fewer than 20 at a level): level 1 = same priority, same recurrence, lead ±1; level 2 = lead ±2; level 3 = lead ±3; level 4 = same priority, recurrence ignored, lead ±1. The first level with ≥ 20 tasks is used; the level is recorded. If none reaches 20, no plan-for date is given |
| R-05 | Percentiles: P50 and P80 of duration over the similar tasks; dates are whole days, so P50 is rounded and P80 rounded **up** |
| R-06 | Fixed random seeds everywhere; a rerun gives identical outputs |
| R-07 | Every number in the report names its source file in `outputs/` or a script's printed output |

### 4.1 Advice rules (`advise(priority, repeated_task, created, due_date)`)

Inputs: priority, recurrence, creation date, due date. Output: a record with the fields below.

| ID | Case | Output |
|---|---|---|
| A-01 | Always | `risk` (probability of missing the due date, from the R-02 model), `flagged` (risk ≥ cut-off), `lead_days`, `likely_finish` and `plan_for` (dates from R-04/R-05, or empty when none), `fallback_level`, `similar_n` |
| A-00 | Lead of 0 days or less (due on or before creation), or an unknown priority or recurrence value | Raise a clear error; give no estimate |
| A-02 | Lead 1–2 or 22+ days | `message`: the deadline is outside anything in the data, so the estimate cannot be trusted. `risk` is still returned but marked `extrapolated = True`. No advice to change the date |
| A-03 | Lead in range, not flagged | `message`: "Your date looks realistic." — a fixed sentence with **no date** in it. `plan_for` is still returned as a field |
| A-04 | Lead in range, flagged | `message`: "You are likely to miss this date. Plan for `<plan_for>` (80% of similar tasks were done by then). Keep working to your own date." If `plan_for` is empty or not after the due date, say only that the risk is high |
| A-05 | Always (note) | A fixed note: the estimate comes from how similar tasks went in the past; it does not know how much work this task needs or who does it |

---

## 5. Hypotheses (Iteration 1)

| ID | Hypothesis | Procedure | Pass when |
|---|---|---|---|
| H-01 | Enough similar tasks exist to give most tasks a plan-for date | For each test task, the R-04 level used and the number of similar training tasks | ≥ 95% of test tasks are served at level 1; every test task with lead 3–21 gets a plan-for date at some level |
| H-02 | The plan-for date is met by about 80% of tasks | On test: share of tasks with duration ≤ plan-for (in days from creation); overall, by priority, and by recurring yes/no | Overall share between 0.75 and 0.85; every priority group between 0.70 and 0.90 |
| H-03 | The likely finish is closer to what happens than the person's own due date | On test: median and mean absolute error in days of (a) likely finish and (b) the due date, against the actual duration | Likely finish has a lower mean absolute error than the due date |
| H-04 | Counting is as good as a machine-learning quantile model (DL-05) | 5-fold CV on train (`KFold(5, shuffle=True, random_state=42)`): P80 pinball loss (mean over held-out rows) of R-04 counting, built from each fold's training part and rounded up as R-05 (raw value also reported), vs `HistGradientBoostingRegressor(loss="quantile", quantile=0.8, random_state=42)` on one-hot priority and recurrence plus lead. Rows with no plan-for date are excluded and counted | Counting's loss is no more than 2% above the model's |
| H-05 | The advice never pushes a later date when the risk is low, and handles out-of-range dates | `advise()` for every priority × recurrence × lead 1–30 (600 cases, created 2026-01-01). Plus the case the Human tried: High priority, one-off, 2-day deadline. Plus a lead of 0 (A-00) | 0 non-flagged in-range cases whose message contains a date; every lead outside 3–21 gets the A-02 message even when flagged; the Human's case gets A-02; a lead of 0 raises the A-00 error |
| H-06 | For tasks the model flags, the plan-for date is a useful backstop | On test, flagged tasks only (risk ≥ 0.3379): share that missed their due date, and share with duration ≤ plan-for | Of flagged tasks that missed their due date, ≥ 70% finished by the plan-for date |

---

## 6. Technical constraints

| ID | Constraint |
|---|---|
| T-01 | Python, only the packages in the repo's `requirements.txt`. No other dependency without asking |
| T-02 | Scripts in `src/`, numbered in run order, runnable from the repo root (`python sandbox/EXP-003-spike-finish-date/src/01_….py`). Paths found relative to the script's location. No absolute path written to a file or printed |
| T-03 | Outputs in `outputs/`: CSV tables, a few PNG charts, and `plan_for_table.csv` (priority, recurrence, lead 3–21, P50, P80, similar_n, fallback_level, plus the model risk at that lead) for the later viewer work. Rows with no plan-for date (no R-04 level reaches 20) are kept with empty P50/P80, and counted in the report. Small, committed |
| T-04 | Code from EXP-002 is copied into `src/`, never imported. EXP-001 and EXP-002 folders are read only |
| T-05 | README commands work in PowerShell |

---

## 7. Deliverables

```
sandbox/EXP-003-spike-finish-date/
├── EXP-003_SPEC.md, EXP-003_PLAN.md, CLAUDE.md, EXP-003_REPORT.md, README.md
├── src/          (numbered scripts; advise() in its own module)
└── outputs/      (tables, plan_for_table.csv, charts)
```

---

## 8. Plan and build steps

**The plan must**, before coding: (0) review this spec against its objective and report gaps, contradictions or missing cases; (1) confirm how R-01 and R-02 are checked; (2) list each script with its inputs and outputs; (3) state whether the work fits the steps.

**Build steps** (stop after each with evidence; fill `EXP-003_REPORT.md` in each step's commit). Proposed order; the plan may change it, with a reason.
1. Model rebuild (R-01, R-02), plan-for table and fallback: H-01, H-02.
2. H-03, H-04.
3. `advise()`: H-05, H-06; README; Verdict.

---

## 9. Assumptions and open items

| # | Item |
|---|---|
| AS-01 | The dataset is probably synthetic; results describe this data. |
| AS-02 | Pass thresholds are judgement, set before the run. |
| AS-03 | Because durations follow the deadline given, the plan-for date only holds for the deadline the person actually set. The advice must not suggest that a longer deadline would make the task finish on time. |
| O-01 | The docs session and the Human decide DL-04 from the report. The experiment only reports. |

---

## Change history

| Version | Date | Change |
|---|---|---|
| v0.2 | 2026-12-12 | Changed in place after plan review, before any build (decided by the docs session under the Human's standing instruction): R-02 compares at the stored 6-decimal precision; cut-off read at full precision; A-00 added (lead ≤ 0 or unknown values raise an error); A-03 message has no date; empty plan-for handled in A-04 and T-03; H-04 method pinned; H-05 checks; assumption IDs renamed AS-nn to avoid a clash with the advice rules |
| v0.1 | 2026-12-12 | Initial spec: Iteration 1 (H-01 to H-06) |
