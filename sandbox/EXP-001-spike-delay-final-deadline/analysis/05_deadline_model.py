"""Phase 5 - Suggest a deadline for a new task.

Key fact from exploration: actual_duration_days tracks allocated_lead_days (corr 0.94) and the
overrun grows with lead time. The data shows how people USE the time they are given, not how much
effort a task intrinsically needs. So we offer two modes and evaluate both:

  Mode 1 "Suggest"  - the user has NOT set a due date. Predict duration from what is known at
                      creation (priority, repeat, optionally category/verb/component) and suggest
                      creation + P80 duration ("safe") with P50 as the "likely" finish.
  Mode 2 "Check"    - the user HAS a due date in mind. Predict duration given that lead time; if the
                      P80 finish lands after the user's date, recommend moving the deadline to it.

"If the task is there in the dataset": when the exact Task Name (or verb + component) exists in the
training data, blend its own past durations into the estimate and test whether that helps.

Same stratified 80/20 split as Phase 4 (seed 42). Test set is used once, for evaluation.

Outputs (analysis/):
  deadline_cv_results.csv, deadline_test_results.csv, deadline_history_test.csv,
  deadline_suggestion_table.csv, deadline_test_predictions.csv,
  models/deadline_models.joblib, figures/fig15-fig17

Run from the repo root:  python sandbox/EXP-001-spike-delay-final-deadline/analysis/05_deadline_model.py
"""
import warnings
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.base import clone
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import KFold, train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from model_utils import GroupQuantile  # shared so the saved model loads from other scripts

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
FIG, MODELS = HERE / "figures", HERE / "models"
SEED = 42
Q_SAFE, Q_LIKELY = 0.80, 0.50
HIST_K = 5  # blending weight: history gets weight n / (n + HIST_K)

df = pd.read_csv(HERE / "features.csv", keep_default_na=False, na_values=[""])
dur = df["actual_duration_days"].values.astype(float)
idx_train, idx_test = train_test_split(np.arange(len(df)), test_size=0.2, stratify=df["is_delayed"],
                                       random_state=SEED)  # identical to Phase 4
train, test = df.iloc[idx_train].reset_index(drop=True), df.iloc[idx_test].reset_index(drop=True)
d_tr, d_te = dur[idx_train], dur[idx_test]

# ------------------------------------------------------------ candidate estimators
MODE1_SETS = {
    "M1_priority_repeat": (["Priority", "Repeated Task"], []),
    "M1_plus_task_type": (["Priority", "Repeated Task", "Category", "verb", "component"], []),
}
MODE2_SETS = {
    "M2_priority_repeat_lead": (["Priority", "Repeated Task"], ["allocated_lead_days"]),
}


def hgb_pipe(cat, num, q):
    prep = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), cat),
                              ("num", "passthrough", num)])
    return Pipeline([("prep", prep), ("reg", HistGradientBoostingRegressor(
        loss="quantile", quantile=q, learning_rate=0.05, max_iter=300, max_depth=4,
        min_samples_leaf=20, random_state=SEED))])


def pinball(y, p, q):
    e = y - p
    return np.mean(np.maximum(q * e, (q - 1) * e))


def evaluate(y, p_likely, p_safe, lead=None):
    p_safe = np.ceil(p_safe)  # deadlines are whole days
    r = {"mae_likely_days": np.mean(np.abs(y - np.round(p_likely))),
         "pinball_p50": pinball(y, p_likely, Q_LIKELY), "pinball_p80": pinball(y, p_safe, Q_SAFE),
         "coverage_safe": np.mean(y <= p_safe), "mean_suggested_lead": p_safe.mean(),
         "mean_days_late_if_missed": np.mean(np.clip(y - p_safe, 0, None)[y > p_safe]) if (y > p_safe).any() else 0}
    if lead is not None:
        r["coverage_original_due"] = np.mean(y <= lead)
    return r


def make(name, q):
    if name == "Baseline: overall quantile":
        return ("overall", q)
    if name == "Baseline: group quantile (priority x repeat)":
        return GroupQuantile(["Priority", "Repeated Task"], q)
    if name == "Baseline: group quantile (priority x repeat x lead)":
        return GroupQuantile(["Priority", "Repeated Task", "allocated_lead_days"], q)
    sets = {**MODE1_SETS, **MODE2_SETS}
    return hgb_pipe(*sets[name], q)


