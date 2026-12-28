"""Policies ADAPTED from two papers read in full on December 27, 2026. EXPLORATORY, added after the confirmatory results were known.
Neither is a reproduction; the changes are listed in each class. Both decide after the local answer and use the shared estimator."""
import bisect, collections, json, pathlib
import numpy as np
from policies import Policy, confidence, norm_entropy

DEADLINES = (.15, .25, 1.0)
def deadline_of(budget): return DEADLINES[min(bisect.bisect_left(DEADLINES, budget), len(DEADLINES) - 1)]


class Listener(Policy):
    """Hears of every completed request through the shared estimator, so that the testbed code stays as it is. No reply within the timeout
    counts as a completion after exactly the timeout."""
    TIMEOUT = 5.0
    def listen(self, net):
        if getattr(self, "open", None) is not None: return
        self.open = collections.OrderedDict(); self.info = None
        for n in net.values():
            def sent(i, t, f=n.sent): f(i, t); self.open[i] = (t, self.info)
            def reply(i, t, s, f=n.reply):
                f(i, t, s)
                if i in self.open: a, x = self.open.pop(i); self.completed(a, t, x)
            n.sent, n.reply = sent, reply
    def expire(self, t):
        while self.open and t - next(iter(self.open.values()))[0] > self.TIMEOUT: _, (a, x) = self.open.popitem(last=False); self.completed(a, a + self.TIMEOUT, x)


class UGSIInspired(Listener):
    """Inspired by UGSI (Asghari and Hosseinalizadeh, IEEE IoT-J 13(21), 2026).
    Kept: send if entropy > tau and bandwidth >= B_min (Eq. 4); violation signal, dual variable and bounded step (Eq. 12 to 14); eta = 0.01,
    delta = 0.05, xi = 0.1 (Table I); temperature scaling.
    Changed: whole inputs instead of a split model; entropy divided by its maximum; the target latency is the deadline of the request; one
    remote tier, chosen in tuning; tuned tau0, B_min and tier. Eq. 14 as printed lowers tau after late replies, which sends MORE, and never
    raises it again. The text says that congestion favours local processing and that the threshold relaxes afterwards. This class follows the
    text: tau moves with step eta towards tau0 + lambda, by at most xi per completed request. UGSIPublished below follows Eq. 14 literally."""
    ETA, DELTA, XI = .01, .05, .1; SPAN = 5.0
    def setup(self, tau0, b_min, tier): self.tau0 = self.tau = tau0; self.b_min, self.tier, self.lam = b_min * 1e6, tier, 0.0
    def adapt(self, seconds, target):
        self.lam = max(0.0, self.lam + self.ETA * ((seconds - target) / target - self.DELTA)); self.tau = max(0.0, self.tau + min(max(self.step(), -self.XI), self.XI))
    def step(self): return self.ETA * (self.tau0 + self.lam - self.tau)
    def completed(self, start, end, x): self.adapt(end - start + x[1], x[0])
    def decide(self, z, budget, t, net, dev):
        self.listen(net); self.expire(t); target = deadline_of(budget); passed = target - budget
        if norm_entropy(z, self.T) > self.tau and net[self.tier].bandwidth(t, self.SPAN) >= self.b_min: self.info = (target, passed); return self.tier
        self.adapt(passed, target); return 0


class UGSIPublished(UGSIInspired):
    """The same policy with the threshold update exactly as printed: tau <- clip(tau - eta * lambda, tau - xi, tau + xi), not below 0 (Eq. 11, 14)."""
    def step(self): return -self.ETA * self.lam


def poisson(mean, n):
    """P(X = k) for k < n. mean: array of any shape; the result has one more axis."""
    k = np.arange(1, n); return np.exp(-mean)[..., None] * np.concatenate([np.ones(mean.shape + (1,)), np.cumprod(mean[..., None] / k, -1)], -1)


def completion(lam, To, D, N):
    """Eq. 15: P(done by D) with n = 0..N requests ahead. lam, To: arrays of shape (G,)."""
    out = np.zeros((len(lam), N + 1)); left = np.maximum(D - To, 0); x, y = poisson(lam * To, N + 1), poisson(lam * left, N + 2); Y = 1 - np.cumsum(y, -1)            # Y[k] = P(Y >= k + 1)
    for n in range(N + 1): out[:, n] = (1 - x[:, :n].sum(-1)) * Y[:, 0] + sum(x[:, j] * Y[:, n - j] for j in range(n))
    return np.where((D > To)[:, None], out, 0)


def transitions(lam, To, dt, N):
    """Eq. 12 to 14: queue length after one interval, without and with a new request. Shapes (G, N + 1, N + 1)."""
    G = len(lam); P0, P1 = np.zeros((G, N + 1, N + 1)), np.zeros((G, N + 1, N + 1)); a = poisson(lam * dt, N + 2); y, z = poisson(lam * To, N + 1), poisson(lam * (dt - To), N + 2); Z = 1 - np.cumsum(z, -1)
    for n in range(N + 1):
        for m in range(1, n + 1): P0[:, n, m] = a[:, n - m]
        P0[:, n, 0] = 1 - P0[:, n, 1:].sum(-1); empty = 1 - y[:, :n].sum(-1)
        if n == N: continue                                  # sending is not allowed in this state
        for m in range(2, n + 2): P1[:, n, m] = a[:, n + 1 - m]
        P1[:, n, 1] = empty * z[:, 0] + sum(y[:, j] * z[:, n - j] for j in range(n)); P1[:, n, 0] = empty * Z[:, 0] + sum(y[:, j] * Z[:, n - j] for j in range(n))
    return P0, P1


