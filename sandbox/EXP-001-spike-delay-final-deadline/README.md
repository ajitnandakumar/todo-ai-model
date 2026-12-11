# EXP-001 — how to run

Frozen experiment. Run every command from the repo root in PowerShell. Install the packages first: `pip install -r requirements.txt`.

## Scripts, in run order

| # | Command | What it writes (in `analysis/`) |
|---|---|---|
| 01 | `python sandbox/EXP-001-spike-delay-final-deadline/analysis/01_data_audit.py` | `data_clean.csv` |
| 02 | `python sandbox/EXP-001-spike-delay-final-deadline/analysis/02_features.py` | `features.csv`, `feature_dictionary.csv`, `feature_correlations.csv`, `feature_corr_matrix.csv` |
| 03 | `python sandbox/EXP-001-spike-delay-final-deadline/analysis/03_eda.py` | `eda_*.csv`, `figures/fig01`–`fig10` |
| 04 | `python sandbox/EXP-001-spike-delay-final-deadline/analysis/04_delay_model.py` | `model_*.csv`, `models/delay_model_A.joblib`, `models/delay_model_B.joblib`, `figures/fig11`–`fig14` |
| 05 | `python sandbox/EXP-001-spike-delay-final-deadline/analysis/05_deadline_model.py` | `deadline_*.csv`, `models/deadline_models.joblib`, `figures/fig15`–`fig17` |
| 06 | `python sandbox/EXP-001-spike-delay-final-deadline/analysis/06_score_task.py` | demo output only |
| 06 | `python sandbox/EXP-001-spike-delay-final-deadline/analysis/06_score_task.py --verify` | checks the scoring function against the saved results |
| 06 | `python sandbox/EXP-001-spike-delay-final-deadline/analysis/06_score_task.py --table` | `deadline_rules_comparison.csv` |
| 07 | `python sandbox/EXP-001-spike-delay-final-deadline/analysis/07_export_model_pack.py` | `viewer/model-pack.json`, `viewer/model-pack.js` |

## Viewer engine test

```powershell
node viewer/tests/run-tests.js
```

The report is `EXP-001_REPORT.md`. The dataset is `data/raw/To-Do List DataSet - Sheet1.csv`.
