"""Phase 8 - Export the trained models as a "model pack" the browser app can run.

Nothing is pre-computed for the delay model: we export its FORMULA (logistic regression weights,
category lists, scaling values). The JavaScript engine in viewer/model-engine.js evaluates it.
The deadline rules are exported as the tables they really are (measured durations per segment).

The pack also contains test cases with Python's answers, so the app can prove it computes the same
results as score_task() (see "self-test" in the app, or: node viewer/tests/run-tests.js).

To try a NEW model later: retrain (Phase 4/5), re-run this script, load the new model-pack.json in
the app. Any logistic-regression model built on the supported inputs loads with no code change.

Run from the repo root:  python sandbox/EXP-001-spike-delay-final-deadline/analysis/07_export_model_pack.py
"""
import importlib.util
import json
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
APP = HERE.parents[2] / "viewer"
sys.path.insert(0, str(HERE))

# Load score_task() from 06_score_task.py (file name starts with a digit, so import by path)
spec = importlib.util.spec_from_file_location("score_mod", HERE / "06_score_task.py")
score_mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(score_mod)
score_task = score_mod.score_task

A = joblib.load(HERE / "models" / "delay_model_A.joblib")
B = joblib.load(HERE / "models" / "delay_model_B.joblib")
DL = joblib.load(HERE / "models" / "deadline_models.joblib")
feats = pd.read_csv(HERE / "features.csv", keep_default_na=False, na_values=[""])
tests = pd.read_csv(HERE / "model_test_results.csv")


def export_logistic(bundle, label):
    """sklearn Pipeline(ColumnTransformer(OneHot, Impute+Scale), LogisticRegression) -> plain JSON."""
    pipe = bundle["pipeline"]
    prep, clf = pipe.named_steps["prep"], pipe.named_steps["clf"]
    if type(clf).__name__ != "LogisticRegression":
        raise TypeError(f"{label}: only LogisticRegression can be exported as a formula (got {type(clf).__name__})")
    coef = clf.coef_[0]
    pos = 0
    categorical, numeric = [], []
    for name, trans, cols in prep.transformers_:
        if name == "cat":
            for i, col in enumerate(cols):
                cats = list(trans.categories_[i])
                drop = trans.drop_idx_[i] if trans.drop_idx_ is not None else None
                weights = []
                for j, _ in enumerate(cats):
                    if drop is not None and j == drop:
                        weights.append(0.0)
                    else:
                        weights.append(float(coef[pos]))
                        pos += 1
                categorical.append({"feature": col, "categories": cats, "weights": weights})
        elif name == "num":
            sc = trans.named_steps["sc"]
            imp = trans.named_steps["imp"]
            for i, col in enumerate(cols):
                numeric.append({"feature": col, "mean": float(sc.mean_[i]), "scale": float(sc.scale_[i]),
                                "fill_if_missing": float(imp.statistics_[i]), "weight": float(coef[pos])})
                pos += 1
    assert pos == len(coef), f"{label}: exported {pos} weights but model has {len(coef)}"
    return {"type": "logistic", "intercept": float(clf.intercept_[0]), "categorical": categorical,
            "numeric": numeric, "threshold": float(bundle["threshold"])}


# ------------------------------------------------------------ deadline tables (measured, not modelled)
m1, m2 = DL["models"]["mode1"], DL["models"]["mode2"]
PRIOS = ["Urgent", "High", "Medium", "Low"]
REPS = ["None", "Daily", "Weekly", "Bi-weekly", "Monthly"]
rule_a = {p: {} for p in PRIOS}
for p in PRIOS:
    for r in REPS:
        row = pd.DataFrame([{"Priority": p, "Repeated Task": r}])
        rule_a[p][r] = {"p50_days": int(round(m1["p50"].predict(row)[0])),
                        "p80_days": int(np.ceil(m1["p80"].predict(row)[0]))}
due_check = {p: {r: {} for r in REPS} for p in PRIOS}
for (p, r, lead), v in m2["p80"].table_.items():
    due_check[p][r][str(int(lead))] = int(np.ceil(v))

# ------------------------------------------------------------ similar past tasks (explanation only)
def stats(g):
    return {"n": int(len(g)), "median_days": float(g["actual_duration_days"].median()),
            "p80_days": round(float(g["actual_duration_days"].quantile(0.8)), 1),
            "delay_rate": round(float(g["is_delayed"].mean()), 3),
            "median_lead_days": float(g["allocated_lead_days"].median())}


similar = {"by_type": {}, "by_type_priority_repeat": {}}
for (v, c), g in feats.groupby(["verb", "component"]):
    similar["by_type"][f"{v}|{c}"] = stats(g)
for (v, c, p, r), g in feats.groupby(["verb", "component", "Priority", "Repeated Task"]):
    similar["by_type_priority_repeat"][f"{v}|{c}|{p}|{r}"] = stats(g)

