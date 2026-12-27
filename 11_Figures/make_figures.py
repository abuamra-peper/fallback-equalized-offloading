"""Figures 2 and 3 (and late replies, not in the paper) and the bodies of the two result tables of the manuscript, from 10_Statistical_Analysis only.
Usage: make_figures.py ANALYSIS_DIR OUT_DIR     All values are emulated, except Fig. 3, which is simulated."""
import csv, json, pathlib, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch, Rectangle

A, OUT = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]); rows = lambda f: list(csv.DictReader(open(A / f)))
plt.rcParams.update({"font.family": "serif", "font.serif": ["Times New Roman", "Nimbus Roman", "STIXGeneral"], "mathtext.fontset": "stix", "font.size": 7, "pdf.fonttype": 42, "axes.linewidth": .5})
C8, DL = [f"N{i}" for i in range(1, 9)], ("150", "250", "1000"); NAME = dict(wisdm="WISDM", speech="Speech Commands", ucihar="UCI-HAR")
FILL = dict(win="#9cc3f2", tie="#d9d9d9", unresolved="#ffffff", loss="#f2a3a0"); INK, MUTED = "#191919", "#666666"
num = lambda v: (f"{v:+.0f}" if abs(v) >= 10 else f"{v:+.1f}").replace("-", "\u2212").replace("+0.0", "0.0").replace("\u22120.0", "0.0")


def verdict_map():
    h3 = {(r["dataset"], r["condition"], r["deadline_ms"]): r for r in rows("H3_cells.csv")}
    by = {(r["dataset"], r["condition"], r["deadline_ms"], r["against"]): r for r in rows("exploratory_B6_vs_each_by_deadline.csv")}
    panels = [("(a) better static, no fallback", lambda k: (float(h3[k]["d_without"]), h3[k]["without"])), ("(b) better static, equal fallback", lambda k: (float(h3[k]["d_with"]), h3[k]["with_"])),
              ("(c) local only (B1)", lambda k: (float(by[(*k, "B1")]["estimate"]), by[(*k, "B1")]["label"])), ("(d) B5b, equal fallback", lambda k: (float(by[(*k, "B5b")]["estimate"]), by[(*k, "B5b")]["label"]))]
    seen = set()
    fig, ax = plt.subplots(2, 4, figsize=(7.16, 1.87), gridspec_kw=dict(wspace=.05, hspace=.12, left=.075, right=.998, top=.84, bottom=.16))
    for i, ds in enumerate(("wisdm", "speech")):
        for j, (title, f) in enumerate(panels):
            a = ax[i, j]
            for x, c in enumerate(C8):
                for y, d in enumerate(DL):
                    v, l = f((ds, c, d)); seen.add(l); a.add_patch(Rectangle((x, y), 1, 1, fc=FILL[l], ec="#8c8c8c", lw=.4)); a.text(x + .5, y + .53, num(v), ha="center", va="center", fontsize=5.8, color=INK)
            a.set(xlim=(0, 8), ylim=(3, 0)); a.tick_params(length=0, pad=1.5)
            a.set_xticks([x + .5 for x in range(8)], C8 if i else [""] * 8); a.set_yticks([.5, 1.5, 2.5], [f"{int(d):,}" for d in DL] if j == 0 else [""] * 3)
            if i == 0:
                n = [sum(f((q, c, d))[1] == l for q in ("wisdm", "speech") for c in C8 for d in DL) for l in ("win", "tie", "unresolved")]; assert sum(n) == 48
                a.set_title(title, fontsize=7.2, pad=10); a.text(.5, 1.035, "win {} \u00b7 tie {} \u00b7 unresolved {}".format(*n), transform=a.transAxes, ha="center", va="bottom", fontsize=6.3, color=INK)
        ax[i, 0].set_ylabel(NAME[ds].split()[0] + "\ndeadline (ms)", fontsize=6.5, labelpad=2)
    fig.legend(handles=[Patch(fc=FILL[k], ec="#8c8c8c", lw=.4, label=k) for k in ("win", "tie", "unresolved", "loss") if k in seen], loc="lower center", ncol=4, frameon=False, fontsize=7, handlelength=1.4, handleheight=.9, bbox_to_anchor=(.53, -.035))
    fig.savefig(OUT / "fig2_verdict_map.pdf"); plt.close(fig)


def late_share():
    lv = {(r["dataset"], r["condition"], r["policy"]): r for r in rows("exploratory_levels.csv")}
    S = [("B3", "Cloud only (B3)", "s", "#f47230"), ("B4", "Confidence only (B4)", "D", "#666666"), ("B5b", "B5b", "^", "#00b894"), ("B6", "B6", "o", "#257de0")]
    fig, ax = plt.subplots(1, 2, figsize=(3.49, 1.75), sharey=True, gridspec_kw=dict(wspace=.07, left=.105, right=.995, top=.78, bottom=.13))
    for a, ds in zip(ax, ("wisdm", "speech")):
        for x in range(8): a.axvline(x, color="#e6e6e6", lw=.5, zorder=0)
        for dx, (p, n, m, col) in zip((-.27, -.09, .09, .27), S): a.plot([x + dx for x in range(8)], [float(lv[ds, c, p]["late_of_sent"]) for c in C8], ls="none", marker=m, ms=4, color=col, mec="white", mew=.5, label=n, clip_on=False, zorder=3)
        a.set(xlim=(-.5, 7.5), ylim=(0, 100)); a.set_xticks(range(8), C8, fontsize=6.3); a.tick_params(length=2, width=.5, pad=2); a.spines[["top", "right"]].set_visible(False); a.set_title(NAME[ds], fontsize=7.2, pad=3)
    ax[0].set_ylabel("Late or lost replies (% of sent)", fontsize=6.8, labelpad=2)
    fig.legend(*ax[0].get_legend_handles_labels(), loc="upper center", ncol=4, frameon=False, fontsize=6.4, handletextpad=.1, columnspacing=.9, bbox_to_anchor=(.53, 1.03))
    fig.savefig(OUT / "figS1_late_replies.pdf"); plt.close(fig)


