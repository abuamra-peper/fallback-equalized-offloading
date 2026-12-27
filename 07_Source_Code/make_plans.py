"""Write the run lists for run_block.py. Usage: make_plans.py OUT_DIR [TUNED.json]
Tuning lists need nothing. The other lists need the tuned parameters and are for test data only (run.py --test)."""
import json, pathlib, random, sys
from policies import ABLATIONS, grid

out = pathlib.Path(sys.argv[1]); TUNABLE = ["B4", "B5a", "B5b", "B5c", "B5d", "B6"]; NET = ["B2", "B3"] + TUNABLE; MAIN = ["wisdm", "speech"]; ALL = [f"N{i}" for i in range(1, 9)]
TUNE_SEED, SEEDS = 101, range(1, 6)                          # tuning never shares a network seed with the test runs


def write(name, rows): (out / f"{name}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows)); print(name, len(rows), "runs")


for ds in MAIN + ["ucihar"]:
    write(f"tuning_{ds}", [dict(dataset=ds, condition="MIX", policy=p, params=g, seed=TUNE_SEED, model_seed=1, tag=f".c{i:02d}") for p in TUNABLE for i, g in enumerate(grid(p))])
if len(sys.argv) > 2:
    T = json.load(open(sys.argv[2])); rng = random.Random(20261222); par = lambda d, p: T[d].get(p, {})
    def blocks(cells, variants):
        """One block = one dataset, condition and run seed. Blocks are in random order, and so are the runs inside each block."""
        b = [(d, c, s) for d, c in cells for s in SEEDS]; rng.shuffle(b); rows = []
        for d, c, s in b:
            r = [dict(dataset=d, condition=c, policy=p, params=q, seed=s, model_seed=s, tag=t) for p, q, t in variants(d)]; rng.shuffle(r); rows += r
        return rows
    main = lambda d: [(p, par(d, p), "") for p in NET]
    write("confirmatory", blocks([(d, c) for d in MAIN for c in ALL], main)); write("no_gain", blocks([("ucihar", c) for c in ("N1", "N3", "N8")], main))
    write("oracle_probes", blocks([(d, c) for d in MAIN for c in ALL] + [("ucihar", c) for c in ("N1", "N3", "N8")], lambda d: [("PROBE", {}, "")]))
    write("ablation", blocks([(d, c) for d in MAIN for c in ("N2", "N6")], lambda d: [("B6", {**par(d, "B6"), **q}, "." + k) for k, q in ABLATIONS.items()]))
