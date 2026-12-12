# Deadline Coach: to-do app demo

A small to-do app that uses the delay model and the plan-for advice in the browser. No server and no Python are needed to use it.

For each task it answers: **will I finish by my date?** (the chance of missing your own original due date) and, if not, **when?** (a plan-for date: 80% of similar past tasks were done by then). It never suggests a longer deadline; keep working to your own date. Deadlines outside 3-21 days are outside the data, so no estimate is trusted.

## Open it
Double-click `index.html`. To share it, send the whole `viewer` folder (zip it). Tasks are saved in each person's own browser.

## Files
| File | What it is |
|---|---|
| `index.html`, `styles.css`, `app.js` | The app screens. These contain no model logic. |
| `model-engine.js` | `TaskModel.advise` (mirrors EXP-003's `advise()`), `riskCurve`, `selfTest` |
| `model-pack.json` | The model pack (format 2): delay-model formula, plan-for table, message texts, test cases |
| `model-pack.js` | The same pack, built in so the app works when opened as a local file |
| `tools/export_pack.py` | Builds both pack files from EXP-002 and EXP-003 |
| `tests/run-tests.js` | Checks the JavaScript engine gives the same answers as Python |

## Rebuild the pack
From the repo root:
```powershell
python viewer/tools/export_pack.py
```
It refits the EXP-002 model, stops unless its test predictions equal EXP-002's at 6 decimals, checks the plan-for table against EXP-003's, and writes both pack files with Python's answers as test cases. It needs pandas and scikit-learn.

The badge at the top shows whether the browser matches Python on every test case. **Load model pack...** loads another format-2 `.json` to compare; a pack in another format is refused. A saved pack in the old format 1 is dropped and the built-in one used.

**Limits:**
- Any **logistic regression** pack loads without code changes, as long as its inputs are priority, repeat and lead time.
- A **different model type** needs a new case in `evaluate()` in `model-engine.js`.
- A model that needs a **new input** fails with an error naming that input.

## Old data
Tasks saved by the earlier version are kept and re-scored with the current pack at their creation and original due dates. Completed tasks are judged against the original due date.

## Test
```powershell
node viewer/tests/run-tests.js
```
