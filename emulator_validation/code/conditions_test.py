"""Part C: what each planned condition delivers. Descriptive, no pass or fail."""
from conditions import schedule
from harness import *

out = open(f"{ROOT}/results/conditions.jsonl", "a")
q = lambda x: [round(float(v), 3) for v in np.quantile(x, (.5, .95, .99))]
for name, dur in (("N1", 20), ("N2", 60), ("N3", 20), ("N4", 60), ("N5", 40), ("N6", 90), ("N8", 20)):
    tag = f"C_{name}"; sch = schedule(name, dur + 30, 1); e = Emulator(sch, dur + 30, tag); n = dur * 200
    flows = [("dev", "edge", 5001, 100, n, 5000, "even", 1, 1), ("dev", "cloud", 5002, 100, n, 5000, "even", 1, 1),
             ("edge", "dev", 5003, 100, n, 5000, "even", 1, 1), ("cloud", "dev", 5004, 100, n, 5000, "even", 1, 1)]
    if name == "N2": flows.append(("edge", "dev", 5005, 1500, dur * 2500, 400, "even", 1, 1))   # 30 Mbit/s, saturates the access link down
    r = probes(e, flows, tag, tail=3); st = e.stop()
    rec = dict(name=name, stats=st)
    for (s, g), lab in zip(r, ("edge_up", "cloud_up", "edge_down", "cloud_down")):
        rec[lab] = dict(delay_ms=q(delay_ms(g)), mean=float(delay_ms(g).mean()), sd=float(delay_ms(g).std()), loss=1 - len(g) / len(s))
    t0 = st["start_wall"]
    if name == "N2":
        ch = sorted((t, v) for t, k, p, v in sch if k == 1 and p == "rate"); g = r[4][1]; at = g["t"] / 1e9 - t0 - .005; seg = []
        hi = at.max()
        for i, (t, v) in enumerate(ch):
            b = min(ch[i + 1][0] if i + 1 < len(ch) else 1e9, r[4][0]["t"][-1] / 1e9 - t0); a = max(t, at.min())
            allf = [r[f][1] for f in (2, 3, 4)]
            if b - a > .5:
                byt = sum(x["len"][((x["t"] / 1e9 - t0 - .005) > a) & ((x["t"] / 1e9 - t0 - .005) <= b)].sum() for x in allf)
                seg.append([round(b - a, 2), v / 1e6, round(float(byt * 8 / (b - a) / 1e6), 3)])
        rec["segments"] = seg
    if name == "N5":
        # Interleave both upward flows in send order: they share one loss process
        order = np.argsort(np.concatenate([r[0][0]["t"], r[1][0]["t"]]), kind="stable"); miss = np.ones(2 * n, bool)
        miss[r[0][1]["seq"]] = False; miss[n + r[1][1]["seq"]] = False; miss = miss[order]
        starts = np.sum(miss & ~np.r_[False, miss[:-1]]); rec["mean_loss_burst"] = float(miss.sum() / starts); rec["loss_up"] = float(miss.mean())
    if name == "N6":
        ev = sorted((t, v) for t, k, p, v in sch if k == 0 and p == "up"); s, g = r[0]; ts = s["t"] / 1e9 - t0; down = np.zeros(n, bool)
        for i, (t, v) in enumerate(ev):
            if v == 0: down |= (ts >= t) & (ts < (ev[i + 1][0] if i + 1 < len(ev) else 1e9))
        ok = np.zeros(n, bool); ok[g["seq"]] = True
        rec["outage"] = dict(outages=int(sum(v == 0 for t, v in ev if t < dur)), share_scheduled=float(down.mean()), delivered_while_down=int((ok & down).sum()), lost_while_up=int((~ok & ~down).sum()))
    if name == "N4": rec["bg_share"] = [round(st["links"][k]["bg_fwd"] * 12000 / 8e6 / (dur + 3.5 + dur * .05), 3) for k in (0, 1)]
    out.write(json.dumps(rec) + "\n"); out.flush(); print(json.dumps({k: v for k, v in rec.items() if k != "stats"}), st["egress_late_us"], flush=True)
