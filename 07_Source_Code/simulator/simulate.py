"""Simulated runs of the testbed in virtual time. All results from this file are SIMULATED, never emulated or measured.

The policy, estimator, workload, network schedules and outcome rules are the testbed's own modules. The network and TCP are netsim.c, server
times are drawn from times logged on the testbed, and the answers of all models on all items are looked up instead of being computed."""
import ctypes, heapq, json, pathlib
import numpy as np
import workload
from estimator import Tier
from policies import POLICIES

HERE = pathlib.Path(__file__).resolve().parent; PAR = {k: i for i, k in enumerate(("rate", "delay", "jitter", "loss", "ge_enter", "ge_leave", "queue", "seed", "bg", "up"))}
PAYLOAD = dict(wisdm=4800, ucihar=4608, speech=32000)
D, I = ctypes.POINTER(ctypes.c_double), ctypes.POINTER(ctypes.c_int); C = ctypes.CDLL(str(HERE / "netsim.so"))
C.sim_new.restype = ctypes.c_void_p; C.sim_new.argtypes = [ctypes.c_int, I, ctypes.c_int, D, I, I, D, D, ctypes.c_int, D, ctypes.c_int, ctypes.c_double, ctypes.c_uint64, ctypes.c_double, ctypes.c_double]
C.sim_send.argtypes = [ctypes.c_void_p, ctypes.c_double, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_double]; C.sim_run.argtypes = [ctypes.c_void_p, ctypes.c_double, D]; C.sim_stats.argtypes = [ctypes.c_void_p, D]; C.sim_free.argtypes = [ctypes.c_void_p]
HOST = 1.2e-4                                                # kernel and process wake-up per one-way trip
DECIDE = 1e-4                                                # decision and send call
ARRIVE, DECIDE_NOW, BEAT = range(3)


def network(sched, tiers, service, seed, t0, t1):
    s = sorted(sched, key=lambda x: x[0]); a = [np.ascontiguousarray(v) for v in (np.array([x[0] for x in s], "f8"), np.array([x[1] for x in s], "i4"), np.array([PAR[x[2]] for x in s], "i4"), np.array([x[3] for x in s], "f8"))]
    t = np.array(tiers, "i4"); q = [np.ascontiguousarray(v, "f8") for v in service]; p = lambda v, k: v.ctypes.data_as(k)
    return C.sim_new(len(t), p(t, I), len(s), p(a[0], D), p(a[1], I), p(a[2], I), p(a[3], D), p(q[0], D), len(q[0]), p(q[1], D), len(q[1]), HOST, seed, t0, t1)


def run(cfg, sched, w, policy, cal, logits, service, payload, seed):
    """cfg: base.json values with device_time_s as a number. logits: local logits per item. Returns arrays per request, times from the run start."""
    n = len(w["t"]); T, items, dl, dev = w["t"].tolist(), w["item"].tolist(), w["deadline"].tolist(), w["device"].tolist(); nd = cfg["devices"]; end = cfg["warmup_s"] + cfg["measure_s"] + cfg["drain_s"]; dt = cfg["device_time_s"]
    tiers = [1, 2] * nd + [1, 2]; z = network(sched, tiers, service, seed, cfg["warmup_s"], cfg["warmup_s"] + cfg["measure_s"]); r = (ctypes.c_double * 6)()
    est = {j: Tier(payload, cfg["nominal_rate_bps"], cfg["nominal_rtt_s"][str(j)], cfg["nominal_service_s"], cfg["timeout_s"]) for j in (1, 2)}
    lazy = not policy.waits_for_local; tier = np.zeros(n, "i1"); t_reply = np.full(n, np.nan); rows = logits.tolist() if isinstance(logits, np.ndarray) else logits
    for c in range(2 * nd): C.sim_send(z, 2.1 + 6e-5 * c, c, 2, 0, 12 + payload, np.inf)
    heap = [(cfg["prime_s"], -1, BEAT, 0), (T[0] + (0 if lazy else dt), 0, ARRIVE, 0)]; beat = 0
    try:
        while heap:
            due, _, kind, i = heapq.heappop(heap)
            if due >= end: break
            while C.sim_run(z, due, r):
                t, j, k, rid = r[0], int(r[1]), int(r[2]), int(r[3])
                if k == 1: est[j].heartbeat_reply(rid, t)
                elif k == 0: t_reply[rid] = t; est[j].reply(rid, t, r[4])
            if kind == BEAT:
                beat += 1
                for j in (1, 2): est[j].heartbeat_sent(beat, due); C.sim_send(z, due, 2 * nd + j - 1, 1, beat, 12, np.inf)
                heapq.heappush(heap, (due + cfg["heartbeat_s"], -1, BEAT, 0)); continue
            if i + 1 < n: heapq.heappush(heap, (T[i + 1] + (0 if lazy else dt), i + 1, ARRIVE, i + 1))
            t = due + DECIDE; j = policy.decide(None if lazy else rows[items[i]], T[i] + dl[i] - t, t, est, dev[i])
            if j: tier[i] = j; est[j].sent(i, t); C.sim_send(z, t, 2 * dev[i] + j - 1, 0, i, 12 + payload, T[i] + cfg["timeout_s"])
        while C.sim_run(z, end, r):
            if int(r[2]) == 0: t_reply[int(r[3])] = r[0]
        st = (ctypes.c_double * 14)(); C.sim_stats(z, st)
    finally: C.sim_free(z)
    return dict(tier=tier, t_reply=t_reply, wire=st[0] + st[1], drops=list(st[2:]))


def outcome(cfg, w, o, pred, y):
    """Same rules as metrics.outcomes. pred: class per item and tier (local, edge, cloud). Returns arrays of the measured window."""
    m = (w["t"] >= cfg["warmup_s"]) & (w["t"] < cfg["warmup_s"] + cfg["measure_s"]); it, dl, tr = w["item"][m], w["deadline"][m], o["tier"][m]; lat = o["t_reply"][m] - w["t"][m]; lat = np.where(np.isnan(lat), np.inf, lat)
    sent = tr > 0; on = sent & (lat <= dl); lok = (pred[it, 0] == y[it]) & (cfg["device_time_s"] <= dl); rok = pred[it, tr] == y[it]
    return dict(item=it, deadline=dl, sent=sent, tier=tr, on=on, lat=lat, local=lok, ota=np.where(on, rok, lok), nofb=np.where(sent, on & rok, lok), bytes=o["wire"] / m.sum())
