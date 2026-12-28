"""Local accuracy and share of requests per confidence bin, from out-of-fold predictions of development people.   chen_tables.py DEV_DATA CAL_DIR BASE_JSON OUT.json"""
import json, pathlib, sys
import numpy as np
D, C = map(pathlib.Path, sys.argv[1:3]); dt = json.load(open(sys.argv[3]))["device_time_s"]; out = {}
for ds in ("wisdm", "speech", "ucihar"):
    y = np.load(D / f"{ds}_dev_meta.npz")["y"]
    for s in range(1, 6):
        T = json.load(open(C / f"{ds}_cal_seed{s}.json"))["temperature"]; z = np.load(D / f"{ds}_oof_local_seed{s}.npy").astype(float) / T; e = np.exp(z - z.max(1, keepdims=True)); c = 1 / e.sum(1); ok = z.argmax(1) == y; x = dict(dataset=ds, seed=s, device_time=dt[ds])
        for M in (5, 10):
            b = np.minimum((c * M).astype(int), M - 1); n = np.bincount(b, minlength=M); x[M] = dict(phi=[float(ok[b == m].mean()) if n[m] else (m + .5) / M for m in range(M)], p=(n / n.sum()).tolist())
        assert f"{T:.10g}" not in out; out[f"{T:.10g}"] = x
json.dump(out, open(sys.argv[4], "w"), indent=1)
