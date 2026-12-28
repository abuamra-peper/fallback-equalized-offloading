"""EXPLORATORY check of the confirmatory statistics. Reads the frozen runs, writes only to OUT, changes no frozen result.

statistics_check.py CODE_DIR RUNS_DIR DATA_DIR SUMMARIES_DIR FROZEN_RESULTS_JSON OUT_DIR

Asks (1) what changes if the better static policy is chosen again inside each bootstrap resample, (2) how the verdicts depend on the
correction for multiple comparisons, (3) whether the tie rule is a valid equivalence test and what a correction does to it.

Found while writing this: the frozen code sizes its person axis by the largest person number, not by the number of people. WISDM people
have numbers up to 1650, so each resample draws 1,651 slots of which 15 hold a test person. The number of real people in a resample then
varies around 15 instead of being 15. Speech has 250 people in 250 slots and is not affected. Everything is therefore computed twice:
"frozen" with the original draws, and "people15" with 15 people drawn from the 15 real ones."""
import collections, itertools, json, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy import stats

CODE, RUNS, DATA, SUMM, FROZEN, OUT = sys.argv[1:7]; sys.path.insert(0, CODE)
import analysis as A

DS, C8, POL, DL = ("wisdm", "speech"), [f"N{i}" for i in range(1, 9)], ("B2", "B3", "B5b", "B6"), (150, 250, 1000)
F = {f: i for i, f in enumerate(A.FIELDS)}; M = A.MARGIN


def load():
    keys = list(itertools.product(DS, C8, POL, range(1, 6))); jobs = [(f"{RUNS}/confirmatory/{d}_{c}_{p}_s{s}", DATA, SUMM) for d, c, p, s in keys]
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(A.cube, jobs, chunksize=8))
    X = collections.defaultdict(list)
    for (d, c, p, s), r in zip(keys, R): X[d, c, p].append(r[0])
    X = {k: np.stack(v) for k, v in X.items()}; real = {d: np.flatnonzero(sum(v[:, 0].sum((0, 2)) for k, v in X.items() if k[0] == d)) for d in DS}; slots = {d: X[d, "N1", "B6"].shape[2] for d in DS}
    for k, v in X.items(): assert v[:, :, np.setdiff1d(np.arange(slots[k[0]]), real[k[0]])].sum() == 0
    return {k: v[:, :, real[k[0]]] for k, v in X.items()}, real, slots                   # (run, field, person, deadline), real people only


class Cells:
    """Bootstrap values of the level of every policy; differences are taken draw by draw, so all comparisons are paired."""
    def __init__(s, X, W): s.X, s.W, s.memo = X, W, {}
    def lev(s, d, c, p, f="ota", i=None):
        k = (d, c, p, f, i)
        if k not in s.memo:
            q, g = ("B2", "local") if p == "B1" else (p, f); a = s.X[d, c, q]; t = (lambda z: z.sum(-1)) if i is None else (lambda z: z[..., i]); e, v = A.boot(t(a[:, F[g]]), t(a[:, F["n"]]), s.W[d]); s.memo[k] = 100 * e, 100 * v
        return s.memo[k]
    def dif(s, d, c, a, b, fa="ota", fb="ota", i=None): (e, v), (g, u) = s.lev(d, c, a, fa, i), s.lev(d, c, b, fb, i); return e - g, v - u
    def fixed(s, d, c, i=None, by="ota"): return max(("B2", "B3"), key=lambda b: s.lev(d, c, b, by, i)[0])
    def again(s, d, c, i=None, fb="ota", by="ota"):
        """B6 minus the better of B2 and B3, which is chosen by `by` in each resample."""
        b = s.fixed(d, c, i, by); first = s.lev(d, c, "B2", by, i)[1] >= s.lev(d, c, "B3", by, i)[1]; e, v = s.lev(d, c, "B6", "ota", i)
        u = np.where(first, s.lev(d, c, "B2", fb, i)[1], s.lev(d, c, "B3", fb, i)[1]); return e - s.lev(d, c, b, fb, i)[0], v - u, float(np.mean(first == (b == "B2")))


