Status: complete

The spec governs on any conflict. In case of conflict stop and raise it with the human.

# EXP-002 — Plan (approved by the Human)

Spec: `EXP-002_SPEC.md` v0.1, Iteration 1.

## Decisions on spec gaps (approved)

1. H-02 uses all 5,000 tasks (description, not model choice).
2. H-03 "best algorithm" = best CV AUC among the five algorithms; the two baselines are excluded.
3. All five algorithms get the same inputs: `Priority`, `Repeated Task`, `allocated_lead_days`, `lead_sq`, `lead_x_priority`. Lookup-table cells unseen in training fall back to the overall training late rate.
4. H-04 rule applied as written (every group gap ≤ 0.10); the gap per group is also reported.
5. H-05: a paired bootstrap interval for the AUC difference is reported only; it is not a pass criterion.
6. H-06: counts and an interval are reported with the recall (269 shifted test tasks; `is_shifted` is not known at creation, so this is a diagnostic).
7. Each hypothesis gets its own result. The overall result is PASS only if all six pass. ML-07 is not decided by the experiment (O-01).
8. The report notes that R-01 stratifies on `is_delayed`, not on the new target, so the test late rate differs slightly from train.
9. Three charts: late rate by lead band and priority; calibration; ROC of the two models.
10. Package versions are printed in step 1; any mismatch with `requirements.txt` is flagged, nothing is changed.

## R-01 split and Task ID check

Read the raw CSV with `keep_default_na=False, na_values=[""]`, parse dates as `%d-%m-%Y`, sort by `Task Creation Date` then `Task ID`, then `train_test_split(np.arange(n), test_size=0.2, stratify=is_delayed, random_state=42)`.
`src/common.py` compares the 1,000 test Task IDs with those in EXP-001's `model_test_predictions.csv` and stops with an error if they differ. Every script calls it. Script 01 writes the result to `outputs/r01_check.csv`.
A read-only quick check before planning found the IDs equal, as a set and in order.

## Scripts (run from the repo root; paths found from the script's own location)

| Script | Reads | Writes (`outputs/`) |
|---|---|---|
| `common.py` (helper) | raw CSV; EXP-001 test predictions (ID check only) | none |
| `01_target_check.py` (H-01) | raw CSV | `r01_check.csv`, `split_ids.csv`, `h01_target_check.csv` |
| `02_drivers.py` (H-02) | raw CSV | `h02_group_rates.csv`, `h02_tests.csv`, `fig_late_by_lead_priority.png` |
| `03_model_cv.py` (H-03 CV) | train rows | `h03_cv_results.csv`, `h03_cutoff.csv` |
| `04_model_test.py` (H-03 test, H-04) | train, test, cut-off file | `h03_test_results.csv`, `h04_calibration.csv`, `h04_brier.csv`, `test_predictions.csv`, `fig_calibration.png` |
| `05_compare.py` (H-05, H-06) | `test_predictions.csv`, EXP-001 `delay_model_A.joblib` (read only) | `h05_comparison.csv`, `h05_auc_bootstrap.csv`, `h06_recall_by_shift.csv`, `fig_roc_compare.png` |

04 refuses to run unless 03's cut-off file exists (R-03). Also: `README.md` (PowerShell commands) and the filled `EXP-002_REPORT.md`.

## Build steps

1. `common.py`, 01, 02 (H-01, H-02).
2. 03, 04 (H-03, H-04).
3. 05, README, Verdict (H-05, H-06).

Each step stops with evidence. The report is filled in each step. Nothing is committed before the Human approves.