def fit_predict(name, Xtr, ytr, Xte, q):
    m = make(name, q)
    if isinstance(m, tuple):
        return np.full(len(Xte), np.quantile(ytr, q)), None
    m.fit(Xtr, ytr)
    return m.predict(Xte), m


MODE1 = ["Baseline: overall quantile", "Baseline: group quantile (priority x repeat)",
         "M1_priority_repeat", "M1_plus_task_type"]
MODE2 = ["Baseline: group quantile (priority x repeat x lead)", "M2_priority_repeat_lead"]

# ------------------------------------------------------------ 1. 5-fold CV on train
cv = KFold(5, shuffle=True, random_state=SEED)
rows = []
for mode, names in [("Mode 1 (no due date)", MODE1), ("Mode 2 (due date given)", MODE2)]:
    for name in names:
        pl, ps = np.zeros(len(train)), np.zeros(len(train))
        for tr_i, va_i in cv.split(train):
            pl[va_i], _ = fit_predict(name, train.iloc[tr_i], d_tr[tr_i], train.iloc[va_i], Q_LIKELY)
            ps[va_i], _ = fit_predict(name, train.iloc[tr_i], d_tr[tr_i], train.iloc[va_i], Q_SAFE)
        rows.append({"mode": mode, "model": name,
                     **evaluate(d_tr, pl, ps, train["allocated_lead_days"].values)})
cv_res = pd.DataFrame(rows)
cv_res.to_csv(HERE / "deadline_cv_results.csv", index=False, float_format="%.4f")
pd.set_option("display.width", 220)
print("5-FOLD CV ON TRAIN - duration quantile models (coverage target = %.0f%%)" % (Q_SAFE * 100))
print(cv_res.round(3).to_string(index=False))


# ------------------------------------------------------------ 2. pick per mode, fit on train, test once
def pick(names):
    sub = cv_res[cv_res["model"].isin(names)].copy()
    # lowest P80 pinball loss; prefer earlier (simpler) entry if within 1%
    best = sub["pinball_p80"].min()
    return sub[sub["pinball_p80"] <= best * 1.01].iloc[0]["model"]


chosen = {"mode1": pick(MODE1), "mode2": pick(MODE2)}
print(f"\nChosen: Mode 1 -> {chosen['mode1']} | Mode 2 -> {chosen['mode2']}")
final, test_rows, preds = {}, [], {}
for mode, name in chosen.items():
    pl, m50 = fit_predict(name, train, d_tr, test, Q_LIKELY)
    ps, m80 = fit_predict(name, train, d_tr, test, Q_SAFE)
    final[mode] = {"name": name, "p50": m50, "p80": m80}
    preds[mode] = (pl, ps)
    test_rows.append({"mode": mode, "model": name, **evaluate(d_te, pl, ps, test["allocated_lead_days"].values)})
# reference: the user's own original due date as the "deadline"
lead_te = test["allocated_lead_days"].values.astype(float)
test_rows.append({"mode": "reference", "model": "Original Due Date (what users chose)",
                  **evaluate(d_te, lead_te, lead_te, lead_te)})
test_res = pd.DataFrame(test_rows)

# Mode 2 recommendation: keep user's date if safe, otherwise move it out to the P80 finish
p80_m2 = np.ceil(preds["mode2"][1])
recommended = np.maximum(lead_te, p80_m2)
moved = recommended > lead_te
test_res = pd.concat([test_res, pd.DataFrame([{
    "mode": "mode2", "model": "Mode 2 recommendation = max(user due, P80)",
    "coverage_safe": np.mean(d_te <= recommended), "mean_suggested_lead": recommended.mean(),
    "coverage_original_due": np.mean(d_te <= lead_te),
    "share_deadlines_moved": moved.mean(), "mean_days_added_when_moved": (recommended - lead_te)[moved].mean()}])])
test_res.to_csv(HERE / "deadline_test_results.csv", index=False, float_format="%.4f")
print("\nHELD-OUT TEST SET")
print(test_res.round(3).to_string(index=False))

