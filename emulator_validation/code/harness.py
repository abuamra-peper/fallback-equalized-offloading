"""Starts the emulator between three network namespaces and runs probes through it."""
import json, os, subprocess, time
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NS = ["emu_dev", "emu_edge", "emu_cloud"]
CPU = {"dev": 0, "emu": 1, "edge": 2, "cloud": 3}   # core assignment from protocol Section 7
SEND = np.dtype([("seq", "i8"), ("t", "i8"), ("len", "i8")])
RECV = np.dtype([("seq", "i8"), ("t", "i8"), ("len", "i8"), ("sent", "i8")])


def sh(cmd, check=True):
    return subprocess.run(cmd, shell=True, check=check, capture_output=True, text=True)


def link(k, t=0, **p):
    return [(t, k, n, v) for n, v in p.items()]


class Emulator:
    def __init__(self, schedule, seconds, tag):
        self.stats = f"{ROOT}/results/raw/{tag}.stats.json"
        path = f"{ROOT}/results/raw/{tag}.schedule.txt"
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            for t, k, n, v in sorted(schedule, key=lambda x: x[0]):
                f.write(f"{t:.6f} {k} {n} {v}\n")
        for n in NS:
            sh(f"ip netns del {n}", check=False)
            sh(f"ip netns add {n}")
        self.p = subprocess.Popen(["taskset", "-c", str(CPU["emu"]), "chrt", "-f", "50", f"{ROOT}/netemu", path, str(seconds), self.stats],
                                  stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
        assert self.p.stdout.readline() == "ready\n"
        for i, n in enumerate(NS):
            sh(f"ip link set {n} netns {n} && ip -n {n} link set lo up && "
               f"ip -n {n} link set {n} mtu 1500 txqueuelen 10000 && ip -n {n} addr add 10.9.0.{i+1}/24 dev {n} && ip -n {n} link set {n} up")
        self.p.stdin.write("go\n"); self.p.stdin.flush()
        self.start = float(self.p.stdout.readline().split()[1])

    def spawn(self, ns, cmd, cpu=None):
        cpu = CPU[ns] if cpu is None else cpu
        return subprocess.Popen(["ip", "netns", "exec", f"emu_{ns}", "taskset", "-c", str(cpu)] + [str(c) for c in cmd],
                                stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)

    def stop(self):
        """Stats, including packets the kernel dropped before the emulator could read them (must be 0)."""
        kernel = {n: json.loads(sh(f"ip -n {n} -s -j link show {n}").stdout)[0]["stats64"]["tx"]["dropped"] for n in NS}
        self.p.terminate(); assert self.p.wait() == 0
        st = json.load(open(self.stats)); st["kernel_dropped"] = kernel
        json.dump(st, open(self.stats, "w"))
        return st


ADDR = {"dev": "10.9.0.1", "edge": "10.9.0.2", "cloud": "10.9.0.3"}


def probes(emu, flows, tag, tail=1.0):
    """flows: (src, dst, port, size, count, interval_us, mode, burst, seed). Returns [(sent, received), ...]."""
    raw = f"{ROOT}/results/raw/{tag}"
    dur = max(f[4] / f[7] * f[5] / 1e6 for f in flows) * 1.05 + tail + 0.5
    rx = [emu.spawn(d, [f"{ROOT}/probe", "recv", ADDR[d], port, dur, f"{raw}.{port}.recv"]) for _, d, port, *_ in flows]
    time.sleep(0.2)
    tx = [emu.spawn(s, [f"{ROOT}/probe", "send", ADDR[d], port, size, n, iv, mode, burst, seed, f"{raw}.{port}.send"])
          for s, d, port, size, n, iv, mode, burst, seed in flows]
    for p in tx + rx:
        assert p.wait() == 0, p.stdout.read()
    return [(np.fromfile(f"{raw}.{f[2]}.send", SEND), np.fromfile(f"{raw}.{f[2]}.recv", RECV)) for f in flows]


def delay_ms(recv):
    return (recv["t"] - recv["sent"]) / 1e6
