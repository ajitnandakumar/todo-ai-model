# EXP-001 — Delay drivers, delay model and deadline suggestions — Spec

| Field | Value |
|---|---|
| Version | v1.0 |
| Date | 2026-12-11 |
| Status | **Executed and frozen.** Written after the fact |
| Owner | Ajit (Human, decides) |
| Type | Spike |
| Location | `sandbox/EXP-001-spike-delay-final-deadline/` |
| Tests decisions | DA-01 to DA-05, ML-01 to ML-06, DL-01 to DL-03, DL-05, DL-06, VW-02 (`docs/decisions.md`) |

---

## 0. How to read this spec

- This experiment was run in the first docs session (2026-11-14), before the repo and this method existed. This spec records **what was done**, so the folder is complete like later experiments.
- The pass rules below record what was measured and judged at the time; they were not all set in advance. Treat them as the record, not as a contract.
- The experiment is frozen. Any new question is a new experiment.

---

## 1. Objective

From the course brief: discover what is associated with task delays; build and evaluate a model that predicts, when a task is created, whether it will finish after its applicable deadline; suggest a deadline for new tasks.

---

## 2. Data

- `data/raw/To-Do List DataSet - Sheet1.csv`: 5,000 tasks created in 2025, 21 columns (task dates, priority, recurrence, category, task name, shift details, completion and delay columns).
- Target: `is_delayed` = completed after the **final** deadline (the shifted date if the deadline moved, else the original due date). Defined by the course.

---

## 3. Scope

### 3.1 In scope
- Data audit, features tagged by when each is known, exploration of what drives delay.
- A delay model at creation time (Model A) and one with shift inputs (Model B).
- Deadline suggestions (Rule A, Rule B).
- A Python scoring function and a browser viewer that runs the model.
- A 1–2 page course report.

### 3.2 Out of scope
- Clustering (DA-04), notebooks (RP-04), the real to-do app (VW-01).

---

## 4. Hypotheses (as run)

| ID | Hypothesis | How it was tested | Pass rule (as judged) |
|---|---|---|---|
| H-01 | The data is internally consistent | Every derived column recomputed from the raw dates | No mismatch beyond a documented rule |
| H-02 | Delay depends on a few creation-time columns | Chi-square / Mann-Whitney tests, Cramér's V, partial correlations | Clear drivers found; the rest shown to add nothing |
| H-03 | Delay can be predicted at creation time | Baselines, logistic regression, decision tree, random forest, gradient boosting; 5-fold CV on 80%, one test on 20% | Test AUC clearly above baselines; recall near the 90% CV target |
| H-04 | Deadline-shift inputs improve the prediction | Model B vs Model A on the same split | A meaningful gain in AUC or recall |
| H-05 | A suggested deadline can be met by most tasks | Rule A (P80 duration) on test tasks | ≥ 80% of test tasks finish by it |
| H-06 | A task's own history improves the suggestion | History blended into Rule A, three match keys | Lower error than without history |
| H-07 | The browser engine gives the same answers as Python | Exported test cases re-computed in JavaScript | All cases match |

---

## 5. Folder layout (exception)

This experiment keeps its original internal layout: scripts and outputs together in `analysis/` (with `figures/` and `models/`), and the course report as `EXP-001_REPORT.md`. Later experiments follow the layout in the repo's `CLAUDE.md`. The report predates the report template.

| Item | Where |
|---|---|
| Scripts, run in order | `analysis/01_data_audit.py` … `analysis/07_export_model_pack.py`, shared class in `analysis/model_utils.py` |
| Outputs | `analysis/*.csv`, `analysis/figures/`, `analysis/models/` |
| Model pack for the viewer | written by `07_export_model_pack.py` to `viewer/` |
| Report | `EXP-001_REPORT.md` |

---

## 6. Results in brief

Full detail in `EXP-001_REPORT.md` and the outputs.

| ID | Result |
|---|---|
| H-01 | PASS. One rule: same-day completions recorded as 1 day |
| H-02 | PASS. Lead time, priority and recurrence; nothing else |
| H-03 | PASS. Logistic regression, test AUC 0.935, recall 87%, precision 72% |
| H-04 | FAIL. Model B AUC 0.936 vs 0.935 |
| H-05 | PASS. 83% of test tasks finished by Rule A's date (users' own dates: 50%). Caveat: tasks given longer deadlines took longer (~1.5 days per extra day) |
| H-06 | FAIL. Every match key made the estimate worse |
| H-07 | PASS. 240 of 240 cases match |
