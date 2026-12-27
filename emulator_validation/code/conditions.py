"""Planned conditions N1 to N8 as emulator schedules. Protocol v0.5 Section 8 is not confirmed;
values marked ASSUMED are not defined there."""
import numpy as np
from harness import link

QUEUE = 256000                          # ASSUMED: bytes per link direction, drop when full


def schedule(name, seconds, seed):
    rng = np.random.default_rng([seed, int(name[1])])
    s = [x for k in range(4) for x in link(k, seed=seed * 100 + k, rate=20e6 if k < 2 else 100e6, delay=5 if k < 2 else 20, queue=QUEUE)]
    if name == "N2":                    # both directions share one state; next state uniform among the other two (ASSUMED)
        t, r = 0.0, 20e6
        while t < seconds:
            for k in (0, 1): s += link(k, t, rate=r)
            t += rng.exponential(5); r = rng.choice([x for x in (0.5e6, 2e6, 20e6) if x != r])
    elif name == "N3":                  # protocol v0.8: delay redrawn every 200 ms, normal, sd 20 ms, order kept, directions independent (ASSUMED)
        for k in (2, 3):
            for i, d in enumerate(rng.normal(100, 20, int(seconds / .2) + 1)): s += link(k, i * .2, delay=max(d, 0))
    elif name == "N3p":                 # first version, tested December 22 and dropped: per-packet normal jitter, sd 20 ms, packet order kept (ASSUMED)
        for k in (2, 3): s += link(k, delay=100, jitter=20)
    elif name == "N4":                  # on/off traffic: 16 Mbit/s for 0.2 s, silent for 0.3 s on average (ASSUMED)
        for k in (0, 1):
            s += link(k, rate=8e6); t = rng.exponential(.3)
            while t < seconds:
                s += link(k, t, bg=16e6); t += rng.exponential(.2); s += link(k, t, bg=0); t += rng.exponential(.3)
    elif name == "N5":                  # two-state loss, mean burst 3 packets (ASSUMED)
        for k in (0, 1): s += link(k, ge_leave=1 / 3, ge_enter=.05 / .95 / 3)
    elif name == "N6":                  # up 13 s and down 2 s on average, so one outage per 15 s; packets in an outage are lost (ASSUMED)
        t = rng.exponential(13)
        while t < seconds:
            for k in (0, 1): s += link(k, t, up=0)
            t += rng.exponential(2)
            for k in (0, 1): s += link(k, t, up=1)
            t += rng.exponential(13)
    elif name == "N8":
        for k in (0, 1): s += link(k, rate=1e6)
    return s
