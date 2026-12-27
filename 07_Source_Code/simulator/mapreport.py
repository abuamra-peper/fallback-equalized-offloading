"""Tables and draft figure of the simulated map.  mapreport.py MAP.jsonl SENSITIVITY.jsonl VALIDATION.json OUT_DIR"""
import collections, csv, json, pathlib, sys
M, Z = ([json.loads(l) for l in open(p)] for p in sys.argv[1:3]); D = pathlib.Path(sys.argv[4]); D.mkdir(exist_ok=True, parents=True); DLS = ("150", "250", "1000")
CMP = {"offload_vs_local": "Better of B2, B3 minus B1", "B6_vs_local": "B6 minus B1", "B6_vs_best_static": "B6 minus best of B1, B2, B3", "B6_vs_best_offload": "B6 minus better of B2, B3", "B5b_vs_best_static": "B5b minus best of B1, B2, B3", "B6_vs_B5b": "B6 minus B5b", "B6_vs_B5b_nofb": "B6 minus B5b, no fallback for either"}; LAB = ("win", "tie", "loss", "unresolved")
MAIN = dict(wisdm=.05, speech=.04); kind = lambda r: "main model" if r["local"] == "local" else f"{r['local'].replace('local-', '')} model, " + ("main device time" if r["device_time_s"] == MAIN[r["dataset"]] else "own device time")
table = lambda h, rows: "| " + " | ".join(h) + " |\n" + "|---" * len(h) + "|\n" + "".join("| " + " | ".join(map(str, r)) + " |\n" for r in rows) + "\n"
def dump(name, R):
    with open(D / name, "w", newline="") as f:
        w = None
        for r in R:
            for n, x in r["results"].items():
                o = {k: r[k] for k in ("dataset", "local", "device_time_s", "condition", "rate", "delay", "loss", "load") if k in r}; o["deadline"] = n; o.update({f"ota_{p}": v for p, v in x["ota"].items()}); o.update({f"nofb_{p}": v for p, v in x["nofb"].items()}); o.update(best_static=x["best_static"], best_offload=x["best_offload"])
                for c in CMP: o.update({c: x[c]["d"], c + "_low": x[c]["ci"][0], c + "_high": x[c]["ci"][1], c + "_label": x[c]["label"]})
                if n == "all": o.update({f"bytes_{p}": v for p, v in r["bytes"].items()}); o.update({f"sent_{p}": v for p, v in r["sent"].items()}); o.update({f"late_{p}": v for p, v in r["late"].items()})
                if w is None: keys = list(o) if n == "all" else None; w = csv.DictWriter(f, keys); w.writeheader()
                w.writerow(o)
M.sort(key=lambda r: (r["dataset"], r["local"], r["device_time_s"], r["load"], r["loss"], r["delay"], r["rate"])); Z.sort(key=lambda r: (r["dataset"], r["local"], r["device_time_s"], r["condition"])); dump("map_simulated.csv", M); dump("sensitivity_simulated.csv", Z)
rows = []; G = collections.defaultdict(list)
for r in M: G[r["dataset"], kind(r), r["device_time_s"]].append(r)
for (ds, k, t), R in sorted(G.items(), reverse=True):
    for c in CMP: n = collections.Counter(r["results"][d][c]["label"] for r in R for d in DLS); v = [r["results"][d][c]["d"] for r in R for d in DLS]; rows.append([ds, k, f"{t * 1e3:.0f}", CMP[c], *(n[l] for l in LAB), f"{min(v):+.1f} to {max(v):+.1f}"])
