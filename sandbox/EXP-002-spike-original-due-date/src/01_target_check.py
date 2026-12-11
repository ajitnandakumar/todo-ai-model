"""H-01: compute late_vs_original and check it against is_delayed / is_shifted.
Also writes the R-01 check and the split table. Prints package versions vs requirements.txt.
Run from the repo root:  python sandbox/EXP-002-spike-original-due-date/src/01_target_check.py
"""
import platform
import sys
from importlib import metadata
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common as C

df = C.load()
tr, te, chk = C.split(df)
C.OUT.mkdir(exist_ok=True)

# ---- versions (flag mismatch only)
print("Python", platform.python_version())
for line in (C.REPO / "requirements.txt").read_text().splitlines():
    if "==" in line and not line.startswith("#"):
        pkg, ver = line.strip().split("==")
        got = metadata.version(pkg)
        print(f"  {pkg} required {ver} installed {got} {'OK' if got == ver else 'MISMATCH'}")

# ---- R-01
pd.DataFrame([chk]).to_csv(C.OUT / "r01_check.csv", index=False)
print("R-01 check:", chk)
split_ids = pd.DataFrame({"Task ID": df["Task ID"],
                          "set": "train"})
split_ids.loc[te, "set"] = "test"
split_ids.to_csv(C.OUT / "split_ids.csv", index=False)

# ---- H-01
late, dl, sh = df["late_vs_original"], df["is_delayed"], df["is_shifted"]
uns, shf = sh == 0, sh == 1
rows = [
    ("tasks_total", len(df)),
    ("tasks_unshifted", int(uns.sum())),
    ("tasks_shifted", int(shf.sum())),
    ("unshifted_rows_where_late_differs_from_is_delayed", int((late[uns] != dl[uns]).sum())),
    ("rows_where_late_is_lower_than_is_delayed", int((late < dl).sum())),
    ("shifted_rows_late_but_not_is_delayed", int(((late == 1) & (dl == 0) & shf).sum())),
    ("late_share_overall", late.mean()),
    ("late_share_unshifted", late[uns].mean()),
    ("late_share_shifted", late[shf].mean()),
    ("is_delayed_share_overall", dl.mean()),
    ("is_delayed_share_shifted", dl[shf].mean()),
    ("late_share_train", late.iloc[tr].mean()),
    ("late_share_test", late.iloc[te].mean()),
    ("is_delayed_share_test", dl.iloc[te].mean()),
]
out = pd.DataFrame(rows, columns=["measure", "value"])
out.to_csv(C.OUT / "h01_target_check.csv", index=False, float_format="%.4f")
print(out.to_string(index=False))
ok = rows[3][1] == 0 and rows[4][1] == 0
print("H-01:", "PASS" if ok else "FAIL")
print("Wrote outputs/r01_check.csv, split_ids.csv, h01_target_check.csv")
