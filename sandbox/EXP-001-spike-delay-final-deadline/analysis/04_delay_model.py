"""Phase 4 - Predict whether a task will be delayed (is_delayed).

Decisions (agreed with user):
  * Model A  = creation-time inputs only (main model).
  * Model B  = Model A + deadline-shift inputs (comparison: how much does a shift tell us?).
  * Target   = official is_delayed (late vs FINAL deadline). Side analysis: late vs ORIGINAL due date.
  * Split    = stratified random 80/20; stratified 5-fold CV on the 80% for model comparison
               and threshold choice. The 20% test set is touched once, at the end.
  * Threshold favours recall: missing a real delay is worse than a false alarm.

Outputs (analysis/):
  model_cv_results.csv, model_test_results.csv, model_lr_coefficients.csv,
  model_permutation_importance.csv, model_error_analysis.csv, model_test_predictions.csv,
  models/delay_model_A.joblib, models/delay_model_B.joblib, figures/fig11-fig14

Run from the repo root:  python sandbox/EXP-001-spike-delay-final-deadline/analysis/04_delay_model.py
"""
import json
import warnings
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.calibration import calibration_curve
from sklearn.compose import ColumnTransformer
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.inspection import permutation_importance
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss, confusion_matrix,
                             f1_score, precision_recall_curve, precision_score, recall_score, roc_auc_score,
                             roc_curve)
from sklearn.model_selection import StratifiedKFold, cross_val_predict, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
FIG = HERE / "figures"
MODELS = HERE / "models"
MODELS.mkdir(exist_ok=True)
SEED = 42
TARGET_RECALL = 0.90  # recall-first threshold policy

df = pd.read_csv(HERE / "features.csv", keep_default_na=False, na_values=[""])
df["lead_sq"] = df["allocated_lead_days"] ** 2
df["lead_x_priority"] = df["allocated_lead_days"] * df["priority_level"]
y = df["is_delayed"].values

# ------------------------------------------------------------ feature sets
CORE_CAT = ["Priority", "Repeated Task"]
CORE_NUM = ["allocated_lead_days", "lead_sq", "lead_x_priority"]
EXTRA_CAT = ["Category", "verb", "component"]
EXTRA_NUM = ["created_month", "created_weekday", "due_weekday", "due_on_weekend", "due_crosses_year_end",
             "business_days_lead", "open_tasks_at_creation", "open_tasks_due_before_mine",
             "tasks_created_same_day", "name_hist_delay_rate", "vc_hist_delay_rate", "cat_hist_delay_rate",
             "verb_hist_delay_rate", "comp_hist_delay_rate", "catpri_hist_delay_rate"]
SHIFT_CAT = ["Shift Reason"]
SHIFT_NUM = ["is_shifted", "shift_count", "shift_days", "shift_ratio", "final_lead_days"]

FEATURE_SETS = {
    "A_core": (CORE_CAT, CORE_NUM),
    "A_all_creation": (CORE_CAT + EXTRA_CAT, CORE_NUM + EXTRA_NUM),
    "B_core_plus_shift": (CORE_CAT + SHIFT_CAT, CORE_NUM + SHIFT_NUM),
}


def prep(cat, num):
    return ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore", drop="if_binary"), cat),
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), num),
    ])


ESTIMATORS = {
    "Logistic regression": LogisticRegression(C=1.0, max_iter=5000),
    "Decision tree": DecisionTreeClassifier(max_depth=5, min_samples_leaf=20, random_state=SEED),
    "Random forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=5, n_jobs=-1, random_state=SEED),
    "Gradient boosting": HistGradientBoostingClassifier(learning_rate=0.05, max_iter=300, max_depth=4,
                                                        random_state=SEED),
}

