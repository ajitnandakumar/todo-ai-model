"""Export the viewer's model pack (format 2) from EXP-002 and EXP-003.  VIEW-001, V-01 to V-03.

Run from the repo root:  python viewer/tools/export_pack.py

- Refits the EXP-002 delay model on the 4,000 training tasks (code copied, EXP-002 is not imported).
- V-02: its test predictions must equal EXP-002's test_predictions.csv at 6 decimals, or it stops.
- Builds the plan-for table (EXP-003 rules R-04/R-05) from the training tasks and checks it against
  EXP-003's plan_for_table.csv.
- V-03: test cases come from EXP-003's advise() (imported read-only as the oracle).
- Writes viewer/model-pack.json and viewer/model-pack.js. Writes nothing under sandbox/.
"""
import json
import math
import sys
from datetime import datetime
from pathlib import Path

sys.dont_write_bytecode = True  # nothing may be written under sandbox/

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import recall_score, precision_score, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

REPO = Path(__file__).resolve().parents[2]
VIEWER = REPO / "viewer"
RAW = REPO / "data" / "raw" / "To-Do List DataSet - Sheet1.csv"
EXP2 = REPO / "sandbox" / "EXP-002-spike-original-due-date" / "outputs"
EXP3 = REPO / "sandbox" / "EXP-003-spike-finish-date"


def rel(p):
    return Path(p).resolve().relative_to(REPO).as_posix()


SEED = 42
MIN_SIMILAR = 20
LEAD_MIN, LEAD_MAX = 3, 21
PRIORITIES = ["Low", "Medium", "High", "Urgent"]
RECURRENCES = ["None", "Daily", "Weekly", "Bi-weekly", "Monthly"]
PRIORITY_LEVEL = {"Low": 1, "Medium": 2, "High": 3, "Urgent": 4}
CAT = ["Priority", "Repeated Task"]
NUM = ["allocated_lead_days", "lead_sq", "lead_x_priority"]
TARGET = "late_vs_original"
LEVELS = {1: (1, False), 2: (2, False), 3: (3, False), 4: (1, True)}  # level: (lead window, ignore recurrence)
CREATED = "2026-01-01"


def fail(msg):
    raise SystemExit(f"STOP: {msg}")


# ---------------------------------------------------------------- data and model (copied from EXP-002 / EXP-003)
def load():
    df = pd.read_csv(RAW, keep_default_na=False, na_values=[""])
    for c in ["Task Creation Date", "Due Date", "Date Completed"]:
        df[c] = pd.to_datetime(df[c], format="%d-%m-%Y")
    df = df.sort_values(["Task Creation Date", "Task ID"]).reset_index(drop=True)
    df[TARGET] = (df["Date Completed"] > df["Due Date"]).astype(int)
    df["duration"] = (df["Date Completed"] - df["Task Creation Date"]).dt.days.clip(lower=1)
    return df


def add_inputs(df):
    df = df.copy()
    df["lead_sq"] = df["allocated_lead_days"] ** 2
    df["lead_x_priority"] = df["allocated_lead_days"] * df["Priority"].map(PRIORITY_LEVEL)
    return df


def delay_pipeline():
    prep = ColumnTransformer([
        ("cat", OneHotEncoder(handle_unknown="ignore", drop="if_binary"), CAT),
        ("num", Pipeline([("imp", SimpleImputer(strategy="median")), ("sc", StandardScaler())]), NUM),
    ])
    return Pipeline([("prep", prep), ("clf", LogisticRegression(C=1.0, max_iter=5000))])


def plan_lookup(train, priority, recurrence, lead):
    base = train[train["Priority"] == priority]
    n = 0
    for lvl, (w, ignore_rec) in LEVELS.items():
        m = base[(base["allocated_lead_days"] - lead).abs() <= w]
        if not ignore_rec:
            m = m[m["Repeated Task"] == recurrence]
        n = len(m)
        if n >= MIN_SIMILAR:
            d = m["duration"].to_numpy()
            return {"level": lvl, "n": n,
                    "p50": int(math.floor(np.percentile(d, 50) + 0.5)),
                    "p80": int(math.ceil(round(float(np.percentile(d, 80)), 9)))}
    return {"level": 0, "n": n, "p50": None, "p80": None}


