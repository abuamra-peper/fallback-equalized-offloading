"""Control runs (tag .k) against the same runs of an earlier batch: on-time accuracy with and without the fallback, in points.   control_check.py TEST_DATA NEW_RUNS OLD_RUNS OUT.csv"""
import csv, glob, os, sys, numpy as np, metrics
data, new, old, out = sys.argv[1:5]; R = []
def level(f): _, _, r = metrics.load(f, data); o = metrics.outcomes(r); return 100 * o["ota"].mean(), 100 * (r["tier"] > 0).mean()
for f in sorted(glob.glob(new + "/*.k_s*.device.npz")):
    n = os.path.basename(f)[:-11]; a, b = level(f[:-11]), level(f"{old}/{n.replace('.k', '')}"); R.append(dict(run=n.replace(".k", ""), new_ota=round(a[0], 4), old_ota=round(b[0], 4), difference=round(a[0] - b[0], 4), sent_difference=round(a[1] - b[1], 4)))
w = csv.DictWriter(open(out, "w", newline=""), list(R[0])); w.writeheader(); w.writerows(R); d = np.array([r["difference"] for r in R]); print(len(R), "controls; mean", d.mean().round(3), "largest", d[np.abs(d).argmax()], "largest sent", max((r["sent_difference"] for r in R), key=abs))
