"""The function `shifted` of run.py, copied so that the simulator does not import the emulator launcher."""
from conditions import schedule
import workload


def shifted(cond, cfg, seed):
    """The validated schedule of conditions.py, starting after the priming seconds. Before that the network is N1."""
    p = cfg["prime_s"]; secs = cfg["warmup_s"] + cfg["measure_s"] + cfg["drain_s"] - p
    if cond == "MIX":                                        # tuning only: the eight conditions one after another, in an order set by the seed
        out, reset = schedule("N1", secs, seed), [(k, n, v) for t, k, n, v in schedule("N1", 1, seed) if n != "seed"]
        reset += [(k, n, v) for k in range(4) for n, v in (("jitter", 0), ("loss", 0), ("ge_enter", 0), ("ge_leave", 0), ("bg", 0), ("up", 1))]
        for a, b, name in workload.segments(seed, cfg):
            out += [(a, *x) for x in reset] + [(a + t, k, n, v) for t, k, n, v in schedule(name, b - a, seed) if n != "seed" and a + t < b]
        a = cfg["warmup_s"] + cfg["measure_s"]; return out + [(a, *x) for x in reset]
    base = schedule("N1", secs, seed); return base + [(t + p, k, n, v) for t, k, n, v in schedule(cond, secs, seed) if n != "seed"]


