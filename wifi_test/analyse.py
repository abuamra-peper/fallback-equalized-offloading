"""Results of the Wi-Fi test, as planned in protocol Section 14. Descriptive only: no tests.
Usage: analyse.py RESULTS_JSONL PROJECT_DIR TEST_INPUTS_DIR OUT_JSON   (test inputs from 07_Source_Code/prepare_test_data.py)
Outcomes follow 07_Source_Code/metrics.py: a reply counts if it arrives by the deadline; otherwise the local answer is used at the
deadline, or, without the fallback, the request is a miss. B1 is computed from the logged local answers of the B2 blocks."""
import json, pathlib, sys
import numpy as np, onnxruntime as ort
P, T = pathlib.Path(sys.argv[2]), pathlib.Path(sys.argv[3]); sys.path.insert(0, str(P / "07_Source_Code"))
from features import model_input
rec = [json.loads(l) for l in open(sys.argv[1], encoding="utf-8") if l.strip()]; warm = json.load(open(P / "wifi_test/app/web/plan.json"))["warmup_requests"]
ended = {r["run"] for r in rec if r["type"] == "end"}; blocks = [r for r in rec if r["type"] == "block"]
quick = {r["run"] for r in rec if r["type"] == "start" and r["quick"]}
first = {}                                                                # planned rule: the first completed run of each position counts
for r in rec:
    if r["type"] == "end" and (r["run"] not in quick or "--quick" in sys.argv): first.setdefault(r["position"], r["run"])
use = [b for b in blocks if b["run"] == first.get(b["position"]) and not b["hidden"] and (b["run"] not in quick or "--quick" in sys.argv)]
num = lambda v: np.array([np.nan if x is None else x for x in v], float)
q = lambda v: dict(zip(("p50", "p95", "max"), [round(float(x), 1) for x in (*np.quantile(v, [.5, .95], method="higher"), np.max(v))])) if len(v) else None
out = dict(computer=[r for r in rec if r["type"] == "computer"], phone=[r for r in rec if r["type"] == "start"], runs_started=len([r for r in rec if r['type'] == 'start']), runs_ended=sorted(ended), runs_used=first, hidden_blocks=sum(b['hidden'] for b in blocks), blocks=[], cells={}); nets, meta, X = {}, {}, {}


def model(ds, tier, item):                                                 # what the same model answers here, as a check
    if (ds, tier) not in nets: nets[ds, tier] = ort.InferenceSession(str(P / f"models/{ds}/seed1/{tier}.onnx"), providers=["CPUExecutionProvider"]); X[ds] = np.load(T / f"{ds}_test_X.npy", mmap_mode="r"); meta[ds] = np.load(T / f"{ds}_test_meta.npz")
    return int(nets[ds, tier].run(None, {"x": model_input(ds, np.asarray(X[ds][item]))})[0][0].argmax())


cells = {}
for b in use:
    ds, m = b["dataset"], slice(warm if b["run"] not in quick else 0, None); r = {k: num(v)[m] for k, v in b.items() if isinstance(v, list) and len(v) == len(b["items"]) and k not in ("events", "beats")}
    loc = np.array([model(ds, "local", int(i)) for i in r["items"]]); edge = np.array([model(ds, "edge", int(i)) for i in r["items"]]); y = meta[ds]["y"][r["items"].astype(int)]
    D = r["deadlines"] * 1e3; sent = r["sent"] == 1; lat = np.where(np.isnan(r["t_reply"]), np.inf, r["t_reply"] - r["t"]); on = sent & (lat <= D)
    lt = r["t_local"] - r["t"]; lok = (r["local_pred"] == y) & (np.where(sent, lt, np.fmax(lt, r["t_decide"] - r["t"])) <= D); rok = r["pred"] == y; got = ~np.isnan(r["pred"])
    out["blocks"].append(dict(position=b["position"], session=b["session"], dataset=ds, policy=b["policy"], at=b["at"], reconnects=len([e for e in b["events"] if e[0] == "closed"]), sent=int(sent.sum()), lost=int((sent & ~got).sum()),
        start_delay_ms=q(r["t_gen"] - r["t"]), local_answers_differ=int((loc != r["local_pred"]).sum()), edge_answers_differ=int((edge[got] != r["pred"][got]).sum()), app_bytes=b["bytes_up"] + b["bytes_down"], requests_all=len(b["items"])))
    rows = dict(ota=np.where(on, rok, lok), nofb=np.where(sent, on & rok, lok), b1=lok, sent=sent, late=sent & ~on, remote=np.where(sent, r["t_reply"] - r["t_send"], np.nan), total=np.where(sent, lat, np.nan), deadline=D,
        latency=np.where(sent, np.minimum(lat, D), np.fmax(lt, np.nan_to_num(r["t_decide"] - r["t"]))), local=lt, run=r["local_run"], decide=r["decide"], server=r["server_s"] / 1e3)
    c = cells.setdefault((b["position"], ds, b["policy"]), []); c.append(rows); rtt = [e - s for s, e in b["beats"] if e is not None]; rows["rtt"] = np.array(rtt); rows["beats_lost"] = np.array([sum(e is None for _, e in b["beats"])]); rows["bytes"] = np.array([(b["bytes_up"] + b["bytes_down"]) / len(b["items"])])
for (pos, ds, pol), v in sorted(cells.items()):
    a = {k: np.concatenate([r[k] for r in v]) for k in v[0]}; pc = lambda x: round(100 * float(np.mean(x)), 1); fin = lambda x: x[np.isfinite(x)]; n = len(a["ota"])
    out["cells"][f"{pos}/{ds}/{pol}"] = dict(requests=n, on_time_accuracy=pc(a["ota"]), without_fallback=pc(a["nofb"]), local_only_same_requests=pc(a["b1"]), sent=pc(a["sent"]), late=int(a["late"].sum()), sent_n=int(a["sent"].sum()),
        by_deadline={str(int(d)): dict(n=int((a["deadline"] == d).sum()), ota=pc(a["ota"][a["deadline"] == d]), late=int(a["late"][a["deadline"] == d].sum())) for d in np.unique(a["deadline"])},
        answer_ms=q(a["latency"]), send_to_reply_ms=q(fin(a["remote"])), arrival_to_reply_ms=q(fin(a["total"])), heartbeat_rtt_ms=q(a["rtt"]), heartbeats_lost=int(a["beats_lost"].sum()), local_answer_ms=q(a["local"]), local_model_ms=q(a["run"]),
        decision_ms=q(a["decide"]), edge_model_ms=q(fin(a["server"])), app_bytes_per_request=round(float(a["bytes"].mean())))
json.dump(out, open(sys.argv[4], "w"), indent=1)
for b in out["blocks"]: print(b)
for k, v in out["cells"].items(): print(k, v)