s = "# Simulated map: label counts\n\nEach row counts 486 simulated cells (162 network points x 3 deadlines). Labels follow the 1-point rule of protocol Section 4 (ten runs per cell). Exploratory.\n\n" + table(["Dataset", "Local model", "Device time (ms)", "Comparison", *LAB, "Range (points)"], rows)
s += "## Main local model: B6 minus the best of B1, B2 and B3, points\n\nLoad 25 requests/s. W win, T tie, L loss, ? unresolved.\n\n"
for ds in ("wisdm", "speech"):
    for l in (0, .02, .05): s += f"**{ds}, loss {l:.0%}**\n\n" + table(["Delay (ms) / deadline (ms)"] + [f"{b} Mbit/s" for b in (.5, 1, 2, 4, 8, 20)], [[f"{w} / {d}"] + [f"{x['d']:+.1f} {dict(win='W', tie='T', loss='L', unresolved='?')[x['label']]}" for r in M if (r["dataset"], r["local"], r["loss"], r["load"], r["delay"]) == (ds, "local", l, 25, w) for x in [r["results"][d]["B6_vs_best_static"]]] for w in (20, 50, 100) for d in DLS])
s += "# Sensitivity to device time and to the stronger speech model (simulated)\n\nAll deadlines pooled, five runs per cell. Differences in points with their label.\n\n" + table(["Dataset", "Local model", "Device time (ms)", "Condition", "B1", "B2", "B3", "B5b", "B6", "B6 minus B1", "B6 minus best static", "B6 minus B5b", "Bytes of B6 / better of B2, B3"], [[r["dataset"], r["local"], f"{r['device_time_s'] * 1e3:.0f}", r["condition"], *(f"{r['results']['all']['ota'][p]:.1f}" for p in ("B1", "B2", "B3", "B5b", "B6")), *(f"{r['results']['all'][c]['d']:+.2f} {r['results']['all'][c]['label']}" for c in ("B6_vs_local", "B6_vs_best_static", "B6_vs_B5b")), f"{r['bytes']['B6'] / r['bytes'][r['results']['all']['best_offload']]:.2f}"] for r in Z])
open(D / "tables_simulated.md", "w").write(s)

import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.colors import LinearSegmentedColormap, Normalize
plt.rcParams.update({"font.size": 7, "font.family": "serif", "pdf.fonttype": 42, "axes.linewidth": .4}); cm = LinearSegmentedColormap.from_list("d", ["#dc3c3d", "#efefef", "#3f86e0"]); RT = (.5, 1, 2, 4, 8, 20)
fig, ax = plt.subplots(1, 2, figsize=(88 / 25.4, 48 / 25.4), sharey=True); RW = [(l, d) for l in (0, .05) for d in DLS]
for a, ds, t in zip(ax, ("wisdm", "speech"), ("(a) WISDM, simulated", "(b) Speech, simulated")):
    for i, (l, d) in enumerate(RW):
        for j, b in enumerate(RT):
            x = next(r for r in M if (r["dataset"], r["local"], r["loss"], r["load"], r["delay"], r["rate"]) == (ds, "local", l, 25, 20, b))["results"][d]["B6_vs_best_static"]
            a.add_patch(plt.Rectangle((j + .03, i + .03), .94, .94, color=cm(Normalize(-5, 5)(x["d"])), lw=0)); v = f"{x['d']:.1f}"; v = "0.0" if v == "-0.0" else v.replace("-", "\u2212"); a.text(j + .5, i + .52, v + ("?" if x["label"] == "unresolved" else ""), ha="center", va="center", fontsize=5.6 if x["label"] == "unresolved" or x["d"] < -.05 else 6.8, weight="bold" if x["label"] == "win" else "normal", color="#1a1a1a")
    a.set(xlim=(0, 6), ylim=(6, 0), title=t); a.title.set_fontsize(7.5); a.set_xticks([j + .5 for j in range(6)], [f"{b:g}" for b in RT]); a.tick_params(length=0, pad=1.5); a.axhline(3, color="#1a1a1a", lw=.6); [s_.set_visible(False) for s_ in a.spines.values()]
ax[0].set_yticks([i + .5 for i in range(6)], [d for _, d in RW]); ax[0].set_ylabel("Deadline (ms)\nloss 5%        no loss"); fig.supxlabel("Access link (Mbit/s)", fontsize=7, y=.02); fig.subplots_adjust(left=.17, right=.995, top=.91, bottom=.16, wspace=.05)
fig.savefig(D / "fig_map_simulated_draft.pdf"); fig.savefig(D / "fig_map_simulated_draft.png", dpi=300)
