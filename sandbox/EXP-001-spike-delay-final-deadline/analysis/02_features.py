"""Phase 2 - Feature engineering.

Builds model inputs from data_clean.csv and tags every column by WHEN it is
known, so later phases can't accidentally use future information:

  creation  - known the moment the task is created   (Model A inputs)
  shift     - known only once a deadline is shifted  (adds to Model B)
  outcome   - known only after completion            (never an input)
  id        - identifiers / raw dates, not model inputs

History features use only tasks whose outcome was ALREADY KNOWN at the
current task's creation date (Date Completed < Task Creation Date), so they
are leakage-free even with a time-based train/test split.

Run from the repo root:  python sandbox/EXP-001-spike-delay-final-deadline/analysis/02_features.py
"""
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
SRC = HERE / "data_clean.csv"
OUT = HERE / "features.csv"
DICT_OUT = HERE / "feature_dictionary.csv"

SMOOTH_M = 10  # pseudo-count for smoothing small-group delay rates toward the prior mean

df = pd.read_csv(SRC, keep_default_na=False, na_values=[""],
                 parse_dates=["Task Creation Date", "Due Date", "Date Shifted",
                              "Date Completed", "Deadline", "Actual Complete Date"])
df = df.sort_values(["Task Creation Date", "Task ID"]).reset_index(drop=True)
C, D, F = df["Task Creation Date"], df["Due Date"], df["Date Completed"]

feat_meta = {}  # column -> (timing, description)


def add(name, values, timing, desc):
    df[name] = values
    feat_meta[name] = (timing, desc)


# ------------------------------------------------------------ 1. Ordinal encodings
add("priority_level", df["Priority"].map({"Low": 1, "Medium": 2, "High": 3, "Urgent": 4}),
    "creation", "Priority as ordinal 1=Low .. 4=Urgent")
add("repeat_period_days",
    df["Repeated Task"].map({"None": 0, "Daily": 1, "Weekly": 7, "Bi-weekly": 14, "Monthly": 30}),
    "creation", "Recurrence period in days (0 = one-off)")
add("is_repeated_flag", (df["is_repeated"] == "Yes").astype(int), "creation", "1 if recurring task")

# ------------------------------------------------------------ 2. Lead time
lead = df["allocated_lead_days"]
add("lead_band", pd.cut(lead, [0, 5, 9, 14, 99], labels=["3-5", "6-9", "10-14", "15+"]).astype(str),
    "creation", "allocated_lead_days binned")
add("lead_per_priority", lead / df["priority_level"], "creation",
    "Lead days divided by priority level (urgent tasks with long leads stand out)")
add("lead_vs_repeat_period",
    np.where(df["repeat_period_days"] > 0, lead / df["repeat_period_days"].replace(0, np.nan), 0),
    "creation", "Lead days / recurrence period (>1 means deadline is longer than the cycle)")

# ------------------------------------------------------------ 3. Calendar
add("created_month", C.dt.month, "creation", "Month of creation (1-12)")
add("created_quarter", C.dt.quarter, "creation", "Quarter of creation")
add("created_weekday", C.dt.day_of_week, "creation", "Weekday of creation (0=Mon)")
add("due_weekday", D.dt.day_of_week, "creation", "Weekday of original due date (0=Mon)")
add("due_on_weekend", (D.dt.day_of_week >= 5).astype(int), "creation", "1 if original due date is Sat/Sun")
add("due_crosses_year_end", (D.dt.year > C.dt.year).astype(int), "creation",
    "1 if due date falls in the next calendar year (holiday period)")
add("business_days_lead",
    np.busday_count(C.values.astype("datetime64[D]"), D.values.astype("datetime64[D]")),
    "creation", "Mon-Fri days between creation and original due date")

# ------------------------------------------------------------ 4. Workload at creation
c = C.values.astype("datetime64[D]")
f = F.values.astype("datetime64[D]")
d = D.values.astype("datetime64[D]")
# open[i, j] = task j was created on/before task i's creation and not yet completed
created_before = c[None, :] <= c[:, None]
not_done = f[None, :] > c[:, None]
open_mat = created_before & not_done
np.fill_diagonal(open_mat, False)
add("open_tasks_at_creation", open_mat.sum(1), "creation",
    "Number of other tasks open (created, not completed) on the creation date")
due_window = (d[None, :] >= c[:, None]) & (d[None, :] <= d[:, None])
add("open_tasks_due_before_mine", (open_mat & due_window).sum(1), "creation",
    "Open tasks whose due date falls between my creation and my due date (competing deadlines)")
add("tasks_created_same_day", (c[None, :] == c[:, None]).sum(1) - 1, "creation",
    "Other tasks created on the same date")
del open_mat, due_window, created_before, not_done

# ------------------------------------------------------------ 5. Leakage-free history
y = df["is_delayed"].values
dur = df["actual_duration_days"].values
known = f[None, :] < c[:, None]          # known[i, j]: outcome of j was known when i was created
seen = c[None, :] < c[:, None]           # seen[i, j]: j was created before i (count only)


