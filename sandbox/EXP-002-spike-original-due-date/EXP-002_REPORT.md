# EXP-002_REPORT — Delay against the original due date

| Field | Value |
|---|---|
| Template | v0.1 |
| Type | spike |
| Spec | `EXP-002_SPEC.md` v0.1 |
| Iterations | 1 (Iteration 1 executed: steps 1–3 done) |
| Branch | `exp/exp-002` |
| Dates | 2026-12-12 – 2026-12-12 |
| Status | complete; result FAIL (3 of 6 hypotheses fail) |
| Commits | Steps 1, 2 and 3: the commits named "EXP-002 step 1", "EXP-002 step 2" and "EXP-002 step 3" in `git log` |

_(The coding agent writes and updates this report at the end of every step, in that step's commit. The Human and the docs session review it against the outputs before each commit.)_

---

## Summary

_(List every hypothesis from the start; mark one not yet run as "not run", with "—" for Deviation.)_

| ID | Hypothesis | Deviation | Result |
|---|---|---|---|
| H-01 | The new target can be computed from the dates and is consistent with the existing columns | — | PASS |
| H-02 | The same three columns drive the new target | — | PASS |
| H-03 | Logistic regression with EXP-001's inputs predicts the new target well | — | FAIL (test AUC 0.895, rule ≥ 0.90; recall and CV-vs-best parts pass) |
| H-04 | The predicted probabilities can be shown to users as they are | — | PASS |
| H-05 | A model trained on the new target predicts it better than EXP-001's model | — | FAIL (test AUC higher by 0.002, rule ≥ 0.01) |
| H-06 | The model catches the tasks whose deadline was later moved | — | FAIL (recall on shifted tasks 81.1%, rule ≥ 90%) |

## Key numbers

_(The few numbers a reader needs, each with the output file it comes from.)_

| Measure | Value | Source |
|---|---|---|
| Test Task IDs equal EXP-001's (R-01) | yes, 1,000 of 1,000, same order | `outputs/r01_check.csv` |
| Late vs original, all tasks | 48.4% | `outputs/h01_target_check.csv` |
| Late vs original, never shifted | 32.3% (equals `is_delayed` in every row) | `outputs/h01_target_check.csv` |
| Late vs original, shifted | 92.6% | `outputs/h01_target_check.csv` |
| Cramér's V: lead band / recurrence / priority | 0.58 / 0.53 / 0.41 | `outputs/h02_tests.csv` |
| Cramér's V: category / creation month / due weekday | 0.04 / 0.05 / 0.02 | `outputs/h02_tests.csv` |
| Cut-off for logistic regression (fixed from CV, R-03) | 0.338 | `outputs/h03_cutoff.csv` |
| Logistic regression, CV AUC (4,000 train tasks) | 0.919 (best of the four algorithms) | `outputs/h03_cv_results.csv` |
| Logistic regression, test AUC | 0.895 | `outputs/h03_test_results.csv` |
| Logistic regression, test recall / precision | 88.1% / 73.9% | `outputs/h03_test_results.csv` |
| Brier score on test (model / constant late rate) | 0.133 / 0.250 | `outputs/h04_brier.csv` |
| Largest calibration group gap on test | 0.081 | `outputs/h04_calibration.csv` |
| Logistic regression test AUC, 95% interval | 0.875 – 0.914 (includes 0.90) | `outputs/h03_auc_bootstrap.csv` |
| EXP-001 model, AUC on the new target (same 1,000 tasks) | 0.893 | `outputs/h05_comparison.csv` |
| AUC difference, EXP-002 minus EXP-001, 95% interval | +0.002 (−0.002 to +0.007) | `outputs/h05_auc_bootstrap.csv` |
| Recall / precision at own cut-off: EXP-002 model | 88.1% / 73.9% | `outputs/h05_comparison.csv` |
| Recall / precision at own cut-off: EXP-001 model | 73.2% / 82.9% | `outputs/h05_comparison.csv` |
| Recall on shifted tasks: EXP-002 model / EXP-001 model | 81.1% / 63.0% | `outputs/h06_recall_by_shift.csv` |

---

## Experiment details

_(Add a hypothesis's section when it is run, in ID order. If run more than once, label each run in Observation (Run 1, Run 2, …); the Result names the run that counts and why.)_

### H-01 — The new target can be computed from the dates and is consistent with the existing columns

- **Procedure:** `src/01_target_check.py` computes `late_vs_original` (1 when `Date Completed` is after `Due Date`) for all 5,000 tasks and compares it with `is_delayed` and `is_shifted`. The same script runs the R-01 split and Task ID check, and prints package versions against `requirements.txt` (all six match; Python 3.14.0).
- **Observation** (source `outputs/h01_target_check.csv`, `outputs/r01_check.csv`):
    - 3,663 tasks never shifted, 1,337 shifted.
    - Never-shifted tasks where the new target differs from `is_delayed`: 0.
    - Rows where the new target is lower than `is_delayed`: 0.
    - 597 shifted tasks are late against the original date but not delayed against the final deadline.
    - Late share: overall 48.4%, never shifted 32.3%, shifted 92.6%. `is_delayed` share: overall 36.5%, shifted 47.9%.
    - R-01: the 1,000 test Task IDs equal EXP-001's, as a set and in the same order.
    - Note: R-01 stratifies on `is_delayed`, not on the new target, so the late share differs slightly between train (48.1%) and test (49.6%).
- **Result: PASS.** Both pass conditions hold.

### H-02 — The same three columns drive the new target

- **Procedure:** `src/02_drivers.py`, on all 5,000 tasks (agreed: description, not model choice). Chi-square test (no continuity correction) and Cramér's V per column; significance limit 0.05 / 6 = 0.0083.
- **Observation** (source `outputs/h02_tests.csv`, group rates in `outputs/h02_group_rates.csv`, chart `outputs/fig_late_by_lead_priority.png`):

| Column | Levels | Cramér's V | p-value | Significant | Rule |
|---|---|---|---|---|---|
| Priority | 4 | 0.408 | 3e-180 | yes | V ≥ 0.30: met |
| Repeated Task | 5 | 0.533 | 2e-306 | yes | V ≥ 0.30: met |
| Lead band | 4 | 0.584 | ~0 | yes | V ≥ 0.30: met |
| Category | 8 | 0.042 | 0.26 | no | V < 0.10: met |
| Creation month | 12 | 0.054 | 0.20 | no | V < 0.10: met |
| Due-date weekday | 7 | 0.018 | 0.96 | no | V < 0.10: met |

- Late rate by lead band: 3–5 days 7.9%, 6–9 days 34.3%, 10–14 days 69.6%, 15+ days 97.0%.
- Late rate by priority: Urgent 13.0%, High 30.1%, Medium 46.0%, Low 79.6%.
- Late rate by recurrence: Daily 11.5%, Weekly 15.2%, Bi-weekly 33.3%, Monthly 34.0%, not repeated 72.0%.
- The chart shows that within every priority the late rate rises with lead time. It has no Urgent point in the 15+ band.
- **Result: PASS.** All six columns meet their rule.

### H-03 — Logistic regression with EXP-001's inputs predicts the new target well

- **Procedure:** `src/03_model_cv.py` runs 5-fold stratified CV (seed 42, stratified on the new target) on the 4,000 training tasks only (R-02). It runs two baselines and four algorithms, all with the same five inputs (`Priority`, `Repeated Task`, `allocated_lead_days`, `lead_sq`, `lead_x_priority`) and EXP-001's algorithm settings. For each, the cut-off is the highest probability with CV recall ≥ 90% (R-03). The logistic regression cut-off is saved to `outputs/h03_cutoff.csv`. `src/04_model_test.py` refuses to run without that file, fits logistic regression on the 4,000 training tasks and scores the 1,000 test tasks once at that cut-off.
- **Observation (CV)** (source `outputs/h03_cv_results.csv`):

| Model | CV AUC | Cut-off | Precision | Recall |
|---|---|---|---|---|
| Baseline: always "not late" | 0.500 | — | 0 | 0 |
| Baseline: lookup table | 0.911 | 0.331 | 0.729 | 0.901 |
| Logistic regression | 0.919 | 0.338 | 0.756 | 0.900 |
| Decision tree | 0.913 | 0.355 | 0.741 | 0.900 |
| Random forest | 0.914 | 0.360 | 0.746 | 0.900 |
| Gradient boosting | 0.916 | 0.336 | 0.747 | 0.900 |

- Logistic regression has the best CV AUC of the four algorithms (gap to best 0.000, so within the 0.005 limit; source `outputs/h03_cutoff.csv`).
- **Observation (test)** (source `outputs/h03_test_results.csv`): AUC 0.895; recall 88.1% (437 of 496 late tasks caught); precision 73.9%; 59.1% of tasks flagged; 154 false alarms, 59 missed.
- **Pass conditions:** test AUC ≥ 0.90: **not met** (0.895, short by 0.005). Test recall ≥ 85%: met (88.1%). CV AUC within 0.005 of the best algorithm: met.
- **Result: FAIL.** The rule was set before the run (A-02) and one of its three conditions is missed by 0.005. Under O-01 the docs session and the Human decide what this means for ML-07. The test AUC is below the CV AUC (0.895 against 0.919) on 1,000 tasks; this experiment did not measure how much of that gap is chance, so it is not claimed to be.

- **Report-only context (agreed after step 2; not a pass criterion):** `src/05_compare.py` resamples the 1,000 test tasks 2,000 times (seed 42) and gives a 95% interval for the test AUC of 0.875 – 0.914 (source `outputs/h03_auc_bootstrap.csv`). This interval includes 0.90. The result stays FAIL: the rule was set before the run and is not changed afterwards.

### H-04 — The predicted probabilities can be shown to users as they are

- **Procedure:** `src/04_model_test.py`: Brier score on the test tasks, and predicted against actual late share in 10 groups of 100 tasks sorted by predicted probability.
- **Observation** (source `outputs/h04_calibration.csv`, `outputs/h04_brier.csv`, chart `outputs/fig_calibration.png`):
    - Brier score 0.133. For context, a model that always predicts the training late rate (48.1%) scores 0.250 on the same tasks. This reference row was added to make the Brier score readable (see Deviations).

| Group | Predicted share | Actual share | Gap |
|---|---|---|---|
| 1 | 0.016 | 0.00 | 0.016 |
| 2 | 0.040 | 0.08 | 0.040 |
| 3 | 0.113 | 0.17 | 0.057 |
| 4 | 0.264 | 0.28 | 0.016 |
| 5 | 0.399 | 0.44 | 0.041 |
| 6 | 0.532 | 0.57 | 0.038 |
| 7 | 0.711 | 0.63 | 0.081 |
| 8 | 0.868 | 0.83 | 0.038 |
| 9 | 0.958 | 0.96 | 0.002 |
| 10 | 0.995 | 1.00 | 0.005 |

- Largest gap 0.081 (group 7), below the 0.10 limit. In 6 of the 10 groups the actual share is higher than predicted.
- **Result: PASS.** Every group's gap is ≤ 0.10.

---

### H-05 — A model trained on the new target predicts it better than EXP-001's model

- **Procedure:** `src/05_compare.py` loads EXP-001's saved model (read only) and scores the same 1,000 test tasks against the new target. As a check, its probabilities match EXP-001's saved test predictions to 4 decimals, and its AUC on its own target is 0.935 (script printed output). The test AUC of the two models is compared; the 95% interval of the difference comes from the same 2,000 resamples (seed 42).
- **Observation** (source `outputs/h05_comparison.csv`, `outputs/h05_auc_bootstrap.csv`, chart `outputs/fig_roc_compare.png`):

| Model | Test AUC (new target) | Cut-off | Precision | Recall | Share flagged |
|---|---|---|---|---|---|
| EXP-002 (trained on new target) | 0.8954 | 0.338 | 73.9% | 88.1% | 59.1% |
| EXP-001 (trained on final-deadline target) | 0.8931 | 0.295 | 82.9% | 73.2% | 43.8% |

- AUC difference +0.0024, 95% interval −0.0018 to +0.0069. The interval includes zero and does not reach the 0.01 rule.
- The two models rank tasks almost the same. The recall and precision differ mainly because each cut-off was set for its own target: EXP-001's cut-off was chosen for 90% recall on delay against the final deadline. Cut-offs are not like for like, so the AUC is the fair comparison.
- **Result: FAIL.** The AUC is higher by 0.002, against the rule of at least 0.01.

### H-06 — The model catches the tasks whose deadline was later moved

- **Procedure:** `src/05_compare.py` splits the test tasks by `is_shifted` (group only, not an input) and gives recall at the EXP-002 cut-off. The same table is given for the EXP-001 model, and a 95% Wilson interval for each recall.
- **Observation** (source `outputs/h06_recall_by_shift.csv`):

| Model | Group | Tasks | Late tasks | Caught | Recall | 95% interval |
|---|---|---|---|---|---|---|
| EXP-002 | shifted | 269 | 254 | 206 | 81.1% | 75.8% – 85.4% |
| EXP-002 | never shifted | 731 | 242 | 231 | 95.5% | 92.1% – 97.4% |
| EXP-001 | shifted | 269 | 254 | 160 | 63.0% | 56.9% – 68.7% |
| EXP-001 | never shifted | 731 | 242 | 203 | 83.9% | 78.7% – 88.0% |

- The whole interval for the EXP-002 model on shifted tasks (75.8% – 85.4%) is below 90%.
- **Result: FAIL.** Recall on shifted tasks is 81.1%, against the rule of at least 90%.

## Observations beyond the hypotheses

_(Anything found that is not part of a hypothesis. State its inference and what it means for the model or the viewer. Write "None." if there are none.)_

- **The new target did not make delay easier to rank.** The model trained on the new target and EXP-001's model reach almost the same AUC on the new target (0.895 and 0.893; source `outputs/h05_comparison.csv`). Inference: the extra signal from training on the new target is small; the same three inputs (priority, recurrence, lead time) carry nearly all of it.
- **The flag is weakly selective on this target.** About half of all tasks are late against the original date (49.6% on test), so a flag that catches 88% of them has to flag 59% of tasks, with precision 73.9% (source `outputs/h03_test_results.csv`). Inference: for the app, a probability shown to the user is more useful than a yes/no flag.
- **EXP-001's probabilities understate the risk on the new target.** On the 1,000 test tasks, EXP-001's model predicts a mean late probability of 0.365, while the actual late share on the new target is 0.496. The EXP-002 model's mean prediction is 0.490. Source: EXP-001's model scored on `outputs/test_predictions.csv` (found by the docs session in its step 3 check; re-confirmed here with the same figures). Inference: the two models rank tasks almost the same (H-05), but EXP-001's probabilities understate the risk on the new target. Only the retrained model's probabilities can be read as "chance the original date is missed" (H-04). Implication: if the viewer shows a percentage for the new target, it needs the EXP-002 model, even though the ranking gain is not measurable.
- **Shifted tasks are the weak spot.** Late shifted tasks are missed more often (recall 81.1%) than late never-shifted tasks (95.5%). A shift is not known at creation, so the model cannot see it coming; it only sees the inputs.
- **Lookup table is close to logistic regression.** In CV the plain lookup table (AUC 0.911) is within 0.008 of logistic regression (0.919), and all four algorithms are within 0.006 of each other (source `outputs/h03_cv_results.csv`). Inference: with these inputs, the model type matters little; the information in the inputs sets the limit. For the viewer, a simple table of rates would be nearly as good as the model.
- **Calibration leans slightly low.** On test, the actual late share is above the predicted share in 6 of 10 groups (source `outputs/h04_calibration.csv`), consistent with the test late rate (49.6%) being above the train rate (48.1%). Not tested further.
- **Inputs are tangled.** Priority, recurrence and lead time are strongly tied to each other in this data (the chart shows priority gaps shrinking within a lead band, and Urgent tasks have no 15+ day lead). Their separate effects are not isolated here; the model weighs them together. This is a description, not a finding about causes.

---

## Deviations beyond the hypotheses

_(Deviations from the spec outside its hypotheses. Write "None." if there are none.)_

| Sr No. | Location | Old | New | Reason |
|---|---|---|---|---|
| 1 | H-04 / `outputs/h04_brier.csv` | Brier score alone | Added a reference row: the Brier score of a constant prediction (training late rate) | A Brier score on its own is hard to read. Not a pass criterion |
| 2 | `src/04_model_test.py` | Test set used only to score the model | Also writes `outputs/test_predictions.csv` (test inputs, flags, predicted probability) | Script 05 needs it to score both models on the same tasks (per the approved plan) |
| 3 | `src/05_compare.py` / `outputs/h05_comparison.csv` | Spec's H-05 asks only for AUC, recall and precision | Added a sanity check that EXP-001's model reproduces its own saved predictions (printed, stops on mismatch) | Confirms the model was loaded and fed correctly |
| 4 | `outputs/h06_recall_by_shift.csv` | Recall of the EXP-002 model on shifted tasks | Also the EXP-001 model's recall, the never-shifted group, and 95% Wilson intervals | Context for the 81.1% figure; the pass rule uses only the EXP-002 shifted row |

---

## Verdict

_(Written at the end. The coding agent drafts it; the Human and the docs session review it.)_

**Overall result: FAIL.** Three of six hypotheses pass (H-01, H-02, H-04); three fail (H-03, H-05, H-06). Under the agreed rule the overall result is FAIL if any hypothesis fails.

**How well can delay against the original due date be predicted?** Well, but not as well as the spec's bar. The model, using only priority, recurrence and lead time known at creation, reaches a test AUC of 0.895 (95% interval 0.875 – 0.914), just under the 0.90 rule. It catches 88.1% of late tasks at the cut-off fixed in cross-validation. Its probabilities can be shown as they are (every calibration gap ≤ 0.08). The price is a weak flag: 59% of tasks are flagged, and 73.9% of those are late, because about half of all tasks are late against the original date.

**How does it compare with EXP-001's model?** On this target, not better. EXP-001's model scores AUC 0.893 on the same 1,000 tasks, and the new model's lead is 0.002 (interval −0.002 to +0.007), below the 0.01 rule. Both models rank tasks nearly the same way. The difference in recall and precision comes mostly from where each cut-off sits. The new target is not harder to predict, and training on it does not predict it better.

**What the failures say:**
- H-03: one of three conditions missed, by 0.005 of AUC. The test interval includes 0.90, so the data cannot tell a true miss from chance.
- H-05: no measurable gain from retraining on the new target.
- H-06: the model misses 19% of the late tasks that were later shifted (recall 81.1%, interval 75.8% – 85.4%). The shift happens after creation, so the model cannot see it.

**Limits:** the dataset is probably synthetic (A-01); one split of 1,000 test tasks; pass thresholds are judgement (A-02). What ML-07 becomes (O-01) is for the docs session and the Human to decide; this report does not decide it.
