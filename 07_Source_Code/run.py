"""Run one emulated experiment: emulator, edge server, cloud server and device, one core each.

    run.py --data-dir DIR --models DIR --out DIR --dataset wisdm --condition N1 --policy B6 --params '{"tau":3,"cost":0.01}' --seed 900 --model-seed 1

Uses development data and held-out logits. Test data needs --test, which also requires a frozen file of tuned parameters."""
import argparse, json, os, pathlib, subprocess, sys, time
import numpy as np
from conditions import schedule
import workload
from policies import ABLATIONS

HERE = pathlib.Path(__file__).resolve().parent
NS = ["emu_dev", "emu_edge", "emu_cloud"]; ADDR = ["10.9.0.1", "10.9.0.2", "10.9.0.3"]; CORE = dict(device=0, emulator=1, edge=2, cloud=3)


def sh(cmd, check=True): return subprocess.run(cmd, shell=True, check=check, capture_output=True, text=True)


def start_emulator(sched, seconds, out):
    with open(out + ".schedule.txt", "w") as f:
        for t, k, name, v in sorted(sched, key=lambda x: x[0]): f.write(f"{t:.6f} {k} {name} {v}\n")
    for n in NS: sh(f"ip netns del {n}", False); sh(f"ip netns add {n}")
    p = subprocess.Popen(["taskset", "-c", str(CORE["emulator"]), "chrt", "-f", "50", str(HERE / "netemu"), out + ".schedule.txt", str(seconds), out + ".emulator.json"],
                         stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    assert p.stdout.readline() == "ready\n"
    for i, n in enumerate(NS):
        sh(f"ip link set {n} netns {n} && ip -n {n} link set lo up && ip -n {n} link set {n} mtu 1500 txqueuelen 10000 && "
           f"ip -n {n} addr add {ADDR[i]}/24 dev {n} && ip -n {n} link set {n} up")
    p.stdin.write("go\n"); p.stdin.flush(); p.stdout.readline(); return p, time.monotonic()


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


def name_of(a): return f"{a.dataset}_{a.condition}_{a.policy}{a.tag}_s{a.seed}"


def run(a, cfg):
    out = str(pathlib.Path(a.out) / name_of(a)); os.makedirs(a.out, exist_ok=True); t_begin = time.time()
    M = pathlib.Path(a.models) / a.dataset / f"seed{a.model_seed}"; D = pathlib.Path(a.data_dir); split = "test" if a.test else "dev"
    X = D / f"{a.dataset}_{split}_X.npy"; n_items = len(np.load(X, mmap_mode="r"))
    for f in (X, *(M / f"{m}.onnx" for m in (a.local, "edge", "cloud"))): f.read_bytes()      # into the page cache, so that no request waits for the disk
    np.savez(out + ".workload.npz", **workload.build(a.condition, a.seed, n_items, cfg))
    total = cfg["warmup_s"] + cfg["measure_s"] + cfg["drain_s"]
    emu, t0 = start_emulator(shifted(a.condition, cfg, a.seed), total + 5, out)
    c = dict(cfg, dataset=a.dataset, condition=a.condition, policy=a.policy, params=a.params, seed=a.seed, model_seed=a.model_seed, split=split, out=out, t0=t0, addr=ADDR,
             t_measure=t0 + cfg["warmup_s"], t_stop=t0 + cfg["warmup_s"] + cfg["measure_s"], t_end=t0 + total + 1, workload=out + ".workload.npz", data=str(X),
             device_time_s=cfg["device_time_s"][a.dataset], models=[str(M / f"{m}.onnx") for m in (a.local, "edge", "cloud")],
             oof_local=None if a.test else str(D / f"{a.dataset}_oof_local_seed{a.model_seed}.npy"), calibration=str(D / f"{a.dataset}_cal_seed{a.model_seed}.json"))
    json.dump(c, open(out + ".config.json", "w"), indent=1)
    env = dict(os.environ, OMP_NUM_THREADS="1", OPENBLAS_NUM_THREADS="1")
    go = lambda ns, core, *cmd: subprocess.Popen(["ip", "netns", "exec", ns, "taskset", "-c", str(core), sys.executable, *map(str, cmd)], stdout=open(out + ".log", "a"), stderr=subprocess.STDOUT, env=env)
    srv = [go("emu_edge", CORE["edge"], HERE / "server.py", out + ".config.json", 1), go("emu_cloud", CORE["cloud"], HERE / "server.py", out + ".config.json", 2)]
    dev = go("emu_dev", CORE["device"], HERE / "device.py", out + ".config.json")
    codes = [dev.wait(timeout=total + 30)]
    for p in srv: p.terminate(); codes.append(p.wait(timeout=10))
    kernel = {n: json.loads(sh(f"ip -n {n} -s -j link show {n}").stdout)[0]["stats64"]["tx"]["dropped"] for n in NS}
    emu.terminate(); codes.append(emu.wait()); st = json.load(open(out + ".emulator.json")); st["kernel_dropped"] = kernel; json.dump(st, open(out + ".emulator.json", "w"))
    rec = dict(run=os.path.basename(out), exit_codes=codes, wall_s=round(time.time() - t_begin, 2)); reasons = validity(out, codes, st, cfg)
    rec.update(valid=not reasons, reasons=reasons); open(pathlib.Path(a.out) / "runs.jsonl", "a").write(json.dumps(rec) + "\n"); return rec


def validity(out, codes, st, cfg):
    """Protocol Section 11: crash, generator late by more than 5 ms at P99, or dropped work in the emulator. Never looks at accuracy."""
    r = []
    if any(codes): r.append(f"exit codes {codes}")
    if st["write_fail"] or st["unroutable"] or any(st["kernel_dropped"].values()): r.append("emulator dropped work")
    if not codes[0]:
        d = np.load(out + ".device.npz"); lag = d["t_gen"] - d["t"]
        if "PROBE" not in out and (np.isnan(lag).any() or np.quantile(lag, .99) > .005): r.append(f"generator lag P99 {np.quantile(lag, .99) * 1e3:.1f} ms")
        if d["primed"] < (8 if "PROBE" in out else 2 * cfg["devices"]): r.append("connections not primed")
    return r


def parse(argv=None):
    p = argparse.ArgumentParser()
    for k in ("--data-dir", "--models", "--out", "--dataset", "--condition", "--policy"): p.add_argument(k, required=True)
    p.add_argument("--params", type=json.loads, default={}); p.add_argument("--seed", type=int, required=True); p.add_argument("--model-seed", type=int, default=1)
    p.add_argument("--base", default=str(HERE.parent / "08_Experiment_Configurations/base.json")); p.add_argument("--tag", default=""); p.add_argument("--local", default="local")
    p.add_argument("--set", type=json.loads, default={}, help="override base values, for example '{\"measure_s\": 20}'"); p.add_argument("--test", action="store_true"); p.add_argument("--tuned")
    a = p.parse_args(argv); cfg = dict(json.load(open(a.base)), **a.set)
    if a.test and a.policy not in ("PROBE", "B2", "B3"):
        assert a.tuned, "test runs need the frozen tuned parameters"
        t = json.load(open(a.tuned))[a.dataset][a.policy]; assert a.params == {**t, **ABLATIONS.get(a.tag[1:], {})}, "parameters differ from the frozen file"
    return a, cfg


if __name__ == "__main__": print(json.dumps(run(*parse())))
