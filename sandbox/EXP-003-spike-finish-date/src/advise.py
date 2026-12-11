"""advise(): the two-date answer for a new task (spec 4.1). The delay model and the plan-for lookup are
fitted/computed from the 4,000 training tasks only (R-03). Import with the src/ folder on sys.path."""
import warnings
from datetime import timedelta

import pandas as pd

import common as C

warnings.filterwarnings("ignore")
NOTE = ("This estimate comes from how similar tasks went in the past. It does not know how much work this "
        "task needs or who does it.")
MSG_OUT_OF_RANGE = ("This deadline is outside anything in the data, so the estimate cannot be trusted.")
MSG_OK = "Your date looks realistic."
_STATE = {}


def _state():
    if not _STATE:
        df = C.add_inputs(C.load())
        tr, _, _ = C.split(df)
        train = df.iloc[tr].reset_index(drop=True)
        _STATE.update(train=train, model=C.delay_pipeline().fit(train, train[C.TARGET]), cutoff=C.read_cutoff())
    return _STATE


def advise(priority, repeated_task, created, due_date):
    """Returns a dict: risk, flagged, lead_days, likely_finish, plan_for, fallback_level, similar_n,
    extrapolated, message, note. Raises ValueError for A-00 cases."""
    if priority not in C.PRIORITIES:
        raise ValueError(f"A-00: unknown priority {priority!r}")
    if repeated_task not in C.RECURRENCES:
        raise ValueError(f"A-00: unknown recurrence {repeated_task!r}")
    created, due = pd.Timestamp(created).normalize(), pd.Timestamp(due_date).normalize()
    lead = (due - created).days
    if lead <= 0:
        raise ValueError("A-00: the due date must be after the creation date")
    st = _state()
    row = C.add_inputs(pd.DataFrame([{"Priority": priority, "Repeated Task": repeated_task,
                                      "allocated_lead_days": lead}]))
    risk = float(st["model"].predict_proba(row)[:, 1][0])
    flagged = risk >= st["cutoff"]
    in_range = C.LEAD_MIN <= lead <= C.LEAD_MAX
    out = {"risk": risk, "flagged": flagged, "lead_days": lead, "likely_finish": None, "plan_for": None,
           "fallback_level": 0, "similar_n": 0, "extrapolated": not in_range, "note": NOTE}
    if not in_range:                                            # A-02
        out["message"] = MSG_OUT_OF_RANGE
        return out
    pl = C.plan_lookup(st["train"], priority, repeated_task, lead)
    out["fallback_level"], out["similar_n"] = pl["fallback_level"], pl["similar_n"]
    if pl["p80"] is not None:
        out["likely_finish"] = (created + timedelta(days=pl["p50"])).date()
        out["plan_for"] = (created + timedelta(days=pl["p80"])).date()
    if not flagged:                                             # A-03
        out["message"] = MSG_OK
    elif out["plan_for"] is not None and pd.Timestamp(out["plan_for"]) > due:   # A-04
        out["message"] = (f"You are likely to miss this date. Plan for {out['plan_for'].isoformat()} "
                          "(80% of similar tasks were done by then). Keep working to your own date.")
    else:
        out["message"] = "You are likely to miss this date. The risk is high."
    return out
