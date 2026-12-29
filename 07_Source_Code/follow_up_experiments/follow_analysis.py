"""Analysis of the Follow-up Experiments. EXPLORATORY: estimates, intervals and 1-point labels, no p values. Written before any test run was finished.

follow_analysis.py OLD_RUNS TEST_DATA SUMMARIES OUT_DIR FOLLOW_RUNS...      run from the folder made by make_source.sh, with analysis.py in it
Data, outcome and label rules are those of analysis.py. Difference: resamples draw the real people (15 on WISDM), not person numbers, for the old and
the new runs alike (known issue in 07_Source_Code/README.md). Limits of old comparisons can therefore differ by up to 0.17 points from the published ones."""
import csv, json, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from analysis import B, DL, FIELDS, boot, ci, cube, draws, label
old, data, summ, out = sys.argv[1:5]; F = {f: i for i, f in enumerate(FIELDS)}; SEEDS = range(1, 6); DEADLINES = dict(all=slice(None), **{str(int(1e3 * v)): slice(i, i + 1) for i, v in enumerate(DL)})
# first minus second. "/new" marks runs of the follow-up batches; retuned policies have the same name as the original
PAIRS = [("CRA/new", p) for p in ("B6/new", "B1", "B2", "B3", "B5b")] + [("CHEN/new", p) for p in ("B6E/new", "B6/new", "B1", "B2", "B3", "B5b")] + [("B6E/new", "B6/new")] \
    + [("UGSI/new", p) for p in ("B5c", "B6/new", "B1", "B2", "B3")] + [("UGSIP/new", p) for p in ("UGSI/new", "B5c", "B6/new")] + [(p + "/new", p) for p in ("B5a", "B5b", "B5d")] + [("B6/new", p + "/new") for p in ("B5a", "B5b", "B5d")] + [("B6/new", "B6"), ("B6/new", "B5b"), ("B6", "B5b/new")] \
    + [("CHEN/new", "B6E.t/new"), ("B6E.t/new", "B6E/new"), ("B6E.t/new", "B6/new"), ("B6E.t/new", "B5b")] \
    + [(u, p) for u in ("UGSI/new", "UGSIP/new") for p in ("B6E.t/new", "B6E/new", "B6C/new")] + [("B6C/new", "B6/new"), ("B6C/new", "B5b")]      # same tiers (batches e and f)


def load(job):
    key, path = job; c = json.load(open(path + ".config.json")); A, _, _ = cube((path, data, summ)); u = np.load(path + ".device.npz")["usage"]
    return key, A[:, np.unique(np.load(f"{data}/{c['dataset']}_test_meta.npz")["s"])], float((u[1, 2:4] - u[0, 2:4]).sum())


def main(folders):
    jobs = {}; valid = {}
    for root, mark in [(old + "/confirmatory", ""), (old + "/no_gain", "")] + [(f, "/new") for f in folders]:
        for l in open(root + "/runs.jsonl"):
            r = json.loads(l); d, c, p, s = r["run"].split("_"); k = (d, c, p + mark, int(s[1:]))
            if r["valid"] and not (mark and p == "B6" and k in jobs): jobs[k] = root + "/" + r["run"]     # fresh B6: the first batch counts; later ones only check the machine
    with ProcessPoolExecutor(4) as ex: X = {k: (a, b) for k, a, b in ex.map(load, jobs.items(), chunksize=8)}
    rows, levels = [], []; cells = sorted({k[:2] for k in X}); full = lambda d, c, p: all((d, c, p, s) in X for s in SEEDS)
    for i, d in enumerate(dict.fromkeys(k[0] for k in X)):
        W = None
        for c in [c for e, c in cells if e == d]:
            get = lambda p, f, sl: np.stack([X[d, c, "B2" if p == "B1" else p, s][0][F["local" if p == "B1" else f]][:, sl].sum(-1) for s in SEEDS]); by = lambda p: 0. if p == "B1" else sum(X[d, c, p, s][1] for s in SEEDS) / get(p, "n", slice(None)).sum()
            for p in sorted({k[2] for k in X}) + ["B1"]:
                if p != "B1" and not full(d, c, p): continue
                n = get(p, "n", slice(None)).sum() if p != "B1" else get("B2", "n", slice(None)).sum(); S = get(p, "sent", slice(None)).sum() if p != "B1" else 0
                levels.append(dict(dataset=d, condition=c, policy=p, ota=100 * get(p, "ota", slice(None)).sum() / n, ota_no_fallback=100 * get(p, "nofb", slice(None)).sum() / n, sent=100 * S / n, late_of_sent=100 * get(p, "late", slice(None)).sum() / S if S else "", bytes_per_request=by(p)))
            for a, b in PAIRS:
                if not full(d, c, a) or (b != "B1" and not full(d, c, b)): continue
                if W is None: W = draws(5, get(a, "n", slice(None)).shape[1], 2000 + i)
                for m in ("ota", "nofb"):
                    for name, sl in DEADLINES.items():
                        N = get(a, "n", sl); other = get(b, m, sl) if b != "B1" else np.stack([X[d, c, a, s][0][F["local"]][:, sl].sum(-1) for s in SEEDS]); e, v = boot(get(a, m, sl) - other, N, W)
                        rows.append(dict(dataset=d, condition=c, first=a, second=b, fallback="yes" if m == "ota" else "no", deadline_ms=name, difference=100 * e, low=ci(100 * v)[0], high=ci(100 * v)[1], label=label(100 * e, 100 * v), bytes_change_percent=100 * (by(a) / by(b) - 1) if by(b) and name == "all" else ""))
    pathlib.Path(out).mkdir(parents=True, exist_ok=True)
    for n, R in (("differences.csv", rows), ("levels.csv", levels)):
        with open(f"{out}/{n}", "w", newline="") as f: w = csv.DictWriter(f, list(R[0])); w.writeheader(); w.writerows({k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()} for r in R)
    drift = [r for r in rows if (r["first"], r["second"], r["fallback"], r["deadline_ms"]) == ("B6/new", "B6", "yes", "all")]
    print("fresh minus old B6, points:", {(r["dataset"], r["condition"]): round(r["difference"], 2) for r in drift}); print("flag old-run comparisons:", any(abs(r["difference"]) > .5 for r in drift)); return rows


if __name__ == "__main__": main(sys.argv[5:])
