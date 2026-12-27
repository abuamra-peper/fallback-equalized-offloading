"""Statistical analysis of protocol Section 10.   analysis.py RUNS_DIR PLANS_DIR DATA_DIR SUMMARIES_DIR OUT_DIR [FIRST_SEED RESAMPLES]

Every result is a ratio of sums over (run, person) blocks. The bootstrap draws the five runs and the people separately, with replacement,
and uses the same draws for every policy of a dataset, so comparisons are paired."""
import collections, json, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np

B, ALPHA, MARGIN, SAVING = 10000, .05, 1.0, 30.0; DL = (.15, .25, 1.0); POL = ("B2", "B3", "B4", "B5a", "B5b", "B5c", "B5d", "B6")
FIELDS = ("n", "ota", "nofb", "local", "sent", "late", "on", "right_if_sent", "harm", "help", "acc", "sent1", "sent2", "late1", "late2", "help1", "help2", "harm1", "harm2")


# ---------- statistics ----------
def draws(runs, people, seed, b=B):
    g = np.random.default_rng(seed); return g.multinomial(runs, np.ones(runs) / runs, b).astype(float), g.multinomial(people, np.ones(people) / people, b).astype(float)


def boot(num, den, W):
    """Estimate and bootstrap values of sum(num) / sum(den); num and den have shape (runs, people)."""
    s = lambda a, wr, wp: np.einsum("br,rp,bp->b", wr, a, wp, optimize=True)
    with np.errstate(all="ignore"): return num.sum() / den.sum(), s(num, *W) / s(den, *W)


def ci(v, level=.95): return [float(x) for x in np.nanquantile(v, [(1 - level) / 2, (1 + level) / 2])]
def p_two(v, null=0.): v = v[np.isfinite(v)]; return float(min(1, 2 * (1 + min((v <= null).sum(), (v >= null).sum())) / (len(v) + 1)))
def p_dir(v, null=0.): v = v[np.isfinite(v)]; return float(min(1, 2 * (1 + (v <= null).sum()) / (len(v) + 1)))     # evidence that the value is above null


def holm(p):
    p = np.asarray(p, float); o = np.argsort(p); a = np.empty(len(p)); m = 0
    for i, k in enumerate(o): m = max(m, (len(p) - i) * p[k]); a[k] = min(1, m)
    return a


def label(est, v):
    lo, hi = ci(v); l9, h9 = ci(v, .9)
    return "win" if est >= MARGIN and lo > 0 else "loss" if est <= -MARGIN and hi < 0 else "tie" if l9 > -MARGIN and h9 < MARGIN else "unresolved"


# ---------- data ----------
def cube(job):
    """Sums per (field, person, deadline) of one run, plus latency samples and outcome by time since the last network change."""
    import metrics
    out, data, summ = job; c, d, r = metrics.load(out, data); o = metrics.outcomes(r); s, on = o["sent"], o["on_time"]; good = r["answer"] == r["y"]; lat = o["remote_latency"]
    Q = np.load(f"{summ}/test_predictions.npz"); T = np.stack([Q[f"{c['dataset']}_seed{c['model_seed']}_{m}"][r["item"]] for m in ("edge", "cloud")])
    would = s & (T[np.maximum(r["tier"], 1) - 1, np.arange(len(s))] == r["y"])        # also known for replies that never came
    v = dict(n=np.ones(len(s)), ota=o["ota"], nofb=o["ota_nofallback"], local=o["local_ok"], sent=s, late=s & ~on, on=on, right_if_sent=would, harm=on & o["local_ok"] & ~good, help=on & ~o["local_ok"] & good, acc=o["delivered"] == r["y"])
    for j in (1, 2): t = r["tier"] == j; v[f"sent{j}"], v[f"late{j}"], v[f"help{j}"], v[f"harm{j}"] = t, t & ~on, v["help"] & t, v["harm"] & t
    P = int(np.load(pathlib.Path(data) / f"{c['dataset']}_test_meta.npz")["s"].max()) + 1; di = np.searchsorted(DL, r["deadline"] - 1e-9); k = r["person"] * 3 + di
    A = np.stack([np.bincount(k, np.asarray(v[f], float), P * 3).reshape(P, 3) for f in FIELDS])
    ch = [float(l.split()[0]) for l in open(out + ".schedule.txt") if l.split()[1] == "0" and l.split()[2] == {"N2": "rate", "N6": "up"}.get(c["condition"], "-") and float(l.split()[0]) > 0]
    age = None
    if ch:
        rel = r["t"] - c["t0"]; i = np.searchsorted(ch, rel) - 1; a = np.where(i >= 0, rel - np.array(ch)[np.maximum(i, 0)], np.inf); b = np.digitize(a, [1, 2, 5]); age = np.stack([np.bincount(b, np.asarray(v[f], float), 4) for f in ("n", "ota", "local", "sent", "late")])
    return A, dict(latency=o["latency"].astype("f4"), remote=lat[s].astype("f4"), decide=r["decide_s"].astype("f4")), age


