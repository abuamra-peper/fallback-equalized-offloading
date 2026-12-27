"""Added after the frozen check: reply times of B2 and B3, simulated against emulated. Descriptive, no pass limit.   check_latency.py RUNS DATA TABLES OUT.json"""
import json, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import simulate as S
from policies import POLICIES
from run_sched import shifted

runs, data, tab, out = map(pathlib.Path, sys.argv[1:5])


def one(k):
    ds, c, p, s = k; f = str(runs / "confirmatory" / f"{ds}_{c}_{p}_s{s}"); cf = json.load(open(f + ".config.json")); d = np.load(f + ".device.npz"); w = dict(np.load(f + ".workload.npz")); v = np.load(tab / "service_times.npz")
    o = S.run(cf, shifted(c, cf, s), w, POLICIES[p](json.load(open(data / f"{ds}_cal_seed{s}.json")), **cf["params"]), None, np.load(tab / "test_answers.npz")[f"{ds}_seed{s}_local_logits"].astype("f8"), [v[f"{ds}_{j}"] for j in (1, 2)], S.PAYLOAD[ds], 7 + s)
    m = (w["t"] >= cf["warmup_s"]) & (w["t"] < cf["warmup_s"] + cf["measure_s"]); q = lambda r: 1e3 * np.nanpercentile((r - w["t"])[m], (50, 95, 99))
    return k, q(d["t_reply"] - d["t0"]), q(o["t_reply"])


if __name__ == "__main__":
    K = [(ds, f"N{c}", p, s) for ds in ("wisdm", "speech") for c in range(1, 9) for p in ("B2", "B3") for s in range(1, 6)]; M = {}; rows = []
    with ProcessPoolExecutor(4) as ex:
        for (*k, s), e, m in ex.map(one, K): M.setdefault(tuple(k), []).append((e, m))
    for k, v in M.items():
        e, m = np.mean(v, 0); rows.append(dict(dataset=k[0], condition=k[1], policy=k[2], emulated_ms=e.round(2).tolist(), simulated_ms=m.round(2).tolist())); print(*k, "emulated p50/95/99", e.round(1), "simulated", m.round(1), "ratio", (m / e).round(2))
    json.dump(rows, open(out, "w"), indent=1)
