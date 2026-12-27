"""Requests of one run. Identical for every policy: depends only on dataset, condition, run seed and the constants in base.json."""
import numpy as np


def arrivals(cond, rate, seconds, rng, burst):
    if cond != "N7":
        t = np.cumsum(rng.exponential(1 / rate, int(rate * seconds * 1.5) + 100)); return t[t < seconds]
    # N7: on/off modulated Poisson. Bursts at 5 x the mean rate; the quiet rate keeps the overall mean unchanged.
    on, off = burst["on_s"], burst["off_s"]; high = burst["factor"] * rate; low = (rate * (on + off) - high * on) / off
    assert low >= 0; out, t, state = [], 0.0, rng.random() < on / (on + off)
    while t < seconds:
        d = rng.exponential(on if state else off); n = rng.poisson((high if state else low) * d); out.append(t + np.sort(rng.random(n)) * d); t += d; state = not state
    t = np.concatenate(out); return t[t < seconds]


def segments(seed, cfg):
    """Tuning runs: (start, end, condition) of the eight equal parts of the measured window."""
    d = cfg["measure_s"] / 8; o = np.random.default_rng([seed, 5]).permutation(8)
    return [(cfg["warmup_s"] + i * d, cfg["warmup_s"] + (i + 1) * d, f"N{k + 1}") for i, k in enumerate(o)]


def build(cond, seed, n_items, cfg):
    rng = np.random.default_rng([seed, 9 if cond == "MIX" else int(cond[1]), 77]); secs = cfg["warmup_s"] - cfg["prime_s"] + cfg["measure_s"]
    t = cfg["prime_s"] + arrivals(cond, cfg["rate_rps"], secs, rng, cfg["burst"])
    if cond == "MIX":
        a, b, _ = next(x for x in segments(seed, cfg) if x[2] == "N7"); u = a + arrivals("N7", cfg["rate_rps"], b - a, rng, cfg["burst"]); t = np.sort(np.concatenate([t[(t < a) | (t >= b)], u]))
    n = len(t)
    items = np.concatenate([rng.permutation(n_items) for _ in range(n // n_items + 1)])[:n]
    return dict(t=t, item=items, deadline=rng.choice(cfg["deadlines_s"], n), device=rng.integers(0, cfg["devices"], n))
