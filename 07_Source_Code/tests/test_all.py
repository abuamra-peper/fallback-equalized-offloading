"""Run with: python3 -m pytest -q tests      (no network emulation needed)"""
import json, math, pathlib, sys
import numpy as np, pytest
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))
import calibrate, estimator, metrics, policies, workload
CFG = json.load(open(pathlib.Path(__file__).resolve().parents[2] / "08_Experiment_Configurations/base.json"))


def tier(payload=4800): return estimator.Tier(payload, 20e6, .01, .002, 5.0)
def feed(n, r, t0=0.0, gap=.1, count=10, first=0):
    for i in range(first, first + count): n.sent(i, t0 + (i - first) * gap); n.reply(i, t0 + (i - first) * gap + n.last_rtt + r, .002)
def cal(gain_edge, gain_cloud, acc=(.7, .75, .8)): return dict(temperature=1.0, accuracy=list(acc), gain=[None, [gain_edge] * 201, [gain_cloud] * 201])
def logits(conf, k=2): return [math.log(conf / (1 - conf)), 0.0]


# estimator
def test_no_observations_uses_nominal(): assert tier().mean_r(0, 5) == pytest.approx(4800 * 8 / 20e6 + .002)
def test_mean_and_bandwidth():
    n = tier(); feed(n, .022); assert n.mean_r(1, 5) == pytest.approx(.022); assert n.bandwidth(1, 5) == pytest.approx(4800 * 8 / .02)
def test_window_forgets(): n = tier(); feed(n, .5); assert n.mean_r(100, 5) == n.r0
def test_unanswered_heartbeat_raises_rtt(): n = tier(); n.heartbeat_sent(1, 0); assert n.rtt(.8) == pytest.approx(.8); n.heartbeat_reply(1, .9); assert n.rtt(1) == pytest.approx(.9)
def test_waiting_request_lowers_p(): n = tier(); feed(n, .01); a = n.p_on_time(1, .1, 3); n.sent(99, 1); assert n.p_on_time(1.05, .1, 3) >= a - 1e-3; assert n.p_on_time(1.5, .1, 3) < a - .05
def test_probability_is_weighted_share():
    n = tier(); feed(n, .01, 0, 1e-6, 50); feed(n, .3, 0, 1e-6, 50, first=50); assert n.p_on_time(.31, .1, 1e6, prior_weight=0) == pytest.approx(.5)
    assert n.p_on_time(.31, .5, 1e6, prior_weight=0) == 1.0
def test_timed_out_requests_leave(): n = tier(); n.sent(1, 0); n.waiting(6); assert not n.pending


# policies
def net(edge_r=.005, cloud_r=.005): a, b = tier(), tier(); b.last_rtt = .05; feed(a, edge_r); feed(b, cloud_r); return {1: a, 2: b}
def test_b6_picks_larger_value(): assert policies.Adaptive(cal(.05, .1), tau=3, cost=0).decide(logits(.6), .2, 1, net(), 0) == 2
def test_b6_deadline_moves_it_to_edge(): assert policies.Adaptive(cal(.05, .1), tau=3, cost=0).decide(logits(.6), .03, 1, net(), 0) == 1
def test_b6_local_when_nothing_feasible(): assert policies.Adaptive(cal(.05, .1), tau=3, cost=0).decide(logits(.6), .001, 1, net(), 0) == 0
def test_b6_cost_and_negative_gain():
    assert policies.Adaptive(cal(.05, .1), tau=3, cost=.2).decide(logits(.6), .2, 1, net(), 0) == 0
    assert policies.Adaptive(cal(-.01, -.02), tau=3, cost=0).decide(logits(.6), .2, 1, net(), 0) == 0
def test_b6_matches_formula():
    rng = np.random.default_rng(0)
    for _ in range(300):
        g, cost, bud = rng.normal(.03, .05, 2), rng.random() * .05, rng.random() * .3; n = {1: tier(), 2: tier()}
        for j in (1, 2):
            for i in range(20): n[j].sent(i, i * .05); n[j].reply(i, i * .05 + .01 + rng.exponential(.1), .002)
        v = [0.0] + [n[j].p_on_time(1.5, bud, 3) * g[j - 1] - cost for j in (1, 2)]
        got = policies.Adaptive(cal(*g), tau=3, cost=cost).decide(logits(.6), bud, 1.5, n, 0); assert v[got] == pytest.approx(max(v))
def test_ablations_change_only_their_term():
    n = net(); n[2] = tier(); feed(n[2], .01, count=6); feed(n[2], .5, count=4, first=6); c = cal(-1, .1)
    assert policies.Adaptive(c, tau=3, cost=.01).decide(logits(.6), .1, 1.1, n, 0) == 2 and policies.Adaptive(c, tau=3, cost=.01, mean_latency=True).decide(logits(.6), .1, 1.1, n, 0) == 0
    assert policies.Adaptive(c, tau=3, cost=.01, no_deadline=True).decide(logits(.6), 0, 1.1, n, 0) == 2 and policies.Adaptive(c, tau=3, cost=.01, tiers=[1]).decide(logits(.6), .1, 1.1, n, 0) == 0
