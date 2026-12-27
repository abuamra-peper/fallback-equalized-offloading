import pathlib, subprocess, sys
R = pathlib.Path(__file__).resolve().parents[1]; sys.path[:0] = [str(R), str(R / "simulator")]
subprocess.run(["gcc", "-O2", "-shared", "-fPIC", "-o", str(R / "simulator/netsim.so"), str(R / "simulator/netsim.c"), "-lm"], check=True)
import json, numpy as np
import simulate as S, workload
from policies import POLICIES
from run_sched import shifted
CFG = dict(rate_rps=25, deadlines_s=[.15, .25, 1.], devices=25, warmup_s=10, prime_s=4, measure_s=30, drain_s=5, burst=dict(factor=5, on_s=1., off_s=9.), device_time_s=.05, timeout_s=5., heartbeat_s=.5, nominal_rate_bps=20e6, nominal_rtt_s={"1": .0105, "2": .0505}, nominal_service_s=.002)


def go(cond, pol, payload=4800):
    w = workload.build(cond, 5, 50, CFG); o = S.run(CFG, shifted(cond, CFG, 5), w, POLICIES[pol](dict(temperature=1, accuracy=[.7, .75, .8])), None, np.zeros((50, 3)), [np.full(4, .001)] * 2, payload, 1); return w, o


def test_idle_latency():                                     # emulated medians on WISDM N1; the simulated cloud reply is known to be about 1.4 ms too slow
    for pol, base in (("B2", 13.1), ("B3", 54.4)): w, o = go("N1", pol); m = 1e3 * np.median(o["t_reply"] - w["t"]); assert abs(m - base) < 2
def test_repeatable(): a, b = go("N5", "B3")[1], go("N5", "B3")[1]; assert np.array_equal(a["t_reply"], b["t_reply"], equal_nan=True)
def test_overload_is_late(): w, o = go("N8", "B2", 32000); assert np.nanmin(np.where(w["t"] > 15, o["t_reply"] - w["t"], np.nan), initial=9) > 1 or np.isnan(o["t_reply"][w["t"] > 15]).all()
def test_loss_is_recovered(): w, o = go("N5", "B2"); assert o["drops"][1] > 0 and np.isfinite(o["t_reply"]).mean() > .99