def p_tie(v): return max((1 + (v <= -M).sum()) / (len(v) + 1), (1 + (v >= M).sum()) / (len(v) + 1))      # two one-sided tests
def p_win(v): return A.p_dir(v)
def h3(w, l): return sum(a != b and "unresolved" not in (a, b) for a, b in zip(w, l))
def moves(w, l): return {f"{a} to {b}": n for (a, b), n in collections.Counter(zip(w, l)).items()}
def weights(first, b=10000, people=(15, 250), runs=5): return {d: A.draws(runs, n, first + k, b) for k, (d, n) in enumerate(zip(DS, people))}
def frozen_weights(first, real, slots, b=10000):
    W = {d: A.draws(5, slots[d], first + k, b) for k, d in enumerate(DS)}; return {d: (w[0], w[1][:, real[d]]) for d, w in W.items()}


def tests(T, Z):
    """The 32 confirmatory tests again with the draws of T. Bytes resample runs only and do not depend on the people, so their p stays."""
    out = []
    for t in Z["tests"]:
        h, d, c, q = t["hypothesis"], t["dataset"], t["condition"], {}
        for b, r in t["parts"].items():
            if b.startswith("bytes"): q[b] = dict(estimate=r["estimate"], lo=r["ci95"][0], hi=r["ci95"][1], p=r["p"]); continue
            if h == "H5":
                (e, v), (g, u) = [(100 * x[0], 100 * x[1]) for p in ("B6", "B3") for x in [A.boot(T.X[d, c, p][:, F["late"]].sum(-1), T.X[d, c, p][:, F["sent"]].sum(-1), T.W[d])]]; e, v = g - e, u - v
            else: e, v = T.dif(d, b if h == "H4" else c, "B6", "B1" if h == "H4" else b.split()[-1])
            q[b] = dict(estimate=e, lo=A.ci(v)[0], hi=A.ci(v)[1], p=A.p_two(v) if h == "H6" else A.p_dir(v, -M if h in ("H2", "H4") else 0.))
        ok = dict(H1=lambda: all(x["estimate"] >= M and x["lo"] > 0 for x in q.values()), H2=lambda: all(x["lo"] >= (A.SAVING if b[0] == "b" else -M) for b, x in q.items()), H4=lambda: all(x["lo"] >= -M for x in q.values()),
                  H5=lambda: all(x["lo"] > 0 for x in q.values()), H6=lambda: any(x["lo"] > 0 or x["hi"] < 0 for x in q.values()))[h]()
        out.append(dict(hypothesis=h, dataset=d, condition=c, p=max(x["p"] for x in q.values()), criterion=bool(ok), parts=q))
    for t, a in zip(out, A.holm([t["p"] for t in out])): t.update(p_holm=float(a), supported=bool(t["criterion"] and a < .05))
    return out


def labels(T, how="fixed"):
    w, l = [], []
    for d, c, i in itertools.product(DS, C8, range(3)):
        if how == "fixed": b = T.fixed(d, c, i); x, y = T.dif(d, c, "B6", b, "ota", "nofb", i), T.dif(d, c, "B6", b, i=i)
        elif how == "again": x, y = T.again(d, c, i, "nofb")[:2], T.again(d, c, i)[:2]
        else: x, y = T.again(d, c, i, "nofb", "nofb")[:2], T.again(d, c, i)[:2]
        w.append(A.label(*x)); l.append(A.label(*y))
    return w, l