def test_b4(): p = policies.ConfidenceThreshold(cal(0, 0), theta=.7, tier=1); assert (p.decide(logits(.6), 0, 0, None, 0), p.decide(logits(.8), 0, 0, None, 0)) == (1, 0)
def test_b5a_steps_down_with_budget():
    p = policies.DeadlineBandwidth(cal(0, 0), window=5, safety=1.0); assert [p.decide(logits(.6), b, 1, net(), 0) for b in (.2, .03, .005)] == [2, 1, 0]
def test_b5a_never_sends_when_local_is_best(): assert policies.DeadlineBandwidth(cal(0, 0, (.9, .8, .85)), window=5, safety=1.0).decide(logits(.6), 1, 1, net(), 0) == 0
def test_b5b_sends_only_what_the_link_carries():
    share = {}
    for r in (.004, .4):                                     # 10 requests/s of 4800 bytes; r = .4 s carries about a quarter
        p = policies.ConfidenceDeadlineBandwidth(cal(0, 0, (.7, .99, .99)), capacity=1, margin=0); rng = np.random.default_rng(1); n = net(r, 9); k = 0
        for i in range(400):
            t = 1 + i * .1; feed(n[1], r, t, 0, 1, first=1000 + i); k += p.decide(logits(.5 + .45 * rng.random()), 1.0, t, n, 0) == 1
        share[r] = k / 400
    assert share[.004] > .95 and .15 < share[.4] < .4
def test_b5c_threshold_rises_with_delay():
    p = policies.EntropyNetwork(cal(0, 0), theta=.5, slope=1); assert p.decide(logits(.6), 0, 1, net(), 0) == 2 and p.decide(logits(.6), 0, 1, net(2, 2), 0) == 0
def test_b5d_risk_limit_and_forecast():
    p = policies.RiskForecast(cal(0, 0), rho=.35, w_time=.1, w_bytes=.1); assert p.decide(logits(.6), .2, 1, net(), 0) == 2 and p.decide(logits(.6), .001, 1, net(), 1) == 0 and p.decide(logits(.95), .2, 1, net(), 2) == 0
def test_thirty_configurations(): assert all(len(policies.grid(k)) == 30 for k in ("B4", "B5a", "B5b", "B5c", "B5d", "B6"))
def test_every_configuration_runs():
    for k in ("B4", "B5a", "B5b", "B5c", "B5d", "B6"):
        for g in policies.grid(k): assert policies.POLICIES[k](cal(.1, .1), **g).decide(logits(.6), .2, 1, net(), 0) in (0, 1, 2)


# calibration
def test_temperature_recovered():
    rng = np.random.default_rng(0); z = rng.normal(size=(40000, 5)) * 2; p = calibrate.softmax(z, 1); y = (p.cumsum(1) > rng.random((len(z), 1))).argmax(1); assert calibrate.fit_temperature(z * 1.7, y) == pytest.approx(1.7, rel=.03)
def test_gain_curve_recovered():
    rng = np.random.default_rng(0); c = rng.uniform(.2, 1, 60000); a = rng.random(60000) < c; b = rng.random(60000) < .8; g = calibrate.fit_gain(c, a, b); assert np.interp([.4, .6, .8], calibrate.GRID, g) == pytest.approx([.4, .2, 0], abs=.04)


# workload
def test_workload_repeats_and_has_right_rate():
    a, b = (workload.build("N1", 3, 500, CFG) for _ in range(2)); assert all((a[k] == b[k]).all() for k in a)
    for c in ("N1", "N7"): assert np.mean([len(workload.build(c, s, 500, CFG)["t"]) / 126 for s in range(150)]) == pytest.approx(25, rel=.04)
def test_burst_peak(): t = np.concatenate([np.histogram(workload.build("N7", s, 500, CFG)["t"], np.arange(4, 130, .5))[0] for s in range(50)]) * 2; assert np.quantile(t, .99) > 100


# metrics
def test_outcomes_by_hand():
    r = dict(t=np.zeros(5), deadline=np.array([.15, .15, .15, .15, 1]), tier=np.array([0, 1, 1, 2, 2]), t_reply=np.array([np.nan, .1, .2, np.nan, .9]), t_decide=np.full(5, .051), t_local=np.full(5, .05),
             local_pred=np.array([1, 0, 1, 1, 0]), y=np.ones(5, int), answer=np.array([1, 1, 1, 1, 0]))
    o = metrics.outcomes(r); assert o["ota"].tolist() == [1, 1, 1, 1, 0] and o["ota_nofallback"].tolist() == [1, 1, 0, 0, 0] and o["miss_nofallback"].tolist() == [0, 0, 1, 1, 0]
    assert o["latency"] == pytest.approx([.051, .1, .15, .15, .9]) and o["remote_latency"][3] == np.inf


def test_mix_covers_all_conditions():
    s = workload.segments(4, CFG); assert sorted(x[2] for x in s) == [f"N{i}" for i in range(1, 9)] and s[0][0] == 10 and s[-1][1] == 130
    assert (np.diff(workload.build("MIX", 4, 500, CFG)["t"]) >= 0).all()


def test_only_policies_that_use_the_local_answer_wait_for_it():
    assert {k for k, p in policies.POLICIES.items() if not p.waits_for_local} == {"B2", "B3", "B5a"}
    assert policies.DeadlineBandwidth(cal(0, 0), window=5, safety=1.0).decide(None, .2, 1, net(), 0) == 2
