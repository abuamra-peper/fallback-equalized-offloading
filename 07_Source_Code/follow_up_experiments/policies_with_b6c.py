"""Placement policies B2 to B6. decide() returns 0 (keep the local answer), 1 (edge) or 2 (cloud).

Shared by all: models, inputs, transport, timeout, the estimator in estimator.py, the calibration file and the local fallback.
A policy differs from the others only in the rule below. B1 sends nothing and the oracle is computed afterwards (metrics.py)."""
import bisect, collections, math


def confidence(z, T):
    m = max(z); return 1 / sum(math.exp((v - m) / T) for v in z)


def norm_entropy(z, T):
    m = max(z); e = [math.exp((v - m) / T) for v in z]; s = sum(e)
    return -sum(v / s * math.log(v / s) for v in e if v > 0) / math.log(len(z))


class Policy:
    waits_for_local = True
    def __init__(self, cal, **params): self.cal, self.T, self.acc = cal, cal["temperature"], cal["accuracy"]; self.setup(**params)
    def setup(self): pass


class EdgeOnly(Policy):
    waits_for_local = False
    def decide(self, z, budget, t, net, dev): return 1


class CloudOnly(Policy):
    waits_for_local = False
    def decide(self, z, budget, t, net, dev): return 2


class ConfidenceThreshold(Policy):
    """B4, hierarchical inference [alatat2023]: send when the raw max softmax is below a threshold. One remote tier, chosen in tuning."""
    def setup(self, theta, tier): self.theta, self.tier = theta, tier
    def decide(self, z, budget, t, net, dev): return self.tier if confidence(z, 1.0) < self.theta else 0


class DeadlineBandwidth(Policy):
    """B5a, adapted from Jellyfish [nigade2024]: the most accurate tier whose network time plus twice its service time fits the budget.
    Changes: placement instead of model choice and batching; per request instead of every 0.5 s; the averaging window (1 s in the
    paper) and a safety factor on network time are tuned. It ignores confidence, so it decides on arrival (protocol change, December 22)."""
    waits_for_local = False
    def setup(self, window, safety): self.w, self.k = window, safety; self.order = sorted((1, 2), key=lambda j: -self.acc[j])
    def decide(self, z, budget, t, net, dev):
        for j in self.order:
            if self.acc[j] <= self.acc[0]: break
            n = net[j]; s = n.server_time(t, self.w)
            if self.k * (n.rtt(t) + max(n.mean_r(t, self.w) - s, 0)) + 2 * s <= budget: return j
        return 0


class ConfidenceDeadlineBandwidth(Policy):
    """B5b, adapted from CBO [tan2022]: calibrated confidence against a threshold that depends on bandwidth, plus a deadline check.
    CBO solves a small dynamic program over the frames waiting at one device: frames with the lowest confidence are sent, as many as
    the uplink can carry. With independent devices there is no such batch, so the same rule is applied online: the threshold is the
    quantile of the last 100 confidences at the share of requests the measured bandwidth can carry.
    Other changes: two remote tiers, no resolution choice, temperature scaling instead of per-class Platt scaling, and two tuned
    parameters (capacity: multiplier on that share; margin: least expected gain)."""
    W = 5.0
    def setup(self, capacity, margin): self.k, self.m = capacity, margin; self.last = collections.deque(maxlen=100); self.times = collections.deque(maxlen=100)
    def decide(self, z, budget, t, net, dev):
        c = confidence(z, self.T); self.last.append(c); self.times.append(t); best, tier = self.m, 0
        n = len(self.times); rate = (n - 1) / max(t - self.times[0], 1e-3) if n > 1 else 1.0; order = sorted(self.last)
        for j in (1, 2):
            if net[j].rtt(t) + net[j].mean_r(t, self.W) > budget or self.acc[j] - c <= best: continue
            share = self.k * net[j].bandwidth(t, self.W) / (net[j].payload * 8 * max(rate, 1e-3))
            if share >= 1 or c <= order[min(int(share * n), n - 1)]: best, tier = self.acc[j] - c, j
        return tier


class EntropyNetwork(Policy):
    """B5c, inspired by the abstract of [asghari2026]; not a reproduction. Send when normalised entropy exceeds a threshold that rises
    with measured round-trip and transmission time. No deadline. If both tiers pass, the more accurate one is used."""
    W = 5.0
    def setup(self, theta, slope): self.th, self.k = theta, slope; self.order = sorted((1, 2), key=lambda j: -self.acc[j])
    def decide(self, z, budget, t, net, dev):
        h = norm_entropy(z, self.T)
        for j in self.order:
            if h > self.th + self.k * (net[j].rtt(t) + net[j].mean_r(t, self.W)): return j
        return 0


