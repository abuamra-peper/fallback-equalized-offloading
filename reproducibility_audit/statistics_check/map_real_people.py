"""EXPLORATORY. The simulated WISDM map (main local model) and the WISDM device-time runs again, resampling the 15 real people. SIMULATED results.

map_real_people.py CODE_DIR DATA TABLES TUNED BASE OUT.jsonl"""
import json, os, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
CODE, *PATHS, OUT = sys.argv[1:7]; sys.path[:0] = [CODE + "/simulator", CODE]
import mapruns as M
REAL = np.unique(np.load(PATHS[0] + "/wisdm_test_meta.npz")["s"])


def draws(runs, slots, seed, b):
    """15 people drawn from the 15 real ones, placed in the slots that the frozen code uses."""
    g = np.random.default_rng(seed); r = g.multinomial(runs, np.ones(runs) / runs, b).astype(float); p = np.zeros((b, slots)); p[:, REAL] = g.multinomial(len(REAL), np.ones(len(REAL)) / len(REAL), b); return r, p


M.draws = draws
if __name__ == "__main__":
    J = [j for k in ("map", "sensitivity") for j in M.plan(k) if j["dataset"] == "wisdm" and j["local"] == "local" and (k == "sensitivity" or j["device_time_s"] == .05)]; t = time.time()
    with ProcessPoolExecutor(4) as e, open(OUT, "w") as f:
        for n, r in enumerate(as_completed([e.submit(M.point, j, *PATHS) for j in J])): f.write(json.dumps(r.result()) + "\n"); f.flush()
    print("done", len(J), round(time.time() - t))
