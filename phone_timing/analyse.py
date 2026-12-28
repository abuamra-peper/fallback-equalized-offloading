"""Summaries of the phone timing, as planned in protocol Section 14: median, P95 and maximum, per session and pooled.
Usage: analyse.py SESSIONS_JSONL OUT_JSON"""
import json, sys
import numpy as np

docs = sorted((json.loads(l)["data"] for l in open(sys.argv[1]) if l.strip()), key=lambda d: d["session"])
use = [d for d in docs if not d["hidden"]]                         # planned rule: a session with a hidden page is left out
stat = lambda a: dict(n=len(a), median=round(float(np.median(a)), 2), p95=round(float(np.percentile(a, 95)), 2), max=round(float(np.max(a)), 2))
out = dict(sessions=[{k: d[k] for k in ("session", "started", "ended", "hidden", "battery_before", "battery_after")} | dict(paced_late_ms=stat(d["paced_late"])) for d in docs], models={})
for m in use[0]["busy"]:
    r = out["models"][m] = {}
    for part in ("paced", "busy"):
        if m in use[0][part]:
            r[part] = stat(sum((d[part][m] for d in use), [])); r[part]["session_medians"] = [stat(d[part][m])["median"] for d in use]
            if m.startswith("speech"): r[part]["feature_median"] = stat(sum((d[part + "_feature"][m] for d in use), []))["median"]
    r["busy"]["block_means"] = [d["blocks"][m] for d in use]
json.dump(out, open(sys.argv[2], "w"), indent=1)
for s in out["sessions"]: print(s)
for m, r in out["models"].items(): print(m, r)
