"""Phase 3 - Exploratory analysis: what is associated with delay?

Outputs (in analysis/):
  eda_group_rates.csv          delay rate + 95% CI for every level of every categorical variable
  eda_categorical_tests.csv    chi-square test + Cramer's V per categorical variable
  eda_numeric_tests.csv        Mann-Whitney test + effect size per numeric variable
  eda_partial_correlations.csv does a feature add anything beyond lead time, priority and repeat?
  figures/fig*.png             charts

Run from the repo root:  python sandbox/EXP-001-spike-delay-final-deadline/analysis/03_eda.py
"""
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

HERE = Path(__file__).resolve().parent
FIG = HERE / "figures"
FIG.mkdir(exist_ok=True)

df = pd.read_csv(HERE / "features.csv", keep_default_na=False, na_values=[""])
y = df["is_delayed"]
BASE = y.mean()

# ------------------------------------------------------------ chart styling (validated default palette)
BLUE, ORANGE = "#2a78d6", "#eb6834"
INK, INK2, MUTED, GRID, AXIS, SURFACE = "#0b0b0b", "#52514e", "#898781", "#e1e0d9", "#c3c2b7", "#fcfcfb"
SEQ = ["#cde2fb", "#9ec5f4", "#6da7ec", "#3987e5", "#256abf", "#184f95", "#0d366b"]
plt.rcParams.update({
    "figure.facecolor": SURFACE, "axes.facecolor": SURFACE, "savefig.facecolor": SURFACE,
    "axes.edgecolor": AXIS, "axes.labelcolor": INK2, "xtick.color": MUTED, "ytick.color": MUTED,
    "text.color": INK, "axes.titlesize": 13, "axes.titleweight": "bold", "axes.titlelocation": "left",
    "axes.spines.top": False, "axes.spines.right": False, "axes.grid": True, "axes.grid.axis": "y",
    "grid.color": GRID, "grid.linewidth": 0.8, "font.size": 10, "figure.dpi": 110,
})
PCT = matplotlib.ticker.PercentFormatter(1.0, decimals=0)


def wilson(k, n, z=1.96):
    p = k / n
    den = 1 + z ** 2 / n
    centre = (p + z ** 2 / (2 * n)) / den
    half = z * np.sqrt(p * (1 - p) / n + z ** 2 / (4 * n ** 2)) / den
    return centre - half, centre + half


def save(fig, name):
    fig.tight_layout()
    fig.savefig(FIG / name, bbox_inches="tight")
    plt.close(fig)


# ------------------------------------------------------------ 1. Categorical variables
CATS = {
    "Priority": ["Low", "Medium", "High", "Urgent"],
    "Repeated Task": ["None", "Monthly", "Bi-weekly", "Weekly", "Daily"],
    "lead_band": ["3-5", "6-9", "10-14", "15+"],
    "Category": None, "verb": None, "component": None,
    "created_month": list(range(1, 13)), "created_weekday": list(range(7)),
    "due_weekday": list(range(7)), "due_on_weekend": [0, 1],
    "is_shifted": [0, 1], "shift_count": [0, 1, 2], "Shift Reason": None,
}
TIMING = {"is_shifted": "shift", "shift_count": "shift", "Shift Reason": "shift"}

rate_rows, test_rows = [], []
for var, order in CATS.items():
    g = df.groupby(var)["is_delayed"].agg(["sum", "size"])
    if order is not None:
        g = g.loc[[o for o in order if o in g.index]]
    for level, (k, n) in g.iterrows():
        lo, hi = wilson(k, n)
        rate_rows.append({"variable": var, "level": level, "n": n, "delayed": k,
                          "delay_rate": k / n, "ci95_low": lo, "ci95_high": hi})
    table = pd.crosstab(df[var], y)
    chi2, p, dof, _ = stats.chi2_contingency(table)
    v = np.sqrt(chi2 / (len(df) * (min(table.shape) - 1)))
    rates = g["sum"] / g["size"]
    test_rows.append({"variable": var, "known_at": TIMING.get(var, "creation"), "levels": len(g),
                      "chi2": chi2, "dof": dof, "p_value": p, "cramers_v": v,
                      "min_rate": rates.min(), "max_rate": rates.max(),
                      "spread_pp": (rates.max() - rates.min()) * 100})

rates_df = pd.DataFrame(rate_rows)
rates_df.round(4).to_csv(HERE / "eda_group_rates.csv", index=False)
cat_tests = pd.DataFrame(test_rows)
n_tests_cat = len(cat_tests)
cat_tests["significant_bonferroni"] = cat_tests["p_value"] < 0.05 / n_tests_cat
cat_tests = cat_tests.sort_values("cramers_v", ascending=False)
cat_tests.to_csv(HERE / "eda_categorical_tests.csv", index=False, float_format="%.4g")

