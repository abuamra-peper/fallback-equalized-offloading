"""Tuning of B6E (B6 limited to local and edge) with the budget of CHEN: 30 configurations per dataset. Follow-up Experiments, batch e.
b6e_plans.py tuning OUT.jsonl
b6e_plans.py test OUT.jsonl RUNS TUNED_A.json TUNED_E.json     chooses by the rule of select_tuned.py and writes the test list.
Tuned B6E runs carry the tag .t; CHEN control runs (seed 1) carry the tag .k. A dataset whose choice equals the untuned setting is not run."""
import json, random, subprocess, sys
from policies import grid
MAIN = ("wisdm", "speech"); write = lambda f, R: open(f, "w").write("".join(json.dumps(r) + "\n" for r in R))
if sys.argv[1] == "tuning":
    write(sys.argv[2], [dict(dataset=ds, condition="MIX", policy="B6E", params=g, seed=101, model_seed=1, tag=f".c{i:02d}") for ds in MAIN for i, g in enumerate(grid("B6"))])
else:
    out, runs, a, e = sys.argv[2:6]; choice = e.replace(".json", "_choice.json"); subprocess.run([sys.executable, "select_tuned.py", "/root/w/fdata", runs, choice], check=True)
    new, old = json.load(open(choice)), json.load(open(a)); T = {ds: {**old[ds], **new.get(ds, {})} for ds in old}; json.dump(T, open(e, "w"), indent=1); R = []
    for ds in MAIN:
        if T[ds]["B6E"] == old[ds]["B6E"]: print(ds, "unchanged, no test runs"); continue
        for c in [f"N{i}" for i in range(1, 9)]:
            R += [dict(dataset=ds, condition=c, policy="B6E", params=T[ds]["B6E"], seed=s, model_seed=s, tag=".t") for s in range(1, 6)] + [dict(dataset=ds, condition=c, policy="CHEN", params=T[ds]["CHEN"], seed=1, model_seed=1, tag=".k")]
    random.Random("20261228e").shuffle(R); write(out, R); print("test_e", len(R))
