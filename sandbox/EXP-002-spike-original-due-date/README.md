# EXP-002 — Delay against the original due date

Question: can a task be predicted late against its **original** due date (the person's own estimate), and is a model trained on that target better than EXP-001's? Spec: `EXP-002_SPEC.md`. Results: `EXP-002_REPORT.md`.

## Run

Run each command from the repo root, in this order. The scripts find their files relative to their own location. Python and package versions are in `requirements.txt`.

```powershell
python sandbox/EXP-002-spike-original-due-date/src/01_target_check.py
python sandbox/EXP-002-spike-original-due-date/src/02_drivers.py
python sandbox/EXP-002-spike-original-due-date/src/03_model_cv.py
python sandbox/EXP-002-spike-original-due-date/src/04_model_test.py
python sandbox/EXP-002-spike-original-due-date/src/05_compare.py
```

A rerun gives the same numbers (fixed seeds).

## Scripts

| Script | Does | Hypotheses | Main outputs (`outputs/`) |
|---|---|---|---|
| `common.py` | Helper, not run directly: loading, target, R-01 split and Task ID check, model settings, metrics | — | — |
| `01_target_check.py` | Computes the new target, checks it against `is_delayed` and `is_shifted`, checks the split against EXP-001, prints package versions | H-01 | `h01_target_check.csv`, `r01_check.csv`, `split_ids.csv` |
| `02_drivers.py` | Late rate by group; chi-square and Cramér's V | H-02 | `h02_tests.csv`, `h02_group_rates.csv`, `fig_late_by_lead_priority.png` |
| `03_model_cv.py` | 5-fold CV on the 4,000 training tasks; baselines and four algorithms; fixes the cut-off | H-03 | `h03_cv_results.csv`, `h03_cutoff.csv` |
| `04_model_test.py` | Fits logistic regression on train, scores the 1,000 test tasks once; calibration | H-03, H-04 | `h03_test_results.csv`, `h04_calibration.csv`, `h04_brier.csv`, `test_predictions.csv`, `fig_calibration.png` |
| `05_compare.py` | Scores the same test tasks with EXP-001's saved model (read only); recall by shifted group; bootstrap intervals | H-05, H-06, H-03 interval | `h05_comparison.csv`, `h05_auc_bootstrap.csv`, `h03_auc_bootstrap.csv`, `h06_recall_by_shift.csv`, `fig_roc_compare.png` |

03 must run before 04 (04 reads the cut-off that 03 fixes), and 04 before 05.

## Notes

- Script 05 loads `sandbox/EXP-001-spike-delay-final-deadline/analysis/models/delay_model_A.joblib`. It needs the same scikit-learn version as `requirements.txt`. It reads, and never changes, EXP-001's files.
- The dataset is probably synthetic; results describe this data.
