"""Run lists for CR-A.   make_plans.py OUT_DIR [TUNED.json]     Without TUNED: the tuning lists. With it: the test list, CR-A and fresh B6 runs side by side.
TUNED.json must hold the delivered parameters of B6 and the chosen ones of CR-A."""
import json, pathlib, random, sys
from policies import POLICIES                                 # first: policies.py registers CR-A
from confroute import GRID
out = pathlib.Path(sys.argv[1]); out.mkdir(parents=True, exist_ok=True); write = lambda n, R: (out / f"{n}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in R)); MAIN = ("wisdm", "speech")
if len(sys.argv) < 3:
    for ds in MAIN: write(f"tuning_{ds}", [dict(dataset=ds, condition="MIX", policy="CRA", params=g, seed=101, model_seed=1, tag=f".c{i:02d}") for i, g in enumerate(GRID)])
else:
    T = json.load(open(sys.argv[2])); R = [dict(dataset=d, condition=f"N{c}", policy=p, params=T[d][p], seed=s, model_seed=s, tag="") for d in MAIN for c in range(1, 9) for s in range(1, 6) for p in ("CRA", "B6")]
    random.Random(20261227).shuffle(R); write("test", R)
