"""Draw the plan of the Wi-Fi test and pack its inputs, models and settings. Run once, before any measurement.
Usage: make_plan.py PROJECT_DIR TEST_INPUTS_DIR   (test inputs from 07_Source_Code/prepare_test_data.py)
Everything is drawn here with a fixed seed: items, deadlines and the order of blocks. B2 and B6 get the same requests."""
import hashlib, json, pathlib, shutil, sys
import numpy as np
P, T = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); W = P / "wifi_test"; web = W / "app" / "web"; (W / "app" / "models").mkdir(exist_ok=True)
base = json.load(open(P / "08_Experiment_Configurations" / "base.json")); tuned = json.load(open(P / "10_Tuning" / "tuned.json"))
WARM, N, SESSIONS, SEED = 6, 120, 2, 20261229
rng = np.random.default_rng(SEED); DS = ("wisdm", "speech")
plan = dict(seed=SEED, warmup_requests=WARM, measured_requests=N, gap_s=1.0, heartbeat_s=base["heartbeat_s"], timeout_s=base["timeout_s"], drain_s=base["drain_s"],
            nominal=dict(rate_bps=base["nominal_rate_bps"], rtt_s=base["nominal_rtt_s"]["1"], service_s=base["nominal_service_s"]),
            b6={d: tuned[d]["B6"] for d in DS}, cal={d: json.load(open(P / "10_Tuning" / "calibration" / f"{d}_cal_seed1.json")) for d in DS}, positions={})
hashes = {}
for d in DS:
    for tier, to in (("local", web), ("edge", W / "app" / "models")):
        shutil.copyfile(P / "models" / d / "seed1" / f"{tier}.onnx", to / f"{d}_{tier}.onnx"); hashes[f"{d}_{tier}"] = hashlib.sha256((to / f"{d}_{tier}.onnx").read_bytes()).hexdigest()
draw = {d: iter(rng.permutation(len(np.load(T / f"{d}_test_X.npy", mmap_mode="r")))) for d in DS}      # no item is used in two sessions
for pos in ("near", "far"):
    plan["positions"][pos] = []
    for s in range(SESSIONS):
        req = {}
        for d in DS:
            items = [int(next(draw[d])) for _ in range(WARM + N)]; req[d] = dict(items=items, deadlines=rng.choice(base["deadlines_s"], WARM + N).tolist(), file=f"{d}_{pos}{s + 1}.bin")
            (web / req[d]["file"]).write_bytes(np.load(T / f"{d}_test_X.npy", mmap_mode="r")[items].tobytes())
        order = [(d, p) for d in DS for p in ("B2", "B6")]; plan["positions"][pos].append(dict(session=s + 1, requests=req, order=[order[i] for i in rng.permutation(4)]))
plan["model_sha256"] = hashes; json.dump(plan, open(web / "plan.json", "w"))
print({k: [s["order"] for s in v] for k, v in plan["positions"].items()}, plan["b6"])
