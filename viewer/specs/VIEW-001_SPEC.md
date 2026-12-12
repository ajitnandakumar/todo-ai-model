# VIEW-001 — Viewer shows the two-date advice — Spec

| Field | Value |
|---|---|
| Version | v0.2 |
| Date | 2026-12-12 |
| Status | Iteration 1: **ready to build** |
| Owner | The Human (decides) |
| Branch | `viewer/advice` |
| Location | `viewer/` |
| Implements decisions | VW-01, VW-02, VW-03, ML-07, ML-08, DL-04, DL-05, DL-07 (`docs/decisions.md`; the coding session does not read it) |
| Coding session | Sonnet, high effort, started at the repo root, working in `viewer/` |

---

## 0. How to read this spec

- Iterations, IDs and "superseded" work as in the experiment specs: a later iteration is a new section at the end; IDs are never reused.
- **Builder instruction:** implement the iteration named in the Status field. Every item not marked superseded must pass.

---

## 1. Objective

The browser model viewer (`viewer/`) today shows EXP-001's model: delay against the *final* deadline, and two deadline suggestions (Rule A, Rule B) that can push a later date even when the person's own date is low-risk. Replace that with the results of EXP-002 and EXP-003:

- **Will I finish by my date?** The chance of missing the person's own **original** due date (EXP-002 model).
- **If not, when?** The plan-for date and likely finish (EXP-003), with EXP-003's advice rules.

The person's date stays the target. Behaviour must equal EXP-003's `advise()` exactly.

---

## 2. Context (read first)

- **Viewer today** (`viewer/`): `index.html`, `styles.css`, `app.js` (screens and storage, no model logic), `model-engine.js` (evaluates a model pack: `TaskModel.scoreTask`, `selfTest`), `model-pack.json` + `model-pack.js` (the same pack; the `.js` embeds it so the page works when opened as a local file), `tests/run-tests.js` (Node parity tests). The pack is produced by `sandbox/EXP-001-…/analysis/07_export_model_pack.py` (pack format 1).
- **EXP-002** (`sandbox/EXP-002-spike-original-due-date/`, read only): logistic regression predicting "completed after the original due date"; inputs `Priority`, `Repeated Task` (one-hot, every level kept), `allocated_lead_days`, `lead_sq`, `lead_x_priority` (priority level Low 1 … Urgent 4), scaled; cut-off in `outputs/h03_cutoff.csv` (0.337942); test predictions in `outputs/test_predictions.csv` (`p_late`, 6 decimals).
- **EXP-003** (`sandbox/EXP-003-spike-finish-date/`, read only): `src/advise.py` is the reference behaviour (rules A-00 to A-05 below); `outputs/plan_for_table.csv` holds, for every priority × recurrence × lead 3–21, the fallback level, number of similar tasks, P50, P80 (days from creation; empty when no level reaches 20 tasks) and the model risk.
- **Deadlines change the work:** in this data, tasks given longer deadlines took longer. The viewer must never suggest a longer deadline as the fix.

### 2.1 Advice rules (copied from EXP-003; `advise.py` governs on any difference)

| ID | Case | Output |
|---|---|---|
| A-00 | Due date on or before the creation date, or an unknown priority or recurrence | An error; no estimate |
| A-01 | Always | risk, flagged (risk ≥ cut-off), lead days, likely finish and plan-for dates (or none), fallback level, number of similar tasks |
| A-02 | Lead 1–2 or 22+ days | "This deadline is outside anything in the data, so the estimate cannot be trusted." No dates. The risk is not shown as a trustworthy number (DL-07) |
| A-03 | Lead 3–21, not flagged | "Your date looks realistic." No date in the message |
| A-04 | Lead 3–21, flagged | "You are likely to miss this date. Plan for `<plan-for date>` (80% of similar tasks were done by then). Keep working to your own date." If there is no plan-for date, or it is not after the due date: "You are likely to miss this date. The risk is high." |
| A-05 | Always | The fixed note that the estimate comes from similar past tasks and does not know the work or the person |

---

## 3. Scope

### 3.1 In scope

