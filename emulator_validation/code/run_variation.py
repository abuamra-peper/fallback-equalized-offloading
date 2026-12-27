"""How much the random conditions differ between 120 s runs (after 10 s warm-up), from 1,000 generated schedules. No network involved."""
from conditions import schedule
import numpy as np
for name, par, val, lab in (("N2", "rate", lambda x: x == 5e5, "share of time at 0.5 Mbit/s"), ("N4", "bg", lambda x: x / 8e6, "offered background load"), ("N6", "up", lambda x: x == 0, "share of time down")):
    v = []
    for seed in range(1000):
        ev = [(t, x) for t, k, p, x in schedule(name, 130, seed) if k == 0 and p == par and t < 130] + [(130, 0)]
        v.append(sum(max(0, b[0] - max(a[0], 10)) * val(a[1]) for a, b in zip(ev, ev[1:])) / 120)
    print(f"{name} {lab}: mean {np.mean(v):.3f}, sd {np.std(v):.3f}, 5th-95th percentile {np.quantile(v,.05):.3f} to {np.quantile(v,.95):.3f}")