# ------------------------------------------------------------ 3. "If the task is there in the dataset"
# Blend the model's P80 with the empirical P80 of the same task's past durations in TRAIN.
def history_blend(key_cols, base_p80, base_p50):
    k_tr = train[key_cols].astype(str).agg("|".join, axis=1)
    k_te = test[key_cols].astype(str).agg("|".join, axis=1)
    g = pd.Series(d_tr).groupby(k_tr.values)
    n = k_te.map(g.size()).fillna(0).values
    h80 = k_te.map(g.quantile(Q_SAFE)).values
    h50 = k_te.map(g.quantile(Q_LIKELY)).values
    w = n / (n + HIST_K)
    b80 = np.where(n > 0, w * h80 + (1 - w) * base_p80, base_p80)
    b50 = np.where(n > 0, w * h50 + (1 - w) * base_p50, base_p50)
    return n, b50, b80


hist_rows = []
pl1, ps1 = preds["mode1"]
for label, cols in [("exact Task Name", ["Task Name"]), ("verb + component", ["verb", "component"]),
                    ("verb + component + priority + repeat", ["verb", "component", "Priority", "Repeated Task"])]:
    n, b50, b80 = history_blend(cols, ps1, pl1)
    has = n > 0
    for variant, p50, p80 in [("model only", pl1, ps1), ("model + history blend", b50, b80)]:
        hist_rows.append({"history_key": label, "test_tasks_with_history": int(has.sum()),
                          "median_past_matches": float(np.median(n[has])) if has.any() else 0,
                          "variant": variant, **evaluate(d_te[has], p50[has], p80[has])})
hist = pd.DataFrame(hist_rows)
hist.to_csv(HERE / "deadline_history_test.csv", index=False, float_format="%.4f")
print("\n'IF THE TASK IS THERE IN THE DATASET' - Mode 1 on test tasks that have history in train")
print(hist[["history_key", "test_tasks_with_history", "median_past_matches", "variant", "mae_likely_days",
            "pinball_p80", "coverage_safe", "mean_suggested_lead"]].round(3).to_string(index=False))

# ------------------------------------------------------------ 4. Refit on ALL data, save + lookup table
all_models = {}
for mode, name in chosen.items():
    _, m50 = fit_predict(name, df, dur, df.head(1), Q_LIKELY)
    _, m80 = fit_predict(name, df, dur, df.head(1), Q_SAFE)
    all_models[mode] = {"name": name, "p50": m50, "p80": m80}
joblib.dump({"models": all_models, "q_safe": Q_SAFE, "q_likely": Q_LIKELY, "hist_k": HIST_K},
            MODELS / "deadline_models.joblib")

grid = pd.MultiIndex.from_product([["Urgent", "High", "Medium", "Low"],
                                   ["Daily", "Weekly", "Bi-weekly", "Monthly", "None"]],
                                  names=["Priority", "Repeated Task"]).to_frame(index=False)
for c in ["Category", "verb", "component"]:
    grid[c] = df[c].mode()[0]  # only used if the chosen Mode 1 model needs them
m1 = all_models["mode1"]
grid["likely_days_P50"] = np.round(m1["p50"].predict(grid)).astype(int)
grid["safe_days_P80"] = np.ceil(m1["p80"].predict(grid)).astype(int)
obs = df.groupby(["Priority", "Repeated Task"])["actual_duration_days"].agg(
    n="size", observed_P50=lambda s: s.quantile(.5), observed_P80=lambda s: s.quantile(.8))
grid = grid.join(obs, on=["Priority", "Repeated Task"])
grid = grid.drop(columns=["Category", "verb", "component"])
grid.to_csv(HERE / "deadline_suggestion_table.csv", index=False)
print("\nMODE 1 SUGGESTION TABLE (days from creation; fitted on all data):")
print(grid.to_string(index=False))

te = test[["Task ID", "Task Name", "Priority", "Repeated Task", "allocated_lead_days",
           "actual_duration_days", "is_delayed"]].copy()
