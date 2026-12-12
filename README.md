# To-do AI Model

Predicting whether a to-do task will finish late, and estimating a realistic finish date, from a dataset of 5,000 tasks. Built as a practical course assignment.

**The course report:** [COURSE_REPORT.md](COURSE_REPORT.md) — findings, the solution and where it can mislead (1–2 pages). EXP-001's own report is the earlier version, kept as it was.

## What's here

| Folder | What it holds |
|---|---|
| `data/raw/` | The dataset (`To-Do List DataSet - Sheet1.csv`), included for course use |
| `sandbox/` | One folder per experiment: spec, code, outputs, report |
| `viewer/` | A browser page that runs the model: the chance of missing your own date, a plan-for date when you're likely to miss it, a what-if chart |
| `docs/` | Plan, status and the decision record |
| `setup/` | Repo setup specs and reports |

## Experiments

| ID | Question | Status |
|---|---|---|
| EXP-001 | What drives delay, and can delay (vs the final deadline) be predicted when a task is created? | Done |
| EXP-002 | Same, measured against the original due date (the person's own estimate) | Done: test AUC 0.895, honest percentages; adopted |
| EXP-003 | "Will I finish by my date? If not, when?" — a realistic finish date | Done: risk of missing your date, plus a plan-for date met by ~85% of tasks; adopted |

Main finding so far: the risk of missing your own due date can be predicted from priority, recurrence and days to the deadline (test AUC 0.895, about half of all tasks miss it). How long a task really needs cannot: the data has no effort information, and tasks given more time took longer.

## Run it (PowerShell)

Python 3 with the packages in `requirements.txt`; Node.js only for the viewer's tests.

```powershell
pip install -r requirements.txt
```

Each experiment's README lists its scripts in run order. To open the viewer, double-click `viewer/index.html`.

## Licence

Not chosen yet.
