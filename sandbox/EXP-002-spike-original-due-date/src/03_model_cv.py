"""H-03 (cross-validation part): baselines and four algorithms on the 4,000 training tasks only (R-02).
Fixes the R-03 cut-off for logistic regression and saves it for script 04.
Run from the repo root:  python sandbox/EXP-002-spike-original-due-date/src/03_model_cv.py
"""
import sys
import warnings
from pathlib import Path

import pandas as pd
from sklearn.base import clone
from sklearn.model_selection import StratifiedKFold, cross_val_predict
from sklearn.pipeline import Pipeline

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

warnings.filterwarnings("ignore")
df = C.add_inputs(C.load())
tr_i, _, _ = C.split(df)
train = df.iloc[tr_i].reset_index(drop=True)
y = train[C.TARGET].values
cv = StratifiedKFold(5, shuffle=True, random_state=C.SEED)
print(f"Train {len(train)} tasks, late share {y.mean():.3f}")

rows, oof = [], {}
# Baseline 1: always "not late"
rows.append({"model": "Baseline: always 'not late'", **C.metrics(y, y * 0 + 1e-9, 0.5)})

# Baseline 2: lookup table of the training late rate per Priority x lead band x recurring
cell = ["Priority", "lead_band", "is_repeated_flag"]
p_lk = pd.Series(0.0, index=train.index)
for a, b in cv.split(train, y):
    rates = train.iloc[a].groupby(cell)[C.TARGET].mean()
    p_lk.iloc[b] = (train.iloc[b].join(rates.rename("r"), on=cell)["r"].fillna(y[a].mean()).values)
oof["lookup"] = p_lk.values
rows.append({"model": "Baseline: lookup table (priority x lead band x recurring)",
             **C.metrics(y, p_lk.values, C.recall_threshold(y, p_lk.values))})

# Four algorithms, same inputs
for name, est in C.estimators().items():
    pipe = Pipeline([("prep", C.prep()), ("clf", clone(est))])
    p = cross_val_predict(pipe, train, y, cv=cv, method="predict_proba")[:, 1]
    oof[name] = p
    rows.append({"model": name, **C.metrics(y, p, C.recall_threshold(y, p))})

res = pd.DataFrame(rows)
res.to_csv(C.OUT / "h03_cv_results.csv", index=False, float_format="%.4f")
pd.set_option("display.width", 220)
print(res[["model", "roc_auc", "pr_auc", "brier", "cutoff", "precision", "recall", "f1", "flagged_share"]]
      .round(4).to_string(index=False))

algos = res[res["model"].isin(C.estimators().keys())]
best = algos.loc[algos["roc_auc"].idxmax()]
lr_auc = float(algos.loc[algos["model"] == "Logistic regression", "roc_auc"].iloc[0])
gap = float(best["roc_auc"]) - lr_auc
print(f"\nBest algorithm by CV AUC: {best['model']} ({best['roc_auc']:.4f}); "
      f"logistic regression {lr_auc:.4f}; gap {gap:.4f} -> {'within' if gap <= 0.005 else 'OUTSIDE'} 0.005")

cut = C.recall_threshold(y, oof["Logistic regression"])
pd.DataFrame([{"model": "Logistic regression", "target_recall": C.TARGET_RECALL, "cutoff": cut,
               "cv_recall_at_cutoff": float(res.loc[res["model"] == "Logistic regression", "recall"].iloc[0]),
               "cv_auc": lr_auc, "best_algorithm": best["model"], "best_cv_auc": float(best["roc_auc"]),
               "gap_to_best": gap}]).to_csv(C.OUT / "h03_cutoff.csv", index=False, float_format="%.6f")
print(f"R-03 cut-off fixed from CV: {cut:.4f}")
print("Wrote outputs/h03_cv_results.csv, h03_cutoff.csv")
