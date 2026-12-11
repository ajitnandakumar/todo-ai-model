# Deadline Coach: to-do app demo

A small to-do app that uses the delay model in the browser. No server and no Python are needed to use it.

## Open it
Double-click `index.html`. To share it, send the whole `viewer` folder (zip it). Tasks are saved in each person's own browser.

## Files
| File | What it is |
|---|---|
| `index.html`, `styles.css`, `app.js` | The app screens. These contain no model logic. |
| `model-engine.js` | Computes the model's formula (`TaskModel.scoreTask`) |
| `model-pack.json` | The model: weights, deadline tables, similar-task stats and test cases |
| `model-pack.js` | The same pack, built in so the app works when opened as a local file |
| `tests/run-tests.js` | Checks the JavaScript engine gives the same answers as Python |

## Try a new model
1. Retrain in Python (`sandbox/EXP-001-spike-delay-final-deadline/analysis/04_delay_model.py`, `sandbox/EXP-001-spike-delay-final-deadline/analysis/05_deadline_model.py`).
2. Run `python sandbox/EXP-001-spike-delay-final-deadline/analysis/07_export_model_pack.py` from the repo root. This rewrites `model-pack.json` and `model-pack.js`.
3. Either reload the app (it uses the new built-in pack), or keep the old one and use **Load model pack…** to compare a different `.json`.

The badge at the top shows whether the browser matches Python on every test case.

**Limits:**
- Any **logistic regression** loads without code changes, as long as its inputs are ones the app provides: priority, repeat, lead time and shift details.
- A **different model type** (for example decision trees) needs a new case in `evaluate()` in `model-engine.js`.
- A model that needs a **new input** (for example who the task is assigned to) fails with an error naming that input.

## Test
```bash
node viewer/tests/run-tests.js
```
