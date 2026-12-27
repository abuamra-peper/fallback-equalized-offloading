"""Simulated operating-region map and sensitivity runs (protocol Sections 5, 7 and 9). SIMULATED results only.
mapruns.py map|sensitivity DATA TABLES TUNED BASE OUT.jsonl      resumable: finished points are skipped"""
import itertools, json, os, pathlib, sys, time
from concurrent.futures import ProcessPoolExecutor, as_completed
import numpy as np
import simulate as S, workload
from conditions import schedule
from harness import link
from policies import POLICIES
from run_sched import shifted
from analysis import boot, ci, draws, label

POL = ("B2", "B3", "B4", "B5a", "B5b", "B5c", "B5d", "B6"); DL = (.15, .25, 1.); FIELDS = ("n", "ota", "nofb", "local", "sent", "late"); B = 2000; T = {}
OWN = dict(wisdm={"local": .05, "local-small": .014, "local-large": .235}, speech={"local": .04, "local-small": .015, "local-large": .275})


def static(rate, delay, loss, cfg, seed):
    p = cfg["prime_s"]; s = schedule("N1", 200, seed); e = loss / (1 - loss) / 3
    for k in (0, 1): s += link(k, p, rate=rate * 1e6, ge_leave=1 / 3, ge_enter=e) if loss else link(k, p, rate=rate * 1e6)
    for k in (2, 3): s += link(k, p, delay=delay)
    return s


def tables(data, tab, tuned, base):
    if not T: T.update(A=dict(np.load(tab + "/test_answers.npz")), V=dict(np.load(tab + "/service_times.npz")), tuned=json.load(open(tuned)), base=json.load(open(base)), data=data, tab=tab)
    return T


def point(job, *paths):
    """One network point, one dataset, one local model and device time: all policies and seeds, then paired intervals over runs and people."""
    t = tables(*paths); ds, m, dt = job["dataset"], job["local"], job["device_time_s"]; cfg = dict(t["base"], device_time_s=dt, rate_rps=job.get("load", 25)); meta = np.load(f"{t['data']}/{ds}_test_meta.npz"); y, person = meta["y"], meta["s"]; np_ = int(person.max()) + 1
    X = {p: [] for p in POL}; Y = {p: [] for p in POL}
    for i, seed in enumerate(job["seeds"]):
        ms = i % 5 + 1; c = job.get("condition", "N1"); w = workload.build(c, seed, len(y), cfg); sch = shifted(c, cfg, seed) if "condition" in job else static(job["rate"], job["delay"], job["loss"], cfg, seed)
        P = np.stack([t["A"][f"{ds}_seed{ms}_{k}"] for k in (m, "edge", "cloud")], 1); L = t["A"][f"{ds}_seed{ms}_{m}_logits"].astype("f8").tolist(); cal = json.load(open(f"{t['data']}/{ds}_cal_seed{ms}.json" if m == "local" else f"{t['tab']}/{ds}_{m}_cal_seed{ms}.json"))
        for p in POL:
            o = S.outcome(cfg, w, S.run(cfg, sch, w, POLICIES[p](cal, **t["tuned"][ds].get(p, {})), None, L, [t["V"][f"{ds}_{j}"] for j in (1, 2)], S.PAYLOAD[ds], seed), P, y)
            v = dict(n=np.ones(len(o["ota"])), ota=o["ota"], nofb=o["nofb"], local=o["local"], sent=o["sent"], late=o["sent"] & ~o["on"]); k = person[o["item"]] * 3 + np.searchsorted(DL, o["deadline"] - 1e-9)
            X[p].append(np.stack([np.bincount(k, np.asarray(v[f], float), np_ * 3).reshape(np_, 3) for f in FIELDS])); Y[p].append((o["bytes"] * len(o["ota"]), len(o["ota"])))
    X = {p: np.stack(v) for p, v in X.items()}; Y = {p: np.array(v) for p, v in Y.items()}; W = draws(len(job["seeds"]), np_, 77, B); F = {f: i for i, f in enumerate(FIELDS)}
    G = [slice(0, 3), slice(0, 1), slice(1, 2), slice(2, 3)]; get = lambda p, f, g: X["B2" if p == "B1" else p][:, F["local" if p == "B1" and f in ("ota", "nofb") else f]][:, :, g].sum(-1); lev = lambda p, f, g: 100 * get(p, f, g).sum() / get(p, "n", g).sum()
    def dif(a, b, g, f="ota"): e, v = boot(get(a, f, g) - get(b, f, g), get(a, "n", g), W); return dict(d=round(100 * float(e), 3), ci=[round(100 * x, 3) for x in ci(v)], label=label(100 * e, 100 * v))
    by = lambda p: Y[p][:, 0].sum() / Y[p][:, 1].sum(); out = dict(job, results={})
    for n, g in zip(("all", "150", "250", "1000"), G):
        st = max(("B1", "B2", "B3"), key=lambda p: lev(p, "ota", g)); off = max(("B2", "B3"), key=lambda p: lev(p, "ota", g))
        out["results"][n] = dict(ota={p: round(lev(p, "ota", g), 3) for p in ("B1",) + POL}, nofb={p: round(lev(p, "nofb", g), 3) for p in ("B1",) + POL}, best_static=st, best_offload=off, offload_vs_local=dif(off, "B1", g), B6_vs_local=dif("B6", "B1", g), B6_vs_best_static=dif("B6", st, g), B6_vs_best_offload=dif("B6", off, g), B6_vs_B5b=dif("B6", "B5b", g), B5b_vs_best_static=dif("B5b", st, g), B6_vs_B5b_nofb=dif("B6", "B5b", g, "nofb"))
    out.update(bytes={p: round(by(p), 1) for p in POL}, sent={p: round(lev(p, "sent", G[0]), 2) for p in POL}, late={p: round(100 * X[p][:, F["late"]].sum() / max(X[p][:, F["sent"]].sum(), 1), 2) for p in POL}); return out