# ------------------------------------------------------------ split
idx_train, idx_test = train_test_split(np.arange(len(df)), test_size=0.2, stratify=y, random_state=SEED)
train, test = df.iloc[idx_train], df.iloc[idx_test]
y_tr, y_te = y[idx_train], y[idx_test]
cv = StratifiedKFold(5, shuffle=True, random_state=SEED)
print(f"Train {len(train)} (delay rate {y_tr.mean():.3f}) | Test {len(test)} (delay rate {y_te.mean():.3f})")


def metrics(y_true, p, thr):
    pred = (p >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    return {"roc_auc": roc_auc_score(y_true, p), "pr_auc": average_precision_score(y_true, p),
            "brier": brier_score_loss(y_true, p), "threshold": thr,
            "accuracy": accuracy_score(y_true, pred), "precision": precision_score(y_true, pred, zero_division=0),
            "recall": recall_score(y_true, pred), "f1": f1_score(y_true, pred),
            "flagged_share": pred.mean(), "tp": tp, "fp": fp, "fn": fn, "tn": tn}


def recall_threshold(y_true, p, target=TARGET_RECALL):
    """Highest threshold that still achieves the target recall (=> best precision at that recall)."""
    prec, rec, thr = precision_recall_curve(y_true, p)
    ok = np.where(rec[:-1] >= target)[0]
    return float(thr[ok].max()) if len(ok) else 0.5


# ------------------------------------------------------------ 1. Baselines (on CV folds of train)
cv_rows, oof = [], {}
p_major = np.zeros(len(train))
cv_rows.append({"model": "Baseline: always 'not delayed'", "features": "-",
                **metrics(y_tr, p_major + 1e-9, 0.5)})

# Rule of thumb: delayed if lead days > X (X chosen on each training fold, for recall >= target)
p_rule = np.zeros(len(train))
for tr_i, va_i in cv.split(train, y_tr):
    lead_tr = train["allocated_lead_days"].values[tr_i]
    cands = sorted(set(lead_tr))
    best = max([c for c in cands if recall_score(y_tr[tr_i], lead_tr > c) >= TARGET_RECALL] or [cands[0]])
    p_rule[va_i] = (train["allocated_lead_days"].values[va_i] > best).astype(float)
cv_rows.append({"model": "Baseline: lead days > X", "features": "lead only", **metrics(y_tr, p_rule, 0.5)})

# Lookup table: historical delay rate of the Priority x lead band x recurring cell
p_lookup = np.zeros(len(train))
cell = ["Priority", "lead_band", "is_repeated"]
for tr_i, va_i in cv.split(train, y_tr):
    rates = train.iloc[tr_i].groupby(cell)["is_delayed"].mean()
    p_lookup[va_i] = train.iloc[va_i].join(rates.rename("r"), on=cell)["r"].fillna(y_tr[tr_i].mean()).values
oof["Lookup table"] = p_lookup
cv_rows.append({"model": "Baseline: lookup table (priority x lead band x repeat)", "features": "core",
                **metrics(y_tr, p_lookup, recall_threshold(y_tr, p_lookup))})

# ------------------------------------------------------------ 2. Models x feature sets (5-fold CV)
pipes = {}
for fs, (cat, num) in FEATURE_SETS.items():
    for name, est in ESTIMATORS.items():
        pipe = Pipeline([("prep", prep(cat, num)), ("clf", clone(est))])
        p = cross_val_predict(pipe, train, y_tr, cv=cv, method="predict_proba")[:, 1]
        oof[(fs, name)] = p
        pipes[(fs, name)] = pipe
        cv_rows.append({"model": name, "features": fs, **metrics(y_tr, p, recall_threshold(y_tr, p))})

cv_res = pd.DataFrame(cv_rows)
cv_res.to_csv(HERE / "model_cv_results.csv", index=False, float_format="%.4f")
pd.set_option("display.width", 200)
print("\n5-FOLD CV ON TRAIN (threshold chosen per model for recall >= %.0f%%)" % (TARGET_RECALL * 100))
print(cv_res[["model", "features", "roc_auc", "pr_auc", "brier", "threshold", "precision", "recall", "f1",
              "flagged_share"]].round(3).to_string(index=False))

# ------------------------------------------------------------ 3. Choose models, fit on full train, test once
# Model A: simplest model within 0.005 AUC of the best creation-time model (prefer explainable).
a_rows = cv_res[cv_res["features"].isin(["A_core", "A_all_creation"])]
best_auc = a_rows["roc_auc"].max()
simplicity = ["Logistic regression", "Decision tree", "Gradient boosting", "Random forest"]
fs_order = ["A_core", "A_all_creation"]
cands = a_rows[a_rows["roc_auc"] >= best_auc - 0.005].copy()
cands["rank"] = cands["model"].map(simplicity.index) * 10 + cands["features"].map(fs_order.index)
pick_A = cands.sort_values("rank").iloc[0]
b_rows = cv_res[cv_res["features"] == "B_core_plus_shift"]
pick_B = b_rows[b_rows["model"] == pick_A["model"]].iloc[0]  # same algorithm, add shift info
print(f"\nChosen Model A: {pick_A['model']} on {pick_A['features']} (CV AUC {pick_A['roc_auc']:.3f}; "
      f"best creation-time AUC {best_auc:.3f})")

test_rows, test_probs, final = [], {}, {}
for label, pick in [("A", pick_A), ("B", pick_B)]:
    key = (pick["features"], pick["model"])
    thr = recall_threshold(y_tr, oof[key])  # threshold fixed from CV, NOT from test
    model = clone(pipes[key]).fit(train, y_tr)
    p = model.predict_proba(test)[:, 1]
    test_probs[label] = p
    final[label] = (model, thr, key)
    test_rows.append({"model": f"Model {label}: {pick['model']} ({pick['features']})",
                      **metrics(y_te, p, thr)})
    for alt_name, alt_thr in [("0.50 cut-off", 0.5)]:
        test_rows.append({"model": f"Model {label} at {alt_name} (for reference)", **metrics(y_te, p, alt_thr)})
    joblib.dump({"pipeline": model, "threshold": thr, "features": FEATURE_SETS[pick["features"]],
                 "algorithm": pick["model"]}, MODELS / f"delay_model_{label}.joblib")

# Baseline on test for context
rates = train.groupby(cell)["is_delayed"].mean()
p_lk = test.join(rates.rename("r"), on=cell)["r"].fillna(y_tr.mean()).values
test_rows.append({"model": "Baseline: lookup table", **metrics(y_te, p_lk, recall_threshold(y_tr, p_lookup))})
test_res = pd.DataFrame(test_rows)
test_res.to_csv(HERE / "model_test_results.csv", index=False, float_format="%.4f")
print("\nHELD-OUT TEST SET (n=%d)" % len(test))
print(test_res[["model", "roc_auc", "pr_auc", "brier", "threshold", "accuracy", "precision", "recall", "f1",
                "flagged_share", "tp", "fp", "fn", "tn"]].round(3).to_string(index=False))

# ------------------------------------------------------------ 4. Explain Model A
model_A, thr_A, key_A = final["A"]
cat_A, num_A = FEATURE_SETS[key_A[0]]
if key_A[1] == "Logistic regression":
    names = model_A.named_steps["prep"].get_feature_names_out()
    coefs = model_A.named_steps["clf"].coef_[0]
    co = pd.DataFrame({"feature": names, "coef_standardised": coefs, "odds_ratio": np.exp(coefs)})
    co = co.reindex(co["coef_standardised"].abs().sort_values(ascending=False).index)
    co.to_csv(HERE / "model_lr_coefficients.csv", index=False, float_format="%.4f")
    print("\nModel A logistic coefficients (numeric features standardised; every category level kept, so "
          "compare levels WITHIN a variable, e.g. Priority_Low vs Priority_Urgent):")
    print(co.round(3).to_string(index=False))

pi = permutation_importance(model_A, test, y_te, scoring="roc_auc", n_repeats=20, random_state=SEED,
                            n_jobs=-1)
cols = cat_A + num_A
col_pos = [list(test.columns).index(c) for c in cols]
imp = pd.DataFrame({"feature": cols,
                    "auc_drop_mean": pi.importances_mean[col_pos],
                    "auc_drop_std": pi.importances_std[col_pos]}) \
    .sort_values("auc_drop_mean", ascending=False)
imp.to_csv(HERE / "model_permutation_importance.csv", index=False, float_format="%.4f")
print("\nPermutation importance on test (drop in ROC-AUC when the column is shuffled):")
print(imp.round(4).to_string(index=False))

# ------------------------------------------------------------ 5. Error analysis (Model A on test)
te = test.copy()
te["p_delay"] = test_probs["A"]
te["pred"] = (te["p_delay"] >= thr_A).astype(int)
te["p_delay_B"] = test_probs["B"]
te["outcome"] = np.select([(te.pred == 1) & (te.is_delayed == 1), (te.pred == 0) & (te.is_delayed == 1),
                           (te.pred == 1) & (te.is_delayed == 0)], ["TP", "FN (missed delay)", "FP (false alarm)"],
                          "TN")
err_rows = []
for var in ["Priority", "Repeated Task", "lead_band", "is_shifted", "Category"]:
    for lvl, g in te.groupby(var):
        pos, neg = (g.is_delayed == 1).sum(), (g.is_delayed == 0).sum()
        err_rows.append({"variable": var, "level": lvl, "n": len(g), "actual_delay_rate": g.is_delayed.mean(),
                         "mean_predicted": g.p_delay.mean(),
                         "recall": ((g.pred == 1) & (g.is_delayed == 1)).sum() / pos if pos else np.nan,
                         "false_alarm_rate": ((g.pred == 1) & (g.is_delayed == 0)).sum() / neg if neg else np.nan,
                         "missed_delays": ((g.pred == 0) & (g.is_delayed == 1)).sum()})
err = pd.DataFrame(err_rows)
err.to_csv(HERE / "model_error_analysis.csv", index=False, float_format="%.4f")
print("\nERROR ANALYSIS - Model A on test, by segment:")
print(err.round(3).to_string(index=False))
te[["Task ID", "Task Name", "Priority", "Repeated Task", "allocated_lead_days", "is_shifted", "is_delayed",
    "p_delay", "pred", "outcome", "p_delay_B"]].to_csv(HERE / "model_test_predictions.csv", index=False,
                                                       float_format="%.4f")

# ------------------------------------------------------------ 6. Side analysis: late vs ORIGINAL due date
y2 = df["late_vs_original_due"].values
side = Pipeline([("prep", prep(*FEATURE_SETS[key_A[0]])), ("clf", clone(ESTIMATORS[key_A[1]]))])
p_side = cross_val_predict(side, train, y2[idx_train], cv=cv, method="predict_proba")[:, 1]
print(f"\nSIDE ANALYSIS - target 'late vs original due date': rate {y2.mean():.3f} "
      f"(vs official {y.mean():.3f}); Model A CV AUC = {roc_auc_score(y2[idx_train], p_side):.3f}")

# ------------------------------------------------------------ 7. Robustness: time-based split
early = df["created_month"] <= 9
tm = clone(pipes[key_A]).fit(df[early], y[early])
p_time = tm.predict_proba(df[~early])[:, 1]
print(f"ROBUSTNESS - train Jan-Sep, test Oct-Dec: AUC = {roc_auc_score(y[~early], p_time):.3f}, "
      f"recall at Model A threshold = {recall_score(y[~early], p_time >= thr_A):.3f}")

# ------------------------------------------------------------ 8. Figures
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK2, MUTED, GRID, AXIS, SURFACE = "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "font.size": 10, "figure.dpi": 110,
})
series = [("Model A (creation-time)", test_probs["A"], BLUE), ("Model B (+ shift info)", test_probs["B"], ORANGE),
          ("Baseline lookup table", p_lk, AQUA)]