# ---------------------------------------------------------------- 1. split and model
df = add_inputs(load())
tr, te = train_test_split(np.arange(len(df)), test_size=0.2, stratify=df["is_delayed"].values, random_state=SEED)
train, test = df.iloc[tr].reset_index(drop=True), df.iloc[te].reset_index(drop=True)
ids = pd.read_csv(EXP2 / "split_ids.csv")
if set(test["Task ID"]) != set(ids.loc[ids["set"] == "test", "Task ID"]) or \
        set(train["Task ID"]) != set(ids.loc[ids["set"] == "train", "Task ID"]):
    fail("the Task IDs of the split differ from EXP-002 split_ids.csv")
print(f"Split: {len(train)} train, {len(test)} test; Task IDs equal EXP-002's split_ids.csv")

model = delay_pipeline().fit(train, train[TARGET])
cutoff = float(pd.read_csv(EXP2 / "h03_cutoff.csv")["cutoff"].iloc[0])

# ---------------------------------------------------------------- 2. V-02: test predictions equal EXP-002's
ref = pd.read_csv(EXP2 / "test_predictions.csv")
p_test = pd.Series(model.predict_proba(test)[:, 1], index=test["Task ID"])
ref_p = ref.set_index("Task ID")["p_late"]
if set(ref_p.index) != set(p_test.index):
    fail("EXP-002 test_predictions.csv has different Task IDs")
equal = int((p_test.round(6).loc[ref_p.index].to_numpy() == ref_p.to_numpy()).sum())
print(f"V-02: {equal} of {len(ref_p)} test predictions equal EXP-002's at 6 decimals")
if equal != len(ref_p):
    fail("test predictions differ from EXP-002")
y_true = test.set_index("Task ID").loc[ref_p.index, TARGET].to_numpy()
y_pred = (p_test.loc[ref_p.index].to_numpy() >= cutoff).astype(int)
metrics = {"roc_auc": round(float(roc_auc_score(y_true, p_test.loc[ref_p.index])), 3),
           "recall": round(float(recall_score(y_true, y_pred)), 3),
           "precision": round(float(precision_score(y_true, y_pred)), 3)}
print(f"Test metrics at cut-off {cutoff}: {metrics}")

# ---------------------------------------------------------------- 3. model as a formula
prep, clf = model.named_steps["prep"], model.named_steps["clf"]
cats = prep.named_transformers_["cat"].categories_
num = prep.named_transformers_["num"]
coef = clf.coef_[0]
categorical, k = [], 0
for feat, cs in zip(CAT, cats):
    categorical.append({"feature": feat, "categories": [str(c) for c in cs],
                        "weights": [float(w) for w in coef[k:k + len(cs)]]})
    k += len(cs)
numeric = []
for i, feat in enumerate(NUM):
    numeric.append({"feature": feat, "mean": float(num.named_steps["sc"].mean_[i]),
                    "scale": float(num.named_steps["sc"].scale_[i]), "weight": float(coef[k + i]),
                    "fill_if_missing": float(num.named_steps["imp"].statistics_[i])})
delay_model = {"type": "logistic", "target": TARGET, "intercept": float(clf.intercept_[0]),
               "categorical": categorical, "numeric": numeric, "threshold": cutoff}

# ---------------------------------------------------------------- 4. plan-for table, checked against EXP-003's
plan_for = {p: {r: {} for r in RECURRENCES} for p in PRIORITIES}
for p in PRIORITIES:
    for r in RECURRENCES:
        for lead in range(LEAD_MIN, LEAD_MAX + 1):
            plan_for[p][r][str(lead)] = plan_lookup(train, p, r, lead)
