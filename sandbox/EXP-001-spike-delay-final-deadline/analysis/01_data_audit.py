"""Phase 1 - Load & audit the To-Do List dataset.

Parses dates, checks that every derived column agrees with the raw dates,
flags anomalies, and writes a cleaned copy for later phases.

Run from the repo root:  python sandbox/EXP-001-spike-delay-final-deadline/analysis/01_data_audit.py
"""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]  # repo root: analysis -> EXP-001 -> sandbox -> root
SRC = ROOT / "data" / "raw" / "To-Do List DataSet - Sheet1.csv"
OUT = Path(__file__).resolve().parent / "data_clean.csv"

DATE_COLS = ["Task Creation Date", "Due Date", "Date Shifted", "Date Completed",
             "Deadline", "Actual Complete Date"]


def section(title):
    print(f"\n{'=' * 70}\n{title}\n{'=' * 70}")


def check(name, mask, df, show_cols=None):
    """mask = True where the row FAILS the check."""
    n = int(mask.sum())
    status = "OK " if n == 0 else "FAIL"
    print(f"[{status}] {name}: {n} rows violate")
    if n and show_cols:
        print(df.loc[mask, show_cols].head(5).to_string(index=False))
    return n


# keep_default_na=False so the literal text "None" (a real category value in
# Repeated Task / Shift Reason) is not silently turned into a missing value.
df = pd.read_csv(SRC, encoding="utf-8-sig", keep_default_na=False, na_values=[""])

# ---------------------------------------------------------------- 1. Basics
section("1. Shape, types, missing values")
print(f"Rows: {len(df)}, Columns: {df.shape[1]}")
print("Blank cells per column (non-zero only):")
blanks = df.isna().sum()
print(blanks[blanks > 0].to_string())

# ---------------------------------------------------------------- 2. Dates
section("2. Date parsing (DD-MM-YYYY)")
for c in DATE_COLS:
    raw_present = df[c].notna()
    parsed = pd.to_datetime(df[c], format="%d-%m-%Y", errors="coerce")
    bad = raw_present & parsed.isna()
    print(f"{c:<22} parsed={parsed.notna().sum():>5}  unparseable={bad.sum()}  "
          f"range={parsed.min().date()} .. {parsed.max().date()}")
    df[c] = parsed

C, D, S, F, DL, A = (df[c] for c in DATE_COLS)
days = lambda a, b: (a - b).dt.days

# ---------------------------------------------------------------- 3. Keys / duplicates
section("3. Identifiers & duplicates")
check("Task ID unique", df["Task ID"].duplicated(keep=False), df)
check("Fully duplicated rows", df.duplicated(keep=False), df)
name_counts = df["Task Name"].value_counts()
print(f"Unique task names: {df['Task Name'].nunique()} "
      f"({(name_counts > 1).sum()} names appear more than once, "
      f"covering {name_counts[name_counts > 1].sum()} rows)")
rep = df[df["Task Name"].isin(name_counts[name_counts > 1].index)]
consistent = rep.groupby("Task Name")[["Category", "Priority", "Repeated Task"]].nunique()
print("Among repeated names, share with a single value of:")
print((consistent == 1).mean().round(3).to_string())

# ---------------------------------------------------------------- 4. Derived-column consistency
section("4. Derived columns vs raw dates")
check("Actual Complete Date == Date Completed", F.ne(A), df,
      ["Task ID", "Date Completed", "Actual Complete Date"])
check("allocated_lead_days == Due - Creation",
      df["allocated_lead_days"].ne(days(D, C)), df,
      ["Task ID", "Task Creation Date", "Due Date", "allocated_lead_days"])
expected_deadline = S.fillna(D)
check("Deadline == Date Shifted if shifted else Due Date",
      DL.ne(expected_deadline), df,
      ["Task ID", "Due Date", "Date Shifted", "Deadline"])
check("shift_days == Date Shifted - Due Date (0 if not shifted)",
      df["shift_days"].ne(days(S, D).fillna(0)), df,
      ["Task ID", "Due Date", "Date Shifted", "shift_count", "shift_days"])
check("completion_difference_days == Completed - Deadline",
      df["completion_difference_days"].ne(days(F, DL)), df,
      ["Task ID", "Deadline", "Date Completed", "completion_difference_days"])