fig, axes = plt.subplots(1, 2, figsize=(11, 4.4))
for name, p, col in series:
    fpr, tpr, _ = roc_curve(y_te, p)
    axes[0].plot(fpr, tpr, color=col, linewidth=2, label=f"{name}  AUC {roc_auc_score(y_te, p):.3f}")
    pr, rc, _ = precision_recall_curve(y_te, p)
    axes[1].plot(rc, pr, color=col, linewidth=2, label=f"{name}  AP {average_precision_score(y_te, p):.3f}")
axes[0].plot([0, 1], [0, 1], color=MUTED, linestyle="--", linewidth=1)
axes[0].set(xlabel="False alarm rate (FPR)", ylabel="Delays caught (recall)", title="ROC curve (test)")
axes[1].axhline(y_te.mean(), color=MUTED, linestyle="--", linewidth=1)
axes[1].set(xlabel="Delays caught (recall)", ylabel="Precision", title="Precision-recall (test)")
for ax in axes:
    ax.legend(frameon=False, fontsize=8, loc="lower right" if ax is axes[0] else "lower left")
fig.tight_layout(); fig.savefig(FIG / "fig11_roc_pr.png", bbox_inches="tight"); plt.close(fig)

fig, ax = plt.subplots(figsize=(5.5, 5))
for name, p, col in series[:2]:
    fp_, mp_ = calibration_curve(y_te, p, n_bins=10, strategy="quantile")
    ax.plot(mp_, fp_, color=col, linewidth=2, marker="o", markersize=5, label=name)
