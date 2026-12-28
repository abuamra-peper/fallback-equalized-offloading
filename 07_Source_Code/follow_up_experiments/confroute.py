"""CR-A, a policy ADAPTED from ConfRoute (Chen, SLOTrace, SSRN 7749298, Section 5). EXPLORATORY, added after the confirmatory results were known.

Kept: conformal violation probability with normalised scores (Eq. 5, 6), one violation virtual queue per latency class (Eq. 7), the
drift-plus-penalty rule (Eq. 8), pooled windows when a class has few scores, exploration, and the paper's values of gamma, W, z0, sigma, n_min.
Changed:
  penalty      expected error of the answer instead of energy. With energy the rule always keeps the local answer here: that answer is
               computed anyway, is never late and has no queue, so all three terms are smallest for it (see literal=True).
  class        the deadline of the request; a violation is a reply that comes after it, or no reply within the timeout
  predictor    the shared estimator (estimator.py), as for every other policy; no link-rate or edge-backlog reports
  queue term   Q = mean remote time above its unloaded value, s = the unloaded value; there is no queue on the device
  when         after the local answer, because the penalty needs its confidence
Tuned: V and epsilon, 30 configurations. The gain curves are those of B6, so CR-A differs from B6 in how lateness is estimated and priced
and in having no price per byte."""
import bisect, collections, math, random
from policies import Policy, confidence

DEADLINES = (.15, .25, 1.0); SPAN = 5.0


class Window:
    """The last W scores, kept sorted."""
    def __init__(self, W): self.W, self.order, self.sorted = W, collections.deque(), []
    def add(self, r):
        self.order.append(r); bisect.insort(self.sorted, r)
        if len(self.order) > self.W: del self.sorted[bisect.bisect_left(self.sorted, self.order.popleft())]
    def risk(self, tau): n = len(self.sorted); return (1 + n - bisect.bisect_right(self.sorted, tau)) / (n + 1)       # Eq. 6


class ConfRouteAdapted(Policy):
    def setup(self, V, eps, gamma=30.0, W=1000, z0=2.0, slack=.8, n_min=100, explore=.005, explore_warm=.05, warm_s=6.0, timeout=5.0, literal=False):
        self.V, self.eps, self.gamma, self.z0, self.slack, self.n_min = V, eps, gamma, z0, slack, n_min; self.explore, self.explore_warm, self.warm_s, self.timeout, self.literal = explore, explore_warm, warm_s, timeout, literal
        self.Z = [z0] * len(DEADLINES); self.win = {(k, c): Window(W) for k in range(3) for c in (*range(len(DEADLINES)), None)}
        self.g = self.cal["gain"]; self.n = len(self.g[1]) - 1; self.rng = random.Random(0); self.t0 = None; self.open = collections.OrderedDict(); self.next = None

    # completions: the policy listens to the shared estimator, so that the testbed code stays as it is
    def attach(self, net):
        for j in (1, 2):
            def sent(i, t, f=net[j].sent): f(i, t); self.open[i] = (t, *self.next)
            def reply(i, t, s, f=net[j].reply): f(i, t, s); i in self.open and self.complete(i, t - self.open[i][0])
            net[j].sent, net[j].reply = sent, reply
    def complete(self, i, L):
        _, k, c, budget, mean, scale = self.open.pop(i); self.update(k, c, (L - mean) / scale, L > budget)
    def update(self, k, c, score, late):
        self.win[k, c].add(score); self.win[k, None].add(score); self.Z[c] = max(self.Z[c] + late - self.slack * self.eps, self.z0)       # Eq. 7

    def gain(self, j, c):
        x = c * self.n; i = min(int(x), self.n - 1); g = self.g[j]; return g[i] + (x - i) * (g[i + 1] - g[i])

    def predict(self, n, t):
        """Point prediction, scale of its error (Eq. 5, in seconds) and backlog, all from the shared estimator."""
        r = n.mean_r(t, SPAN); s = [o[2] for o in n.recent(t, SPAN)] or [n.service0]; m = sum(s) / len(s)
        return n.rtt(t) + r, math.sqrt(sum((v - m) ** 2 for v in s) / len(s) + max(r - m, 0) ** 2 + 25e-6), max(r - n.r0, 0)

    def decide(self, z, budget, t, net, dev):
        if self.t0 is None: self.t0 = t; self.attach(net)
        while self.open and t - next(iter(self.open.values()))[0] > self.timeout: self.complete(next(iter(self.open)), self.timeout)
        c = min(bisect.bisect_left(DEADLINES, budget), len(DEADLINES) - 1); conf = confidence(z, self.T); unit = 1 - self.acc[0]
        pred = [(0.0, 1.0, 0.0)] + [self.predict(net[j], t) for j in (1, 2)]; score = []
        for k, (mean, scale, backlog) in enumerate(pred):
            w = self.win[k, c] if len(self.win[k, c].order) >= self.n_min else self.win[k, None]
            cost = (k > 0) if self.literal else (1 - conf - (self.gain(k, conf) if k else 0)) / unit
            score.append(self.V * cost + self.Z[c] * w.risk((budget - mean) / scale) + (self.gamma / DEADLINES[0] ** 2 * backlog * net[k].r0 if k else 0))       # Eq. 8
        k = score.index(min(score))
        if self.rng.random() < (self.explore_warm if t - self.t0 < self.warm_s else self.explore): k = self.rng.choice([j for j in range(3) if pred[j][0] <= budget] or [0])
        if k: self.next = (k, c, budget, pred[k][0], pred[k][1])
        else: self.update(0, c, 0.0, False)
        return k


GRID = [dict(V=v, eps=e) for v in (.03, .1, .3, 1, 3, 10) for e in (.01, .05, .1, .2, .5)]
