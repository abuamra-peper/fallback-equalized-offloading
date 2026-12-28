"""python3 -m pytest -q test_extra.py      from the folder made by make_source.sh"""
import json, numpy as np, estimator, policies
import extra_policies as X
TAB = json.load(open(X.ChenMDPAdapted.TABLES)); KEY = next(k for k, v in TAB.items() if v["dataset"] == "wisdm")
CAL = dict(temperature=float(KEY), accuracy=[.7, .73, .75], gain=[None, [.05] * 201, [.05] * 201]); FLAT, SURE = [.1, 0, 0], [9., 0, 0]
NET = lambda: {j: estimator.Tier(4800, 20e6, r, .002, 5.0) for j, r in ((1, .01), (2, .05))}


def drive(p, remote=.004, n=300, z=FLAT, budget=.1, gap=.04):
    net, out, late = NET(), [], []
    for i in range(n):
        t = i * gap
        while late and late[0][0] <= t: a, j, k = late.pop(0); net[k].reply(j, a, .002)
        k = p.decide(z, budget, t, net, 0); out.append(k)
        if k: net[k].sent(i, t); (remote is None) or late.append((t + net[k].rtt(t) + remote, i, k))
    return out
def test_grids(): assert all(len(v) == 30 for v in X.GRID.values())
def test_deadline_classes(): assert [X.deadline_of(b) for b in (.099, .15, .199, .95)] == [.15, .15, .25, 1.0]


def test_ugsi_gates():
    assert drive(X.UGSIInspired(CAL, tau0=.2, b_min=1, tier=1))[-50:] == [1] * 50 and not any(drive(X.UGSIInspired(CAL, tau0=.2, b_min=1, tier=1), z=SURE)) and not any(drive(X.UGSIInspired(CAL, tau0=.2, b_min=100, tier=1)))
def test_ugsi_directions():
    a, b = X.UGSIInspired(CAL, tau0=.2, b_min=0, tier=1), X.UGSIPublished(CAL, tau0=.2, b_min=0, tier=1)
    for p in (a, b): p.lam = 0.; [p.adapt(1.5, .15) for _ in range(20)]
    assert a.tau > .3 and b.tau < .1
    for p in (a, b): [p.adapt(.05, .15) for _ in range(3000)]
    assert abs(a.tau - .2) < 1e-3 and b.tau < .1             # relaxes, never recovers


def test_chen_formulas_against_simulation():
    rng = np.random.default_rng(1); lam, To, dt, D, R = 60., .012, .04, .09, 40000; P0, P1 = X.transitions(np.array([lam]), np.array([To]), dt, 6); C = X.completion(np.array([lam]), np.array([To]), D, 6)
    assert np.allclose(P0.sum(-1), 1) and np.allclose(P1[:, :6].sum(-1), 1)
    for n in (0, 1, 3, 5):
        s = rng.exponential(1 / lam, (R, n + 1)); before = np.cumsum(s[:, :n], 1); free = before[:, -1] if n else np.zeros(R); end = np.maximum(free, To) + s[:, n]
        left0 = (before > dt).sum(1); left1 = left0 + (end > dt)
        assert abs(np.bincount(left0, minlength=7) / R - P0[0, n]).max() < .012 and abs(np.bincount(left1, minlength=7) / R - P1[0, n]).max() < .012 and abs((end <= D).mean() - C[0, n]) < .012


def test_chen_table_and_decisions():
    p = X.ChenMDPAdapted(CAL, bins=10, window=10, n_max=10); assert p.gap < 1e-6 and not p.send[:, :, 10].any()
    s = p.send.sum((1, 2, 3, 4)); assert s[-1] > s[20] >= s[0]                 # a faster service never makes it send less overall
    assert drive(p)[-50:] == [1] * 50 and not any(drive(X.ChenMDPAdapted(CAL, bins=10, window=10, n_max=10), z=SURE))
    q = X.ChenMDPAdapted(CAL, bins=10, window=10, n_max=5); out = drive(q, remote=None); assert sum(out[:20]) == 5 and set(out) == {0, 1}
def test_registered(): assert all(k in policies.POLICIES for k in ("UGSI", "UGSIP", "CHEN", "B6E")) and policies.POLICIES["B6E"](CAL, tau=3, cost=0).tiers == (1,)
