"""Run a list of experiments one after another (the machine has room for one at a time) and resume after interruption.
Usage: run_block.py PLAN.jsonl ORDER_SEED COMMON_ARGS...     each plan line is a JSON object with the run.py options that vary
ORDER_SEED shuffles the list; 0 keeps the order written by make_plans.py.
A run is repeated, at most twice, only for the reasons in run.validity. Every failed attempt is kept in failed/ and in runs.jsonl."""
import glob, json, os, pathlib, random, shutil, sys
from run import name_of, parse, run

plan = [json.loads(l) for l in open(sys.argv[1]) if l.strip()]
if int(sys.argv[2]): random.Random(int(sys.argv[2])).shuffle(plan)
bad = {}
for i, x in enumerate(plan):
    a, cfg = parse(sys.argv[3:] + [f"--{k.replace(chr(95), chr(45))}={json.dumps(u) if isinstance(u, dict) else u}" for k, u in x.items()])
    log = pathlib.Path(a.out) / "runs.jsonl"; done = {json.loads(l)["run"] for l in open(log) if json.loads(l)["valid"]} if log.exists() else set()
    if name_of(a) in done: continue
    for attempt in range(3):
        rec = run(a, cfg); print(f"{i + 1}/{len(plan)}", json.dumps(rec), flush=True)
        if rec["valid"]: break
        cell = "_".join((a.dataset, a.condition, a.policy + a.tag)); bad[cell] = bad.get(cell, 0) + 1
        keep = pathlib.Path(a.out) / "failed" / f"{name_of(a)}_{attempt}"; os.makedirs(keep, exist_ok=True)
        for f in glob.glob(str(pathlib.Path(a.out) / name_of(a)) + ".*"): shutil.move(f, keep)
    ok = pathlib.Path(a.out) / "diagnosed.json"              # list of cells cleared by hand after a pause, with the reason in the project log
    for cell, k in bad.items():
        if k > .1 * sum("_".join((y["dataset"], y["condition"], y["policy"] + y.get("tag", ""))) == cell for y in plan) and cell not in (json.load(open(ok)) if ok.exists() else []):
            sys.exit(f"paused: more than 10% failed runs in {cell} (protocol Section 11)")