| ID | Item |
|---|---|
| V-01 | **Pack format 2**, produced by a new script `viewer/tools/export_pack.py` (run from the repo root): the EXP-002 delay model as a formula (intercept, one-hot weights per category, numeric means/scales/weights, cut-off), the EXP-003 plan-for table, the observed lead range (3–21), the A-02 to A-05 message texts, a name, a version (date and time), the source experiments, test metrics (AUC, recall, precision at the cut-off, from the proven test predictions) for the header, and test cases with Python's answers. It writes `viewer/model-pack.json` and `viewer/model-pack.js` |
| V-02 | **Model rebuilt and proven:** the export script fits the model as EXP-002 did (copy the code; do not import EXP-002) and checks its test predictions against EXP-002's `test_predictions.csv` at 6 decimals; it stops if they differ |
| V-03 | **Test cases from the reference:** the export script calls EXP-003's `advise()` (imported read-only from its `src/` folder, as the test oracle) for every priority × recurrence × lead 0–30 (created 2026-01-01; lead 0 expects the A-00 error), and stores risk, flagged, likely finish, plan-for, fallback level, similar count, extrapolated flag and message |
| V-04 | **Engine** (`model-engine.js`): `TaskModel.advise(pack, task)` implementing A-00 to A-05 from the pack, plus `riskCurve` for the chart; `selfTest(pack)` compares every stored test case (risk to 1e-9; every other field exactly). It rejects a pack whose format is not 2 with a clear message. EXP-001's Rule A / Rule B and the shift model are removed |
| V-05 | **New-task panel** (`app.js`, `index.html`, `styles.css`): the due date is needed for advice (no date → a prompt to pick one, and the what-if chart). Shows: the advice message; the risk as a percentage with its band, except under A-02; the likely finish and plan-for dates **only under A-04 with a plan-for date after the due date**, labelled as how similar tasks went (never next to "Your date looks realistic."); the A-05 note; the number of similar tasks. The what-if chart shows risk by deadline length with the 3–21 range shaded and a marker for the chosen date; moving the slider sets the due date. Rule A / Rule B cards, the conflict callout, the shift re-score, the name-based similar-task card and the task-name suggestions are removed |
| V-06 | **Task list:** each open task shows its risk (or "outside the data" under A-02) and its plan-for date when flagged. "Move deadline" stays, but records the move as a **missed original date** (no re-score, no shift model); after a move, days left count to the moved date and the card is marked "original date missed". Completed tasks are judged against the **original** due date; "predictions right" compares the flag at creation with "missed the original date" |
| V-07 | **Stored data:** tasks saved by the old viewer are kept and re-scored with the new pack at their creation and original due dates (their stored risk and flag are replaced); a stored pack of format 1 is dropped and the built-in pack used, with a one-line notice |
| V-08 | `viewer/README.md` and `viewer/tests/run-tests.js` updated to the new pack and behaviour |

### 3.2 Out of scope (do NOT build)

- Changes to any experiment folder; new models or rules beyond §2.1.
- A server, a framework, or new dependencies (plain HTML, CSS and JavaScript as today; Python only for the export).
- Anything not in §3.1. **If something seems missing, ask; do not add.**

---

## 4. Acceptance criteria

All are **tested** unless marked. Commands run from the repo root in PowerShell.

| ID | Title | Pass when |
|---|---|---|
| AC-01 | Export | `python viewer/tools/export_pack.py` exits 0, prints no absolute path, and writes both pack files with format 2 |
| AC-02 | Model proven | The export's V-02 check reports 1,000 of 1,000 test predictions equal to EXP-002's at 6 decimals |
| AC-03 | Engine parity | `node viewer/tests/run-tests.js` reports every test case matching (600 + the lead-0 cases) and `ALL TESTS PASSED` |
| AC-04 | Behaviour checks | The Node tests also check: a low-risk in-range task's message has no date; every lead outside 3–21 gets the A-02 message even when flagged; the Human's case (High, one-off, 2 days) gets A-02; a lead of 0 is an error; a format-1 pack is rejected with a clear message |
| AC-05 | Viewer opens (checked by the docs session) | Served by `.claude/launch.json`, the page loads with no console error and its self-test badge shows every case matching |
| AC-06 | Screens (checked by the docs session) | In the browser: a flagged task shows the A-04 message with a plan-for date; a low-risk task shows "Your date looks realistic." with no date; a 2-day deadline shows the A-02 message and no trusted percentage; no Rule A / Rule B text remains; moving a deadline records it as a missed original date; completing a task judges it against the original date |
| AC-07 | Old data | A task list saved by the old viewer loads without error and is re-scored; a stored format-1 pack is replaced by the built-in one with a notice |
| AC-08 | No personal data | No absolute path, personal name or email in any file under `viewer/` |

---

## 5. Build steps

Proposed order; the plan may change it, with a reason. Stop after each with evidence; fill `VIEW-001_REPORT.md` in each step's commit.

0. **Plan:** gaps in this spec; the pack format 2 layout; how the engine mirrors `advise()` (date handling, rounding, empty plan-for); the step list. Save the approved plan as `viewer/specs/VIEW-001_PLAN.md` (`Status: active` and "The spec governs on any conflict. In case of conflict stop and raise it with the human." at the top).
1. Export script and pack (V-01 to V-03): AC-01, AC-02.
2. Engine and tests (V-04, V-08 tests): AC-03, AC-04.
3. Screens and stored data (V-05 to V-07, V-08 README): AC-07, AC-08; the docs session then runs AC-05 and AC-06.

---

## 6. Assumptions

| # | Item |
|---|---|
| AS-01 | Dates are whole days in the browser's local calendar, as today (the engine works in UTC days). |
| AS-02 | The model and table describe probably synthetic data; the viewer's footer says so (it already does). |

---

## Change history

| Version | Date | Change |
|---|---|---|
| v0.2 | 2026-12-12 | Changed in place after plan review, before any build (docs session, under the Human's standing instruction): dates shown only under A-04; name-based similar tasks and name suggestions removed; old tasks re-scored; after a move, days left follow the moved date; test metrics in the pack |
| v0.1 | 2026-12-12 | Initial spec |
