"""H-05, H-06, and the report-only AUC interval for H-03.
Scores the same 1,000 test tasks with EXP-001's saved model (read only) against the new target.
Run from the repo root:  python sandbox/EXP-002-spike-original-due-date/src/05_compare.py
"""
import sys
import warnings
from pathlib import Path

import joblib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score, roc_curve

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

warnings.filterwarnings("ignore")
EXP1 = C.REPO / "sandbox" / "EXP-001-spike-delay-final-deadline" / "analysis"
sys.path.insert(0, str(EXP1))  # EXP-001's model_utils must be importable to load its model (T-04 exception)

df = C.load()
C.split(df)  # R-01 check
pred_file = C.OUT / "test_predictions.csv"
if not pred_file.exists():
    raise SystemExit("Run 04_model_test.py first.")
t = pd.read_csv(pred_file, keep_default_na=False, na_values=[""])  # "None" is a value
y = t[C.TARGET].values
cut_new = float(pd.read_csv(C.OUT / "h03_cutoff.csv")["cutoff"].iloc[0])

# ---- EXP-001 model on the same tasks
pack = joblib.load(EXP1 / "models" / "delay_model_A.joblib")
cut_old = float(pack["threshold"])
t["p_late_exp001"] = pack["pipeline"].predict_proba(t)[:, 1]
# sanity: same probabilities as EXP-001's own saved test predictions, and its own AUC on its own target
e1 = pd.read_csv(C.EXP1_TEST).set_index("Task ID")
max_diff = float((t.set_index("Task ID")["p_late_exp001"] - e1["p_delay"]).abs().max())
auc_own = roc_auc_score(t["is_delayed"], t["p_late_exp001"])
print(f"Sanity: max |p - EXP-001 saved p| = {max_diff:.4f} (saved values are rounded to 4 decimals); "
      f"EXP-001 model AUC on its own target = {auc_own:.4f}")
assert max_diff < 1e-3, "EXP-001 model does not reproduce its saved predictions. Stop and report."

p_new, p_old = t["p_late"].values, t["p_late_exp001"].values
rows = []
for name, p, cut in [("EXP-002 model (trained on new target)", p_new, cut_new),
                     ("EXP-001 model (trained on final-deadline target)", p_old, cut_old)]:
    m = C.metrics(y, p, cut)
    rows.append({"model": name, **{k: m[k] for k in ["roc_auc", "cutoff", "precision", "recall", "flagged_share",
                                                    "tp", "fp", "fn", "tn"]}})
cmp_ = pd.DataFrame(rows)
cmp_.to_csv(C.OUT / "h05_comparison.csv", index=False, float_format="%.4f")
pd.set_option("display.width", 220)
print(cmp_.round(4).to_string(index=False))

# ---- bootstrap: same 2,000 resamples of the 1,000 test tasks for H-03 interval and H-05 difference
rng = np.random.default_rng(C.SEED)
B = 2000
a_new, a_old = [], []
for _ in range(B):
    i = rng.integers(0, len(y), len(y))
    if y[i].min() == y[i].max():
        continue
    a_new.append(roc_auc_score(y[i], p_new[i]))
    a_old.append(roc_auc_score(y[i], p_old[i]))
a_new, a_old = np.array(a_new), np.array(a_old)
diff = a_new - a_old
q = lambda x: (np.percentile(x, 2.5), np.percentile(x, 97.5))
auc_new, auc_old = roc_auc_score(y, p_new), roc_auc_score(y, p_old)
boot = pd.DataFrame([
    {"measure": "EXP-002 model test AUC", "estimate": auc_new, "ci95_low": q(a_new)[0], "ci95_high": q(a_new)[1]},
    {"measure": "EXP-001 model test AUC (new target)", "estimate": auc_old, "ci95_low": q(a_old)[0],
     "ci95_high": q(a_old)[1]},
    {"measure": "AUC difference (EXP-002 minus EXP-001)", "estimate": auc_new - auc_old,
     "ci95_low": q(diff)[0], "ci95_high": q(diff)[1]}])
boot["resamples"] = len(a_new)
boot["seed"] = C.SEED
boot.to_csv(C.OUT / "h05_auc_bootstrap.csv", index=False, float_format="%.4f")
boot[boot["measure"] == "EXP-002 model test AUC"].drop(columns=[]).to_csv(
    C.OUT / "h03_auc_bootstrap.csv", index=False, float_format="%.4f")
print(boot.round(4).to_string(index=False))
d = auc_new - auc_old
print(f"H-05 AUC difference {d:.4f} (rule: >= 0.01) -> {'PASS' if d >= 0.01 else 'FAIL'}")

# ---- H-06: recall by is_shifted (group only)
def wilson(k, n, z=1.96):
    ph = k / n
    den = 1 + z * z / n
    c = (ph + z * z / (2 * n)) / den
    h = z * np.sqrt(ph * (1 - ph) / n + z * z / (4 * n * n)) / den
    return c - h, c + h

h6 = []
for name, p, cut in [("EXP-002 model", p_new, cut_new), ("EXP-001 model", p_old, cut_old)]:
    pr = (p >= cut).astype(int)
    for g, label in [(1, "shifted"), (0, "never shifted")]:
        mk = (t["is_shifted"].values == g) & (y == 1)
        n, k = int(mk.sum()), int(pr[mk].sum())
        lo, hi = wilson(k, n)
        h6.append({"model": name, "group": label, "tasks_in_group": int((t["is_shifted"].values == g).sum()),
                   "late_tasks": n, "caught": k, "recall": k / n, "ci95_low": lo, "ci95_high": hi})
h6 = pd.DataFrame(h6)
h6.to_csv(C.OUT / "h06_recall_by_shift.csv", index=False, float_format="%.4f")
print(h6.round(4).to_string(index=False))
r = float(h6[(h6["model"] == "EXP-002 model") & (h6["group"] == "shifted")]["recall"].iloc[0])
print(f"H-06 recall on shifted tasks {r:.4f} (rule: >= 0.90) -> {'PASS' if r >= 0.90 else 'FAIL'}")

# ---- chart
fig, ax = plt.subplots(figsize=(5.5, 5))
for name, p in [(f"EXP-002 model (AUC {auc_new:.3f})", p_new), (f"EXP-001 model (AUC {auc_old:.3f})", p_old)]:
    fpr, tpr, _ = roc_curve(y, p)
    ax.plot(fpr, tpr, label=name)
ax.plot([0, 1], [0, 1], "--", color="grey")
ax.set_xlabel("False positive rate"); ax.set_ylabel("True positive rate (recall)")
ax.set_title("Test tasks, target: late vs original due date"); ax.legend(loc="lower right")
fig.tight_layout()
fig.savefig(C.OUT / "fig_roc_compare.png", dpi=120)
print("Wrote outputs/h05_comparison.csv, h05_auc_bootstrap.csv, h03_auc_bootstrap.csv, h06_recall_by_shift.csv, fig_roc_compare.png")
