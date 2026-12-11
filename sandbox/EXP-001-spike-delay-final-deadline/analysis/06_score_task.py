"""Phase 6 - Score a new task: delay risk + suggested deadline + similar past tasks.

    from score_task import ...   (or run this file directly for demos)

    score_task(task_name="Deploy Dashboard UI", priority="Low", repeated_task="None",
               created="2026-01-05", due_date="2026-01-20")

Inputs (only what a to-do app knows when the task is created):
    task_name      free text; "<Verb> <Component> ..." enables the similar-tasks lookup
    priority       Low | Medium | High | Urgent
    repeated_task  None | Daily | Weekly | Bi-weekly | Monthly
    created        date the task is created (default: today)
    due_date       optional - the user's intended deadline (enables Mode 2 + risk at that date)
    shifted_due_date, shift_reason, shift_count
                   optional - if the deadline was later moved, re-scores with Model B

Output: a dict with delay risk, suggested deadline(s), similar past tasks, and caveats.

Run from the repo root:
    python sandbox/EXP-001-spike-delay-final-deadline/analysis/06_score_task.py            # demo tasks
    python sandbox/EXP-001-spike-delay-final-deadline/analysis/06_score_task.py --verify   # check it reproduces Phase 4/5 test results
    python sandbox/EXP-001-spike-delay-final-deadline/analysis/06_score_task.py --table    # Rule A vs Rule B per segment -> deadline_rules_comparison.csv

Two deadline rules are returned, because they disagree in this data:
    Rule A ("suggestion")        P80 of past durations for this priority x recurrence.
    Rule B ("suggestion_rule_b") longest deadline whose predicted delay risk stays <= 20%.
Tasks given longer deadlines took ~1.5 extra days per extra day, so Rule A deadlines are often overrun.
"""
import json
import re
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import joblib
import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))  # so model_utils (used inside the saved deadline model) can be found

PRIORITIES = {"Low": 1, "Medium": 2, "High": 3, "Urgent": 4}
REPEATS = ["None", "Daily", "Weekly", "Bi-weekly", "Monthly"]
SHIFT_REASONS = ["Client Feedback Delay", "Dependency Block", "Resource Reallocation", "Scope Expansion",
                 "Technical Roadblock"]
OBSERVED_LEAD = (3, 21)  # lead times seen in the data; outside this the models extrapolate
RISK_TARGET = 0.20       # Rule B: longest deadline whose predicted delay risk stays at or below this
NAME_RE = re.compile(r"^(?P<verb>\S+)\s+(?P<component>.+?)(?:\s+#\d+)?$")

_MODEL_A = joblib.load(HERE / "models" / "delay_model_A.joblib")
_MODEL_B = joblib.load(HERE / "models" / "delay_model_B.joblib")
_DEADLINE = joblib.load(HERE / "models" / "deadline_models.joblib")
_HISTORY = pd.read_csv(HERE / "features.csv", keep_default_na=False, na_values=[""],
                       usecols=["Task Name", "verb", "component", "Priority", "Repeated Task",
                                "actual_duration_days", "is_delayed", "allocated_lead_days"])


