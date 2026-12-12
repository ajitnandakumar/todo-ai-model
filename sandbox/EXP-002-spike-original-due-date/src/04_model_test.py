"""H-03 (test part) and H-04: fit logistic regression on the 4,000 training tasks, score the 1,000 test
tasks once at the cut-off fixed in script 03 (R-03). Calibration check.
Run from the repo root:  python sandbox/EXP-002-spike-original-due-date/src/04_model_test.py
"""
import sys
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.metrics import brier_score_loss
from sklearn.pipeline import Pipeline

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

warnings.filterwarnings("ignore")
cut_file = C.OUT / "h03_cutoff.csv"
if not cut_file.exists():
    raise SystemExit("Run 03_model_cv.py first: the cut-off must be fixed before the test set is scored (R-03).")
cutoff = float(pd.read_csv(cut_file)["cutoff"].iloc[0])

df = C.add_inputs(C.load())
tr_i, te_i, _ = C.split(df)
train, test = df.iloc[tr_i], df.iloc[te_i].reset_index(drop=True)
y_tr, y_te = train[C.TARGET].values, test[C.TARGET].values
model = Pipeline([("prep", C.prep()), ("clf", clone(C.estimators()["Logistic regression"]))]).fit(train, y_tr)
p = model.predict_proba(test)[:, 1]

# ---- H-03 test result
m = C.metrics(y_te, p, cutoff)
t = pd.DataFrame([{"model": "Logistic regression (new target)", **m}])
t.to_csv(C.OUT / "h03_test_results.csv", index=False, float_format="%.4f")
pd.set_option("display.width", 220)
print(t.round(4).to_string(index=False))

cvr = pd.read_csv(cut_file).iloc[0]
auc_ok, rec_ok, cv_ok = m["roc_auc"] >= 0.90, m["recall"] >= 0.85, cvr["gap_to_best"] <= 0.005
print(f"H-03 test AUC >= 0.90: {auc_ok} | test recall >= 85%: {rec_ok} | CV AUC within 0.005 of best: {cv_ok} "
      f"(best {cvr['best_algorithm']}, gap {cvr['gap_to_best']:.4f})")

# ---- H-04 calibration: 10 groups of equal size, sorted by predicted probability
order = np.argsort(p, kind="stable")
groups = np.array_split(order, 10)
cal = pd.DataFrame([{"group": i + 1, "n": len(g), "predicted_share": p[g].mean(), "actual_share": y_te[g].mean(),
                     "abs_gap": abs(p[g].mean() - y_te[g].mean())} for i, g in enumerate(groups)])
cal.to_csv(C.OUT / "h04_calibration.csv", index=False, float_format="%.4f")
print(cal.round(4).to_string(index=False))
brier = pd.DataFrame([
    {"measure": "Brier score, model (test)", "value": brier_score_loss(y_te, p)},
    {"measure": "Brier score, reference: constant training late rate (test)",
     "value": brier_score_loss(y_te, np.full(len(y_te), y_tr.mean()))},
    {"measure": "Largest group gap", "value": cal["abs_gap"].max()}])
brier.to_csv(C.OUT / "h04_brier.csv", index=False, float_format="%.4f")
print(brier.round(4).to_string(index=False))
print("H-04 every gap <= 0.10:", bool((cal["abs_gap"] <= 0.10).all()))

# ---- predictions for script 05
out = pd.DataFrame({"Task ID": test["Task ID"], "Priority": test["Priority"], "Repeated Task": test["Repeated Task"],
                    "allocated_lead_days": test["allocated_lead_days"], "lead_sq": test["lead_sq"],
                    "lead_x_priority": test["lead_x_priority"], "is_shifted": test["is_shifted"],
                    "is_delayed": test["is_delayed"], "late_vs_original": y_te,
                    "p_late": p, "pred": (p >= cutoff).astype(int)})
out.to_csv(C.OUT / "test_predictions.csv", index=False, float_format="%.6f")

fig, ax = plt.subplots(figsize=(5, 5))
ax.plot([0, 1], [0, 1], "--", color="grey", label="perfect")
ax.plot(cal["predicted_share"], cal["actual_share"], "o-", label="10 groups of 100 tasks")
ax.set_xlabel("Predicted share late"); ax.set_ylabel("Actual share late")
ax.set_title("Calibration on test tasks"); ax.legend(); fig.tight_layout()
fig.savefig(C.OUT / "fig_calibration.png", dpi=120)
print("Wrote outputs/h03_test_results.csv, h04_calibration.csv, h04_brier.csv, test_predictions.csv, fig_calibration.png")
