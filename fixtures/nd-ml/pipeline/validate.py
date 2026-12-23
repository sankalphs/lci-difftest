import sys
import pandas as pd

df = pd.read_csv(sys.argv[1])
bad = []
if df.isna().any().any():
    bad.append("nulls:%d" % df.isna().sum().sum())
for c in ("x", "z"):
    if df[c].dtype.kind != "f":
        bad.append("type:%s:%s" % (c, df[c].dtype))
if not df.y.isin([0, 1]).all():
    bad.append("range:y")
print("DIFF::%s=%s" % (sys.argv[1].split("/")[1].split(".")[0], ",".join(bad) or "ok"))
sys.exit(len(bad))