ax.plot([0, 1], [0, 1], color=MUTED, linestyle="--", linewidth=1, label="Perfect calibration")
ax.set(xlabel="Predicted probability of delay", ylabel="Actual share delayed",
       title="Calibration: do predicted\nprobabilities match reality?")
ax.legend(frameon=False, fontsize=8)
fig.tight_layout(); fig.savefig(FIG / "fig12_calibration.png", bbox_inches="tight"); plt.close(fig)

fig, ax = plt.subplots(figsize=(7, 3.6))
ax.barh(imp["feature"][::-1], imp["auc_drop_mean"][::-1], xerr=imp["auc_drop_std"][::-1], color=BLUE,
        edgecolor=SURFACE, linewidth=2, ecolor=INK2, height=0.6)
ax.grid(axis="y", visible=False)
ax.set(xlabel="Drop in test ROC-AUC when the column is shuffled", title="What Model A relies on")
fig.tight_layout(); fig.savefig(FIG / "fig13_importance.png", bbox_inches="tight"); plt.close(fig)

thr_grid = np.linspace(0.02, 0.95, 94)
rec = [recall_score(y_te, test_probs["A"] >= t) for t in thr_grid]
prec = [precision_score(y_te, test_probs["A"] >= t, zero_division=0) for t in thr_grid]
flag = [(test_probs["A"] >= t).mean() for t in thr_grid]
fig, ax = plt.subplots(figsize=(7, 4))
ax.plot(thr_grid, rec, color=BLUE, linewidth=2, label="Delays caught (recall)")
ax.plot(thr_grid, prec, color=ORANGE, linewidth=2, label="Flags that are real (precision)")
ax.plot(thr_grid, flag, color=AQUA, linewidth=2, label="Share of tasks flagged")
ax.axvline(thr_A, color=INK2, linestyle="--", linewidth=1)
ax.text(thr_A + 0.01, 0.05, f"chosen cut-off {thr_A:.2f}", color=INK2, fontsize=8)
ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
ax.set(xlabel="Probability cut-off for flagging 'will be delayed'", ylim=(0, 1.03),
       title="Model A: the recall vs false-alarm trade-off (test)")
ax.legend(frameon=False, fontsize=8, loc="center right")
fig.tight_layout(); fig.savefig(FIG / "fig14_threshold.png", bbox_inches="tight"); plt.close(fig)

print("\nSaved results CSVs, models/delay_model_A.joblib, models/delay_model_B.joblib, figures fig11-fig14")
