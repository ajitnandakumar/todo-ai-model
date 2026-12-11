"""H-02: which columns drive late_vs_original. Group rates, chi-square, Cramer's V (all 5,000 tasks).
Run from the repo root:  python sandbox/EXP-002-spike-original-due-date/src/02_drivers.py
"""
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import chi2_contingency

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

df = C.load()
C.split(df)  # R-01 check (stops on mismatch)
df["creation_month"] = df["Task Creation Date"].dt.strftime("%m")
df["due_weekday"] = df["Due Date"].dt.day_name()
df["recurring"] = np.where(df["Repeated Task"] == "None", "No", "Yes")

VARS = ["Priority", "Repeated Task", "lead_band", "Category", "creation_month", "due_weekday"]
EXPECT = {"Priority": "driver", "Repeated Task": "driver", "lead_band": "driver",
          "Category": "non-driver", "creation_month": "non-driver", "due_weekday": "non-driver"}
alpha = 0.05 / len(VARS)

rates, tests = [], []
for v in VARS:
    g = df.groupby(v)["late_vs_original"].agg(["size", "sum", "mean"]).reset_index()
    for _, r in g.iterrows():
        rates.append({"variable": v, "level": r[v], "n": int(r["size"]), "late": int(r["sum"]),
                      "late_rate": r["mean"]})
    ct = pd.crosstab(df[v], df["late_vs_original"])
    chi2, p, dof, _ = chi2_contingency(ct, correction=False)
    n = ct.values.sum()
    V = np.sqrt(chi2 / (n * (min(ct.shape) - 1)))
    sig = p < alpha
    if EXPECT[v] == "driver":
        meets = bool(sig and V >= 0.30)
    else:
        meets = bool(V < 0.10)
    tests.append({"variable": v, "expected": EXPECT[v], "levels": ct.shape[0], "chi2": chi2, "dof": dof,
                  "p_value": p, "bonferroni_alpha": alpha, "significant": bool(sig), "cramers_v": V,
                  "meets_rule": meets})
pd.DataFrame(rates).to_csv(C.OUT / "h02_group_rates.csv", index=False, float_format="%.4f")
t = pd.DataFrame(tests)
t.to_csv(C.OUT / "h02_tests.csv", index=False, float_format="%.6g")
pd.set_option("display.width", 200)
print(t[["variable", "expected", "chi2", "p_value", "significant", "cramers_v", "meets_rule"]]
      .to_string(index=False, float_format=lambda x: f"{x:.4g}"))
print(pd.DataFrame(rates).round(3).to_string(index=False))
print("H-02:", "PASS" if t["meets_rule"].all() else "FAIL")

# ---- chart: late rate by lead band, one line per priority
pv = df.pivot_table(index="lead_band", columns="Priority", values="late_vs_original", aggfunc="mean")
pv = pv.reindex(C.LEAD_LABELS)[["Low", "Medium", "High", "Urgent"]]
fig, ax = plt.subplots(figsize=(6.5, 4))
for col in pv.columns:
    ax.plot(pv.index, pv[col], marker="o", label=col)
ax.set_xlabel("Lead time (days from creation to original due date)")
ax.set_ylabel("Share late vs original due date")
ax.set_ylim(0, 1)
ax.legend(title="Priority")
ax.set_title("Late rate by lead band and priority (5,000 tasks)")
fig.tight_layout()
fig.savefig(C.OUT / "fig_late_by_lead_priority.png", dpi=120)
print("Wrote outputs/h02_group_rates.csv, h02_tests.csv, fig_late_by_lead_priority.png")
