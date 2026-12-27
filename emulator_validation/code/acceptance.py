"""Part A: acceptance grid. Usage: acceptance.py <seed>. Two settings per run, one on each link."""
import sys
from harness import *

seed = int(sys.argv[1]); N = 6000; SIZE = 100
RATES, out = (1, 4, 20), open(f"{ROOT}/results/acceptance.jsonl", "a")


def record(name, delay, mbit, loss, d, r, u, tcp, st):
    (s, q), (us, uq) = r, u
    err = delay_ms(q) - delay - SIZE * 8 / (mbit * 1e3)
    thr = uq["len"][1:].sum() * 8 / (uq["t"][-1] - uq["t"][0]) * 1e3
    np.save(f"{ROOT}/results/raw/{name}.{d}.err.npy", err.astype("f4"))
    rec = dict(link=name.split("_")[-1], delay=delay, mbit=mbit, loss=loss, dir=d, seed=seed, sent=len(s), got=len(q),
               dup=int(len(q) - len(np.unique(q["seq"]))), err_med=float(np.median(err)), err_abs_p99=float(np.quantile(np.abs(err), .99)),
               err_min=float(err.min()), err_max=float(err.max()), udp_mbit=float(thr), tcp_mbit=tcp, late=st["egress_late_us"],
               write_fail=st["write_fail"], unroutable=st["unroutable"], busy_ms=st["loop_busy_max_us"] / 1e3)
    out.write(json.dumps(rec) + "\n"); out.flush()
    print(name, d, f"med={rec['err_med']:.3f} p99={rec['err_abs_p99']:.3f} max={rec['err_max']:.2f} loss={1-len(q)/len(s):.4f} udp={thr:.3f} tcp={tcp}", flush=True)


for i, delay in enumerate((0, 20, 100)):
    for j, mbit in enumerate(RATES):
        # access: (delay, rate, no loss); wide area: (delay, next rate, 5% loss). Seeds 2 and 3 swap the links.
        a, w = (delay, mbit, 0), (delay, RATES[(j + 1) % 3], 0.05)
        if seed % 2 == 0: a, w = w, a
        tag = f"A_s{seed}_d{delay}_{j}"; iv = 1e6 / 600; base = seed * 1000 + i * 10 + j
        cond = [x for (dl, r, l), ks in ((a, (0, 1)), (w, (2, 3))) for k in ks for x in link(k, seed=base, rate=r * 1e6, delay=dl, loss=l, queue=256000)]
        e = Emulator(cond, 300, tag)
        pairs = [("dev", "edge"), ("edge", "dev"), ("edge", "cloud"), ("cloud", "edge")]
        r = probes(e, [(s, d, 5001 + n, SIZE, N, iv, "even", 1, base) for n, (s, d) in enumerate(pairs)], tag)
        sat = [12000 / (1.5 * x[1]) for x in (a, a, w, w)]
        u = probes(e, [(s, d, 5011 + n, 1500, int(5e6 / sat[n]), sat[n], "even", 1, base) for n, (s, d) in enumerate(pairs)], tag, tail=2.5)
        tcp = None
        if seed == 1:
            srv = e.spawn("edge", ["iperf3", "-s", "-1"]); time.sleep(0.3)
            c = e.spawn("dev", ["iperf3", "-c", ADDR["edge"], "-t", 4, "-O", 2, "-J"])
            js = json.loads(c.communicate()[0]); srv.wait(); tcp = js["end"]["sum_received"]["bits_per_second"] / 1e6
        st = e.stop()
        for n, (x, l, d) in enumerate(((a, "access", "up"), (a, "access", "down"), (w, "wan", "up"), (w, "wan", "down"))):
            record(f"{tag}_{l}", *x, d, r[n], u[n], tcp if n == 0 else None, st)
