"""Check of the simulator against the 640 confirmatory emulator runs (protocol Section 9).   validate.py RUNS DATA SUMMARIES OUT"""
import collections, glob, json, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import simulate as S
from policies import POLICIES
from run_sched import shifted

runs, data, summ, dest = map(pathlib.Path, sys.argv[1:5]); POL = ("B2", "B3", "B4", "B5a", "B5b", "B5c", "B5d", "B6"); DL = (.15, .25, 1.)


def one(k):
    ds, c, p, s = k; out = str(runs / "confirmatory" / f"{ds}_{c}_{p}_s{s}"); cf = json.load(open(out + ".config.json")); d = np.load(out + ".device.npz"); w = dict(np.load(out + ".workload.npz")); y = np.load(data / f"{ds}_test_meta.npz")["y"]
    A = np.load(summ / "test_answers.npz"); P = np.stack([A[f"{ds}_seed{s}_{m}"] for m in ("local", "edge", "cloud")], 1); cal = json.load(open(data / f"{ds}_cal_seed{s}.json"))
    o = S.run(cf, shifted(c, cf, s), w, POLICIES[p](cal, **cf["params"]), None, A[f"{ds}_seed{s}_local_logits"].astype("f8"), np.load(dest / "service_times.npz") and [np.load(dest / "service_times.npz")[f"{ds}_{j}"] for j in (1, 2)], S.PAYLOAD[ds], 7 + s)
    sim = S.outcome(cf, w, o, P, y); emu = S.outcome(cf, w, dict(tier=d["tier"], t_reply=d["t_reply"] - d["t0"], wire=0), P, y); u = d["usage"]; emu["bytes"] = float((u[1, 2:4] - u[0, 2:4]).sum() / len(emu["ota"]))
    f = lambda x: dict(ota=100 * x["ota"].mean(), nofb=100 * x["nofb"].mean(), local=100 * x["local"].mean(), sent=100 * x["sent"].mean(), late=100 * (1 - x["on"][x["sent"]].mean()) if x["sent"].any() else 0., bytes=x["bytes"], **{f"ota{int(v * 1e3)}": 100 * x["ota"][x["deadline"] == v].mean() for v in DL}, **{f"local{int(v * 1e3)}": 100 * x["local"][x["deadline"] == v].mean() for v in DL})
    return k, f(emu), f(sim)


if __name__ == "__main__":
    K = [(ds, f"N{c}", p, s) for ds in ("wisdm", "speech") for c in range(1, 9) for p in POL for s in range(1, 6)]
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(one, K, chunksize=4))
    M = collections.defaultdict(list)
    for (ds, c, p, s), e, m in R: M[ds, c, p].append((e, m))
    mean = lambda k, i, f: float(np.mean([x[i][f] for x in M[k]])); cells = []; dc = []
    for ds in ("wisdm", "speech"):
        for c in (f"N{i}" for i in range(1, 9)):
            for b in ("B1",) + POL[:-1]:
                D = lambda i, f, g=None: mean((ds, c, "B6"), i, f) - (mean((ds, c, "B6"), i, g or f.replace("ota", "local").replace("nofb", "local")) if b == "B1" else mean((ds, c, b), i, f))
                cells.append(dict(dataset=ds, condition=c, against=b, emulated=D(0, "ota"), simulated=D(1, "ota"), emulated_nofallback=D(0, "nofb"), simulated_nofallback=D(1, "nofb")))
                for v in (150, 250, 1000): dc.append(abs(D(0, f"ota{v}") - D(1, f"ota{v}")))
    e, m, n, k = (np.array([x[f] for x in cells]) for f in ("emulated", "simulated", "emulated_nofallback", "simulated_nofallback")); side = lambda v: np.where(v >= 1, 1, np.where(v <= -1, -1, 0))
    lv = lambda f: [mean(q, 1, f) - mean(q, 0, f) for q in M]; by = [mean(q, 1, "bytes") / mean(q, 0, "bytes") - 1 for q in M]
    out = dict(cells=len(cells), within_1_point=int((abs(e - m) <= 1).sum()), share=float((abs(e - m) <= 1).mean()), passed=bool((abs(e - m) <= 1).mean() >= .9), share_if_simulator_always_said_zero=float((abs(e) <= 1).mean()), mean_abs_error=float(abs(e - m).mean()), max_abs_error=float(abs(e - m).max()), same_side_of_1_point=int((side(e) == side(m)).sum()),
               per_deadline=dict(cells=len(dc), within_1_point=int((np.array(dc) <= 1).sum()), max_abs_error=float(max(dc))), nofallback=dict(within_1_point=int((abs(n - k) <= 1).sum()), mean_abs_error=float(abs(n - k).mean()), max_abs_error=float(abs(n - k).max())),
               policy_levels=dict(ota_max_abs_error=float(max(map(abs, lv("ota")))), sent_points_mean_max=[float(np.mean(np.abs(lv("sent")))), float(max(map(abs, lv("sent"))))], late_points_mean_max=[float(np.mean(np.abs(lv("late")))), float(max(map(abs, lv("late"))))], bytes_relative_mean_max=[float(np.mean(np.abs(by))), float(max(map(abs, by)))]), detail=cells,
               levels=[dict(dataset=q[0], condition=q[1], policy=q[2], **{f"{f}_{t}": mean(q, i, f) for f in ("ota", "nofb", "sent", "late", "bytes") for i, t in ((0, "emulated"), (1, "simulated"))}) for q in M])
    json.dump(out, open(dest / "validation.json", "w"), indent=1); print(json.dumps({k: v for k, v in out.items() if k not in ("detail", "levels")}, indent=1))
