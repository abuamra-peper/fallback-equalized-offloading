"""python3 -m pytest -q test_confroute.py      from the folder made by make_source.sh"""
import math, estimator, policies
from confroute import GRID, ConfRouteAdapted, Window
CAL = lambda g=.2: dict(temperature=1.0, accuracy=[.7, .8, .9], gain=[None, [g] * 201, [g + .05] * 201])
NET = lambda: {j: estimator.Tier(4800, 20e6, r, .002, 5.0) for j, r in ((1, .01), (2, .05))}
Z = [1.0, 0.0, 0.0]; quiet = dict(explore=0, explore_warm=0)


def drive(p, net, n=400, remote=.01, budget=.2, gap=.04):
    out = []
    for i in range(n):
        t = i * gap; k = p.decide(Z, budget, t, net, 0); out.append(k)
        if k: net[k].sent(i, t); (remote is None) or net[k].reply(i, t + net[k].rtt(t) + remote, .002)
    return out
def test_registered_and_thirty_configurations(): assert policies.POLICIES["CRA"] is ConfRouteAdapted and len(GRID) == 30
def test_conformal_risk():
    w = Window(3)
    for r in (9, 1, 2, 3): w.add(r)
    assert w.sorted == [1, 2, 3] and w.risk(2) == 2 / 4 and w.risk(5) == 1 / 4 and Window(3).risk(0) == 1
def test_virtual_queue():
    p = ConfRouteAdapted(CAL(), V=1, eps=.1); p.update(1, 0, 0., True); assert math.isclose(p.Z[0], 2.92) and p.Z[1] == 2
    for _ in range(50): p.update(1, 0, 0., False)
    assert p.Z[0] == 2
def test_sends_on_a_good_link_to_the_better_tier(): assert drive(ConfRouteAdapted(CAL(), V=1, eps=.1, **quiet), NET())[-50:] == [2] * 50
def test_stops_when_replies_never_come(): p = ConfRouteAdapted(CAL(), V=.3, eps=.01, **quiet); out = drive(p, NET(), remote=None); assert out[0] and not any(out[-100:]) and max(p.Z) > 2
def test_late_replies_are_counted_once(): p = ConfRouteAdapted(CAL(), V=10, eps=.01, gamma=0, **quiet); drive(p, NET(), n=30, remote=.5); assert not p.open and len(p.win[2, None].order) + len(p.win[1, None].order) + len(p.win[0, None].order) == 30
def test_energy_version_is_local_only(): assert not any(drive(ConfRouteAdapted(CAL(), V=.3, eps=.01, literal=True, **quiet), NET()))
def test_no_gain_means_local(): assert not any(drive(ConfRouteAdapted(CAL(-.1), V=1, eps=.1, **quiet), NET()))
