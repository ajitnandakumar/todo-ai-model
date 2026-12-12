"""Step 1: R-01 split check, R-02 model rebuild check, plan-for table, H-01, H-02.
Run from the repo root:  python sandbox/EXP-003-spike-finish-date/src/01_rebuild_and_table.py
"""
import sys
import warnings
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

warnings.filterwarnings("ignore")
C.OUT.mkdir(exist_ok=True)
df = C.add_inputs(C.load())
tr, te, chk = C.split(df)
train, test = df.iloc[tr].reset_index(drop=True), df.iloc[te].reset_index(drop=True)
print(f"R-01: train {chk['n_train']}, test {chk['n_test']}, ids equal split_ids.csv "
      f"(test {chk['test_ids_equal_split_ids']}, train {chk['train_ids_equal_split_ids']}), "
      f"test order equals test_predictions.csv: {chk['test_order_equal_predictions']}")

# ---- R-02
model = C.delay_pipeline().fit(train, train[C.TARGET])
p = model.predict_proba(test)[:, 1]
stored = pd.read_csv(C.EXP2 / "test_predictions.csv").set_index("Task ID").loc[test["Task ID"], "p_late"].to_numpy()
raw_diff = float(np.abs(p - stored).max())
n_equal6 = int((np.abs(np.round(p, 6) - stored) < 1e-9).sum())
r02_pass = n_equal6 == len(test) and raw_diff <= 5e-7 + 1e-12
cutoff = C.read_cutoff()
flags_same = int(((p >= cutoff) == (stored >= cutoff)).sum())
print(f"R-02: {n_equal6}/{len(test)} equal at 6 decimals; max raw diff {raw_diff:.3e}; "
      f"-> {'PASS' if r02_pass else 'FAIL'}. Cut-off {cutoff:.6f}; same flag as stored on {flags_same}/{len(test)}")
pd.DataFrame([{**chk, "n_equal_at_6dp": n_equal6, "max_raw_diff": raw_diff, "r02_pass": r02_pass,
               "cutoff": cutoff, "same_flag_as_stored": flags_same}]).to_csv(
    C.OUT / "r01_r02_check.csv", index=False, float_format="%.10g")
if not r02_pass:
    raise SystemExit("R-02 FAILED. Stop and report.")

# ---- plan-for table (T-03): every priority x recurrence x lead 3-21, training tasks only
rows = []
for pr in C.PRIORITIES:
    for rc in C.RECURRENCES:
        for lead in range(C.LEAD_MIN, C.LEAD_MAX + 1):
            rows.append({"Priority": pr, "Repeated Task": rc, "allocated_lead_days": lead,
                         **C.plan_lookup(train, pr, rc, lead)})
tab = pd.DataFrame(rows)
grid = C.add_inputs(tab[["Priority", "Repeated Task", "allocated_lead_days"]])
tab["risk"] = model.predict_proba(grid)[:, 1]
tab = tab.rename(columns={"p50": "P50", "p80": "P80", "Priority": "priority",
                          "Repeated Task": "recurrence", "allocated_lead_days": "lead"})
tab["P50"] = tab["P50"].astype("Int64")
tab["P80"] = tab["P80"].astype("Int64")
tab.to_csv(C.OUT / "plan_for_table.csv", index=False, float_format="%.6f")
by_lvl = tab["fallback_level"].value_counts().sort_index()
print(f"\nPlan-for table: {len(tab)} rows; rows by level (0 = no plan-for date): {by_lvl.to_dict()}")

# ---- H-01
t = test.copy()
res = [C.plan_lookup(train, r.Priority, r["Repeated Task"], r.allocated_lead_days) for _, r in t.iterrows()]
t["level"] = [x["fallback_level"] for x in res]
t["similar_n"] = [x["similar_n"] for x in res]
t["p80"] = [x["p80"] for x in res]
lv = t["level"].value_counts().sort_index()
h01 = pd.DataFrame({"level": lv.index, "n_test_tasks": lv.values, "share": lv.values / len(t)})
h01.to_csv(C.OUT / "h01_levels.csv", index=False, float_format="%.4f")
share1 = float((t["level"] == 1).mean())
none = int((t["level"] == 0).sum())
print(f"\nH-01: test tasks by level {lv.to_dict()}; level-1 share {share1:.3f}; without plan-for {none}; "
      f"min similar_n {int(t['similar_n'].min())}; leads in test {t['allocated_lead_days'].min()}-"
      f"{t['allocated_lead_days'].max()}")
