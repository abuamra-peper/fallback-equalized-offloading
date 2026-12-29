// The shared network estimate (estimator.py) and policy B6 (policies.py), rewritten line by line in JavaScript for the phone.
// checks/ replays random event traces through both versions and compares every decision. Times are in seconds.
export class Tier {
  constructor(payload, nominalRate, nominalRtt, nominalService, timeout) {
    this.timeout = timeout; this.r0 = payload * 8 / nominalRate + nominalService;
    this.lastRtt = nominalRtt; this.hb = new Map(); this.pending = new Map(); this.obs = [];          // obs: [time of reply, r]
  }
  heartbeatSent(i, t) { this.hb.set(i, t); }
  heartbeatReply(i, t) { if (this.hb.has(i)) { this.lastRtt = t - this.hb.get(i); this.hb.delete(i); } }
  sent(i, t) { this.pending.set(i, [t, this.rtt(t)]); }
  reply(i, t) { const p = this.pending.get(i); if (p) { this.pending.delete(i); this.obs.push([t, t - p[0] - p[1]]); if (this.obs.length > 512) this.obs.shift(); } }
  rtt(t) { return this.hb.size ? Math.max(this.lastRtt, t - this.hb.values().next().value) : this.lastRtt; }
  waiting(t) {
    for (const [i, [ts]] of this.pending) { if (t - ts > this.timeout) this.pending.delete(i); else break; }
    return [...this.pending.values()].map(([ts, rtt]) => t - ts - rtt);
  }
  pOnTime(t, budget, tau) {
    const lim = budget - this.rtt(t); let w = 1, hit = this.r0 <= lim ? 1 : 0;
    for (let n = this.obs.length - 1; n >= 0; n--) { const [to, r] = this.obs[n], a = t - to; if (a > 5 * tau) break; const k = Math.exp(-a / tau); w += k; if (r <= lim) hit += k; }
    for (const a of this.waiting(t)) if (a > lim) w += 1;
    return hit / w;
  }
}
export function confidence(z, T) { const m = Math.max(...z); let s = 0; for (const v of z) s += Math.exp((v - m) / T); return 1 / s; }
// cal: calibration file of the testbed; params: tuned {tau, cost}. Only the edge is available, so the loop over tiers has one step.
export function decideB6(cal, params, z, budget, t, edge) {
  const c = confidence(z, cal.temperature), g = cal.gain[1], n = g.length - 1, x = c * n, i = Math.min(Math.floor(x), n - 1), gain = g[i] + (x - i) * (g[i + 1] - g[i]);
  if (gain - params.cost <= 0) return 0;
  return edge.pOnTime(t, budget, params.tau) * gain - params.cost > 0 ? 1 : 0;
}