# ------------------------------------------------------------ 2. Numeric variables
NUMS = ["allocated_lead_days", "business_days_lead", "lead_per_priority", "priority_level",
        "repeat_period_days", "open_tasks_at_creation", "open_tasks_due_before_mine",
        "tasks_created_same_day", "name_hist_delay_rate", "vc_hist_delay_rate", "verb_hist_delay_rate",
        "comp_hist_delay_rate", "cat_hist_delay_rate", "catpri_hist_delay_rate",
        "vc_hist_mean_duration", "shift_days", "shift_ratio"]
num_rows = []
for col in NUMS:
    a = df.loc[y == 1, col].dropna()
    b = df.loc[y == 0, col].dropna()
    u, p = stats.mannwhitneyu(a, b, alternative="two-sided")
    rbc = 2 * u / (len(a) * len(b)) - 1  # rank-biserial: +1 = delayed always higher
    num_rows.append({"variable": col, "known_at": "shift" if col.startswith("shift") else "creation",
                     "mean_delayed": a.mean(), "mean_not_delayed": b.mean(),
                     "median_delayed": a.median(), "median_not_delayed": b.median(),
                     "U": u, "p_value": p, "rank_biserial": rbc})
num_tests = pd.DataFrame(num_rows)
num_tests["significant_bonferroni"] = num_tests["p_value"] < 0.05 / len(num_tests)
num_tests = num_tests.reindex(num_tests["rank_biserial"].abs().sort_values(ascending=False).index)
num_tests.to_csv(HERE / "eda_numeric_tests.csv", index=False, float_format="%.4g")

# ------------------------------------------------------------ 3. Beyond the core three?
# Partial correlation with is_delayed after removing what lead time, priority and repeat explain.
core = pd.get_dummies(df[["Priority", "Repeated Task"]], drop_first=True, dtype=float)
core["lead"] = df["allocated_lead_days"]
core["lead2"] = df["allocated_lead_days"] ** 2
X = np.column_stack([np.ones(len(df)), core.values])


def resid(v):
    beta, *_ = np.linalg.lstsq(X, v, rcond=None)
    return v - X @ beta


ry = resid(y.values.astype(float))
partial_rows = []
for col in ["open_tasks_at_creation", "open_tasks_due_before_mine", "tasks_created_same_day",
            "business_days_lead", "due_on_weekend", "due_crosses_year_end", "created_month",
            "name_hist_delay_rate", "vc_hist_delay_rate", "cat_hist_delay_rate", "comp_hist_delay_rate",
            "verb_hist_delay_rate", "is_shifted", "shift_days"]:
    v = df[col].astype(float).values
    raw = np.corrcoef(v, y)[0, 1]
    pr = np.corrcoef(resid(v), ry)[0, 1]
    t = pr * np.sqrt((len(df) - X.shape[1] - 1) / (1 - pr ** 2))
    p = 2 * stats.t.sf(abs(t), len(df) - X.shape[1] - 1)
    partial_rows.append({"variable": col, "raw_corr": raw, "partial_corr_given_core": pr, "p_value": p})
partial = pd.DataFrame(partial_rows)
partial.to_csv(HERE / "eda_partial_correlations.csv", index=False, float_format="%.4g")
core_r2 = 1 - (ry ** 2).sum() / ((y - BASE) ** 2).sum()

# ------------------------------------------------------------ 4. Deadline-shift paradox
late_final = df.groupby("is_shifted")["is_delayed"].mean()
late_orig = df.groupby("is_shifted")["late_vs_original_due"].mean()

# ------------------------------------------------------------ 5. Charts
def rate_bars(var, title, fname, xlabel, labels=None):
    r = rates_df[rates_df["variable"] == var]
    fig, ax = plt.subplots(figsize=(7, 4))
    x = np.arange(len(r))
    ax.bar(x, r["delay_rate"], width=0.6, color=BLUE, edgecolor=SURFACE, linewidth=2)
    ax.errorbar(x, r["delay_rate"], yerr=[r["delay_rate"] - r["ci95_low"], r["ci95_high"] - r["delay_rate"]],
                fmt="none", ecolor=INK2, elinewidth=1, capsize=3)
    for xi, rate in enumerate(r["delay_rate"]):
        ax.text(xi, r["ci95_high"].iloc[xi] + 0.02, f"{rate:.0%}", ha="center", color=INK, fontsize=9)
    ax.axhline(BASE, color=MUTED, linestyle="--", linewidth=1)
    ax.text(len(r) - 0.45, BASE, f" overall\n {BASE:.0%}", ha="left", va="center", color=MUTED,
            fontsize=8, clip_on=False)
    names = [textwrap.fill(str(nm), 12, break_long_words=False) for nm in (labels or r["level"])]
    fig.set_size_inches(max(7, 1.15 * len(r)), 4.2)
    ax.set_xticks(x, [f"{nm}\nn={n:,}" for nm, n in zip(names, r["n"])], fontsize=9)
    ax.set_ylim(0, 1.08)
    ax.yaxis.set_major_formatter(PCT)
    ax.set_ylabel("Share of tasks delayed")
    ax.set_xlabel(xlabel)
    ax.set_title(title)
    save(fig, fname)


