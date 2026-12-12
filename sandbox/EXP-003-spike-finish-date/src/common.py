"""Shared helpers for EXP-003: data, R-01 split, copied EXP-002 delay model, R-04/R-05 plan-for lookup."""
import math
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
REPO = EXP.parent.parent
OUT = EXP / "outputs"
RAW = REPO / "data" / "raw" / "To-Do List DataSet - Sheet1.csv"
EXP2 = REPO / "sandbox" / "EXP-002-spike-original-due-date" / "outputs"   # read only
SEED = 42
MIN_SIMILAR = 20
LEAD_MIN, LEAD_MAX = 3, 21
PRIORITIES = ["Low", "Medium", "High", "Urgent"]
RECURRENCES = ["None", "Daily", "Weekly", "Bi-weekly", "Monthly"]
PRIORITY_LEVEL = {"Low": 1, "Medium": 2, "High": 3, "Urgent": 4}
CAT = ["Priority", "Repeated Task"]
NUM = ["allocated_lead_days", "lead_sq", "lead_x_priority"]
TARGET = "late_vs_original"


def rel(p):
    return Path(p).resolve().relative_to(REPO).as_posix()


def load():
    """Raw data sorted by creation date then Task ID; adds target and duration (min 1 day)."""
    df = pd.read_csv(RAW, keep_default_na=False, na_values=[""])
    for c in ["Task Creation Date", "Due Date", "Date Completed"]:
        df[c] = pd.to_datetime(df[c], format="%d-%m-%Y")
    df = df.sort_values(["Task Creation Date", "Task ID"]).reset_index(drop=True)
    df[TARGET] = (df["Date Completed"] > df["Due Date"]).astype(int)
    df["duration"] = (df["Date Completed"] - df["Task Creation Date"]).dt.days.clip(lower=1)
    return df


def add_inputs(df):
    """Copied from EXP-002: creation-time inputs only."""
    df = df.copy()
    df["lead_sq"] = df["allocated_lead_days"] ** 2
    df["lead_x_priority"] = df["allocated_lead_days"] * df["Priority"].map(PRIORITY_LEVEL)
    return df


def split(df):
    """R-01. Returns (train_idx, test_idx, check). Stops if the Task IDs differ from EXP-002's."""
    tr, te = train_test_split(np.arange(len(df)), test_size=0.2, stratify=df["is_delayed"].values,
                              random_state=SEED)
    ids = pd.read_csv(EXP2 / "split_ids.csv")
    pred_ids = pd.read_csv(EXP2 / "test_predictions.csv")["Task ID"].tolist()
    mine_te, mine_tr = df["Task ID"].iloc[te].tolist(), df["Task ID"].iloc[tr].tolist()
    check = {"n_train": len(tr), "n_test": len(te),
             "test_ids_equal_split_ids": set(mine_te) == set(ids.loc[ids["set"] == "test", "Task ID"]),
             "train_ids_equal_split_ids": set(mine_tr) == set(ids.loc[ids["set"] == "train", "Task ID"]),
             "test_order_equal_predictions": mine_te == pred_ids}
    if not (check["test_ids_equal_split_ids"] and check["train_ids_equal_split_ids"]):
        raise SystemExit("R-01 FAILED: Task IDs differ from EXP-002 split_ids.csv. Stop and report.")
    return tr, te, check


def delay_pipeline():
    """Copied from EXP-002 (prep + logistic regression, C=1.0, max_iter=5000)."""
    prep = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore", drop="if_binary"), CAT),
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), NUM),
    ])
    return Pipeline([("prep", prep), ("clf", LogisticRegression(C=1.0, max_iter=5000))])


def read_cutoff():
    return float(pd.read_csv(EXP2 / "h03_cutoff.csv")["cutoff"].iloc[0])


# ---------------------------------------------------------------- plan-for lookup (R-04, R-05)
# level: (lead window, ignore recurrence)
LEVELS = {1: (1, False), 2: (2, False), 3: (3, False), 4: (1, True)}


def plan_lookup(train, priority, recurrence, lead, with_raw=False):
    """R-04/R-05 from `train` only. Returns dict level (0 = none), similar_n, p50, p80 (days, or None)."""
    base = train[train["Priority"] == priority]
    n = 0
    for lvl, (w, ignore_rec) in LEVELS.items():
        m = base[(base["allocated_lead_days"] - lead).abs() <= w]
        if not ignore_rec:
            m = m[m["Repeated Task"] == recurrence]
        n = len(m)
        if n >= MIN_SIMILAR:
            d = m["duration"].to_numpy()
            p50 = int(math.floor(np.percentile(d, 50) + 0.5))
            p80 = int(math.ceil(round(float(np.percentile(d, 80)), 9)))
            out = {"fallback_level": lvl, "similar_n": n, "p50": p50, "p80": p80}
            if with_raw:
                out["p80_raw"] = float(np.percentile(d, 80))
            return out
    out = {"fallback_level": 0, "similar_n": n, "p50": None, "p80": None}
    if with_raw:
        out["p80_raw"] = None
    return out
