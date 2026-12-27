"""TCP request (payload up, 64-byte reply) under N1 on kept-open connections. Usage: tcp_transfer.py; helper modes: serve, ask."""
import socket, sys

if len(sys.argv) > 1 and sys.argv[1] == "serve":
    ip, port, size = sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
    l = socket.create_server((ip, port)); c, _ = l.accept(); c.setsockopt(6, 1, 1)
    while True:
        n = 0
        while n < size:
            b = c.recv(65536)
            if not b: sys.exit()
            n += len(b)
        c.sendall(b"x" * 64)
elif len(sys.argv) > 1:
    import time
    ip, port, size, off, count, period = sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6]), float(sys.argv[7])
    s = socket.create_connection((ip, port)); s.setsockopt(6, 1, 1); t = time.monotonic() + .5 + off
    for i in range(count):
        time.sleep(max(0, t - time.monotonic())); a = time.monotonic(); s.sendall(b"y" * size); n = 0
        while n < 64: n += len(s.recv(64))
        print((time.monotonic() - a) * 1e3); t += period
else:
    from conditions import schedule
    from harness import *
    for idle in (1, 0):
        e = Emulator(schedule("N1", 60, 1), 60, f"T_idle{idle}")
        for n in NS: sh(f"ip netns exec {n} sh -c 'echo {idle} > /proc/sys/net/ipv4/tcp_slow_start_after_idle'")
        combos = [(d, z) for d in ("edge", "cloud") for z in (4800, 32000)]
        srv = [e.spawn(d, ["python3", __file__, "serve", ADDR[d], 6000 + i, z]) for i, (d, z) in enumerate(combos)]; time.sleep(.5)
        cl = [e.spawn("dev", ["python3", __file__, "ask", ADDR[d], 6000 + i, z, i * .15, 50, .6]) for i, (d, z) in enumerate(combos)]
        for (d, z), c in zip(combos, cl):
            v = np.array([float(x) for x in c.communicate()[0].split()])
            rec = dict(slow_start_after_idle=idle, dst=d, bytes=z, n=len(v), first_ms=float(v[0]), p50=float(np.median(v[1:])), p95=float(np.quantile(v[1:], .95)), max=float(v[1:].max()))
            open(f"{ROOT}/results/tcp_transfer.jsonl", "a").write(json.dumps(rec) + "\n"); print(rec, flush=True)
        e.stop()
