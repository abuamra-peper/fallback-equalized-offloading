"""Verdict for the acceptance grid. Writes results/summary.json and prints it."""
import collections, glob, json, os
import numpy as np
from scipy.stats import binomtest

R = os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + "/results"
rows = [json.loads(l) for l in open(f"{R}/acceptance.jsonl")]
cells = collections.defaultdict(list)
for r in rows: cells[r["delay"], r["mbit"], r["loss"], r["dir"]].append(r)
idx = {}
for p in glob.glob(f"{R}/raw/A_*.err.npy"): idx[os.path.basename(p)] = p
rates = (1, 4, 20)
res = []
for (delay, mbit, loss, d), rs in sorted(cells.items()):
    e = np.concatenate([np.load(f"{R}/raw/A_s{r['seed']}_d{delay}_{(rates.index(mbit) - (loss > 0)) % 3}_{r['link']}.{d}.err.npy") for r in rs])
    sent, got = sum(r["sent"] for r in rs), sum(r["got"] for r in rs); assert len(e) == got
    b = binomtest(sent - got, sent, loss) if loss else None
    thr = [r["udp_mbit"] / (mbit * (1 - loss)) - 1 for r in rs]
    ci = b.proportion_ci(.95) if b else None
    res.append(dict(delay=delay, mbit=mbit, loss=loss, dir=d, runs=len(rs), n=sent, med=float(np.median(e)), p99=float(np.quantile(np.abs(e), .99)), worst_run_p99=max(r["err_abs_p99"] for r in rs),
                    max=float(e.max()), observed_loss=1 - got / sent, loss_ci=[ci.low, ci.high] if ci else None, loss_p=b.pvalue if b else None,
                    loss_in_ci=bool(ci.low <= loss <= ci.high) if ci else got == sent, thr_err_worst=max(thr, key=abs), dup=sum(r["dup"] for r in rs), write_fail=sum(r["write_fail"] for r in rs)))
lossy = sorted((c for c in res if c["loss"]), key=lambda c: c["loss_p"]); ok = True
for i, c in enumerate(lossy): ok &= c["loss_p"] > .05 / (len(lossy) - i); c["holm_ok"] = bool(ok)
n, k = sum(c["n"] for c in lossy), sum(round(c["n"] * c["observed_loss"]) for c in lossy); pool = binomtest(k, n, .05)
s = dict(cells=len(res), runs_per_cell=sorted({c["runs"] for c in res}), median_ok=sum(abs(c["med"]) <= 2 for c in res), p99_ok=sum(c["p99"] <= 5 for c in res), worst_median=max(abs(c["med"]) for c in res),
         worst_p99=max(c["p99"] for c in res), worst_run_p99=max(c["worst_run_p99"] for c in res), max_error=max(c["max"] for c in res), throughput_ok=sum(abs(c["thr_err_worst"]) <= .05 for c in res), worst_throughput=max((c["thr_err_worst"] for c in res), key=abs),
         zero_loss_ok=sum(c["loss_in_ci"] for c in res if not c["loss"]), lossy_in_ci=sum(c["loss_in_ci"] for c in lossy), lossy=len(lossy), holm_all_ok=bool(ok), smallest_p=lossy[0]["loss_p"],
         outside=[(c["delay"], c["mbit"], c["dir"], round(c["observed_loss"], 5), c["loss_p"]) for c in lossy if not c["loss_in_ci"]], pooled_loss=k / n, pooled_ci=[*pool.proportion_ci(.95)], pooled_p=pool.pvalue, duplicates=sum(c["dup"] for c in res), write_fail=sum(c["write_fail"] for c in res), tcp=[(r["mbit"], r["delay"], r["tcp_mbit"]) for r in rows if r["tcp_mbit"]])
json.dump(dict(summary=s, cells=res), open(f"{R}/summary.json", "w"), indent=1); print(json.dumps(s, indent=1))