def key(j): return json.dumps({k: j[k] for k in sorted(j) if k in ("dataset", "local", "device_time_s", "rate", "delay", "loss", "load", "condition", "seeds")}, sort_keys=True)


def plan(kind):
    if kind == "sensitivity":
        V = [(ds, "local", d) for ds, x in (("wisdm", .05), ("speech", .04)) for d in (.02, x, .13)] + [("speech", "local-BC", .19), ("speech", "local-BC", .4)]
        return [dict(dataset=ds, local=m, device_time_s=d, condition=f"N{c}", seeds=[1, 2, 3, 4, 5]) for ds, m, d in V for c in range(1, 9)]
    J = []
    for ds in ("wisdm", "speech"):
        main = OWN[ds]["local"]
        for m, d in [("local", main), ("local-small", OWN[ds]["local-small"]), ("local-large", OWN[ds]["local-large"]), ("local-small", main), ("local-large", main)]:
            J += [dict(dataset=ds, local=m, device_time_s=d, rate=r, delay=w, loss=l, load=q, seeds=list(range(301, 311))) for r, w, l, q in itertools.product((.5, 1, 2, 4, 8, 20), (20, 50, 100), (0, .02, .05), (12.5, 25, 50))]
    return J


if __name__ == "__main__":
    kind, *paths, dest = sys.argv[1:7]; J = plan(kind); done = {key(json.loads(l)) for l in open(dest)} if os.path.exists(dest) else set(); J = [j for j in J if key(j) not in done]; t = time.time()
    with ProcessPoolExecutor(4) as ex, open(dest, "a") as f:
        for n, r in enumerate(as_completed([ex.submit(point, j, *paths) for j in J])): f.write(json.dumps(r.result()) + "\n"); f.flush(); (n + 1) % 20 == 0 and print(n + 1, len(J), round(time.time() - t), flush=True)
    print("finished", kind, len(J), round(time.time() - t))
