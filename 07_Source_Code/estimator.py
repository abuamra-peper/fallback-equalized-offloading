"""Shared view of the network and servers. Every policy reads the same object; none has private measurements.

For a request sent to tier j, the remote time is split as   T = rtt + r
  rtt  round-trip time of small heartbeats (every 0.5 s per tier), or the age of the oldest unanswered heartbeat if that is larger
  r    everything else: transmission, queueing, TCP recovery, server queue and service
r is observed for every reply. A request still waiting after more than its expected time is used as a lower bound, so that
an outage or overload is noticed before replies arrive. With no recent observation, the nominal value r0 is used."""
import collections


class Tier:
    def __init__(self, payload, nominal_rate, nominal_rtt, nominal_service, timeout):
        self.payload, self.service0, self.timeout = payload, nominal_service, timeout
        self.r0 = payload * 8 / nominal_rate + nominal_service
        self.last_rtt, self.hb, self.pending = nominal_rtt, collections.OrderedDict(), collections.OrderedDict()
        self.obs = collections.deque(maxlen=512)             # (time of reply, r, server time)

    # events
    def heartbeat_sent(self, i, t): self.hb[i] = t
    def heartbeat_reply(self, i, t):
        if i in self.hb: self.last_rtt = t - self.hb.pop(i)
    def sent(self, i, t): self.pending[i] = (t, self.rtt(t))
    def reply(self, i, t, server_time):
        if i in self.pending: ts, rtt = self.pending.pop(i); self.obs.append((t, t - ts - rtt, server_time))

    # estimates
    def rtt(self, t): return max(self.last_rtt, t - next(iter(self.hb.values()))) if self.hb else self.last_rtt

    def waiting(self, t):
        """r so far of each unanswered request (a lower bound on its final r)."""
        while self.pending and t - next(iter(self.pending.values()))[0] > self.timeout: self.pending.popitem(last=False)
        return [t - ts - rtt for ts, rtt in self.pending.values()]

    def recent(self, t, window):
        out = []
        for o in reversed(self.obs):
            if t - o[0] > window: break
            out.append(o)
        return out

    def mean_r(self, t, window):
        """Mean of r over the window. Because the payload is constant, this is the harmonic-mean bandwidth estimate in time units."""
        v = [o[1] for o in self.recent(t, window)]; m = sum(v) / len(v) if v else self.r0
        late = [a for a in self.waiting(t) if a > m]
        return (sum(v) + sum(late)) / (len(v) + len(late)) if v or late else self.r0

    def quantile_r(self, t, window, q):
        v = [o[1] for o in self.recent(t, window)]; m = max(v) if v else self.r0
        v = sorted(v + [a for a in self.waiting(t) if a > m]) or [self.r0]
        return v[min(int(q * len(v)), len(v) - 1)]

    def server_time(self, t, window):
        v = [o[2] for o in self.recent(t, window)]; return max(v) if v else self.service0

    def bandwidth(self, t, window): return self.payload * 8 / max(self.mean_r(t, window) - self.server_time(t, window), 5e-4)

    def p_on_time(self, t, budget, tau, prior_weight=1.0):
        """Share of recent r values for which rtt + r fits the budget, weighted by exp(-age / tau). The nominal r0 counts as one old observation."""
        import math
        lim = budget - self.rtt(t); w = prior_weight; hit = prior_weight if self.r0 <= lim else 0.0
        for o in reversed(self.obs):
            a = t - o[0]
            if a > 5 * tau: break
            k = math.exp(-a / tau); w += k
            if o[1] <= lim: hit += k
        for a in self.waiting(t):
            if a > lim: w += 1.0                             # already too late for this budget: a miss, observed now
        return hit / w