h01_pass = share1 >= 0.95 and none == 0
print(f"H-01 -> {'PASS' if h01_pass else 'FAIL'}")

# ---- H-02
s = t[t["level"] > 0].copy()
s["met"] = (s["duration"] <= s["p80"]).astype(int)
s["recurring"] = np.where(s["Repeated Task"] == "None", "one-off", "recurring")
out = [{"group": "overall", "value": "all", "n": len(s), "share_met": s["met"].mean()}]
for g, col in [("priority", "Priority"), ("recurring", "recurring")]:
    for k, d in s.groupby(col):
        out.append({"group": g, "value": k, "n": len(d), "share_met": d["met"].mean()})
h02 = pd.DataFrame(out)
h02.to_csv(C.OUT / "h02_coverage.csv", index=False, float_format="%.4f")
print("\nH-02 (excluded, no plan-for date:", none, ")")
print(h02.round(4).to_string(index=False))
ov = float(h02.loc[0, "share_met"])
pg = h02[h02["group"] == "priority"]["share_met"]
h02_pass = 0.75 <= ov <= 0.85 and bool(((pg >= 0.70) & (pg <= 0.90)).all())
print(f"H-02 -> {'PASS' if h02_pass else 'FAIL'} (overall {ov:.3f}; priority range {pg.min():.3f}-{pg.max():.3f})")

# ---- H-02 context: raw (unrounded) P80, level-1 similar tasks only; and rounded for the same tasks
def raw_p80(r):
    m = train[(train["Priority"] == r.Priority) & (train["Repeated Task"] == r["Repeated Task"])
              & ((train["allocated_lead_days"] - r.allocated_lead_days).abs() <= 1)]
    return len(m), float(np.percentile(m["duration"], 80)) if len(m) else np.nan
rp = [raw_p80(r) for _, r in t.iterrows()]
t["n1"] = [x[0] for x in rp]
t["raw_p80"] = [x[1] for x in rp]
l1 = t[t["level"] == 1]
ctx = pd.DataFrame([
    {"variant": "R-05 rounded P80, all served tasks", "n": len(s), "share_met": s["met"].mean()},
    {"variant": "R-05 rounded P80, level-1 tasks only", "n": len(l1), "share_met": (l1["duration"] <= l1["p80"]).mean()},
    {"variant": "raw P80, level-1 tasks only", "n": len(l1), "share_met": (l1["duration"] <= l1["raw_p80"]).mean()},
    {"variant": "raw P80, level-1 window, every test task (any n)", "n": int(t["raw_p80"].notna().sum()),
     "share_met": (t["duration"] <= t["raw_p80"])[t["raw_p80"].notna()].mean()},
])
ctx.to_csv(C.OUT / "h02_raw_coverage.csv", index=False, float_format="%.4f")
print("\nH-02 context (rounding effect):")
print(ctx.round(4).to_string(index=False))

fig, ax = plt.subplots(figsize=(7, 3.6))
ax.bar(h02["group"] + ": " + h02["value"], h02["share_met"], color="#4C78A8")
ax.axhspan(0.75, 0.85, color="green", alpha=0.12, label="overall pass band")
ax.axhline(0.8, color="k", lw=0.8, ls="--")
ax.set_ylim(0.5, 1.0)
ax.set_ylabel("Share finished by plan-for date")
ax.set_title("H-02: plan-for date coverage on test tasks")
ax.legend(loc="lower right")
plt.xticks(rotation=30, ha="right")
fig.tight_layout()
fig.savefig(C.OUT / "fig_h02_coverage.png", dpi=110)
print("\nWrote outputs/: r01_r02_check.csv, plan_for_table.csv, h01_levels.csv, h02_coverage.csv, h02_raw_coverage.csv, fig_h02_coverage.png")