class ChenMDPAdapted(Listener):
    """Adapted from Chen et al., IEEE Trans. Cloud Computing 2026, DOI 10.1109/TCC.2026.3745559.
    Kept: state = (unfinished requests, binned local accuracy), exponential service in order of arrival, transition and completion
    probabilities (Eq. 12 to 15), expected gain as reward, relative value iteration solved before the run, table lookup, service rate
    from the last completed requests, no sending at N_max, the local answer after a late reply.
    Changed: the 25 devices are one stream with the nominal gap of 40 ms between requests; the deadline (three equally likely values, less
    the time already used) is part of the state; T_o is the measured round-trip time, and 'service' is everything else, mostly the shared
    link; accuracy levels are drawn independently, because our inputs are not consecutive video frames. Edge only: the paper has one server.
    Tables hold development data only. No future information is used."""
    RATES = np.geomspace(.5, 4000, 60); TOS = np.arange(.002, .039, .004); GAP = .04
    TABLES = pathlib.Path(__file__).with_name("chen_tables.json"); CACHE = TABLES.with_name("chen_solved")
    def setup(self, bins, window, n_max):
        self.N = n_max; self.M = bins; self.done = collections.deque(maxlen=window); self.last = -1e9; f = self.CACHE / f"{self.T:.10g}_{bins}_{n_max}.npz"
        if not f.exists(): f.parent.mkdir(exist_ok=True); np.savez_compressed(f, **self.solve(bins, n_max))        # solve before the runs: chen_solve.py
        v = np.load(f); self.gap, self.send = float(v["gap"]), v["send"]

    def solve(self, bins, n_max):
        x = json.load(open(self.TABLES))[f"{self.T:.10g}"]; phi, p = (np.array(x[str(bins)][k]) for k in ("phi", "p"))
        lam, To = (v.ravel() for v in np.meshgrid(self.RATES, self.TOS, indexing="ij")); P0, P1 = transitions(lam, To, self.GAP, n_max); gain = self.acc[1] - phi
        R = np.stack([completion(lam, To, D - x["device_time"], n_max) for D in DEADLINES], -1)[:, :, None, :] * gain[None, None, :, None]       # grid, n, bin, deadline
        H = np.zeros((len(lam), n_max + 1))
        for _ in range(2000):                                # value of a queue length, averaged over the next accuracy level and deadline
            q0, q1 = np.einsum("gnm,gm->gn", P0, H)[..., None, None], R + np.einsum("gnm,gm->gn", P1, H)[..., None, None]; q1[:, n_max] = -np.inf
            new = (np.maximum(q0, q1).mean(-1) * p).sum(-1); new -= new[:, :1]; gap = abs(new - H).max(); H = new
            if gap < 1e-6: break
        return dict(gap=gap, send=(q1 > q0).reshape(len(self.RATES), len(self.TOS), n_max + 1, bins, 3))
    def completed(self, start, end, x):
        self.done.append(max(end - max(start + x, self.last), 1e-5)); self.last = max(end, self.last)
    def decide(self, z, budget, t, net, dev):
        self.listen(net); self.expire(t); n = len(self.open); To = net[1].rtt(t)
        if n >= self.N or To >= budget: return 0
        rate = len(self.done) / sum(self.done) if self.done else 1 / net[1].r0
        i = min(max(round(np.log(rate / self.RATES[0]) / np.log(self.RATES[1] / self.RATES[0])), 0), len(self.RATES) - 1); j = min(max(round((To - self.TOS[0]) / .004), 0), len(self.TOS) - 1)
        self.info = To; return int(self.send[i, j, n, min(int(confidence(z, self.T) * self.M), self.M - 1), DEADLINES.index(deadline_of(budget))])


P = lambda **k: [dict(zip(k, v)) for v in __import__("itertools").product(*k.values())]
_U = P(tau0=[.02, .05, .1, .2, .4], b_min=[.25, 1, 5], tier=[1, 2])
GRID = {"UGSI": _U, "UGSIP": _U, "CHEN": P(bins=[5, 10], window=[5, 10, 20, 50, 100], n_max=[5, 10, 20])}
# Wider ranges for the policies whose chosen value was at an edge that is not a natural limit
WIDER = {"wisdm": {"B5a": P(window=[.25, .5], safety=[.75, .9, 1, 1.1])},
         "speech": {"B5a": P(window=[10, 20], safety=[1, 1.1, 1.25, 1.5]), "B5b": P(capacity=[.0625, .125], margin=[0, .025, .05, .1]), "B5d": P(rho=[.05, .1, .15], w_time=[0, .1], w_bytes=[0, .025])},
         "ucihar": {"B5b": P(capacity=[.25, .5, 1], margin=[.3, .5]), "B5d": P(rho=[1], w_time=[0, .1], w_bytes=[.3, .5]), "B6": P(tau=[.25, .5], cost=[0, .0025])}}