# fig01 - outcome distribution
counts = df["delay_status"].value_counts().reindex(["Early", "On Time", "Delayed"])
fig, ax = plt.subplots(figsize=(6, 3.6))
ax.bar(counts.index, counts.values, width=0.6, color=BLUE, edgecolor=SURFACE, linewidth=2)
for i, v in enumerate(counts.values):
    ax.text(i, v + 40, f"{v:,}  ({v / len(df):.0%})", ha="center", fontsize=9)
ax.set_ylabel("Tasks")
ax.set_title("Outcome: 36% of tasks finish after their final deadline")
save(fig, "fig01_delay_status.png")

rate_bars("Priority", "Higher priority, far fewer delays", "fig02_priority.png", "Priority")
rate_bars("Repeated Task", "Recurring tasks are rarely late", "fig04_repeat.png", "Recurrence")
rate_bars("Category", "Category makes no difference", "fig06_category.png", "Category")
rate_bars("Shift Reason", "Shifted tasks look riskier, whatever the reason (but see fig10)",
          "fig08_shift_reason.png", "Shift reason")

# fig03 - delay rate by exact lead days
g = df.groupby("allocated_lead_days")["is_delayed"].agg(["sum", "size"])
lo, hi = wilson(g["sum"], g["size"])
rate = g["sum"] / g["size"]
fig, ax = plt.subplots(figsize=(7, 4))
ax.fill_between(g.index, lo, hi, color=BLUE, alpha=0.15, linewidth=0)
ax.plot(g.index, rate, color=BLUE, linewidth=2, marker="o", markersize=5)
ax.axhline(BASE, color=MUTED, linestyle="--", linewidth=1)
ax.set_xticks(g.index)
ax.set_ylim(0, 1.05)
ax.yaxis.set_major_formatter(PCT)
ax.set_xlabel("Allocated lead days (creation -> original due date)")
ax.set_ylabel("Share of tasks delayed")
ax.set_title("More time to do the task, more likely to be late")
save(fig, "fig03_lead_days.png")

# fig05 - priority x lead band heatmap
pv = df.pivot_table(index="Priority", columns="lead_band", values="is_delayed", aggfunc="mean") \
    .loc[CATS["Priority"], CATS["lead_band"]]
pn = df.pivot_table(index="Priority", columns="lead_band", values="is_delayed", aggfunc="size") \
    .loc[CATS["Priority"], CATS["lead_band"]]
cmap = matplotlib.colors.LinearSegmentedColormap.from_list("seq", SEQ)
fig, ax = plt.subplots(figsize=(6.5, 4))
ax.imshow(pv.values, cmap=cmap, vmin=0, vmax=1, aspect="auto")
ax.grid(False)
for i in range(pv.shape[0]):
    for j in range(pv.shape[1]):
        val, n = pv.iat[i, j], pn.iat[i, j]
        txt = "n=0" if np.isnan(val) else f"{val:.0%}\nn={int(n)}"
        ax.text(j, i, txt, ha="center", va="center", fontsize=9,
                color="#ffffff" if (not np.isnan(val) and val > 0.55) else INK)
ax.set_xticks(range(pv.shape[1]), [f"{c} days" for c in pv.columns])
ax.set_yticks(range(pv.shape[0]), pv.index)
ax.set_xlabel("Allocated lead time")
ax.set_title("Delay rate: lead time matters within every priority")
for s in ax.spines.values():
    s.set_visible(False)
save(fig, "fig05_priority_x_lead.png")

# fig07 - shift paradox (two series)
fig, ax = plt.subplots(figsize=(6.5, 4))
x = np.arange(2)
w = 0.36
b1 = ax.bar(x - w / 2 - 0.01, late_final.values, w, color=BLUE, edgecolor=SURFACE, linewidth=2,
            label="Late vs FINAL deadline (official is_delayed)")
b2 = ax.bar(x + w / 2 + 0.01, late_orig.values, w, color=ORANGE, edgecolor=SURFACE, linewidth=2,
            label="Late vs ORIGINAL due date")
for bars in (b1, b2):
    for bar in bars:
        ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() + 0.02, f"{bar.get_height():.0%}",
                ha="center", fontsize=9)
