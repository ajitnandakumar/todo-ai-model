# To-do AI Model — Decisions

| Field | Value |
|---|---|
| Version | v0.2 |
| Date | 2026-12-12 |
| Owner | The Human (decides) |
| Source | Back-filled from the first docs session (2026-11-14 to 2026-12-11), which did EXP-001 before this repo existed |

## How to use this file

- **Purpose:** the record of decisions made in Human–AI discussions, so none is lost in long sessions. Each entry: what was decided, why, status, evidence. Specs are written from it. Coding sessions don't read it.
- **Status:** `Decided` = agreed; don't reopen without a reason. `Proposed` = suggested, awaiting evidence. `Open` = to decide. `Superseded by <ID>` = replaced; the row stays.
- **Evidence:** an experiment and the part of its report (`EXP-001` phase or file), or `Judgement`.
- **IDs** are stable and never reused. Prefixes: `DA` data, `ML` delay model, `DL` deadline and finish date, `VW` viewer, `RP` repo and process.
- Status and next steps are in `progress.md`, which refers to decisions by ID only.

---

## 1. Data

| ID | Decision | Why | Status | Date | Evidence |
|---|---|---|---|---|---|
| DA-01 | The dataset (5,000 tasks created in 2025, 21 columns) is internally consistent and used as is. Treated as **probably synthetic** | Every derived column matches the raw dates. Synthetic signs: perfectly balanced categories, flat monthly volume, lateness capped at ±5 days, timing never matters | Decided | 2026-11-14 | EXP-001 phase 1 (`01_data_audit.py`) |
| DA-02 | The text value `None` in `Repeated Task` and `Shift Reason` is a category ("not repeated", "not shifted"), not missing data | Read as missing by default, it produced false audit failures | Decided | 2026-11-14 | EXP-001 phase 1 |
| DA-03 | Every column is tagged by **when it is known**: at creation, after a deadline shift, or only after completion. Outcome columns (`Date Completed`, `Actual Complete Date`, `completion_difference_days`, `actual_duration_days`, `is_delayed`, `delay_status`) are never model inputs | Using outcome columns would leak the answer and give a useless model | Decided | 2026-11-14 | EXP-001 phase 2 (`feature_dictionary.csv`) |
| DA-04 | **No clustering; one model for all tasks** | No natural clusters beyond priority, repeat and lead time (silhouette 0.04–0.15 with task attributes); subgroups (category, verb, component, task number, quarter) don't change the delay pattern (likelihood-ratio tests p ≥ 0.07). No column identifies a person. Chosen by the Human | Decided | 2026-11-14 | EXP-001 (cluster check, after phase 3) |
| DA-05 | Inputs used: **priority, recurrence, days to the original due date**. Category, task name (verb, component), calendar, workload and task history are not used | All tested; none adds anything once the three are known (Cramér's V ≤ 0.06; partial correlations ≈ 0); a model with all creation-time columns scored slightly worse | Decided | 2026-11-14 | EXP-001 phases 3, 4 |

## 2. Delay model

| ID | Decision | Why | Status | Date | Evidence |
|---|---|---|---|---|---|
| ML-01 | Predict **when the task is created** (Model A). A second model with deadline-shift inputs (Model B) is kept for comparison and for re-scoring after a shift | Creation time is when the prediction is useful. Model B adds almost nothing (test AUC 0.936 vs 0.935): shifted tasks were already the risky ones | Decided | 2026-11-14 | EXP-001 phase 4 |
| ML-02 | Target in EXP-001: official `is_delayed` = completed after the **final** (possibly moved) deadline. Lateness vs the original due date reported as a side analysis | The assignment defines delay this way | Superseded by ML-07 | 2026-11-14; superseded 2026-12-12 | EXP-001 phase 4 |
| ML-03 | **Stratified random 80/20 split**; stratified 5-fold cross-validation on the 80% for model choice and cut-off; the 20% used once. A Jan–Sep / Oct–Dec time split run only as a robustness check | Stratifying keeps the delayed share equal in both sets. Chosen by the Human over a time split | Decided | 2026-11-14 | EXP-001 phase 4 |
| ML-04 | **Recall first:** the flag cut-off is the highest that still catches 90% of delays in cross-validation | Missing a real delay is worse than a false alarm. Chosen by the Human | Decided | 2026-11-14 | EXP-001 phase 4 |
| ML-05 | **Logistic regression** on priority, recurrence, lead days, lead², lead × priority. Test: AUC 0.935, recall 87%, precision 72% | Decision tree, random forest and gradient boosting scored the same (AUC 0.939–0.946 in CV); logistic regression is the simplest, explainable, and a formula that runs anywhere. A lookup table (priority × lead band × repeat) nearly matches (AUC 0.927) but gives no answer for unseen combinations | Decided | 2026-11-14 | EXP-001 phase 4 (`model_cv_results.csv`, `model_test_results.csv`) |
| ML-06 | Known weak spot: delays of **High-priority** tasks are caught only 46% of the time | They are rarely late (16%), so the model rarely flags them | Decided (accepted, reported) | 2026-11-14 | EXP-001 phase 4 (`model_error_analysis.csv`) |
| ML-07 | Measure delay against the **original Due Date** (the person's own estimate and commitment), not the final deadline | Moving a deadline hides lateness: 93% of shifted tasks missed their original date, but only 48% count as delayed. The product question is "will my estimate hold?". Raised by the Human. **EXP-002 (2026-12-12):** the target is consistent (H-01: equals `is_delayed` for unshifted tasks, never lower for shifted ones; 48.4% late); the same three columns drive it (H-02); logistic regression on the same inputs reaches test AUC 0.895 (95% interval 0.875–0.914), recall 88%, precision 74% (H-03 FAIL against a 0.90 rule set in advance; the miss is within noise); its probabilities are calibrated (H-04). EXP-001's model ranks these tasks as well (AUC 0.893; H-05 FAIL, gain +0.002) but its probabilities understate the risk (mean 0.365 vs 0.496 actual), so only a model trained on this target can show "chance your date is missed". **Decided on the target, not on a better ranking:** the question users ask is whether their own date holds, and the retrained model answers it with honest percentages. Alternatives: keep ML-02 (rejected: hides 597 extended tasks that missed the person's date); keep EXP-001's model with the new label (rejected: understates risk by 13 points on average). The overall FAIL of EXP-002 comes from pass bars, not from a defect. Decided by the docs session under the Human's standing instruction (2026-12-12) | Decided | 2026-12-11; decided 2026-12-12 | EXP-002 (H-01 to H-06, Observations) |
| ML-08 | The delay model for the viewer and later experiments is **EXP-002's logistic regression** (target ML-07, cut-off 0.338, recall-first per ML-04). Known limits: it flags 59% of tasks (about half of all tasks are late); it catches 81% of tasks whose deadline is later moved (H-06 FAIL against 90%) and 95% of the rest | Same inputs and method as ML-05; its probabilities match the new target (H-04). The flag is weakly selective because the base rate is ~50%: the percentage is more useful to show than the yes/no flag. Decided by the docs session under the Human's standing instruction | Decided | 2026-12-12 | EXP-002 (H-03, H-04, H-06) |

## 3. Deadline and finish date

| ID | Decision | Why | Status | Date | Evidence |
|---|---|---|---|---|---|
| DL-01 | **Rule A:** suggested deadline = the day by which 80% of past tasks with the same priority and recurrence finished (P80 of actual duration) | 83% of test tasks finished by it, vs 50% by the dates users set | Decided (EXP-001); to be replaced by DL-04 | 2026-11-14 | EXP-001 phase 5 |
| DL-02 | **Rule B:** the longest deadline (3–21 days) at which the model's delay risk is ≤ 20%. Shown beside Rule A with a conflict note where they disagree (7 of 20 priority × recurrence combinations) | In the data, each extra day of deadline goes with about 1.5 more days of work, so Rule A deadlines are often overrun. Actual rates: Medium one-off never below ~25% risk; Low one-off late 100% at every deadline 6–21 days. Chosen by the Human ("show both") | Decided (EXP-001); to be replaced by DL-04 | 2026-11-14 | EXP-001 phases 5, 6 (`deadline_rules_comparison.csv`) |
| DL-03 | A task's own history is **shown as context only** ("similar past tasks took X days"), not used to set the deadline | Blending it in made estimates worse for every match key tried (exact name, verb + component, with priority and repeat) | Decided | 2026-11-14 | EXP-001 phase 5 (`deadline_history_test.csv`) |
| DL-04 | **Two dates, the person's date first:** a *target date* (the person's own, kept tight) with its delay risk, and a *plan-for date* = the day by which 80% of similar past tasks finished (same priority, same recurrence, deadline within ±1 day). Don't push a later date when the risk is low. Warn when the date is outside 3–21 days or shorter than such tasks usually take | Rules A and B answered "what deadline should I set?", which the data can't answer (no effort information; the deadline itself changes how long work takes). "If I miss my date, when will I finish?" it can answer by counting. The viewer's old advice told the Human to add 14 days to a 4%-risk date. Agreed with the Human | Proposed | 2026-12-11 | EXP-001 (Medium one-off, 12 days: 62% late, median finish day 14, 80% by day 17); to build in EXP-003 |
| DL-05 | Finish-date estimates use **counting** (percentiles of similar past tasks), not an ML model, while the inputs stay at three | Gradient-boosting quantile regression scored the same (P80 error 0.630 vs 0.629). Switch to an ML model if more inputs are added (effort, owner) | Decided | 2026-11-14; confirmed 2026-12-11 | EXP-001 phase 5 (`deadline_cv_results.csv`) |
| DL-06 | **Conclusion:** the data is enough to flag the risk of a chosen deadline (3–21 days); it is not enough to say how long a task needs | No effort, size or owner columns; durations follow the deadline given | Decided | 2026-12-11 | EXP-001 phases 3, 5 |

## 4. Viewer

| ID | Decision | Why | Status | Date | Evidence |
|---|---|---|---|---|---|
| VW-01 | The browser page is a **model viewer**, not the product. **One shared viewer** (`viewer/`) loads a model pack exported by any experiment. The real to-do app is built in another repo | One viewer built once; experiments compared in it. Alternatives: a UI per experiment (duplication), no UI (results can't be seen). Chosen by the Human (Option B) | Decided | 2026-12-11 | Judgement |
| VW-02 | The model runs **in the browser as a formula**: the experiment exports logistic-regression weights and its tables to a JSON model pack; a small JavaScript engine evaluates it; a self-test proves it gives the same answers as Python | No server needed; models swap by loading a pack. A pre-computed lookup grid was rejected by the Human. A new model type needs one new evaluator in the engine | Decided | 2026-11-14 | EXP-001 (`07_export_model_pack.py`; viewer self-test 240/240) |
| VW-03 | The viewer's advice must follow DL-04 (the person's date first) | It currently pushes later dates even when the person's date is low-risk | Open | 2026-12-11 | Human's test in the viewer (High, one-off, 2 days: 4% risk, advised +14 days) |

## 5. Repo and process

| ID | Decision | Why | Status | Date | Evidence |
|---|---|---|---|---|---|
| RP-01 | Public GitHub repo `todo-ai-model`; the dataset is included. Licence to be chosen | Chosen by the Human | Decided; licence Open | 2026-12-11 | Judgement |
| RP-02 | Layout modelled on the Human's Trio repo, lighter: root `CLAUDE.md`, `docs/`, `sandbox/EXP-nnn-…`, `viewer/`, `setup/`, `data/raw/`. No method log, no reviewer loop. Restructured **in place**, with relative paths only; moved or cloned elsewhere only if the current folder causes a problem | Keeps the current session working during the restructure; relative paths make a later clone safe | Decided | 2026-12-11 | Judgement |
| RP-03 | Sessions: this docs session at the root decides and writes specs; linked coding sessions (Sonnet; medium effort for setup and viewer work, high for model work) build from a spec, one at a time | Keeps the long discussion context out of coding; specs carry what a fresh session needs | Decided | 2026-12-11 | Judgement |
| RP-04 | Python scripts, no notebook. Reports short and practical (1–2 pages for the course report) | The course is practical, not academic | Decided | 2026-11-14 | Judgement |