# ------------------------------------------------------------ helpers
def _to_date(d):
    if d is None or isinstance(d, date):
        return d
    for fmt in ("%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(str(d), fmt).date()
        except ValueError:
            pass
    raise ValueError(f"Unrecognised date '{d}' (use YYYY-MM-DD or DD-MM-YYYY)")


def _risk_band(p, threshold):
    if p < 0.15:
        return "Low"
    if p < threshold:
        return "Medium"
    if p < 0.70:
        return "High"
    return "Very high"


def _model_a_row(priority, repeat, lead):
    return pd.DataFrame([{"Priority": priority, "Repeated Task": repeat, "allocated_lead_days": lead,
                          "lead_sq": lead ** 2, "lead_x_priority": lead * PRIORITIES[priority]}])


def _delay_risk(priority, repeat, lead):
    p = float(_MODEL_A["pipeline"].predict_proba(_model_a_row(priority, repeat, lead))[0, 1])
    return {"probability": round(p, 3), "band": _risk_band(p, _MODEL_A["threshold"]),
            "flagged": p >= _MODEL_A["threshold"], "lead_days": lead}


def _rule_b_days(priority, repeat, target=RISK_TARGET):
    """Longest lead (within the observed range) whose Model A delay risk is <= target, or None."""
    leads = np.arange(OBSERVED_LEAD[0], OBSERVED_LEAD[1] + 1)
    X = pd.concat([_model_a_row(priority, repeat, int(L)) for L in leads], ignore_index=True)
    p = _MODEL_A["pipeline"].predict_proba(X)[:, 1]
    ok = leads[p <= target]
    return (int(ok.max()) if len(ok) else None), float(p[0])


def _similar_tasks(task_name, priority, repeat):
    m = NAME_RE.match(task_name.strip())
    verb, comp = (m["verb"], m["component"]) if m else (None, None)
    h = _HISTORY

    def summ(rows, label):
        if rows.empty:
            return {"match": label, "n": 0}
        return {"match": label, "n": int(len(rows)),
                "median_duration_days": round(float(rows["actual_duration_days"].median()), 1),
                "p80_duration_days": round(float(rows["actual_duration_days"].quantile(0.8)), 1),
                "delay_rate": round(float(rows["is_delayed"].mean()), 3),
                "median_lead_given_days": round(float(rows["allocated_lead_days"].median()), 1)}

    out = []
    if re.search(r"#\d+$", task_name.strip()):
        out.append(summ(h[h["Task Name"] == task_name.strip()], "exact task name"))
    if verb:
        vc = h[(h["verb"] == verb) & (h["component"] == comp)]
        out.append(summ(vc[(vc["Priority"] == priority) & (vc["Repeated Task"] == repeat)],
                        f"'{verb} {comp}' with same priority and recurrence"))
        out.append(summ(vc, f"'{verb} {comp}', any priority or recurrence"))
    return out


# ------------------------------------------------------------ main entry point
def score_task(task_name, priority, repeated_task="None", created=None, due_date=None,
               shifted_due_date=None, shift_reason=None, shift_count=1):
    repeated_task = "None" if repeated_task in (None, "", "No") else repeated_task
    if priority not in PRIORITIES:
        raise ValueError(f"priority must be one of {list(PRIORITIES)}")
    if repeated_task not in REPEATS:
        raise ValueError(f"repeated_task must be one of {REPEATS}")
    created = _to_date(created) or date.today()
    due_date, shifted_due_date = _to_date(due_date), _to_date(shifted_due_date)
    notes = []

    # --- Mode 1: suggested deadline from priority + recurrence
    m1 = _DEADLINE["models"]["mode1"]
    row = pd.DataFrame([{"Priority": priority, "Repeated Task": repeated_task}])
    p50 = int(round(m1["p50"].predict(row)[0]))
    p80 = int(np.ceil(m1["p80"].predict(row)[0]))
    result = {
        "task": {"name": task_name, "priority": priority, "repeated_task": repeated_task,
                 "created": created.isoformat(), "due_date": due_date.isoformat() if due_date else None},
        "suggestion": {
            "likely_finish": (created + timedelta(days=p50)).isoformat(), "likely_days": p50,
            "suggested_deadline": (created + timedelta(days=p80)).isoformat(), "suggested_days": p80,
            "meaning": "80% of similar past tasks finished within the suggested days; half within the likely days",
        },
    }
    # Rule B - the deadline people actually tend to meet
    b_days, risk_min = _rule_b_days(priority, repeated_task)
    result["suggestion_rule_b"] = {
        "deadline": (created + timedelta(days=b_days)).isoformat() if b_days else None,
        "days": b_days,
        "meaning": f"Longest deadline (within {OBSERVED_LEAD[0]}-{OBSERVED_LEAD[1]} days) at which past tasks of "
                   f"this type had <= {RISK_TARGET:.0%} predicted risk of finishing late",
    }
    if b_days is None:
        notes.append(f"Rule B: no deadline between {OBSERVED_LEAD[0]} and {OBSERVED_LEAD[1]} days keeps delay risk "
                     f"under {RISK_TARGET:.0%} (lowest is {risk_min:.0%} at {OBSERVED_LEAD[0]} days). "
                     "Consider raising priority, splitting the task, or making it recurring.")
    if p80 > OBSERVED_LEAD[1]:
        notes.append(f"Suggested {p80} days is longer than any deadline in the data (max {OBSERVED_LEAD[1]}). "
                     "Past tasks took ~1.5 extra days per extra day given, so a long deadline may itself "
                     "stretch the task - consider splitting it.")

    # --- Delay risk IF the suggested deadline were set as the deadline
    result["risk_at_suggested_deadline"] = _delay_risk(priority, repeated_task, p80)
    if result["risk_at_suggested_deadline"]["flagged"]:
        b_txt = (f"Rule B suggests {b_days} days instead" if b_days else
                 "Rule B finds no deadline that keeps the risk low")
        notes.append(f"Conflict: Rule A ({p80} days) covers 80% of past durations, but tasks GIVEN {p80} days in "
                     "the past usually overran them (risk "
                     f"{result['risk_at_suggested_deadline']['probability']:.0%}). {b_txt}. In this data, longer "
                     "deadlines go with longer durations (~1.5 days per extra day given), so a tighter deadline "
                     "or splitting the task may work better than more time. This is a correlation in probably "
                     "synthetic data, not proven cause and effect.")

    # --- Mode 2: user's own due date
    if due_date:
        lead = (due_date - created).days
        if lead < 1:
            raise ValueError("due_date must be after created")
        risk = _delay_risk(priority, repeated_task, lead)
        m2 = _DEADLINE["models"]["mode2"]
        row2 = pd.DataFrame([{"Priority": priority, "Repeated Task": repeated_task, "allocated_lead_days": lead}])
        if m2["p80"].known(row2)[0]:
            safe = int(np.ceil(m2["p80"].predict(row2)[0]))
            source = "past tasks with the same priority, recurrence and lead time"
        else:
            safe = p80
            source = "priority + recurrence only (no past task had this exact lead time)"
            notes.append(f"Lead time of {lead} days was never seen with this priority/recurrence; "
                         "the check falls back to the Mode 1 estimate.")
        recommended = max(lead, safe)
        result["your_due_date"] = {
            "lead_days": lead, "delay_risk": risk,
            "safe_finish_days": safe, "based_on": source,
            "recommended_deadline": (created + timedelta(days=recommended)).isoformat(),
            "recommendation": ("Keep your due date" if recommended == lead else
                               f"Move the deadline out by {recommended - lead} day(s), "
                               "or reduce the scope / raise priority"),
        }
        if recommended > OBSERVED_LEAD[1]:
            notes.append(f"Recommended {recommended} days is beyond any deadline in the data "
                         f"(max {OBSERVED_LEAD[1]}); extending this far is untested.")
        if not OBSERVED_LEAD[0] <= lead <= OBSERVED_LEAD[1]:
            notes.append(f"Lead time {lead} days is outside the observed range {OBSERVED_LEAD}; "
                         "risk is an extrapolation.")

        # --- Model B: deadline was shifted
        if shifted_due_date:
            if shift_reason not in SHIFT_REASONS:
                raise ValueError(f"shift_reason must be one of {SHIFT_REASONS}")
            shift_days = (shifted_due_date - due_date).days
            if shift_days <= 0:
                raise ValueError("shifted_due_date must be after due_date")
            rb = _model_a_row(priority, repeated_task, lead).assign(
                **{"Shift Reason": shift_reason, "is_shifted": 1, "shift_count": shift_count,
                   "shift_days": shift_days, "shift_ratio": shift_days / lead,
                   "final_lead_days": lead + shift_days})
            pb = float(_MODEL_B["pipeline"].predict_proba(rb)[0, 1])
            result["after_shift"] = {"new_deadline": shifted_due_date.isoformat(), "shift_days": shift_days,
                                     "delay_probability": round(pb, 3),
                                     "band": _risk_band(pb, _MODEL_B["threshold"]),
                                     "change_vs_before": round(pb - risk["probability"], 3)}
    else:
        notes.append("No due date given: risk is shown for the suggested deadline only.")

    result["similar_past_tasks"] = _similar_tasks(task_name, priority, repeated_task)
    result["notes"] = notes + ["Model trained on 2025 data that is probably synthetic and has no information "
                               "about who does the task; treat numbers as indicative."]
    return result


# ------------------------------------------------------------ verification against Phase 4/5
def verify():
    tp = pd.read_csv(HERE / "model_test_predictions.csv", keep_default_na=False, na_values=[""])
    dp = pd.read_csv(HERE / "deadline_test_predictions.csv", keep_default_na=False, na_values=[""])
    feats = pd.read_csv(HERE / "features.csv", keep_default_na=False, na_values=[""])
    feats["Task Creation Date"] = pd.to_datetime(feats["Task Creation Date"])
    feats["Due Date"] = pd.to_datetime(feats["Due Date"])
    sample = tp.sample(200, random_state=0).merge(feats[["Task ID", "Task Creation Date", "Due Date"]], on="Task ID")
    diffs = []
    for r in sample.itertuples():
        out = score_task(r._2, r.Priority, r._4, created=r._12.date(), due_date=r._13.date())
        diffs.append(abs(out["your_due_date"]["delay_risk"]["probability"] - r.p_delay))
    print(f"Model A: max |score_task - Phase 4 test prediction| over 200 tasks = {max(diffs):.4f} "
          f"(<= 0.0005 expected from rounding)")
    # Mode 1 deadline model is refitted on ALL data in Phase 5, so compare with the saved table instead
    table = pd.read_csv(HERE / "deadline_suggestion_table.csv", keep_default_na=False, na_values=[""])
    bad = 0
    for r in table.itertuples():
        out = score_task("Check Task", r.Priority, r._2, created="2026-01-01")
        bad += out["suggestion"]["suggested_days"] != r.safe_days_P80
    print(f"Mode 1: {len(table) - bad}/{len(table)} segments match deadline_suggestion_table.csv")


def rules_table():
    """Rule A vs Rule B for every priority x recurrence segment -> deadline_rules_comparison.csv."""
    rows = []
    for pr in ["Urgent", "High", "Medium", "Low"]:
        for rp in ["Daily", "Weekly", "Bi-weekly", "Monthly", "None"]:
            out = score_task("Table Task", pr, rp, created="2026-01-01")
            b, risk_min = _rule_b_days(pr, rp)
            rows.append({"Priority": pr, "Repeated Task": rp,
                         "rule_a_days_P80": out["suggestion"]["suggested_days"],
                         "risk_if_rule_a_deadline_set": out["risk_at_suggested_deadline"]["probability"],
                         "rule_b_days_risk_le_20pct": b, "lowest_risk_in_range": round(risk_min, 3),
                         "conflict": out["risk_at_suggested_deadline"]["flagged"]})
    t = pd.DataFrame(rows)
    t.to_csv(HERE / "deadline_rules_comparison.csv", index=False)
    print(t.to_string(index=False))


if __name__ == "__main__":
    if "--verify" in sys.argv:
        verify()
        sys.exit()
    if "--table" in sys.argv:
        rules_table()
        sys.exit()
    demos = [
        dict(task_name="Deploy Dashboard UI", priority="Low", repeated_task="None",
             created="2026-01-05", due_date="2026-01-25"),
        dict(task_name="Review Security Patch", priority="Urgent", repeated_task="Weekly",
             created="2026-01-05", due_date="2026-01-09"),
        dict(task_name="Migrate Billing Pipeline", priority="Medium", repeated_task="None",
             created="2026-01-05"),
        dict(task_name="Audit Quarterly Audit Report", priority="Medium", repeated_task="None",
             created="2026-01-05", due_date="2026-01-17", shifted_due_date="2026-01-22",
             shift_reason="Scope Expansion"),
    ]
    for d in demos:
        print(json.dumps(score_task(**d), indent=2, default=str))
        print("-" * 70)
