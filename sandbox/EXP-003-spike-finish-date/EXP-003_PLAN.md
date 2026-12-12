Status: complete

The spec governs on any conflict. In case of conflict stop and raise it with the human.

# EXP-003 — Plan (spec v0.2, Iteration 1)

Approved by the docs session under the Human's standing delegation.

## Decisions taken at plan review (all now in spec v0.2)

| Gap | Decision |
|---|---|
| R-02 tolerance | Rebuilt `p_late` rounded to 6 decimals equals the stored file for all 1,000 tasks; largest raw difference ≤ 5e-7 + 1e-12 |
| Cut-off | Read at full precision (0.337942) from EXP-002 `h03_cutoff.csv` |
| Rows with no plan-for date | Kept in `plan_for_table.csv` with empty P50/P80; count given in the report |
| Empty `plan_for` (A-04) | Flagged with empty or not-later `plan_for`: say only that the risk is high |
| A-03 | Fixed sentence, no date; `plan_for` still a field. H-05 checks no non-flagged in-range message contains a date |
| A-02 vs flagged | A-02 wins for leads 1–2 and 22+ |
| A-00 | Lead ≤ 0, unknown priority or recurrence: raise an error |
| H-04 | Method pinned in the spec |
| IDs | Assumptions renamed AS-01 to AS-03 |

## Checks

- **R-01:** same sort and split as EXP-002; test and train Task ID sets must equal `split_ids.csv`, and test order must equal `test_predictions.csv`. Stop if not.
- **R-02:** EXP-002's model code is copied into `src/common.py` (never imported), fitted on the 4,000 training tasks; compared as in the table above.

## Implementation choices (not spelled out in the spec)

- Duration = days from creation to completion, minimum 1.
- P50 and P80 use the linear percentile method; P50 rounded half up, P80 rounded up (after removing floating noise at 9 decimals).
- `similar_n` is the count at the level used; when no level reaches 20 it is the level-4 count and `fallback_level` is 0.
- H-02 and H-03 exclude test tasks with no plan-for date and count them.

## Scripts (`src/`, run from the repo root)

| Script | Inputs | Outputs |
|---|---|---|
| `common.py` | raw CSV | Copied EXP-002 loader, split and model helpers; duration; R-04 / R-05 lookup |
| `01_rebuild_and_table.py` | raw CSV, EXP-002 `split_ids.csv`, `test_predictions.csv`, `h03_cutoff.csv` | `r01_r02_check.csv`, `plan_for_table.csv`, `h01_levels.csv`, `h02_coverage.csv`, `fig_h02_coverage.png` |
| `02_percentile_vs_ml.py` | raw CSV | `h03_error.csv`, `h04_pinball_cv.csv` (step 2) |
| `advise.py` | model, training table | `advise()` (step 3) |
| `03_advise_checks.py` | `advise.py`, test set | `h05_cases.csv`, `h05_summary.csv`, `h06_flagged.csv` (step 3) |

## Build steps

1. Rebuild, R-01, R-02, plan-for table, H-01, H-02.
2. H-03, H-04.
3. `advise()`, H-05, H-06, README, Verdict.
