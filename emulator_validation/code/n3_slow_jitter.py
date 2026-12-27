"""N3 with jitter redrawn every 200 ms (protocol v0.8). Wide-area one-way delay = device-cloud delay minus the fixed access part."""
from conditions import schedule
from harness import *
out = open(f"{ROOT}/results/n3_slow_jitter.jsonl", "a"); DUR = 40; pool = []
for seed in (1, 2, 3):
    tag = f"N3slow_s{seed}"; sch = schedule("N3", DUR + 10, seed); e = Emulator(sch, DUR + 10, tag); n = DUR * 200
    r = probes(e, [("dev", "cloud", 5001, 100, n, 5000, "even", 1, seed), ("cloud", "dev", 5002, 100, n, 5000, "even", 1, seed)], tag); st = e.stop()
    for (s, g), lab, k in zip(r, ("up", "down"), (2, 3)):
        w = delay_ms(g) - 5 - 800 / 20e6 * 1e3 - 800 / 100e6 * 1e3; pool.append(w)
        # What was configured while the probes ran, and what a perfect link keeping packet order would give
        d = np.array([v for t, q, p, v in sorted((x for x in sch if x[2] == "delay" and x[1] == k and x[3] != 20), key=lambda x: x[0])])
        at = s["t"] / 1e9 - st["start_wall"] + (.00504 if k == 2 else 0) + 800 / 100e6
        conf = d[(at / .2).astype(int)]; ideal = np.maximum.accumulate(at * 1e3 + conf) - at * 1e3
        err = np.full(n, np.nan); err[g["seq"]] = w; err -= ideal
        rec = dict(seed=seed, dir=lab, lost=len(s) - len(g), reordered=int((np.diff(g["seq"]) < 0).sum()), mean=float(w.mean()), sd=float(w.std()), p50=float(np.median(w)), p99=float(np.quantile(w, .99)),
                   drawn_mean=float(conf.mean()), drawn_sd=float(conf.std()), ideal_mean=float(ideal.mean()), ideal_sd=float(ideal.std()), err_med=float(np.nanmedian(err)), err_abs_p99=float(np.nanquantile(abs(err), .99)), late=st["egress_late_us"], kernel_dropped=st["kernel_dropped"])
        out.write(json.dumps(rec) + "\n"); out.flush(); print(rec, flush=True)
w = np.concatenate(pool); print("pooled measured mean %.2f sd %.2f" % (w.mean(), w.std()))
# Long-run expectation and spread of the mean between 120 s runs, from schedules only
rng = np.random.default_rng(0); t = np.arange(0, 120, .005) * 1e3; m = []; sd = []
for _ in range(1000):
    c = np.repeat(rng.normal(100, 20, 600), 40); i = np.maximum.accumulate(t + c) - t; m.append(i.mean()); sd.append(i.std())
print("expected mean %.2f, sd %.2f; run-to-run sd of the mean %.2f" % (np.mean(m), np.mean(sd), np.std(m)))