def simulated_map():
    """B6 minus the best static policy against the link share that sending every input would need. SIMULATED."""
    R = [r for r in rows("simulated_map/map_simulated.csv") if r["local"] == "local"]
    # bytes per request of cloud-only without loss and without overload: the largest mean over the loss-free points
    full = {d: max(float(r["bytes_B3"]) for r in R if r["dataset"] == d and r["deadline"] == "all" and r["loss"] == "0") for d in ("wisdm", "speech")}
    S = dict(unresolved=("o", "#ffffff", "#8c8c8c"), tie=("s", "#b5b5b5", "#ffffff"), win=("^", "#257de0", "#ffffff"), loss=("v", "#d03b3b", "#ffffff"))
    fig, ax = plt.subplots(1, 2, figsize=(3.49, 1.6), sharey=True, gridspec_kw=dict(wspace=.07, left=.1, right=.99, top=.79, bottom=.215))
    seen = {}
    for a, ds in zip(ax, ("wisdm", "speech")):
        a.axvline(1, color="#666666", lw=.7, ls=(0, (3, 2)), zorder=1); a.axhline(0, color="#bbbbbb", lw=.5, zorder=0); a.axhline(1, color="#e0e0e0", lw=.5, zorder=0)
        for l, (m, fc, ec) in S.items():
            P = [(full[ds] * 8 * float(r["load"]) / 1e6 / float(r["rate"]) * {"150": .9, "250": 1, "1000": 1.11}[r["deadline"]], float(r["B6_vs_best_static"])) for r in R if r["dataset"] == ds and r["deadline"] != "all" and r["B6_vs_best_static_label"] == l]
            if P: seen[l] = a.plot(*zip(*P), ls="none", marker=m, ms=3.2, mfc=fc, mec=ec, mew=.4, label=l, zorder=3)[0]
        a.set_xscale("log"); a.set(xlim=(.02, 45), ylim=(-1, 7.2)); a.set_yticks([0, 2, 4, 6]); a.set_xticks([.1, 1, 10], ["0.1", "1", "10"]); a.tick_params(which="both", length=2, width=.5, pad=2); a.spines[["top", "right"]].set_visible(False); a.set_title(NAME[ds], fontsize=7.2, pad=3)
    ax[0].set_ylabel("B6 minus best static (points)", fontsize=7, labelpad=2); fig.supxlabel("Traffic if every input is sent / access rate", fontsize=7, y=.01)
    fig.legend(handles=[seen[k] for k in ("win", "tie", "unresolved", "loss") if k in seen], loc="upper center", ncol=4, frameon=False, fontsize=7, handletextpad=.1, columnspacing=1.2, bbox_to_anchor=(.53, 1.04))
    fig.savefig(OUT / "fig3_simulated_map.pdf"); plt.close(fig)


def tables():
    lv = {(r["dataset"], r["condition"], r["policy"]): r for r in rows("exploratory_levels.csv")}; orc = {}
    for r in map(json.loads, open(A.parent / "09_Raw_Experimental_Results/summaries/oracle.jsonl")): orc.setdefault((r["dataset"], r["condition"]), []).append(r)
    P = ["B1", "B2", "B3", "B4", "B5a", "B5b", "B5c", "B5d", "B6"]; out = []
    for ds in ("wisdm", "speech", "ucihar"):
        cs = [c for c in C8 if (ds, c, "B6") in lv]
        for i, c in enumerate(cs):
            g = lambda p, k: float(lv[ds, c, p][k]); o = sum(100 * r["ota"] for r in orc[ds, c]) / len(orc[ds, c])
            cell = [f"{g(p, 'ota_est'):.1f}" for p in P] + [f"{o:.1f}"] + [f"{g(p, 'nofallback_est'):.1f}" for p in ("B3", "B5b", "B5d", "B6")] + [f"{g(p, 'bytes_est') / 1e3:.2f}" if g(p, "bytes_est") < 9995 else f"{g(p, 'bytes_est') / 1e3:.1f}" for p in ("B3", "B4", "B5b", "B5d", "B6")]
            out.append((r"\multirow{%d}{*}{\rotatebox{90}{%s}}" % (len(cs), {"wisdm": "WISDM", "speech": "Speech", "ucihar": "UCI"}[ds]) if i == 0 else "") + " & " + c + " & " + " & ".join(cell) + r"\\")
        if ds != "ucihar": out.append(r"\midrule")
    (OUT / "table_ota.tex").write_text("\n".join(out) + "\n")
    ab = {(r["dataset"], r["condition"], r["variant"]): r for r in rows("exploratory_ablation.csv")}; k = list(next(iter(ab.values())))
    est, byt = k[3], [x for x in k if "byte" in x][0]; m = lambda v, d: f"${float(v):+.{d}f}$" if abs(float(v)) >= .5 * 10 ** -d else f"${0:.{d}f}$"; t = []
    for v, n in (("mean_latency", "Mean latency, no distribution"), ("raw_confidence", "Uncalibrated confidence"), ("no_byte_cost", "No byte cost"), ("no_deadline", "No deadline term"), ("two_tiers", "No cloud tier")):
        t.append(n + "".join(f" & {m(ab[d, c, v][est], 1)} & {m(ab[d, c, v][byt], 0)}" for d in ("wisdm", "speech") for c in ("N2", "N6")) + r"\\")
    (OUT / "table_ablation.tex").write_text("\n".join(t) + "\n")


verdict_map(); late_share(); simulated_map(); tables()
