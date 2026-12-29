"""B6C: B6 limited to local and cloud, the tier that UGSI and UGSIP chose on WISDM. Follow-up Experiments, batch f.
b6c_plans.py tuning OUT.jsonl
b6c_plans.py test OUT.jsonl RUNS TUNED_E.json TUNED_F.json     rule of select_tuned.py. B6C is tested whatever it chooses; UGSI control runs (seed 1) carry the tag .k"""
import json, random, subprocess, sys
from policies import grid
write = lambda f, R: open(f, "w").write("".join(json.dumps(r) + "\n" for r in R)); ds = "wisdm"
if sys.argv[1] == "tuning": write(sys.argv[2], [dict(dataset=ds, condition="MIX", policy="B6C", params=g, seed=101, model_seed=1, tag=f".c{i:02d}") for i, g in enumerate(grid("B6"))])
else:
    out, runs, e, f = sys.argv[2:6]; choice = f.replace(".json", "_choice.json"); subprocess.run([sys.executable, "select_tuned.py", "/root/w/fdata", runs, choice], check=True)
    T = json.load(open(e)); T[ds]["B6C"] = json.load(open(choice))[ds]["B6C"]; json.dump(T, open(f, "w"), indent=1); R = []
    for c in [f"N{i}" for i in range(1, 9)]:
        R += [dict(dataset=ds, condition=c, policy="B6C", params=T[ds]["B6C"], seed=s, model_seed=s, tag="") for s in range(1, 6)] + [dict(dataset=ds, condition=c, policy="UGSI", params=T[ds]["UGSI"], seed=1, model_seed=1, tag=".k")]
    random.Random("20261228f").shuffle(R); write(out, R); print("test_f", len(R))
