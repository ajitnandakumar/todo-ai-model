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


# ------------------------------------------------------------------ model helpers (step 2)
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, brier_score_loss, confusion_matrix,
                             f1_score, precision_recall_curve, precision_score, recall_score, roc_auc_score)
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.tree import DecisionTreeClassifier

TARGET = "late_vs_original"
TARGET_RECALL = 0.90
CAT = ["Priority", "Repeated Task"]
NUM = ["allocated_lead_days", "lead_sq", "lead_x_priority"]
PRIORITY_LEVEL = {"Low": 1, "Medium": 2, "High": 3, "Urgent": 4}


def add_inputs(df):
    """EXP-001's derived inputs (creation-time only)."""
    df = df.copy()
    df["lead_sq"] = df["allocated_lead_days"] ** 2
    df["lead_x_priority"] = df["allocated_lead_days"] * df["Priority"].map(PRIORITY_LEVEL)
    df["is_repeated_flag"] = (df["Repeated Task"] != "None").astype(int)
    return df


def prep():
    return ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore", drop="if_binary"), CAT),
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), NUM),
    ])


def estimators():
    """Same settings as EXP-001's 04_delay_model.py."""
    return {
        "Logistic regression": LogisticRegression(C=1.0, max_iter=5000),
        "Decision tree": DecisionTreeClassifier(max_depth=5, min_samples_leaf=20, random_state=SEED),
        "Random forest": RandomForestClassifier(n_estimators=300, min_samples_leaf=5, n_jobs=-1,
                                                random_state=SEED),
        "Gradient boosting": HistGradientBoostingClassifier(learning_rate=0.05, max_iter=300, max_depth=4,
                                                            random_state=SEED),
    }


def recall_threshold(y_true, p, target=TARGET_RECALL):
    """R-03: highest probability that still gives recall >= target."""
    _, rec, thr = precision_recall_curve(y_true, p)
    ok = np.where(rec[:-1] >= target)[0]
    if not len(ok):
        raise SystemExit("No cut-off reaches the target recall. Stop and report.")
    return float(thr[ok].max())


def metrics(y_true, p, thr):
    pred = (p >= thr).astype(int)
    tn, fp, fn, tp = confusion_matrix(y_true, pred, labels=[0, 1]).ravel()
    return {"roc_auc": roc_auc_score(y_true, p), "pr_auc": average_precision_score(y_true, p),
            "brier": brier_score_loss(y_true, p), "cutoff": thr,
            "accuracy": accuracy_score(y_true, pred), "precision": precision_score(y_true, pred, zero_division=0),
            "recall": recall_score(y_true, pred), "f1": f1_score(y_true, pred),
            "flagged_share": pred.mean(), "tp": tp, "fp": fp, "fn": fn, "tn": tn}