ax.set_xticks(x, ["Not shifted", "Deadline shifted"])
ax.set_ylim(0, 1.1)
ax.yaxis.set_major_formatter(PCT)
ax.set_ylabel("Share of tasks late")
ax.legend(frameon=False, loc="upper left", fontsize=9)
ax.set_title("Shifting the deadline hides most of the lateness")
save(fig, "fig07_shift_paradox.png")

# fig09 - small multiples of variables that look like they should matter but don't
fig, axes = plt.subplots(1, 3, figsize=(12, 3.6), sharey=True)
for ax, (var, title, labels) in zip(axes, [
        ("created_month", "Month created", ["J", "F", "M", "A", "M", "J", "J", "A", "S", "O", "N", "D"]),
        ("due_weekday", "Due-date weekday", ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]),
        ("verb", "Task verb", None)]):
    r = rates_df[rates_df["variable"] == var]
    x = np.arange(len(r))
    ax.bar(x, r["delay_rate"], width=0.6, color=BLUE, edgecolor=SURFACE, linewidth=2)
    ax.errorbar(x, r["delay_rate"], yerr=[r["delay_rate"] - r["ci95_low"], r["ci95_high"] - r["delay_rate"]],
                fmt="none", ecolor=INK2, elinewidth=1, capsize=2)
    ax.axhline(BASE, color=MUTED, linestyle="--", linewidth=1)
    ax.set_xticks(x, labels or list(r["level"]), rotation=0 if labels else 60, fontsize=8)
    ax.set_title(title, fontsize=11)
    ax.yaxis.set_major_formatter(PCT)
    ax.set_ylim(0, 0.6)
axes[0].set_ylabel("Share of tasks delayed")
fig.suptitle("No signal: delay rate is flat across month, weekday and task type",
             x=0.01, ha="left", fontweight="bold", fontsize=13)
save(fig, "fig09_no_signal.png")

# fig10 - is the shift effect real, or just WHICH tasks get shifted? (confounding check)
# Expected delay for each shifted task = delay rate of NON-shifted tasks in the same
# Priority x lead_band x recurring cell. Compare with what actually happened.
cell = ["Priority", "lead_band", "is_repeated"]
ref = df[df.is_shifted == 0].groupby(cell)["is_delayed"].mean().rename("expected")
sh = df[df.is_shifted == 1].join(ref, on=cell)
sh["expected"] = sh["expected"].fillna(df[df.is_shifted == 0]["is_delayed"].mean())
shift_compare = pd.Series({
    "Not shifted\n(actual)": df.loc[df.is_shifted == 0, "is_delayed"].mean(),
    "Shifted: expected\nfrom priority, lead, repeat": sh["expected"].mean(),
    "Shifted\n(actual)": sh["is_delayed"].mean(),
})
fig, ax = plt.subplots(figsize=(7, 4))
ax.bar(range(3), shift_compare.values, width=0.6, color=[BLUE, "#9ec5f4", BLUE], edgecolor=SURFACE, linewidth=2)
for i, v in enumerate(shift_compare.values):
    ax.text(i, v + 0.02, f"{v:.0%}", ha="center", fontsize=9)
ax.set_xticks(range(3), shift_compare.index, fontsize=9)
ax.set_ylim(0, 0.75)
ax.yaxis.set_major_formatter(PCT)
ax.set_ylabel("Share of tasks delayed (vs final deadline)")
ax.set_title("Shifted tasks were already the risky ones;\nthe shift itself slightly lowers delay")
save(fig, "fig10_shift_confounding.png")

# ------------------------------------------------------------ 6. Console summary
print("Shift confounding check:")
print(shift_compare.rename(lambda s: s.replace("\n", " ")).round(3).to_string(), "\n")
pd.set_option("display.width", 160)
print(f"Overall delay rate: {BASE:.3f}  (n={len(df)})\n")
print("CATEGORICAL - chi-square / Cramer's V (Bonferroni alpha = %.4f)" % (0.05 / n_tests_cat))
print(cat_tests[["variable", "known_at", "levels", "p_value", "cramers_v", "min_rate", "max_rate",
                 "significant_bonferroni"]].round(4).to_string(index=False))
print("\nNUMERIC - Mann-Whitney (rank-biserial: +ve = higher in delayed tasks)")
print(num_tests[["variable", "known_at", "mean_delayed", "mean_not_delayed", "p_value", "rank_biserial",
                 "significant_bonferroni"]].round(4).to_string(index=False))
print(f"\nCore model (priority + repeat + lead + lead^2), linear R^2 = {core_r2:.3f}")
print("PARTIAL correlation with is_delayed after removing the core three:")
print(partial.round(4).to_string(index=False))
print("\nShift paradox:")
print(pd.DataFrame({"late_vs_final": late_final, "late_vs_original": late_orig}).round(3).to_string())
print(f"\nCharts written to {FIG}")
