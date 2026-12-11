"""Step 3: H-05 (advice rules over 600 cases + Human's case + lead 0) and H-06 (flagged test tasks).
Run from the repo root:  python sandbox/EXP-003-spike-finish-date/src/03_advise_checks.py
"""
import re
import sys
from pathlib import Path

import pandas as pd

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C
from advise import MSG_OK, MSG_OUT_OF_RANGE, NOTE, advise

DATE = re.compile(r"\d{4}-\d{2}-\d{2}|\d{1,2}[/-]\d{1,2}[/-]\d{2,4}")
created = pd.Timestamp("2026-01-01")

# ---------------------------------------------------------------- H-05
rows = []
for pr in C.PRIORITIES:
    for rc in C.RECURRENCES:
        for lead in range(1, 31):
            a = advise(pr, rc, created, created + pd.Timedelta(days=lead))
            rows.append({"priority": pr, "recurrence": rc, "lead": lead, "risk": a["risk"], "flagged": a["flagged"],
                         "extrapolated": a["extrapolated"], "plan_for": a["plan_for"], "message": a["message"],
                         "message_has_date": bool(DATE.search(a["message"])), "note_ok": a["note"] == NOTE})
h = pd.DataFrame(rows)
h.to_csv(C.OUT / "h05_cases.csv", index=False, float_format="%.6f")
inr = h[(h["lead"] >= 3) & (h["lead"] <= 21)]
outr = h[~h["lead"].between(3, 21)]
nf = inr[~inr["flagged"]]
bad_nf = int((nf["message_has_date"] | (nf["message"] != MSG_OK)).sum())
bad_out = int((outr["message"] != MSG_OUT_OF_RANGE).sum() + (~outr["extrapolated"]).sum())
human = advise("High", "None", created, created + pd.Timedelta(days=2))
human_ok = human["message"] == MSG_OUT_OF_RANGE and human["extrapolated"]
try:
    advise("High", "None", created, created)
    lead0 = "no error"
except ValueError as e:
    lead0 = str(e)
lead0_ok = lead0.startswith("A-00")
fl = inr[inr["flagged"]]
with_date = int(fl["message_has_date"].sum())
print(f"H-05: {len(h)} cases; in range {len(inr)} (not flagged {len(nf)}, flagged {len(fl)}); out of range {len(outr)} "
      f"(flagged among them: {int(outr['flagged'].sum())})")
print(f"  non-flagged in-range cases whose message is not the fixed no-date sentence or has a date: {bad_nf}")
print(f"  out-of-range cases without the A-02 message / not marked extrapolated: {bad_out}")
print(f"  flagged in-range: message with a plan-for date {with_date}, risk-only message {len(fl) - with_date}")
print(f"  Human's case (High, None, 2 days): risk {human['risk']:.3f}, flagged {human['flagged']}, "
      f"extrapolated {human['extrapolated']}, message: {human['message']}")
print(f"  lead 0: {lead0}")
print(f"  A-05 note present in all cases: {bool(h['note_ok'].all())}")
h05_pass = bad_nf == 0 and bad_out == 0 and human_ok and lead0_ok and bool(h["note_ok"].all())
print(f"H-05 -> {'PASS' if h05_pass else 'FAIL'}")
pd.DataFrame([{"check": "in-range non-flagged cases", "n": len(nf), "violations": bad_nf},
              {"check": "out-of-range cases (leads 1-2, 22-30)", "n": len(outr), "violations": bad_out},
              {"check": "Human case: High, None, 2 days gets A-02", "n": 1, "violations": int(not human_ok)},
              {"check": "lead 0 raises A-00", "n": 1, "violations": int(not lead0_ok)}]
             ).to_csv(C.OUT / "h05_summary.csv", index=False)

# ---------------------------------------------------------------- H-06
df = C.load()
_, te, _ = C.split(df)
test = df.iloc[te].reset_index(drop=True)
recs = []
for _, r in test.iterrows():
    a = advise(r.Priority, r["Repeated Task"], r["Task Creation Date"], r["Due Date"])
    recs.append({"Task ID": r["Task ID"], "risk": a["risk"], "flagged": a["flagged"], "plan_for": a["plan_for"],
                 "missed_due": bool(r["Date Completed"] > r["Due Date"]),
                 "done_by_plan_for": (a["plan_for"] is not None and r["Date Completed"] <= pd.Timestamp(a["plan_for"])),
                 "plan_for_after_due": (a["plan_for"] is not None and pd.Timestamp(a["plan_for"]) > r["Due Date"])})
t = pd.DataFrame(recs)
f = t[t["flagged"]]
m = f[f["missed_due"]]
summary = pd.DataFrame([{
    "n_test": len(t), "n_flagged": len(f), "flagged_share": len(f) / len(t),
    "flagged_that_missed_due": len(m), "share_flagged_missed_due": len(m) / len(f),
    "missed_and_done_by_plan_for": int(m["done_by_plan_for"].sum()),
    "share_missed_done_by_plan_for": m["done_by_plan_for"].mean(),
    "share_all_flagged_done_by_plan_for": f["done_by_plan_for"].mean(),
    "flagged_with_plan_for_after_due": int(f["plan_for_after_due"].sum()),
    "flagged_risk_only_message": int((~f["plan_for_after_due"]).sum()),
    "all_test_missed_due": int(t["missed_due"].sum()),
    "all_missed_caught_by_flag": int((t["missed_due"] & t["flagged"]).sum())}])
summary.to_csv(C.OUT / "h06_flagged.csv", index=False, float_format="%.4f")
s = summary.iloc[0]
print(f"\nH-06 (test, cut-off {C.read_cutoff():.6f}): flagged {int(s.n_flagged)} of {int(s.n_test)} ({s.flagged_share:.3f}); "
      f"of flagged, missed due date {int(s.flagged_that_missed_due)} ({s.share_flagged_missed_due:.3f})")
print(f"  flagged and missed: done by plan-for {int(s.missed_and_done_by_plan_for)} of {int(s.flagged_that_missed_due)} "
      f"= {s.share_missed_done_by_plan_for:.3f}; all flagged done by plan-for {s.share_all_flagged_done_by_plan_for:.3f}")
print(f"  flagged with plan-for after due date (date shown) {int(s.flagged_with_plan_for_after_due)}; "
      f"risk-only message {int(s.flagged_risk_only_message)}")
print(f"  all missed tasks {int(s.all_test_missed_due)}; caught by flag {int(s.all_missed_caught_by_flag)}")
print(f"H-06 -> {'PASS' if s.share_missed_done_by_plan_for >= 0.70 else 'FAIL'} (needs >= 0.70)")
print("\nWrote outputs/h05_cases.csv, h05_summary.csv, h06_flagged.csv")
