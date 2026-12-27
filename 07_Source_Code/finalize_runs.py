"""After all final runs: check the logs, recompute every server answer directly from the models, then write per-run outcome summaries.

finalize_runs.py RUNS_DIR PLANS_DIR DATA_DIR OUT_DIR MODELS_DIR
Step 1 (integrity) never looks at accuracy and must pass before step 3 writes summaries."""
import collections, hashlib, json, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import metrics
from features import model_input
from run import validity

runs, plans, data, dest, models = map(pathlib.Path, sys.argv[1:6]); BLOCKS = ("confirmatory", "no_gain", "oracle_probes", "ablation")
name = lambda x: f"{x['dataset']}_{x['condition']}_{x['policy']}{x.get('tag', '')}_s{x['seed']}"


def digest(z): return hashlib.sha256(b"".join(k.encode() + z[k].tobytes() for k in sorted(z.files))).hexdigest()


def check(job):
    block, x = job; out = str(runs / block / name(x)); c = json.load(open(out + ".config.json")); st = json.load(open(out + ".emulator.json")); d = np.load(out + ".device.npz")
    probe = x["policy"] == "PROBE"; lag = d["t_gen"] - d["t"]; dec = d["decide_s"][np.isfinite(d["decide_s"])]
    srv = [np.load(f"{out}.server{j}.npz") for j in (1, 2)]; got = d["tier"] > 0
    return dict(block=block, run=name(x), cell=(x["dataset"], x["condition"], x["seed"]), reasons=validity(out, [0], st, c),
        config_ok=all(c[k] == x[k] for k in ("dataset", "condition", "policy", "params", "seed", "model_seed")) and c["split"] == "test" and f"seed{x['model_seed']}/" in c["models"][1],
        workload=digest(np.load(out + ".workload.npz")), network=hashlib.sha256(open(out + ".schedule.txt", "rb").read()).hexdigest(),
        requests=len(d["t"]), lag_p99_ms=None if probe else float(np.quantile(lag, .99) * 1e3), decide_p99_ms=float(np.quantile(dec, .99) * 1e3) if len(dec) and not probe else None,
        egress_p99_us=st["egress_late_us"]["p99"], write_fail=st["write_fail"], server_rows=[len(v["log"]) for v in srv], replies=int(np.isfinite(d["t_reply"][got]).sum()))


def predict(path):
    import onnxruntime as ort
    ds = pathlib.Path(path).parts[-3]; o = ort.SessionOptions(); o.intra_op_num_threads = o.inter_op_num_threads = 1; net = ort.InferenceSession(str(models.joinpath(*pathlib.Path(path).parts[-3:])), o, providers=["CPUExecutionProvider"])
    X = np.load(data / f"{ds}_test_X.npy", mmap_mode="r"); return path, np.array([net.run(None, {"x": model_input(ds, np.asarray(x))})[0][0].argmax() for x in X], "i2")


def score(job):
    block, x, pred = job; out = str(runs / block / name(x)); d = np.load(out + ".device.npz"); c = json.load(open(out + ".config.json")); P = np.stack([pred[m] for m in c["models"]], 1)
    k = (d["tier"] > 0) & np.isfinite(d["t_reply"]); ok = np.isfinite(d["t_local"])
    wrong = int((d["pred"][k] != P[d["item"][k], d["tier"][k]]).sum()); wrong_local = int((d["local_pred"][ok] != P[d["item"][ok], 0]).sum())
    s = metrics.summary(out, data); s.pop("ota_arithmetic", None)      # wrong when replies are lost (summaries/README.md); metrics.py is frozen, so it is dropped here
    s.update(block=block, model_seed=c["model_seed"], tag=x.get("tag", ""), answers=int(k.sum()), answers_differ=wrong, local_answers=int(ok.sum()), local_differ=wrong_local); return s


def bound(job):
    block, x, pred = job; out = str(runs / block / name(x)); c = json.load(open(out + ".config.json")); probe = runs / "oracle_probes" / f"{x['dataset']}_{x['condition']}_PROBE_s{x['seed']}"
    if not pathlib.Path(str(probe) + ".device.npz").exists(): return None
    return dict(dataset=x["dataset"], condition=x["condition"], seed=x["seed"], ota=metrics.oracle(out, str(probe), data, np.stack([pred[m] for m in c["models"]], 1)))


if __name__ == "__main__":
    dest.mkdir(parents=True, exist_ok=True); jobs = [(b, json.loads(l)) for b in BLOCKS for l in open(plans / f"{b}.jsonl") if l.strip()]
    with ProcessPoolExecutor(4) as ex:
        R = list(ex.map(check, jobs, chunksize=8)); W = collections.defaultdict(set); N = collections.defaultdict(set)
        for r in R: W[r["cell"]].add(r["workload"]) if "PROBE" not in r["run"] else None; N[r["cell"]].add(r["network"])
        attempts = [json.loads(l) for b in BLOCKS for l in open(runs / b / "runs.jsonl")]; top = lambda k: max(r[k] for r in R if r[k] is not None)
        rep = dict(planned=len(jobs), checked=len(R), attempts=len(attempts), failed_attempts=[a for a in attempts if not a["valid"]], invalid=[(r["run"], r["reasons"]) for r in R if r["reasons"]],
                   wrong_config=[r["run"] for r in R if not r["config_ok"]], cells=len(W), cells_with_different_workload=[k for k, v in W.items() if len(v) > 1], cells_with_different_network=[k for k, v in N.items() if len(v) > 1],
                   runs_by_block=dict(collections.Counter(r["block"] for r in R)), requests=sum(r["requests"] for r in R), generator_lag_p99_ms_max=top("lag_p99_ms"), decision_p99_ms_max=top("decide_p99_ms"),
                   emulator_egress_p99_us_max=top("egress_p99_us"), emulator_write_failures=sum(r["write_fail"] for r in R))
        json.dump(rep, open(dest / "integrity.json", "w"), indent=1); print(json.dumps(rep, indent=1), flush=True)
        if rep["invalid"] or rep["wrong_config"] or rep["cells_with_different_workload"] or rep["cells_with_different_network"]: sys.exit("integrity check failed; no outcome was computed")
        paths = sorted({m for b, x in jobs for m in json.load(open(runs / b / (name(x) + ".config.json")))["models"]}); pred = dict(ex.map(predict, paths))
        np.savez_compressed(dest / "test_predictions.npz", **{"_".join(pathlib.Path(p).parts[-3:])[:-5]: v for p, v in pred.items()})
        S = list(ex.map(score, [(b, x, pred) for b, x in jobs if b != "oracle_probes"], chunksize=4))
        with open(dest / "run_summaries.jsonl", "w") as f: f.writelines(json.dumps(s) + "\n" for s in S)
        O = [o for o in ex.map(bound, [(b, x, pred) for b, x in jobs if b in ("confirmatory", "no_gain") and x["policy"] == "B6"], chunksize=4) if o]
        with open(dest / "oracle.jsonl", "w") as f: f.writelines(json.dumps(o) + "\n" for o in O)
    print("server answers", sum(s["answers"] for s in S), "different from direct model run", sum(s["answers_differ"] for s in S), "| local answers", sum(s["local_answers"] for s in S), "different", sum(s["local_differ"] for s in S), "| oracle cells", len(O))
