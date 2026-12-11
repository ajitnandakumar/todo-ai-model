"""Shared helpers for EXP-002: data loading, target, R-01 split, Task ID check."""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split

HERE = Path(__file__).resolve().parent
EXP = HERE.parent
REPO = EXP.parent.parent
OUT = EXP / "outputs"
RAW = REPO / "data" / "raw" / "To-Do List DataSet - Sheet1.csv"
EXP1_TEST = (REPO / "sandbox" / "EXP-001-spike-delay-final-deadline" / "analysis"
             / "model_test_predictions.csv")
SEED = 42
LEAD_BINS = [0, 5, 9, 14, 99]
LEAD_LABELS = ["3-5", "6-9", "10-14", "15+"]


def rel(p):
    """Repo-relative path text, for printing."""
    return Path(p).resolve().relative_to(REPO).as_posix()


def load():
    """Raw data sorted by creation date then Task ID, with the new target and lead band."""
    df = pd.read_csv(RAW, keep_default_na=False, na_values=[""])
    for c in ["Task Creation Date", "Due Date", "Date Completed"]:
        df[c] = pd.to_datetime(df[c], format="%d-%m-%Y")
    df = df.sort_values(["Task Creation Date", "Task ID"]).reset_index(drop=True)
    df["late_vs_original"] = (df["Date Completed"] > df["Due Date"]).astype(int)
    df["lead_band"] = pd.cut(df["allocated_lead_days"], LEAD_BINS, labels=LEAD_LABELS).astype(str)
    return df


def split(df):
    """R-01: identical to EXP-001. Returns (train_idx, test_idx, id_check) and stops if IDs differ."""
    tr, te = train_test_split(np.arange(len(df)), test_size=0.2, stratify=df["is_delayed"].values,
                              random_state=SEED)
    mine = df["Task ID"].iloc[te].tolist()
    theirs = pd.read_csv(EXP1_TEST)["Task ID"].tolist()
    check = {"n_test_here": len(mine), "n_test_exp001": len(theirs),
             "same_ids_as_set": set(mine) == set(theirs), "same_ids_in_order": mine == theirs}
    if not check["same_ids_as_set"]:
        raise SystemExit("R-01 FAILED: test Task IDs differ from EXP-001. Stop and report.")
    return tr, te, check
