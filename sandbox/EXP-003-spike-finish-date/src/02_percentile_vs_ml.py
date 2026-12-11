"""Step 2: H-03 (likely finish vs due date, on test) and H-04 (counting vs quantile model, CV on train).
Run from the repo root:  python sandbox/EXP-003-spike-finish-date/src/02_percentile_vs_ml.py
"""
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.model_selection import KFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

warnings.filterwarnings("ignore")
df = C.add_inputs(C.load())
tr, te, _ = C.split(df)
train, test = df.iloc[tr].reset_index(drop=True), df.iloc[te].reset_index(drop=True)

# ---------------------------------------------------------------- H-03
res = [C.plan_lookup(train, r.Priority, r["Repeated Task"], r.allocated_lead_days) for _, r in test.iterrows()]
test["p50"] = [x["p50"] for x in res]
s = test[test["p50"].notna()].copy()
s["p50"] = s["p50"].astype(float)
e_likely = (s["p50"] - s["duration"]).abs()
e_due = (s["allocated_lead_days"] - s["duration"]).abs()
h03 = pd.DataFrame([
    {"estimate": "likely finish (P50)", "n": len(s), "mean_abs_error_days": e_likely.mean(),
     "median_abs_error_days": e_likely.median(), "mean_signed_error_days": (s["p50"] - s["duration"]).mean()},
    {"estimate": "person's due date (lead)", "n": len(s), "mean_abs_error_days": e_due.mean(),
     "median_abs_error_days": e_due.median(), "mean_signed_error_days": (s["allocated_lead_days"] - s["duration"]).mean()},
])
h03.to_csv(C.OUT / "h03_error.csv", index=False, float_format="%.4f")
print(f"H-03 (test; {len(test) - len(s)} tasks without plan-for excluded)")
print(h03.round(4).to_string(index=False))
print(f"H-03 -> {'PASS' if e_likely.mean() < e_due.mean() else 'FAIL'}")

# ---------------------------------------------------------------- H-04
Q = 0.8
def pinball(y, p):
    d = y - p
    return np.maximum(Q * d, (Q - 1) * d)

kf = KFold(5, shuffle=True, random_state=C.SEED)
rows = []
for k, (a, b) in enumerate(kf.split(train), 1):
    fa, fb = train.iloc[a], train.iloc[b]
    cache, cnt_round, cnt_raw = {}, [], []
    for _, r in fb.iterrows():
        key = (r.Priority, r["Repeated Task"], r.allocated_lead_days)
        if key not in cache:
            cache[key] = C.plan_lookup(fa, *key, with_raw=True)
        cnt_round.append(cache[key]["p80"])
        cnt_raw.append(cache[key]["p80_raw"])
    fb = fb.assign(cr=cnt_round, cw=cnt_raw)
    ml = Pipeline([("prep", ColumnTransformer([("c", OneHotEncoder(handle_unknown="ignore"), C.CAT)],
                                              remainder="passthrough")),
                   ("m", HistGradientBoostingRegressor(loss="quantile", quantile=Q, random_state=C.SEED))])
    cols = C.CAT + ["allocated_lead_days"]
    ml.fit(fa[cols], fa["duration"])
    fb["ml"] = ml.predict(fb[cols])
    ok = fb["cr"].notna()
    y = fb.loc[ok, "duration"].to_numpy(float)
    rows.append({"fold": k, "n_heldout": len(fb), "n_excluded_no_plan_for": int((~ok).sum()), "n_scored": int(ok.sum()),
                 "counting_rounded": pinball(y, fb.loc[ok, "cr"].to_numpy(float)).mean(),
                 "counting_raw": pinball(y, fb.loc[ok, "cw"].to_numpy(float)).mean(),
                 "quantile_model": pinball(y, fb.loc[ok, "ml"].to_numpy(float)).mean(),
                 "_w": int(ok.sum())})
f = pd.DataFrame(rows)
w = f["_w"]
tot = {"fold": "all", "n_heldout": f["n_heldout"].sum(), "n_excluded_no_plan_for": f["n_excluded_no_plan_for"].sum(),
       "n_scored": f["n_scored"].sum()}
for c in ["counting_rounded", "counting_raw", "quantile_model"]:
    tot[c] = float((f[c] * w).sum() / w.sum())
f = pd.concat([f.drop(columns="_w"), pd.DataFrame([tot])], ignore_index=True)
f["rounded_vs_model_pct"] = (f["counting_rounded"] / f["quantile_model"] - 1) * 100
f["raw_vs_model_pct"] = (f["counting_raw"] / f["quantile_model"] - 1) * 100
f.to_csv(C.OUT / "h04_pinball_cv.csv", index=False, float_format="%.4f")
pd.set_option("display.width", 200)
print("\nH-04 (5-fold CV on train, P80 pinball loss, mean over held-out rows)")
print(f.round(4).to_string(index=False))
gap = float(f.iloc[-1]["rounded_vs_model_pct"])
print(f"H-04 -> {'PASS' if gap <= 2.0 else 'FAIL'} (counting rounded is {gap:+.2f}% vs model; limit +2%)")
print("\nWrote outputs/h03_error.csv, h04_pinball_cv.csv")
