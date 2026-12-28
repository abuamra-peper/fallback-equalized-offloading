"""Run lists of the Follow-up Experiments except CR-A (see confroute_plans.py).
make_plans.py OUT_DIR tuning                    tuning lists: a (UGSI, CHEN), b (wider ranges), c (UGSIP), d (wider ranges, UCI-HAR)
make_plans.py OUT_DIR test BATCH TUNED.json OLD.json     test list of one batch. In b and d only policies whose parameters changed are run."""
import json, pathlib, random, sys
from policies import POLICIES                                # first: policies.py registers the new policies
from extra_policies import GRID, WIDER
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); MAIN = ("wisdm", "speech"); N = [f"N{i}" for i in range(1, 9)]
def write(n, R): (out / f"{n}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in R)); print(n, len(R))
tune = lambda ds, p, G, mark: [dict(dataset=ds, condition="MIX", policy=p, params=g, seed=101, model_seed=1, tag=f".{mark}{i:02d}") for i, g in enumerate(G)]
if sys.argv[2] == "tuning":
    write("tuning_a", [r for ds in MAIN for p in ("UGSI", "CHEN") for r in tune(ds, p, GRID[p], "c")]); write("tuning_c", [r for ds in MAIN for r in tune(ds, "UGSIP", GRID["UGSIP"], "c")])
    write("tuning_b", [r for ds in MAIN for p, G in WIDER[ds].items() for r in tune(ds, p, G, "w")]); write("tuning_d", [r for p, G in WIDER["ucihar"].items() for r in tune("ucihar", p, G, "w")])
else:
    b, T, O = sys.argv[3], *(json.load(open(f)) for f in sys.argv[4:6]); run = lambda ds, c, p, s, tag="": dict(dataset=ds, condition=c, policy=p, params=T[ds][p], seed=s, model_seed=s, tag=tag); R = []
    if b == "a": R = [run(ds, c, p, s) for ds in MAIN for c in N for s in range(1, 6) for p in ("UGSI", "CHEN", "B6E")]
    if b == "c": R = [run(ds, c, "UGSIP", s) for ds in MAIN for c in N for s in range(1, 6)]
    if b in "bd": R = [run(ds, c, p, s) for ds in (MAIN if b == "b" else ("ucihar",)) for p in WIDER[ds] if T[ds][p] != O[ds][p] for c in (N if b == "b" else ("N1", "N3", "N8")) for s in range(1, 6)]
    if R and b != "d": R += [run(ds, c, "B6", 1) for ds in MAIN for c in ("N1", "N8")]          # has the machine changed since the first batch?
    random.Random(f"20261227{b}").shuffle(R); write(f"test_{b}", R)
