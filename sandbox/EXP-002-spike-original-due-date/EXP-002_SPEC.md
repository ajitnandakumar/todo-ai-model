# EXP-002 — Delay against the original due date — Spec

| Field | Value |
|---|---|
| Version | v0.1 |
| Date | 2026-12-12 |
| Status | Iteration 1: **ready to build** |
| Owner | The Human (decides) |
| Type | Spike |
| Branch | `exp/exp-002` |
| Location | `sandbox/EXP-002-spike-original-due-date/` |
| Tests decisions | ML-07 (`docs/decisions.md`; the coding session does not read it) |
| Coding session | Sonnet, high effort, started inside this folder |

---

## 0. How to read this spec

- **Iteration** = a correction loop on this experiment (spec gap, defect, or the Human's feedback). New scope is a new experiment.
- Iteration 1 is §1–§9. A later iteration is added as a new section at the end with only its changes. An executed iteration is frozen.
- A changed item gets a new ID; the old one is marked `→ superseded by <ID> (Iteration n)`. IDs are never reused.
- **Builder instruction:** implement the iteration named in the Status field. Every item not marked superseded must pass or be reported.

---

## 1. Objective

Find out whether delay can be predicted, when a task is created, against the **original due date**: the date the person first set, which is their own estimate and commitment. EXP-001 measured delay against the **final** deadline, after any extension, and so counted most extended tasks as on time.

The result decides ML-07: whether the delay model uses this target from now on.

---

## 2. Context (read first)

- **Dataset:** `data/raw/To-Do List DataSet - Sheet1.csv` (from the repo root): 5,000 tasks created in 2025. Dates are `DD-MM-YYYY`. The text `None` in `Repeated Task` and `Shift Reason` is a value ("not repeated", "not shifted"), not missing: read the file with `keep_default_na=False, na_values=[""]`.
- **Columns used:** `Task ID`, `Task Creation Date`, `Due Date` (original), `Date Completed`, `Priority`, `Repeated Task`, `Category`, `allocated_lead_days` (= Due Date − Creation, in days), `is_shifted`, `is_delayed` (the EXP-001 target, for comparison only).
- **New target:** `late_vs_original` = 1 when `Date Completed` is after `Due Date`, else 0.
- **What EXP-001 found**, from its report and outputs (read-only, in `../EXP-001-spike-delay-final-deadline/`):
    - Delay depends on lead time, priority and recurrence; other columns add nothing.
    - The model is logistic regression with inputs `Priority` and `Repeated Task` (one-hot, every level kept), plus `allocated_lead_days`, `lead_sq` = lead² and `lead_x_priority` = lead × priority level (Low 1, Medium 2, High 3, Urgent 4), scaled. Its test results: AUC 0.935, recall 87%.
    - The flag cut-off is the highest that still catches 90% of delays in cross-validation.
    - 93% of tasks whose deadline was later moved had missed their original date.
- **Inputs are known when the task is created.** Never use as an input: `Date Completed`, `Actual Complete Date`, `completion_difference_days`, `actual_duration_days`, `is_delayed`, `delay_status`, or any shift column (`Date Shifted`, `is_shifted`, `shift_count`, `shift_days`, `Shift Reason`, `Deadline`). `is_shifted` is used only to group results (H-06).

---

## 3. Scope

### 3.1 In scope

- Compute the new target and check it against the existing columns.
- Check which columns drive it.
- Train and evaluate the delay model on it, with baselines and other algorithms for comparison.
- Compare with EXP-001's model on the same test tasks.
- Hypotheses H-01 to H-06 (§5), each with evidence.

### 3.2 Out of scope (do NOT build)

- The viewer, model packs, or any change outside this folder.
- A shift-aware model (EXP-001's Model B): under this target, a later shift is an outcome, not an input.
- Deadline or finish-date suggestions (a later experiment).
- New features beyond §2, clustering, notebooks.
- Any change to EXP-001: its files are read only.
- Anything not in §3.1. **If something seems missing, ask; do not add.**

---

## 4. Rules (apply to every hypothesis)

| ID | Rule |
|---|---|
| R-01 | **Split identical to EXP-001**, so the two models are compared on the same tasks. Sort rows by `Task Creation Date`, then `Task ID`. Then `train_test_split(test_size=0.2, stratify=is_delayed, random_state=42)` (scikit-learn). Check that the 1,000 test Task IDs equal those in `../EXP-001-spike-delay-final-deadline/analysis/model_test_predictions.csv`; if they don't, stop and report |
| R-02 | Model choice and cut-off use 5-fold stratified cross-validation on the 4,000 training tasks only (`StratifiedKFold(5, shuffle=True, random_state=42)`, stratified on the new target). The 1,000 test tasks are used once, at the end |
| R-03 | Cut-off: the highest probability that still gives recall ≥ 90% on the cross-validation predictions. It is fixed before the test set is scored |
| R-04 | Fixed random seeds everywhere; a rerun gives the same numbers |
| R-05 | Every number in the report comes from a file in `outputs/` or from a script's printed output, and is named with its source |

---

## 5. Hypotheses (Iteration 1)

| ID | Hypothesis | Procedure | Pass when |
|---|---|---|---|
| H-01 | The new target can be computed from the dates and is consistent with the existing columns | Compute `late_vs_original` for all 5,000 tasks | For tasks never shifted, it equals `is_delayed` in every row. For shifted tasks, it is never lower than `is_delayed`. Report the share of tasks late (overall, unshifted, shifted) |
| H-02 | The same three columns drive the new target | Delay rate by group and a chi-square test with Cramér's V for `Priority`, `Repeated Task`, lead band (3–5, 6–9, 10–14, 15+ days), `Category`, creation month and due-date weekday. Significance at 0.05 divided by the number of tests | `Priority`, `Repeated Task` and lead band are significant, each with V ≥ 0.30; `Category`, creation month and due-date weekday each have V < 0.10 |
| H-03 | Logistic regression with EXP-001's inputs predicts the new target well | 5-fold CV on train: baselines (always "not late"; lookup table of the training delay rate per `Priority` × lead band × recurring yes/no), logistic regression, decision tree, random forest, gradient boosting, all with the same inputs. Then logistic regression on test once, at the R-03 cut-off | Logistic regression's test AUC ≥ 0.90 and test recall ≥ 85%. Its CV AUC is within 0.005 of the best algorithm; if not, report which algorithm is better and by how much |
| H-04 | The predicted probabilities can be shown to users as they are | On test: Brier score; predicted vs actual late share in 10 groups of equal size, sorted by prediction | Every group's predicted and actual shares differ by ≤ 0.10 |
| H-05 | A model trained on the new target predicts it better than EXP-001's model | Score the same 1,000 test tasks with EXP-001's saved model (`../EXP-001-spike-delay-final-deadline/analysis/models/delay_model_A.joblib`, read only; it needs `model_utils` from the same folder on the import path) against the new target. Compare AUC with this experiment's model | Test AUC higher by ≥ 0.01. Also report recall and precision of both at their own cut-offs |
| H-06 | The model catches the tasks whose deadline was later moved | On test, split by `is_shifted` (group only, not an input). Recall at the cut-off for each group | Recall on shifted tasks ≥ 90% |

---

## 6. Technical constraints

| ID | Constraint |
|---|---|
| T-01 | Python, with only the packages in the repo's `requirements.txt` at those versions. No other dependency without asking |
| T-02 | Scripts in `src/`, numbered in run order, each runnable from the repo root (`python sandbox/EXP-002-spike-original-due-date/src/01_….py`). All paths are found relative to the script's own location. No absolute path is written to any file or printed |
| T-03 | Outputs in `outputs/` (CSV tables, a few PNG charts). They are small and committed |
| T-04 | Code from EXP-001 may be copied into `src/` and adapted; it is never imported from the EXP-001 folder. Exception: loading EXP-001's saved model for H-05 |
| T-05 | Commands in the README must work in PowerShell |

---

## 7. Deliverables

```
sandbox/EXP-002-spike-original-due-date/
├── EXP-002_SPEC.md       (this file)
├── EXP-002_PLAN.md       (the approved plan)
├── CLAUDE.md             (working rules for this folder)
├── EXP-002_REPORT.md     (filled at every step)
├── README.md             (scripts in run order, PowerShell commands)
├── src/                  (numbered scripts)
└── outputs/              (tables and charts)
```

---

## 8. Plan and build steps

**The plan must**, before coding:
0. review this spec against its objective (§1) and report any gaps, contradictions or missing cases;
1. confirm how R-01's split is reproduced, and how the Task ID check is done;
2. list each script, its inputs and outputs;
3. state whether the work fits the proposed steps; if not, propose a split.

**Build steps** (stop after each with evidence; fill `EXP-002_REPORT.md` in each step's commit). Proposed order; the plan may change it, with a reason.
1. Target and drivers: H-01, H-02.
2. Model: H-03, H-04.
3. Comparison: H-05, H-06; then the Verdict.

---

## 9. Assumptions and open items

| # | Item |
|---|---|
| A-01 | The dataset is probably synthetic (EXP-001). Results describe this data; real task data will be noisier. |
| A-02 | Thresholds in the pass rules (0.90 AUC, 85% recall, V ≥ 0.30, ≤ 0.10 calibration gap) are judgement, set before the run. |
| O-01 | If H-03 or H-05 fails, the docs session and the Human decide what ML-07 becomes. The experiment only reports. |

---

## Change history

| Version | Date | Change |
|---|---|---|
| v0.1 | 2026-12-12 | Initial spec: Iteration 1 (H-01 to H-06) |