def history(key_cols, prefix, label):
    keys, _ = pd.factorize(df[key_cols].astype(str).agg("|".join, axis=1))
    same = keys[None, :] == keys[:, None]
    k = same & known
    n_known = k.sum(1)
    n_seen = (same & seen).sum(1)
    # prior = delay rate of ALL tasks known at that time (also expanding)
    prior = (known * y[None, :]).sum(1) / np.maximum(known.sum(1), 1)
    prior = np.where(known.sum(1) == 0, y.mean(), prior)  # first days: fall back to overall
    rate = ((k * y[None, :]).sum(1) + SMOOTH_M * prior) / (n_known + SMOOTH_M)
    mean_dur = np.where(n_known > 0, (k * dur[None, :]).sum(1) / np.maximum(n_known, 1), np.nan)
    add(f"{prefix}_prior_count", n_seen, "creation", f"Earlier tasks with same {label}")
    add(f"{prefix}_known_count", n_known, "creation", f"Earlier tasks with same {label} already completed")
    add(f"{prefix}_hist_delay_rate", rate, "creation",
        f"Smoothed delay rate of completed earlier tasks with same {label} (m={SMOOTH_M})")
    add(f"{prefix}_hist_mean_duration", mean_dur, "creation",
        f"Mean actual_duration_days of completed earlier tasks with same {label} (NaN if none)")


history(["Task Name"], "name", "exact Task Name")
history(["verb", "component"], "vc", "verb + component")
history(["verb"], "verb", "verb")
history(["component"], "comp", "component")
history(["Category"], "cat", "Category")
history(["Category", "Priority"], "catpri", "Category + Priority")

# ------------------------------------------------------------ 6. Shift-time features (Model B only)
add("shift_reason", df["Shift Reason"], "shift", "Reason for the deadline shift ('None' if not shifted)")
add("shift_ratio", df["shift_days"] / lead, "shift", "Extra days granted as a share of original lead time")
add("final_lead_days", (df["Deadline"] - C).dt.days, "shift", "Days from creation to the final deadline")
for col in ["is_shifted", "shift_count", "shift_days", "Date Shifted", "Deadline", "Shift Reason"]:
    feat_meta[col] = ("shift", "Raw shift column")

# ------------------------------------------------------------ 7. Targets / outcome / ids
add("late_vs_original_due", ((F - D).dt.days > 0).astype(int), "outcome",
    "1 if completed after ORIGINAL due date (alternative target)")
for col in ["is_delayed", "delay_status", "completion_difference_days", "actual_duration_days",
            "Date Completed", "Actual Complete Date"]:
    feat_meta[col] = ("outcome", "Outcome - never use as an input")
for col in ["Task ID", "Task Name", "num", "Task Creation Date", "Due Date"]:
    feat_meta[col] = ("id", "Identifier / raw date")
for col in ["Priority", "Category", "Repeated Task", "is_repeated", "allocated_lead_days",
            "verb", "component"]:
    feat_meta.setdefault(col, ("creation", "Original creation-time column"))

# ------------------------------------------------------------ Save + report
missing_meta = set(df.columns) - set(feat_meta)
assert not missing_meta, f"Untagged columns: {missing_meta}"

df.to_csv(OUT, index=False, date_format="%Y-%m-%d")
meta = pd.DataFrame([(k, *v) for k, v in feat_meta.items()], columns=["column", "timing", "description"])
meta = meta.set_index("column").loc[df.columns].reset_index()
meta.to_csv(DICT_OUT, index=False)

print(f"Saved {OUT.name}: {df.shape[0]} rows x {df.shape[1]} cols")
print(f"Saved {DICT_OUT.name}")
print("\nColumns by timing:")
print(meta["timing"].value_counts().to_string())

new = [k for k, v in feat_meta.items() if v[0] == "creation" and k not in
       ["Priority", "Category", "Repeated Task", "is_repeated", "allocated_lead_days", "verb", "component"]
       and pd.api.types.is_numeric_dtype(df[k])]
print("\nNew numeric creation-time features:")
summary = df[new].describe().T[["mean", "min", "50%", "max"]]
summary["nan"] = df[new].isna().sum()
summary["corr_is_delayed"] = df[new].corrwith(df["is_delayed"])
print(summary.round(3).to_string())

# Persist correlations: (1) each feature vs is_delayed, (2) feature-to-feature matrix
corr_out = HERE / "feature_correlations.csv"
summary.assign(abs_corr=summary["corr_is_delayed"].abs()) \
    .sort_values("abs_corr", ascending=False).drop(columns="abs_corr") \
    .round(4).rename_axis("feature").to_csv(corr_out)
matrix_out = HERE / "feature_corr_matrix.csv"
df[new + ["is_delayed"]].corr().round(4).to_csv(matrix_out)
print(f"\nSaved {corr_out.name} and {matrix_out.name}")

print("\nHistory coverage (share of tasks with >=1 completed earlier match):")
for p in ["name", "vc", "verb", "comp", "cat", "catpri"]:
    print(f"  {p:<7} {(df[f'{p}_known_count'] > 0).mean():.3f}   "
          f"median matches = {df[f'{p}_known_count'].median():.0f}")

print("\nDelay rate by lead_band:")
print(df.groupby("lead_band")["is_delayed"].agg(["mean", "size"]).round(3).to_string())
