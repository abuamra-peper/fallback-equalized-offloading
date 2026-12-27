"""Part B: highest planned load, device to cloud over both links, other cores busy. Compared with an independent queue model."""
import collections
from harness import *

RATE, WAN, QUEUE, SIZE, PK = 20e6, 100e6, 256000, 1500, 22


def model(t):
    """Arrival time (ns) at the cloud for each packet sent at t (ns); -1 when the full queue drops it."""
    out = np.full(len(t), -1.0); q = collections.deque(); free = wfree = 0.0
    s1, s2 = SIZE * 8 / RATE * 1e9, SIZE * 8 / WAN * 1e9
    for i, a in enumerate(t):
        while q and q[0] <= a: q.popleft()
        if (len(q) + 1) * SIZE > QUEUE: continue
        free = max(free, a) + s1; q.append(free)
        wfree = max(wfree, free + 5e6) + s2; out[i] = wfree + 20e6
    return out


if __name__ == "__main__":
    out = open(f"{ROOT}/results/load_test.jsonl", "a")
    for seed in (1, 2, 3):
        tag = f"B_s{seed}"
        cond = [x for k in range(4) for x in link(k, seed=seed, rate=RATE if k < 2 else WAN, delay=5 if k < 2 else 20, queue=QUEUE)]
        e = Emulator(cond, 100, tag)
        burn = [subprocess.Popen(["taskset", "-c", str(c), "python3", "-c", "while True: pass"]) for c in (0, 2, 3)]
        try:
            clips = 125 * 30
            (s, r), (s2, r2) = probes(e, [("dev", "cloud", 5001, SIZE, clips * PK, 8000, "poisson", PK, seed),
                                          ("cloud", "dev", 5002, 200, clips, 8000, "poisson", 1, seed + 10)], tag, tail=2)
        finally:
            for b in burn: b.kill()
        st = e.stop()
        m = model(s["t"]); got = np.full(len(s), -1, dtype="i8"); got[r["seq"]] = r["t"]
        both = (m > 0) & (got > 0); err = (got[both] - m[both]) / 1e6
        w = r["len"][1:].sum() * 8 / (r["t"][-1] - r["t"][0]) * 1e3
        back = delay_ms(r2) - 25 - 1.6e3 / WAN * 1e3 - 1.6e3 / RATE * 1e3
        rec = dict(seed=seed, sent=len(s), offered_mbit=float(len(s) * SIZE * 8 / (s["t"][-1] - s["t"][0]) * 1e3), got=int((got > 0).sum()), model_got=int((m > 0).sum()),
                   differ=int(((m > 0) != (got > 0)).sum()), err_med=float(np.median(err)), err_abs_p99=float(np.quantile(np.abs(err), .99)), err_max=float(np.abs(err).max()),
                   mbit=float(w), reply_lost=len(s2) - len(r2), reply_err_med=float(np.median(back)), reply_err_abs_p99=float(np.quantile(np.abs(back), .99)),
                   delay_p50=float(np.median(delay_ms(r))), delay_p99=float(np.quantile(delay_ms(r), .99)), stats=st)
        out.write(json.dumps(rec) + "\n"); out.flush(); print({k: v for k, v in rec.items() if k != "stats"}, st["egress_late_us"], flush=True)