class RiskForecast(Policy):
    """B5d, adapted from [wolk2026]: among actions with risk at most rho and a 95th-percentile finish within the budget, minimise
    risk + w_time * finish / deadline + w_bytes * bytes / window size + 0.02 * switching. If none is eligible, keep the local answer.
    Changes: risk is 1 - calibrated confidence (local) or 1 - development accuracy (remote); the 95th percentile is measured online
    instead of taken from a known jitter model; no permission or energy terms; rho, w_time and w_bytes are tuned (paper: 0.20, 0.1, 0.1)."""
    W = 5.0
    def setup(self, rho, w_time, w_bytes): self.rho, self.wt, self.wb = rho, w_time, w_bytes; self.prev = {}
    def decide(self, z, budget, t, net, dev):
        prev = self.prev.get(dev, 0); best, tier = math.inf, 0; r = 1 - confidence(z, self.T)
        if r <= self.rho: best = r + .02 * (prev != 0)
        for j in (1, 2):
            r = 1 - self.acc[j]; f = net[j].rtt(t) + net[j].quantile_r(t, self.W, .95)
            if r > self.rho or f > budget: continue
            v = r + self.wt * f / budget + self.wb + .02 * (prev != j)
            if v < best: best, tier = v, j
        self.prev[dev] = tier; return tier


class Adaptive(Policy):
    """B6: maximise P(T_j <= budget | recent observations) * gain_j(c) - lambda * bytes_j; local if no tier is positive.
    cost = lambda * payload bytes, in units of accuracy. The four flags give the ablations of protocol Section 9."""
    def setup(self, tau, cost, mean_latency=False, raw_confidence=False, no_deadline=False, tiers=(1, 2)):
        self.tau, self.cost, self.mean, self.nodl, self.tiers = tau, cost, mean_latency, no_deadline, tuple(tiers)
        if raw_confidence: self.T = 1.0
        self.g = self.cal["gain"]; self.n = len(self.g[1]) - 1
    def gain(self, j, c):
        x = c * self.n; i = min(int(x), self.n - 1); g = self.g[j]; return g[i] + (x - i) * (g[i + 1] - g[i])
    def decide(self, z, budget, t, net, dev):
        c = confidence(z, self.T); best, tier = 0.0, 0
        for j in self.tiers:
            g = self.gain(j, c)
            if g - self.cost <= best: continue               # cannot win even if certainly on time
            if self.nodl: p = 1.0
            elif self.mean: p = float(net[j].rtt(t) + net[j].mean_r(t, self.tau) <= budget)
            else: p = net[j].p_on_time(t, budget, self.tau)
            if p * g - self.cost > best: best, tier = p * g - self.cost, j
        return tier


POLICIES = {"B2": EdgeOnly, "B3": CloudOnly, "B4": ConfidenceThreshold, "B5a": DeadlineBandwidth, "B5b": ConfidenceDeadlineBandwidth,
            "B5c": EntropyNetwork, "B5d": RiskForecast, "B6": Adaptive}
ABLATIONS = {"mean_latency": dict(mean_latency=True), "raw_confidence": dict(raw_confidence=True), "no_byte_cost": dict(cost=0.0),
             "two_tiers": dict(tiers=[1]), "no_deadline": dict(no_deadline=True)}


def grid(name):
    """The 30 configurations each tunable policy gets (protocol Section 6, rule 3)."""
    P = lambda **k: [dict(zip(k, v)) for v in __import__("itertools").product(*k.values())]
    return {"B4": P(theta=[.3, .4, .5, .6, .65, .7, .75, .8, .85, .9, .925, .95, .97, .985, .995], tier=[1, 2]),
            "B5a": P(window=[1, 2, 5], safety=[.6, .75, .9, 1, 1.1, 1.25, 1.5, 1.75, 2, 3]),
            "B5b": P(capacity=[.25, .5, 1, 2, 4, 1e9], margin=[0, .025, .05, .1, .2]),
            "B5c": P(theta=[.02, .05, .1, .2, .3, .45], slope=[0, .25, .5, 1, 2]),
            "B5d": P(rho=[.2, .35, 1], w_time=[0, .1], w_bytes=[0, .025, .05, .1, .2]),
            "B6": P(tau=[1, 3, 10], cost=[0, .0025, .005, .01, .02, .03, .05, .075, .1, .15])}[name]


class AdaptiveEdgeOnly(Adaptive):
    """B6 with the tiers of the Chen adaptation: local and edge. Parameters of B6, not tuned again."""
    def setup(self, tau, cost): super().setup(tau, cost, tiers=(1,))


class AdaptiveCloudOnly(Adaptive):
    """B6 limited to local and cloud, the tier that UGSI chose on WISDM. Tuned on its own (Follow-up Experiments, batch f)."""
    def setup(self, tau, cost): super().setup(tau, cost, tiers=(2,))


from confroute import ConfRouteAdapted
from extra_policies import ChenMDPAdapted, UGSIInspired, UGSIPublished
POLICIES.update(CRA=ConfRouteAdapted, UGSI=UGSIInspired, UGSIP=UGSIPublished, CHEN=ChenMDPAdapted, B6E=AdaptiveEdgeOnly, B6C=AdaptiveCloudOnly)