def tail(samples, q=.99):
    """Quantile over pooled requests with a run-level bootstrap interval (all 126 distinct draws of five runs, exactly weighted)."""
    import itertools, math
    R = len(samples); sets = list(itertools.combinations_with_replacement(range(R), R)); w = []
    for s in sets: k = np.bincount(s, minlength=R); w.append(math.factorial(R) / math.prod(math.factorial(x) for x in k) / R ** R)
    f = lambda s: float(np.quantile(np.concatenate([samples[i] for i in s]), q, method="higher")) if sum(len(samples[i]) for i in s) else float("nan")
    return f(range(R)), np.array([f(s) for s in sets]), np.array(w)


def wq(v, w, q):
    o = np.argsort(v); c = np.cumsum(w[o]); return float(v[o][min(np.searchsorted(c, q), len(v) - 1)])


def tail_row(samples):
    e, v, w = tail(samples); return [1e3 * x for x in (e, wq(v, w, .025), wq(v, w, .975))]


def main(runs, plans, data, summ, dest, first_seed=1000, b=B):
    from scipy import stats
    jobs = [dict(json.loads(l), block=b) for b in ("confirmatory", "no_gain", "ablation") for l in open(f"{plans}/{b}.jsonl") if l.strip()]
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(cube, [(f"{runs}/{j['block']}/{j['dataset']}_{j['condition']}_{j['policy']}{j['tag']}_s{j['seed']}", data, summ) for j in jobs], chunksize=8))
    S = {(s["block"], s["dataset"], s["condition"], s["policy"] + s["tag"], s["seed"]): s for s in map(json.loads, open(f"{summ}/run_summaries.jsonl"))}
    X, L, G, Y = {}, {}, {}, {}
    for j, (a, l, g) in sorted(zip(jobs, R), key=lambda x: x[0]["seed"]):
        k = (j["dataset"], j["condition"], j["policy"] + j["tag"]); X.setdefault(k, []).append(a); L.setdefault(k, []).append(l); G.setdefault(k, []).append(g); s = S[(j["block"], *k, j["seed"])]; Y.setdefault(k, []).append((s["wire_bytes_per_request"] * s["requests"], s["requests"]))
        assert abs(a[1].sum() / a[0].sum() - s["ota"]) < 1e-12
    X = {k: np.stack(v) for k, v in X.items()}; Y = {k: np.array(v) for k, v in Y.items()}      # (run, field, person, deadline)
    W = {}
    for n, ds in enumerate(("wisdm", "speech", "ucihar")): W[ds] = draws(5, next(v for k, v in X.items() if k[0] == ds).shape[2], int(first_seed) + n, int(b))
    F = {f: i for i, f in enumerate(FIELDS)}; allD = slice(None)
    def get(ds, c, p, f, dl=allD): p, f = ("B2", "local") if p == "B1" and f != "n" else ("B2" if p == "B1" else p, f); return X[ds, c, p][:, F[f]][:, :, dl].sum(-1) if dl == allD else X[ds, c, p][:, F[f]][:, :, dl]
    def diff(ds, c, a, b, fa="ota", fb="ota", dl=allD):
        e, v = boot(get(ds, c, a, fa, dl) - get(ds, c, b, fb, dl), get(ds, c, a, "n", dl), W[ds]); return 100 * e, 100 * v
    def rate(ds, c, p, f, g="n", dl=allD): e, v = boot(get(ds, c, p, f, dl), get(ds, c, p, g, dl), W[ds]); return 100 * e, 100 * v
    def bytes_(ds, c, p): y = Y[ds, c, p]; w = W[ds][0]; return y[:, 0].sum() / y[:, 1].sum(), (w @ y[:, 0]) / (w @ y[:, 1])
    def saving(ds, c, a, b): (e, v), (f, u) = bytes_(ds, c, a), bytes_(ds, c, b); return 100 * (1 - e / f), 100 * (1 - v / u)
    def by_run(ds, c, a, b, fa="ota", fb="ota"): return 100 * (get(ds, c, a, fa).sum(1) / get(ds, c, a, "n").sum(1) - get(ds, c, b, fb).sum(1) / get(ds, c, b, "n").sum(1))
    def tci(x): m, h = x.mean(), stats.t.ppf(.975, len(x) - 1) * x.std(ddof=1) / len(x) ** .5; return [float(m - h), float(m + h)]
    def rec(e, v, null=0., p=p_two): return dict(estimate=float(e), ci95=ci(v), ci90=ci(v, .9), p=p(v, null))
    MAIN, C8 = ("wisdm", "speech"), [f"N{i}" for i in range(1, 9)]; T = []; out = dict(resamples=int(b), first_seed=int(first_seed), tests=T)
    add = lambda h, ds, c, parts, ok: T.append(dict(hypothesis=h, dataset=ds, condition=c, p=max(x["p"] for x in parts.values()), criterion=bool(ok), parts=parts))
    for ds in MAIN:
        for c in ("N2", "N4", "N8"):
            q = {b: dict(rec(*diff(ds, c, "B6", b), p=p_dir), t_ci95=tci(by_run(ds, c, "B6", b)), by_run=by_run(ds, c, "B6", b).tolist()) for b in ("B1", "B2", "B3")}
            add("H1", ds, c, q, all(x["estimate"] >= MARGIN and x["ci95"][0] > 0 for x in q.values()))
        for c in ("N1", "N3", "N5"):
            q = {b: dict(rec(*diff(ds, c, "B6", b), -MARGIN, p_dir), t_ci95=tci(by_run(ds, c, "B6", b))) for b in ("B1", "B2", "B3")}; ref = max(("B2", "B3"), key=lambda b: rate(ds, c, b, "ota")[0]); q["bytes saved vs " + ref] = rec(*saving(ds, c, "B6", ref), SAVING, p_dir)
            add("H2", ds, c, q, all(q[b]["ci95"][0] >= -MARGIN for b in ("B1", "B2", "B3")) and q["bytes saved vs " + ref]["ci95"][0] >= SAVING)
        q = {c: dict(rec(*diff(ds, c, "B6", "B1"), -MARGIN, p_dir), t_ci95=tci(by_run(ds, c, "B6", "B1"))) for c in C8}; add("H4", ds, "all", q, all(x["ci95"][0] >= -MARGIN for x in q.values()))
        for c in ("N2", "N3", "N4", "N5", "N6", "N8"):
            (a, va), (b, vb) = rate(ds, c, "B6", "late", "sent"), rate(ds, c, "B3", "late", "sent"); x = rec(b - a, vb - va, p=p_dir); x.update(late_B6=a, late_B3=b); add("H5", ds, c, {"B3 minus B6": x}, x["ci95"][0] > 0)
        for c in ("N2", "N4", "N6"): x = dict(rec(*diff(ds, c, "B6", "B5b")), t_ci95=tci(by_run(ds, c, "B6", "B5b")), label=label(*diff(ds, c, "B6", "B5b"))); add("H6", ds, c, {"B6 minus B5b": x}, x["ci95"][0] > 0 or x["ci95"][1] < 0)
    for t, a in zip(T, holm([t["p"] for t in T])): t.update(p_holm=float(a), supported=bool(t["criterion"] and a < ALPHA))
    alt = [(t, None) for t in T if t["hypothesis"] != "H4"] + [(t, c) for t in T if t["hypothesis"] == "H4" for c in t["parts"]]; pa = holm([t["p"] if c is None else t["parts"][c]["p"] for t, c in alt])
    out["check_H4_as_16_tests_changes"] = [(t["hypothesis"], t["dataset"], t["condition"]) for (t, c), a in zip(alt, pa) if c is None and bool(t["criterion"] and a < ALPHA) != t["supported"]] + [("H4", t["dataset"], c) for (t, c), a in zip(alt, pa) if c and a >= ALPHA]
    # H3 and H7
    cells = []
    for ds in MAIN:
        for c in C8:
            for i, dl in enumerate(DL):
                pick = lambda f: max(("B2", "B3"), key=lambda b: rate(ds, c, b, f, dl=i)[0]); b, b0 = pick("ota"), pick("nofb"); lab = lambda b, f: label(*diff(ds, c, "B6", b, "ota", f, i))
                cells.append(dict(dataset=ds, condition=c, deadline_ms=int(dl * 1e3), static=b, without=lab(b, "nofb"), with_=lab(b, "ota"), d_without=diff(ds, c, "B6", b, "ota", "nofb", i)[0], d_with=diff(ds, c, "B6", b, dl=i)[0], static_without=b0, without_own_best=lab(b0, "nofb")))
    def count(a): ch = [(x[a], x["with_"]) for x in cells if x[a] != x["with_"]]; return dict(changed=sum("unresolved" not in y for y in ch), involving_unresolved=sum("unresolved" in y for y in ch), same=len(cells) - len(ch), moves={f"{k[0]} to {k[1]}": n for k, n in collections.Counter(ch).items()})
    out["H3"] = dict(cells=cells, primary=count("without"), check_best_chosen_separately=count("without_own_best"), needed=len(cells) / 4); out["H3"]["met"] = out["H3"]["primary"]["changed"] >= len(cells) / 4
    dec = {f"{k[0]} {k[1]}": tail_row([x["decide"] for x in L[k]]) for k in L if k[2] == "B6"}; out["H7"] = dict(p99_ms_by_cell=dec, worst=max(v[0] for v in dec.values()), worst_upper=max(v[2] for v in dec.values()), worst_single_run=max(float(np.quantile(x["decide"], .99) * 1e3) for k in L if k[2] == "B6" for x in L[k])); out["H7"]["met"] = out["H7"]["worst"] < 1
    # exploratory
    E = out["exploratory"] = {}; keys = sorted({k[:2] for k in X}, key=lambda k: (("wisdm", "speech", "ucihar").index(k[0]), k[1])); row = lambda e, v: dict(estimate=float(e), ci95=ci(v), label=label(e, v))
    E["levels"] = [dict(dataset=d, condition=c, policy=p, ota=[rate(d, c, p, "ota")[0], *ci(rate(d, c, p, "ota")[1])], **({} if p == "B1" else dict(nofallback=[rate(d, c, p, "nofb")[0], *ci(rate(d, c, p, "nofb")[1])], bytes=[bytes_(d, c, p)[0], *ci(bytes_(d, c, p)[1])], late_of_sent=rate(d, c, p, "late", "sent")[0], sent=rate(d, c, p, "sent")[0], latency_p99_ms=tail_row([x["latency"] for x in L[d, c, p]]), remote_p99_ms=tail_row([x["remote"] for x in L[d, c, p]]), remote_p50_ms=tail([x["remote"] for x in L[d, c, p]], .5)[0] * 1e3, latency_p50_ms=tail([x["latency"] for x in L[d, c, p]], .5)[0] * 1e3,
        by_tier={t: dict(sent=rate(d, c, p, f"sent{j}")[0], on_time=100 - rate(d, c, p, f"late{j}", f"sent{j}")[0], net_gain=rate(d, c, p, f"help{j}")[0] - rate(d, c, p, f"harm{j}")[0]) for j, t in ((1, "edge"), (2, "cloud"))}, helped=rate(d, c, p, "help")[0], harmed=rate(d, c, p, "harm")[0])))
        for d, c in keys for p in ("B1",) + POL]
    E["B6_vs_each"] = [dict(dataset=d, condition=c, against=p, **row(*diff(d, c, "B6", p)), without_fallback_both=row(*diff(d, c, "B6", p, "nofb", "nofb")), byte_saving=None if p == "B1" else [saving(d, c, "B6", p)[0], *ci(saving(d, c, "B6", p)[1])]) for d, c in keys for p in ("B1",) + POL[:-1]]
    E["B6_vs_each_by_deadline"] = [dict(dataset=d, condition=c, deadline_ms=int(dl * 1e3), against=p, **row(*diff(d, c, "B6", p, dl=i))) for d, c in keys for i, dl in enumerate(DL) for p in ("B1",) + POL[:-1]]
    E["static_vs_arithmetic"] = []
    for d, c in keys:
        for p in ("B2", "B3"):
            f = lambda x: boot(get(d, c, p, x), get(d, c, p, "n"), W[d]); (o, vo), (l, vl), (r, vr), (s, vs) = f("ota"), f("local"), f("right_if_sent"), f("on"); E["static_vs_arithmetic"].append(dict(dataset=d, condition=c, policy=p, ota=100 * o, predicted=100 * (l + (r - l) * s), **row(100 * (o - l - (r - l) * s), 100 * (vo - vl - (vr - vl) * vs))))
    E["ablation"] = [dict(dataset=k[0], condition=k[1], variant=k[2][3:], **row(*diff(k[0], k[1], k[2], "B6")), byte_change=[-saving(*k, "B6")[0], *[-x for x in ci(saving(*k, "B6")[1])][::-1]]) for k in sorted(X) if k[2].startswith("B6.")]
    E["after_network_change"] = []
    for (d, c, p), g in G.items():
        if g[0] is not None and p in POL: a = sum(g); E["after_network_change"].append(dict(dataset=d, condition=c, policy=p, seconds=["0-1", "1-2", "2-5", "over 5 or before the first change"], requests=a[0].tolist(), ota=(100 * a[1] / a[0]).tolist(), gain_over_local=(100 * (a[1] - a[2]) / a[0]).tolist(), late_of_sent=(100 * a[4] / np.maximum(a[3], 1)).tolist()))
    pathlib.Path(dest).mkdir(parents=True, exist_ok=True); json.dump(out, open(f"{dest}/results.json", "w"), indent=1, default=float); return out


if __name__ == "__main__": main(*sys.argv[1:8])