def check(X, W, Z, large, seeds, frozen):
    T = Cells(X, W); o = {}; N = tests(T, Z); FZ = Z; Z = dict(tests=N)
    # 0. same numbers as the frozen analysis
    w, l = labels(T); C = FZ["H3"]["cells"]
    if frozen: assert w == [x["without"] for x in C] and l == [x["with_"] for x in C]
    if frozen:
        for t, u in zip(N, FZ["tests"]): assert t["supported"] == u["supported"] and np.allclose([t["p"], t["p_holm"]], [u["p"], u["p_holm"]]) and all(np.allclose([x["lo"], x["hi"]], y["ci95"], atol=1e-8) for x, y in zip(t["parts"].values(), u["parts"].values()))
    o["tests_other_verdict_than_frozen"] = [(t["hypothesis"], t["dataset"], t["condition"], u["p_holm"], t["p_holm"]) for t, u in zip(N, FZ["tests"]) if t["supported"] != u["supported"]]
    o["tests"] = N; o["cells_other_label_than_frozen"] = [(x["dataset"], x["condition"], x["deadline_ms"], x["without"], a, x["with_"], b) for x, a, b in zip(C, w, l) if (x["without"], x["with_"]) != (a, b)]
    # 1. choosing the better static policy again in each resample
    o["H3"] = {k: dict(changed=h3(*labels(T, k)), moves=moves(*labels(T, k))) for k in ("fixed", "again", "again_own_best")}
    a = labels(T, "again"); o["H3"]["cells_with_other_label"] = [dict(dataset=d, condition=c, deadline=DL[i], without=[w[k], a[0][k]], with_=[l[k], a[1][k]]) for k, (d, c, i) in enumerate(itertools.product(DS, C8, range(3))) if (w[k], l[k]) != (a[0][k], a[1][k])]
    o["pooled"] = []
    for d, c in itertools.product(DS, C8):
        b = T.fixed(d, c); e, v = T.dif(d, c, "B6", b); e2, v2, same = T.again(d, c); o["pooled"].append(dict(dataset=d, condition=c, static=b, chosen_in_resamples=same, estimate=e, fixed_ci=A.ci(v), fixed=A.label(e, v), again_ci=A.ci(v2), again=A.label(e2, v2)))
    # 2. multiple comparisons
    P = [t["p"] for t in Z["tests"]]; assert np.allclose(A.holm(P), [t["p_holm"] for t in Z["tests"]])
    parts = [(t, k, r["p"]) for t in Z["tests"] for k, r in t["parts"].items()]; hp = A.holm([x[2] for x in parts]); bad = collections.defaultdict(float)
    for (t, k, _), q in zip(parts, hp): i = (t["hypothesis"], t["dataset"], t["condition"]); bad[i] = max(bad[i], q)
    o["holm_every_part"] = dict(tests=len(parts), changed=[(i, t["p_holm"], bad[i]) for t in Z["tests"] for i in [(t["hypothesis"], t["dataset"], t["condition"])] if bool(t["criterion"] and bad[i] < .05) != t["supported"]])
    o["bonferroni_changes"] = [(t["hypothesis"], t["dataset"], t["condition"]) for t in Z["tests"] if bool(t["criterion"] and 32 * t["p"] < .05) != t["supported"]]
    o["uncorrected_changes"] = [(t["hypothesis"], t["dataset"], t["condition"]) for t in Z["tests"] if t["criterion"] != t["supported"]]
    big = Cells(X, dict(wisdm=large))                                                     # 500,000 resamples
    e, v = big.dif("wisdm", "N1", "B6", "B3"); pv = A.p_dir(v, -M); rank = sum(p < pv for p in P); o["H2_wisdm_N1_large"] = dict(resamples=len(v), p=pv, multiplier=32 - rank, holm=pv * (32 - rank))
    o["H2_wisdm_N1_large"]["t_with_bootstrap_se"] = {f"df{k}": float(2 * stats.t.sf((e + M) / v.std(), k)) for k in (4, 14)}
    # is the gain in H1 shown to reach the margin itself?
    o["H1_against_margin"] = [dict(dataset=d, condition=c, lower=min(A.ci(T.dif(d, c, "B6", b)[1])[0] for b in ("B1", "B2", "B3")), p=max(A.p_dir(T.dif(d, c, "B6", b)[1], M) for b in ("B1", "B2", "B3"))) for d in DS for c in ("N2", "N4", "N8")]
    # 3. equivalence
    six = [dict(dataset=d, condition=c, estimate=e, ci90=A.ci(v, .9), ci95=A.ci(v), p_tost=p_tie(v), t14=max(stats.t.sf((M - e) / v.std(), 14), stats.t.sf((M + e) / v.std(), 14)), t4=max(stats.t.sf((M - e) / v.std(), 4), stats.t.sf((M + e) / v.std(), 4))) for d in DS for c in ("N2", "N4", "N6") for e, v in [T.dif(d, c, "B6", "B5b")]]
    for x, q in zip(six, A.holm([x["p_tost"] for x in six])): x["holm_of_6"] = q
    o["H6_equivalence"] = six
    k48 = list(itertools.product(DS, C8, range(3)))
    def corrected(sel):
        tie = [p_tie(sel(d, c, i)[1]) for d, c, i in k48]; q = A.holm(tie); return tie, q
    ti, q = corrected(lambda d, c, i: T.dif(d, c, "B6", T.fixed(d, c, i), i=i)); wi = A.holm([p_win(T.dif(d, c, "B6", T.fixed(d, c, i), "ota", "nofb", i)[1]) for d, c, i in k48])
    counted = [k for k in range(48) if w[k] == "win" and l[k] == "tie"]; q13 = dict(zip(counted, A.holm([ti[k] for k in counted])))
    o["H3_equivalence"] = dict(rule_equals_tost=all((A.ci(T.dif(d, c, "B6", T.fixed(d, c, i), i=i)[1], .9)[0] > -M and A.ci(T.dif(d, c, "B6", T.fixed(d, c, i), i=i)[1], .9)[1] < M) == (ti[k] < .05) for k, (d, c, i) in enumerate(k48)),
        ties=[dict(cell=f"{k48[k][0]} {k48[k][1]} {DL[k48[k][2]]} ms", p=ti[k], holm48=float(q[k]), holm_within_13=float(q13[k]), win_without_holm48=float(wi[k])) for k in counted], left_holm48=sum(q[k] < .05 and wi[k] < .05 for k in counted), left_holm_within_13=sum(v < .05 for v in q13.values()), left_with_95_interval=sum(A.ci(T.dif(k48[k][0], k48[k][1], "B6", T.fixed(*k48[k]), i=k48[k][2])[1])[0] > -M and A.ci(T.dif(k48[k][0], k48[k][1], "B6", T.fixed(*k48[k]), i=k48[k][2])[1])[1] < M for k in counted))
    cb = [A.label(*T.dif(d, c, "B6", "B5b", i=i)) for d, c, i in k48]; qb = A.holm([p_tie(T.dif(d, c, "B6", "B5b", i=i)[1]) for d, c, i in k48]); o["B5b_by_deadline"] = dict(ties=cb.count("tie"), ties_after_holm48=sum(a == "tie" and p < .05 for a, p in zip(cb, qb)))
    # 4. stability of the H3 count
    o["H3_seeds"] = {h: dict(collections.Counter(h3(*labels(Cells(X, x), h)) for x in seeds)) for h in ("fixed", "again")}
    if not frozen:
        o["H3_leave_one_run_out"] = [h3(*labels(Cells({k: np.delete(v, r, 0) for k, v in X.items()}, weights(3000, runs=4)))) for r in range(5)]
        o["H3_leave_one_wisdm_person_out"] = [h3(*labels(Cells({k: (np.delete(v, j, 2) if k[0] == "wisdm" else v) for k, v in X.items()}, weights(4000, people=(14, 250))))) for j in range(15)]
    return o


def main():
    X, real, slots = load(); Z = json.load(open(FROZEN)); cat = lambda f: tuple(np.concatenate(z) for z in zip(*(f(s) for s in range(7000, 7025))))
    o = dict(people={d: len(real[d]) for d in DS}, slots=slots)
    def large(s): w = A.draws(5, slots["wisdm"], s, 20000); return w[0], w[1][:, real["wisdm"]]
    o["frozen"] = check(X, frozen_weights(1000, real, slots), Z, cat(large), [frozen_weights(s, real, slots) for s in range(2000, 2060, 3)], True)
    o["people15"] = check(X, weights(1000), Z, cat(lambda s: A.draws(5, 15, s, 20000)), [weights(s) for s in range(2000, 2060, 3)], False)
    pathlib.Path(OUT).mkdir(parents=True, exist_ok=True); json.dump(o, open(f"{OUT}/statistics_check.json", "w"), indent=1, default=float)


if __name__ == "__main__": main()