check("actual_duration_days == Completed - Creation",
      df["actual_duration_days"].ne(days(F, C)), df,
      ["Task ID", "Task Creation Date", "Date Completed", "actual_duration_days"])
same_day = days(F, C).eq(0)
check("  ...after treating same-day completion as 1 day (max(Completed-Creation, 1))",
      df["actual_duration_days"].ne(days(F, C).clip(lower=1)), df,
      ["Task ID", "Task Creation Date", "Date Completed", "actual_duration_days"])
print(f"  Same-day completions: {same_day.sum()}")

# ---------------------------------------------------------------- 5. Flag consistency
section("5. Flag / label consistency")
shifted = S.notna()
check("is_shifted == (Date Shifted present)", df["is_shifted"].ne(shifted.astype(int)), df)
check("is_shifted == (shift_count > 0)", df["is_shifted"].ne((df["shift_count"] > 0).astype(int)), df)
check("Shift Reason != 'None' iff shifted", (df["Shift Reason"] != "None").ne(shifted), df,
      ["Task ID", "is_shifted", "Shift Reason"])
check("is_repeated == (Repeated Task != 'None')",
      (df["is_repeated"] == "Yes").ne(df["Repeated Task"] != "None"), df,
      ["Task ID", "Repeated Task", "is_repeated"])
diff = df["completion_difference_days"]
check("is_delayed == (completion_difference_days > 0)", df["is_delayed"].ne((diff > 0).astype(int)), df)
expected_status = pd.Series("On Time", index=df.index).mask(diff < 0, "Early").mask(diff > 0, "Delayed")
check("delay_status matches sign of completion_difference_days",
      df["delay_status"].ne(expected_status), df,
      ["Task ID", "completion_difference_days", "delay_status"])

# ---------------------------------------------------------------- 6. Logical anomalies
section("6. Logical anomalies")
check("Due Date before Creation", D < C, df, ["Task ID", "Task Creation Date", "Due Date"])
check("Due Date == Creation (0 lead days)", D == C, df)
check("Completed before Creation", F < C, df, ["Task ID", "Task Creation Date", "Date Completed"])
check("Shifted deadline earlier than Due Date", S < D, df, ["Task ID", "Due Date", "Date Shifted"])
check("Completed before original Due Date but still shifted (shift may have been unnecessary)",
      shifted & (F <= D), df)
print("\nshift_count vs is_shifted (note: only ONE Date Shifted column exists, "
      "so tasks shifted twice only record the final date):")
print(pd.crosstab(df["shift_count"], df["is_shifted"]).to_string())

# ---------------------------------------------------------------- 7. Distributions
section("7. Numeric distributions")
num = ["allocated_lead_days", "shift_days", "completion_difference_days", "actual_duration_days"]
print(df[num].describe().round(2).T.to_string())
print("\nTarget balance (is_delayed):")
print(df["is_delayed"].value_counts(normalize=True).round(3).to_string())
print("\ndelay_status:")
print(df["delay_status"].value_counts().to_string())
print("\nTasks created per month:")
print(C.dt.to_period("M").value_counts().sort_index().to_string())
print("\nDelay rate: not shifted vs shifted:")
print(df.groupby("is_shifted")["is_delayed"].agg(["mean", "size"]).round(3).to_string())

# ---------------------------------------------------------------- 8. Task Name structure
section("8. Task Name structure  (expected: '<Verb> <Component> #<n>')")
parts = df["Task Name"].str.extract(r"^(?P<verb>\S+)\s+(?P<component>.+?)\s+#(?P<num>\d+)$")
check("Task Name matches pattern", parts["verb"].isna(), df, ["Task ID", "Task Name"])
print(f"Distinct verbs: {parts['verb'].nunique()} -> {sorted(parts['verb'].dropna().unique())}")
print(f"Distinct components: {parts['component'].nunique()}")
comp_cat = pd.crosstab(parts["component"], df["Category"])
print(f"Components appearing in >1 category: {(comp_cat.gt(0).sum(axis=1) > 1).sum()} "
      f"of {len(comp_cat)}  (tells us if component is tied to category)")

# ---------------------------------------------------------------- Save
df = df.join(parts)
df.to_csv(OUT, index=False, date_format="%Y-%m-%d")
section(f"Saved cleaned data -> {OUT.name}  ({len(df)} rows, {df.shape[1]} cols)")