te["m1_likely_P50"], te["m1_safe_P80"] = np.round(pl1), np.ceil(ps1)
te["m2_safe_P80"], te["m2_recommended_lead"] = p80_m2, recommended
te.to_csv(HERE / "deadline_test_predictions.csv", index=False)

# ------------------------------------------------------------ 5. Figures
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK2, MUTED, GRID, AXIS, SURFACE = "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": MUTED, "ytick.color": MUTED,
    "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True,
    "grid.color": GRID, "grid.linewidth": 0.8, "font.size": 10, "figure.dpi": 110,
})

# fig15 - the core problem: duration follows the lead time given
g = df.groupby("allocated_lead_days")["actual_duration_days"]
fig, ax = plt.subplots(figsize=(7, 4.2))
ax.fill_between(g.median().index, g.quantile(.1), g.quantile(.9), color=BLUE, alpha=0.15, linewidth=0,
                label="10th-90th percentile")
ax.plot(g.median().index, g.median(), color=BLUE, linewidth=2, marker="o", markersize=4, label="Median duration")
ax.plot([3, 21], [3, 21], color=MUTED, linestyle="--", linewidth=1, label="Finished exactly on original due date")
ax.set(xlabel="Lead time given (days to original due date)", ylabel="Actual duration (days)",
       title="Tasks take as long as the time they are given, plus more")
ax.legend(frameon=False, fontsize=8, loc="upper left")
fig.tight_layout(); fig.savefig(FIG / "fig15_duration_vs_lead.png", bbox_inches="tight"); plt.close(fig)

# fig16 - Mode 1 suggestion table as P50/P80 range per segment
gp = grid.copy()
gp["label"] = gp["Priority"] + " / " + gp["Repeated Task"]
gp = gp.iloc[::-1]
fig, ax = plt.subplots(figsize=(7.5, 6.5))
y_pos = np.arange(len(gp))
ax.hlines(y_pos, gp["likely_days_P50"], gp["safe_days_P80"], color=BLUE, linewidth=2)
ax.plot(gp["likely_days_P50"], y_pos, "o", color=BLUE, markersize=7, label="Likely finish (P50)")
ax.plot(gp["safe_days_P80"], y_pos, "o", color=SURFACE, markeredgecolor=BLUE, markeredgewidth=2, markersize=8,
        label="Suggested deadline (P80)")
for yp, v in zip(y_pos, gp["safe_days_P80"]):
    ax.text(v + 0.4, yp, f"{v}d", va="center", fontsize=8, color=INK2)
ax.set_yticks(y_pos, gp["label"], fontsize=8)
ax.grid(axis="y", visible=False)
ax.set(xlabel="Days from task creation", title="Mode 1: suggested deadline by priority and recurrence")
ax.legend(frameon=False, fontsize=8, loc="upper right")
fig.tight_layout(); fig.savefig(FIG / "fig16_suggestion_table.png", bbox_inches="tight"); plt.close(fig)

# fig17 - coverage comparison on test
bars = pd.Series({
    "Original due date\n(user's choice)": np.mean(d_te <= lead_te),
    f"Mode 1 suggestion\n(P80, no due date)": test_res.iloc[0]["coverage_safe"],
    "Mode 2 recommendation\nmax(user due, P80)": np.mean(d_te <= recommended),
})
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(range(3), bars.values, width=0.6, color=BLUE, edgecolor=SURFACE, linewidth=2)
for i, v in enumerate(bars.values):
    ax.text(i, v + 0.02, f"{v:.0%}", ha="center", fontsize=9)
ax.axhline(Q_SAFE, color=MUTED, linestyle="--", linewidth=1)
ax.text(2.45, Q_SAFE + 0.01, "80% target", ha="right", color=MUTED, fontsize=8)
ax.set_xticks(range(3), bars.index, fontsize=9)
ax.set_ylim(0, 1.05)
ax.yaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
ax.set(ylabel="Test tasks finished by the deadline", title="Share of tasks finished by the suggested deadline")
fig.tight_layout(); fig.savefig(FIG / "fig17_deadline_coverage.png", bbox_inches="tight"); plt.close(fig)

print("\nSaved deadline CSVs, models/deadline_models.joblib, figures fig15-fig17")
