"""EXPLORATORY. Labels and intervals of every comparison of B6 in the frozen exploratory tables, with the frozen person axis and with real people only.

other_labels.py CODE_DIR RUNS_DIR DATA_DIR SUMMARIES_DIR FROZEN_RESULTS_JSON OUT_DIR"""
import json, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
CODE, RUNS, DATA, SUMM, FROZEN, OUT = sys.argv[1:7]; sys.path.insert(0, CODE)
import analysis as A
F = {f: i for i, f in enumerate(A.FIELDS)}; DS = ("wisdm", "speech", "ucihar"); Z = json.load(open(FROZEN))["exploratory"]


def main():
    todo = [("each", x, "B6", x["against"], None) for x in Z["B6_vs_each"]] + [("by deadline", x, "B6", x["against"], A.DL.index(x["deadline_ms"] / 1e3)) for x in Z["B6_vs_each_by_deadline"]] + [("ablation", x, "B6." + x["variant"], "B6", None) for x in Z["ablation"]]
    pol = lambda p: "B2" if p == "B1" else p; need = sorted({(x["dataset"], x["condition"], pol(p)) for _, x, a, b, _ in todo for p in (a, b)}); block = lambda d, p: "no_gain" if d == "ucihar" else "ablation" if "." in p else "confirmatory"
    with ProcessPoolExecutor(4) as ex: R = list(ex.map(A.cube, [(f"{RUNS}/{block(d, p)}/{d}_{c}_{p}_s{s}", DATA, SUMM) for d, c, p in need for s in range(1, 6)], chunksize=8))
    X = {k: np.stack([r[0] for r in R[5 * i:5 * i + 5]]) for i, k in enumerate(need)}; n = {d: next(v for k, v in X.items() if k[0] == d).shape[2] for d in DS}; real = {d: np.flatnonzero(sum(v[:, 0].sum((0, 2)) for k, v in X.items() if k[0] == d)) for d in DS}
    W = {"frozen": {}, "real": {}}
    for i, d in enumerate(DS): w = A.draws(5, n[d], 1000 + i); W["frozen"][d] = w[0], w[1][:, real[d]]; W["real"][d] = A.draws(5, len(real[d]), 1000 + i)
    out = dict(slots=n, people={d: len(real[d]) for d in DS}, checked=len(todo), other_label=[], largest_change_of_a_limit={}); shift = {d: 0. for d in DS}
    for kind, x, a, b, i in todo:
        d, c = x["dataset"], x["condition"]; t = (lambda z: z.sum(-1)) if i is None else (lambda z: z[..., i]); g = lambda p: t(X[d, c, pol(p)][:, F["local" if p == "B1" else "ota"]][:, real[d]]); den = t(X[d, c, pol(a)][:, F["n"]][:, real[d]])
        (e, v), (_, u) = (A.boot(g(a) - g(b), den, W[k][d]) for k in ("frozen", "real")); e, v, u = 100 * e, 100 * v, 100 * u
        assert np.allclose(A.ci(v), x["ci95"], atol=1e-8) and A.label(e, v) == x["label"], x
        shift[d] = max(shift[d], *(abs(p - q) for p, q in zip(A.ci(v), A.ci(u))))
        if A.label(e, u) != x["label"]: out["other_label"].append(dict(table=kind, dataset=d, condition=c, deadline=x.get("deadline_ms"), policy=a, against=b, frozen=x["label"], real_people=A.label(e, u), estimate=e, frozen_ci=A.ci(v), real_ci=A.ci(u), frozen_ci90=A.ci(v, .9), real_ci90=A.ci(u, .9)))
    out["largest_change_of_a_limit"] = shift; json.dump(out, open(f"{OUT}/other_labels.json", "w"), indent=1, default=float); print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__": main()
