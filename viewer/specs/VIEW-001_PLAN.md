# VIEW-001 — Plan

Status: complete

The spec governs on any conflict. In case of conflict stop and raise it with the human.

Spec: `VIEW-001_SPEC.md` v0.2. Approved by the docs session under the Human's delegation, 2026-12-12.

## 1. Decisions taken at plan review

| # | Decision |
|---|---|
| 1 | Likely-finish and plan-for dates are shown only under A-04 when the plan-for date is after the due date. No dates under A-03 or "The risk is high." |
| 2 | The name-based similar-task card and the task-name suggestions are removed. The name is free text. |
| 3 | Old stored tasks are re-scored at their creation and original due dates; their snapshot is overwritten. "Predictions right" uses the new flag against "missed the original date". |
| 4 | "Move deadline" records the move, marks the card "original date missed", and days left / overdue count to the moved date. Completion is judged against the original date. |
| 5 | Bands: Low below 15%, Medium up to the cut-off, High up to 70%, Very high above. Flagged = High or Very high. Bands live in `settings.risk_bands`. |
| 6 | `test_metrics` (AUC, recall, precision at the cut-off) are computed by the export from the proven test predictions. |
| 7 | "Flagged at risk" counts only in-range flagged tasks. "Predictions right" counts all completed tasks. Out-of-range tasks show "outside the data". |
| 8 | The A-04 message keeps `advise()`'s ISO date, for parity. |
| 9 | CSV export drops the Rule A / Rule B columns and adds risk, plan-for date and an outside-the-data flag. Header subtitle and due-date hint are reworded. Dropdowns run Low to Urgent, default Medium. Sample tasks stay, plus one 2-day task. |
| 10 | The cut-off is the stored 0.337942, as `advise()` uses it. |
| 11 | Export imports EXP-003's `advise()` read-only as the oracle, with bytecode writing off. Nothing is written under `sandbox/`. |

## 2. Pack format 2

| Field | Content |
|---|---|
| `pack_format` | `2` |
| `name`, `version` | Text; `YYYY-MM-DD HH:MM` |
| `trained_on`, `source_experiments` | Description; `["EXP-002", "EXP-003"]` |
| `test_metrics` | `roc_auc`, `recall`, `precision` at the cut-off |
| `settings` | `observed_lead_days [3, 21]`; `risk_bands {low_below, very_high_from}`; `test_created "2026-01-01"` |
| `inputs` | `priorities` (Low, Medium, High, Urgent); `priority_level`; `repeats` |
| `delay_model` | `type "logistic"`, `target "late_vs_original"`, `intercept`, `categorical` (Priority, Repeated Task: categories + weights, every level kept), `numeric` (feature, mean, scale, weight, fill_if_missing), `threshold` 0.337942 |
| `plan_for` | `[priority][recurrence]["<lead>"]` for lead 3–21: `{level, n, p50, p80}`; p50/p80 `null` when no level reaches 20 tasks |
| `messages` | `out_of_range`, `ok`, `miss_plan` (`{plan_for}` placeholder), `miss_high`, `note` |
| `test_cases` | 4 priorities × 5 recurrences × lead 0–30 = 620; each `{priority, repeated_task, lead_days, expected}`; `expected` is `{error: true}` for lead 0, else risk (full precision), flagged, likely_finish, plan_for, fallback_level, similar_n, extrapolated, message |

## 3. Engine mirror of `advise()`

- Checks in the same order: priority, recurrence, then due date after creation (errors start "A-00:").
- Dates are whole UTC days; lead = due − created; all comparisons on integers.
- Risk is the full-precision formula; flagged = risk ≥ threshold, unrounded. Percent rounding is display only.
- Lead outside 3–21: A-02 message, no dates, level 0, count 0, extrapolated true.
- P50/P80 are precomputed integers from Python (floor(x+0.5); ceil(round(x, 9))). Dates = created + p50 / p80. No percentile maths in JavaScript.
- Not flagged: "ok". Flagged with plan-for after due: `miss_plan`. Otherwise `miss_high`.
- A pack not in format 2 is rejected with a clear message.

## 4. Removed

Engine: `scoreTask`, Rule A / Rule B, shift model and features, name parsing, similar tasks. Pack: `deadline`, `shift_model`, `similar_tasks`, shift reasons, verbs, components. Screens: Rule cards, conflict callout, "Use this date", shift re-score, similar-task card, name suggestions. Tests: the old scoring tests.

## 5. Build steps

1. Export script and pack (V-01 to V-03): AC-01, AC-02.
2. Engine and tests (V-04, V-08 tests): AC-03, AC-04.
3. Screens and stored data (V-05 to V-07, V-08 README): AC-07, AC-08; the docs session then runs AC-05 and AC-06.
