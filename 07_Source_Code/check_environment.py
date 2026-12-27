"""Check the machine before any emulated run: root, tools, four cores, the compiled emulator, and TCP congestion control inside a fresh network
namespace, because that is what the runs use. The reported runs used BBR version 1 (Linux 6.18). Stops with an error on any difference.

check_environment.py [OUT.json]      python3 check_environment.py OUT/environment.json && python3 run_block.py ..."""
import json, os, pathlib, platform, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent; EXPECTED = "bbr"


def congestion_control():
    ns = f"emu_check_{os.getpid()}"; subprocess.run(["ip", "netns", "add", ns], check=True)
    try: return subprocess.run(["ip", "netns", "exec", ns, "cat", "/proc/sys/net/ipv4/tcp_congestion_control"], check=True, capture_output=True, text=True).stdout.strip()
    finally: subprocess.run(["ip", "netns", "del", ns], check=True)


def problems(e):
    p = [f"missing tool: {t}" for t in e["missing_tools"]]
    if not e["root"]: p.append("root is needed")
    if e["cores"] < 4: p.append(f"4 cores are needed, found {e['cores']}")
    if not e["netemu"]: p.append("compile the emulator first: gcc -O2 -o netemu netemu.c -lm")
    if e["root"] and "ip" not in e["missing_tools"] and e["tcp_congestion_control"] != EXPECTED:
        p.append(f"TCP uses {e['tcp_congestion_control']}, the reported runs used {EXPECTED}: modprobe tcp_bbr; sysctl -w net.ipv4.tcp_congestion_control={EXPECTED}")
    return p


if __name__ == "__main__":
    e = dict(kernel=platform.release(), python=platform.python_version(), cores=len(os.sched_getaffinity(0)), root=os.geteuid() == 0, netemu=(HERE / "netemu").exists(), missing_tools=[t for t in ("ip", "taskset", "chrt") if not shutil.which(t)])
    e["tcp_congestion_control"] = congestion_control() if e["root"] and "ip" not in e["missing_tools"] else None; e["problems"] = problems(e); print(json.dumps(e, indent=1))
    if len(sys.argv) > 1: f = pathlib.Path(sys.argv[1]); f.parent.mkdir(parents=True, exist_ok=True); f.write_text(json.dumps(e, indent=1))
    sys.exit("environment differs from the reported runs: " + "; ".join(e["problems"]) if e["problems"] else 0)
