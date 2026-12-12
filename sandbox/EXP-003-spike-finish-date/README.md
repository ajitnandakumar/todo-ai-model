# EXP-003 — Will I finish by my date? If not, when?

Given a task's priority, recurrence, creation date and the person's own due date, `advise()` says how likely they are to miss it (EXP-002 delay model) and, if so, a plan-for date (the day by which 80% of similar past tasks were done). The person's date stays the target; the advice never suggests a later deadline. Results: `EXP-003_REPORT.md`. Spec: `EXP-003_SPEC.md` (v0.2).

## Run (PowerShell, from the repo root)

```powershell
python sandbox/EXP-003-spike-finish-date/src/01_rebuild_and_table.py
python sandbox/EXP-003-spike-finish-date/src/02_percentile_vs_ml.py
python sandbox/EXP-003-spike-finish-date/src/03_advise_checks.py
```

Each script prints its evidence and writes tables to `outputs/`. Reruns give identical files.

## Use `advise()`

```powershell
python -c "import sys; sys.path.insert(0, 'sandbox/EXP-003-spike-finish-date/src'); from advise import advise; print(advise('High', 'None', '2026-01-01', '2026-01-10'))"
```

`advise(priority, repeated_task, created, due_date)` lives in `src/advise.py`. It returns `risk`, `flagged`, `lead_days`, `likely_finish`, `plan_for`, `fallback_level`, `similar_n`, `extrapolated`, `message` and `note`. It raises an error for a due date on or before creation, or an unknown priority or recurrence.

## Files

| File | What it is |
|---|---|
| `src/common.py` | Data loading, the R-01 split, the delay model (copied from EXP-002) and the plan-for lookup |
| `src/advise.py` | `advise()` |
| `src/01_…`, `02_…`, `03_…` | Step 1 (model rebuild check, plan-for table, H-01, H-02), step 2 (H-03, H-04), step 3 (H-05, H-06) |
| `outputs/plan_for_table.csv` | P50, P80, similar-task count, fallback level and model risk for every priority × recurrence × lead 3–21 (64 of 380 rows have no plan-for date) |
| `outputs/` (others) | One table per hypothesis, and a chart |

## Limits

The data is probably synthetic, and tasks given longer deadlines took longer in it, so a plan-for date only describes tasks given that same deadline. Leads outside 3–21 days are outside the data; `advise()` marks them as not trustworthy.