# ------------------------------------------------------------ test cases: Python's answers
created = date(2026, 1, 1)
cases = []
rng = np.random.default_rng(7)
for p in PRIOS:
    for r in REPS:
        for lead in [1, 3, 5, 8, 12, 16, 21, 25, 30]:
            cases.append({"priority": p, "repeated_task": r, "lead_days": lead})
for _ in range(60):
    lead = int(rng.integers(3, 22))
    cases.append({"priority": str(rng.choice(PRIOS)), "repeated_task": str(rng.choice(REPS)), "lead_days": lead,
                  "shift_days": int(rng.integers(1, 12)), "shift_count": int(rng.integers(1, 3)),
                  "shift_reason": str(rng.choice(score_mod.SHIFT_REASONS))})


def model_a_frame(p, r, lead):
    return pd.DataFrame([{"Priority": p, "Repeated Task": r, "allocated_lead_days": lead, "lead_sq": lead ** 2,
                          "lead_x_priority": lead * score_mod.PRIORITIES[p]}])


for c in cases:
    due = created + timedelta(days=c["lead_days"])
    kw = {}
    if "shift_days" in c:
        kw = {"shifted_due_date": due + timedelta(days=c["shift_days"]), "shift_reason": c["shift_reason"],
              "shift_count": c["shift_count"]}
    out = score_task("Test Task", c["priority"], c["repeated_task"], created=created, due_date=due, **kw)
    exp = {"risk_a": float(A["pipeline"].predict_proba(model_a_frame(c["priority"], c["repeated_task"],
                                                                       c["lead_days"]))[0, 1]),
           "rule_a_p50_days": out["suggestion"]["likely_days"], "rule_a_p80_days": out["suggestion"]["suggested_days"],
           "rule_b_days": out["suggestion_rule_b"]["days"],
           "due_check_safe_days": out["your_due_date"]["safe_finish_days"]}
    if kw:
        fb = model_a_frame(c["priority"], c["repeated_task"], c["lead_days"]).assign(**{
            "Shift Reason": c["shift_reason"], "is_shifted": 1, "shift_count": c["shift_count"],
            "shift_days": c["shift_days"], "shift_ratio": c["shift_days"] / c["lead_days"],
            "final_lead_days": c["lead_days"] + c["shift_days"]})
        exp["risk_b"] = float(B["pipeline"].predict_proba(fb)[0, 1])
    c["expected"] = exp

# ------------------------------------------------------------ assemble + write
row_a = tests[tests["model"].str.startswith("Model A: ")].iloc[0]
pack = {
    "pack_format": 1,
    "name": "Task delay model - logistic regression (priority, repeat, lead time)",
    "version": datetime.now().strftime("%Y-%m-%d %H:%M"),
    "trained_on": "To-Do List DataSet - Sheet1.csv (2025, 4,000 training tasks)",
    "test_metrics": {"roc_auc": round(float(row_a["roc_auc"]), 3), "recall": round(float(row_a["recall"]), 3),
                     "precision": round(float(row_a["precision"]), 3)},
    "settings": {"risk_target_rule_b": score_mod.RISK_TARGET, "observed_lead_days": list(score_mod.OBSERVED_LEAD),
                 "risk_bands": {"low_below": 0.15, "very_high_from": 0.70},
                 "duration_growth_per_extra_day": 1.5},
    "inputs": {"priorities": PRIOS, "priority_level": score_mod.PRIORITIES, "repeats": REPS,
               "shift_reasons": score_mod.SHIFT_REASONS,
               "verbs": sorted(feats["verb"].unique()), "components": sorted(feats["component"].unique())},
    "delay_model": export_logistic(A, "Model A"),
    "shift_model": export_logistic(B, "Model B"),
    "deadline": {"rule_a": rule_a, "rule_a_fallback": {"p50_days": int(round(float(np.quantile(feats["actual_duration_days"], .5)))),
                                                       "p80_days": int(np.ceil(m1["p80"].overall_))},
                 "due_check_p80": due_check},
    "similar_tasks": similar,
    "test_cases": cases,
}
APP.mkdir(exist_ok=True)
text = json.dumps(pack, indent=1)
(APP / "model-pack.json").write_text(text, encoding="utf-8")
(APP / "model-pack.js").write_text("// Default model pack, embedded so the app works when opened as a local file.\n"
                                   "// Generated by sandbox/EXP-001-spike-delay-final-deadline/analysis/07_export_model_pack.py - do not edit by hand.\n"
                                   f"window.DEFAULT_MODEL_PACK = {text};\n", encoding="utf-8")
print(f"Wrote {APP / 'model-pack.json'} and model-pack.js  ({len(text) / 1024:.0f} KB, {len(cases)} test cases)")