ref_t = pd.read_csv(EXP3 / "outputs" / "plan_for_table.csv", keep_default_na=False)
bad = 0
for _, rw in ref_t.iterrows():
    e = plan_for[rw.priority][rw.recurrence][str(int(rw.lead))]
    got = (int(rw.fallback_level), int(rw.similar_n), None if rw.P50 == "" else int(rw.P50),
           None if rw.P80 == "" else int(rw.P80))
    bad += (e["level"], e["n"], e["p50"], e["p80"]) != got
print(f"Plan-for table: {len(ref_t)} rows checked against EXP-003 plan_for_table.csv, {bad} differ")
if bad or len(ref_t) != len(PRIORITIES) * len(RECURRENCES) * (LEAD_MAX - LEAD_MIN + 1):
    fail("plan-for table differs from EXP-003")

# ---------------------------------------------------------------- 5. V-03: test cases from advise() (oracle)
sys.path.insert(0, str(EXP3 / "src"))
import advise as ORACLE  # noqa: E402  (read-only import; it fits its own copy of the model)

created = pd.Timestamp(CREATED)
cases, nerr = [], 0
for p in PRIORITIES:
    for r in RECURRENCES:
        for lead in range(0, 31):
            c = {"priority": p, "repeated_task": r, "lead_days": lead}
            try:
                o = ORACLE.advise(p, r, CREATED, created + pd.Timedelta(days=lead))
            except ValueError:
                c["expected"] = {"error": True}
                nerr += 1
            else:
                if o["lead_days"] != lead:
                    fail("oracle lead differs")
                c["expected"] = {
                    "risk": o["risk"], "flagged": bool(o["flagged"]),
                    "likely_finish": o["likely_finish"].isoformat() if o["likely_finish"] else None,
                    "plan_for": o["plan_for"].isoformat() if o["plan_for"] else None,
                    "fallback_level": o["fallback_level"], "similar_n": o["similar_n"],
                    "extrapolated": bool(o["extrapolated"]), "message": o["message"]}
            cases.append(c)
# the exported cut-off and model must agree with the oracle
if ORACLE._state()["cutoff"] != cutoff:
    fail("oracle cut-off differs")
print(f"V-03: {len(cases)} test cases from advise() ({nerr} expected errors, {len(cases) - nerr} answers)")

# ---------------------------------------------------------------- 6. write the pack
pack = {
    "pack_format": 2,
    "name": "Task delay model - missing your own due date (logistic regression) with plan-for date",
    "version": datetime.now().strftime("%Y-%m-%d %H:%M"),
    "trained_on": "To-Do List DataSet - Sheet1.csv (2025, 4,000 training tasks)",
    "source_experiments": ["EXP-002", "EXP-003"],
    "test_metrics": metrics,
    "settings": {"observed_lead_days": [LEAD_MIN, LEAD_MAX],
                 "risk_bands": {"low_below": 0.15, "very_high_from": 0.70},
                 "test_created": CREATED},
    "inputs": {"priorities": PRIORITIES, "priority_level": PRIORITY_LEVEL, "repeats": RECURRENCES},
    "delay_model": delay_model,
    "plan_for": plan_for,
    "messages": {
        "out_of_range": ORACLE.MSG_OUT_OF_RANGE,
        "ok": ORACLE.MSG_OK,
        "miss_plan": "You are likely to miss this date. Plan for {plan_for} (80% of similar tasks were done by then). "
                     "Keep working to your own date.",
        "miss_high": "You are likely to miss this date. The risk is high.",
        "note": ORACLE.NOTE,
    },
    "test_cases": cases,
}
text = json.dumps(pack, indent=1)
(VIEWER / "model-pack.json").write_text(text, encoding="utf-8")
(VIEWER / "model-pack.js").write_text(
    "// Default model pack, embedded so the app works when opened as a local file.\n"
    "// Generated by viewer/tools/export_pack.py - do not edit by hand.\n"
    f"window.DEFAULT_MODEL_PACK = {text};\n", encoding="utf-8")
print(f"Wrote viewer/model-pack.json and viewer/model-pack.js (format 2, {len(text) / 1024:.0f} KB, {len(cases)} test cases)")
