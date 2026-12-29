"""Tables for one follow-up batch from differences.csv and levels.csv. Usage: follow_report.py FOLDER NEW_POLICY [...]"""
import sys,pandas as pd
F=sys.argv[1]; d=pd.read_csv(F+"/differences.csv"); l=pd.read_csv(F+"/levels.csv"); out=[]
a=d[d.deadline_ms.astype(str)=="all"]
def sgn(v): return "" if pd.isna(v) else f"{v:+.0f}%"
for p in sys.argv[2:]:
    out+=[f"## {p}","","Label counts over the dataset-condition cells (1-point margin, all deadlines together).","","| Compared with | Local answer kept as fallback | win | tie | loss | unresolved |","|---|---|---|---|---|---|"]
    x=a[a["first"]==p]
    for (s,f),g in x.groupby(["second","fallback"],sort=False):
        c=g.label.value_counts(); out.append(f"| {s} | {f} | "+" | ".join(str(c.get(k,0)) for k in("win","tie","loss","unresolved"))+" |")
    out.append("")
    for s in [s for s in x.second.unique() if s.startswith(("B5","B6")) or p.startswith("B6")]:
        g=x[x.second==s]
        if g.empty: continue
        out+=[f"### {p} minus {s}, on-time accuracy in points [95% interval]","","| Dataset | Condition | With fallback | Label | Without fallback | Label | Bytes |","|---|---|---|---|---|---|---|"]
        for (ds,c),h in g.groupby(["dataset","condition"],sort=False):
            y=h[h.fallback=="yes"].iloc[0]; n=h[h.fallback=="no"].iloc[0]; t=lambda r:f"{r.difference:+.2f} [{r.low:+.2f}, {r.high:+.2f}]"
            out.append(f"| {ds} | {c} | {t(y)} | {y.label} | {t(n)} | {n.label} | {sgn(y.bytes_change_percent)} |")
        out.append("")
    out+=[f"### Levels","","| Dataset | Condition | Policy | With fallback | Without | Sent % | Late % of sent | Bytes per request |","|---|---|---|---|---|---|---|---|"]
    for r in l[l.policy.isin([p,"B1","B5b","B5c","B5d","B6","B6/new","B6E/new","B6E.t/new","B6C/new"])].itertuples(): out.append(f"| {r.dataset} | {r.condition} | {r.policy} | {r.ota:.2f} | {r.ota_no_fallback:.2f} | {r.sent:.1f} | {'' if pd.isna(r.late_of_sent) else f'{r.late_of_sent:.1f}'} | {r.bytes_per_request:.0f} |")
    out.append("")
open(F+"/tables.md","w").write("\n".join(out))
