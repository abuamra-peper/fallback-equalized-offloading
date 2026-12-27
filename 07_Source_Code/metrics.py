"""Outcome measures of one run, from its logs. Only requests that arrive in the measured window count.

Fallback and no-fallback results come from the same log (protocol Section 6, rule 2): a late or lost reply gives the local answer
at the deadline in the first case and counts as a miss in the second. B1 is computed from the logged local answers, the oracle from
a separate probe run with the same network seed."""
import json, pathlib, sys
import numpy as np


def load(out, data_dir):
    c = json.load(open(out + ".config.json")); d = dict(np.load(out + ".device.npz")); m = (d["t"] >= c["t_measure"]) & (d["t"] < c["t_stop"])
    r = {k: v[m] for k, v in d.items() if len(np.shape(v)) == 1 and len(v) == len(m)}
    meta = np.load(pathlib.Path(data_dir) / f"{c['dataset']}_{c['split']}_meta.npz"); r["y"], r["person"] = meta["y"][r["item"]], meta["s"][r["item"]]
    if c["split"] == "dev":                                  # held-out predictions, because the final models were trained on these people
        P = np.load(pathlib.Path(data_dir) / f"{c['dataset']}_oof_pred_seed{c['model_seed']}.npy")[r["item"]]
        r["tier_pred"] = P; r["answer"] = P[np.arange(len(P)), r["tier"]]
    else: r["answer"] = np.where(r["tier"] > 0, r["pred"], r["local_pred"])
    return c, d, r


def outcomes(r):
    """Per-request arrays used by the statistical analysis."""
    lat = r["t_reply"] - r["t"]; lat = np.where(np.isnan(lat), np.inf, lat); sent = r["tier"] > 0; on = sent & (lat <= r["deadline"])
    lt = r["t_decide"] - r["t"]; local_time = np.where(sent, r["t_local"] - r["t"], np.maximum(lt, r["t_local"] - r["t"]))
    lok = (r["local_pred"] == r["y"]) & (local_time <= r["deadline"]); rok = r["answer"] == r["y"]
    return dict(sent=sent, on_time=on, remote_latency=lat, ota=np.where(on, rok, lok), ota_nofallback=np.where(sent, on & rok, lok), local_ok=lok,
                delivered=np.where(on, r["answer"], r["local_pred"]), latency=np.where(sent, np.minimum(lat, r["deadline"]), local_time),
                miss_nofallback=sent & ~on)


def macro_f1(y, p):
    f = [2 * ((y == k) & (p == k)).sum() / max((y == k).sum() + (p == k).sum(), 1) for k in np.unique(y)]; return float(np.mean(f))


def summary(out, data_dir):
    c, d, r = load(out, data_dir); o = outcomes(r); s = o["sent"]; q = lambda v: [float(x) for x in np.quantile(v, [.5, .95, .99], method="higher")] if len(v) else None
    u = d["usage"]; secs = u[1, 0] - u[0, 0]; srv = [np.load(f"{out}.server{j}.npz") for j in (1, 2)]; n = len(s)
    base = o["local_ok"].mean(); res = dict(run=pathlib.Path(out).name, dataset=c["dataset"], condition=c["condition"], policy=c["policy"], params=c["params"], seed=c["seed"], requests=n,
        ota=float(o["ota"].mean()), ota_nofallback=float(o["ota_nofallback"].mean()), ota_local=float(base), macro_f1=macro_f1(r["y"], o["delivered"]),
        ota_by_deadline={str(v): float(o["ota"][r["deadline"] == v].mean()) for v in np.unique(r["deadline"])},
        sent_share=float(s.mean()), sent_edge=float((r["tier"] == 1).mean()), sent_cloud=float((r["tier"] == 2).mean()), late_share=float((~o["on_time"][s]).mean()) if s.any() else None,
        lost_share=float(np.isinf(o["remote_latency"][s]).mean()) if s.any() else None, miss_nofallback=float(o["miss_nofallback"].mean()),
        latency_ms=[1e3 * v for v in q(o["latency"])], remote_ms=[1e3 * v for v in q(o["remote_latency"][s])] if s.any() else None,
        wire_bytes_per_request=float((u[1, 2:4] - u[0, 2:4]).sum() / n), wire_up_mbit=float((u[1, 2] - u[0, 2]) * 8e-6 / secs), delivered_per_s=n / secs,
        decision_us=[1e6 * v for v in q(r["decide_s"])], cpu=dict(device=float((u[1, 1] - u[0, 1]) / secs), **{k: float(np.diff(v["usage"][:, 1])[0] / np.diff(v["usage"][:, 0])[0]) for k, v in zip(("edge", "cloud"), srv)}),
        rss_mb=[round(float(v) / 1024, 1) for v in (d["rss_kb"], srv[0]["rss_kb"], srv[1]["rss_kb"])])
    if c["policy"] in ("B2", "B3"):                          # protocol Section 1: gap x share on time, for comparison with the measured value
        rok = (r["answer"] == r["y"]); res["ota_arithmetic"] = float(base + (rok.mean() - base) * o["on_time"].mean())
    return res


def oracle(out, probe_out, data_dir, tier_pred=None):
    """Approximate upper bound. Remote time of a request = remote time of the probe sent nearest to it, tier by tier, on a network without
    the load of any policy. A request counts if any answer that would be on time is right. tier_pred: class per tier (test runs)."""
    c, _, r = load(out, data_dir); p = np.load(probe_out + ".device.npz"); P = r["tier_pred"] if tier_pred is None else tier_pred[r["item"]]; o = outcomes(r); ok = o["local_ok"].copy()
    rel = r["t"] - c["t0"]
    for j in (1, 2):
        b = p["probes"][p["probes"][:, 1] == j]; ts, T = b[:, 0] - p["t0"], np.nan_to_num(b[:, 2] - b[:, 0], nan=np.inf)
        k = np.clip(np.searchsorted(ts, rel), 1, len(ts) - 1); k -= (rel - ts[k - 1]) < (ts[k] - rel); ok |= (T[k] <= r["deadline"]) & (P[:, j] == r["y"])
    return float(ok.mean())


if __name__ == "__main__":
    for f in sys.argv[2:]: print(json.dumps(summary(f.replace(".device.npz", ""), sys.argv[1])))
