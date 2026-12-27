"""Choose the configuration with the best mean OTA per dataset and policy (protocol Section 6, rule 3). The mean gives each of the
eight conditions equal weight. Exact ties go to fewer bytes. Usage: select_tuned.py DATA_DIR RUN_DIR OUT.json"""
import collections, glob, json, sys
import numpy as np
import metrics, workload

best = collections.defaultdict(dict); table = []
for f in sorted(glob.glob(sys.argv[2] + "/*_MIX_*.device.npz")):
    c, d, r = metrics.load(f[:-11], sys.argv[1]); assert c["split"] == "dev"; o = metrics.outcomes(r)["ota"]; t = r["t"] - c["t0"]
    ota = float(np.mean([o[(t >= a) & (t < b)].mean() for a, b, _ in workload.segments(c["seed"], c)])); sent = float((r["tier"] > 0).mean())
    table.append(dict(dataset=c["dataset"], policy=c["policy"], params=c["params"], ota=ota, sent=sent)); k = best[c["dataset"]].get(c["policy"])
    if k is None or (ota, -sent) > k[0]: best[c["dataset"]][c["policy"]] = ((ota, -sent), c["params"])
for (ds, p) in sorted({(t["dataset"], t["policy"]) for t in table}): print(ds, p, "configurations", sum(t["dataset"] == ds and t["policy"] == p for t in table), "best", best[ds][p])
json.dump({d: {p: v[1] for p, v in b.items()} for d, b in best.items()}, open(sys.argv[3], "w"), indent=1); json.dump(table, open(sys.argv[3].replace(".json", "_all.json"), "w"), indent=1)
