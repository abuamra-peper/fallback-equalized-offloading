"""Load generator, local model, policy and network client of all emulated devices: one thread, one core.
Usage: device.py CONFIG.json   (run.py writes the config)

Order of events for a request that arrives at t:
  B2, B3, B5a   decide() at t, then send if chosen; the local answer is ready at t + device time
  other policies local answer at t + device time, then decide(), then send if chosen
The local model really runs; only its completion time is assigned (protocol Section 7). Decision time is real and is part of latency.
The program records facts only. Deadlines, fallback and accuracy are applied afterwards in metrics.py."""
import collections, gc, heapq, json, os, resource, select, socket, sys, time
import numpy as np, onnxruntime as ort
from estimator import Tier
from features import DTYPE, PAYLOAD, model_input
from policies import POLICIES
from wire import *

now = time.monotonic
ARRIVE, DECIDE, BEAT, MARK, PROBE = range(5)


class Conn:
    """One open TCP connection. Requests wait in a first-come-first-served queue until the previous one is handed to the kernel."""
    def __init__(self, dev, tier, addr, cfg, ep):
        self.dev, self.tier, self.ep, self.q, self.cur, self.off, self.want = dev, tier, ep, collections.deque(), None, 0, False
        t_try = now() + 3
        while True:
            try: self.s = socket.create_connection((addr, PORT[tier]), timeout=1); break
            except OSError:
                if now() > t_try: raise
                time.sleep(.02)
        self.s.setblocking(False); self.s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        self.s.setsockopt(socket.IPPROTO_TCP, 25, cfg["notsent_lowat"])          # TCP_NOTSENT_LOWAT: keep the backlog here, where it can still be dropped
        self.buf = bytearray(); ep.register(self.s, select.EPOLLIN)

    def send(self, kind, rid, body, expires, started): self.q.append((kind, rid, body, expires, started)); self.flush()

    def flush(self):
        while True:
            if self.cur is None:
                t = now()
                while self.q and self.q[0][3] <= t: self.q.popleft()             # not started before its limit: dropped, never sent
                if not self.q: break
                kind, rid, body, _, started = self.q.popleft(); self.cur, self.off = memoryview(REQ.pack(kind, rid, len(body)) + body), 0
                if started is not None: started[rid] = t
            try: self.off += self.s.send(self.cur[self.off:])
            except BlockingIOError: break
            if self.off == len(self.cur): self.cur = None
        if self.want != (self.cur is not None):
            self.want = self.cur is not None; self.ep.modify(self.s, select.EPOLLIN | (select.EPOLLOUT if self.want else 0))


def link_bytes():
    for l in open("/proc/self/net/dev"):
        if "emu_dev" in l: f = l.split(":")[1].split(); return int(f[8]), int(f[0])     # sent, received


def main():
    c = json.load(open(sys.argv[1])); ds, w = c["dataset"], np.load(c["workload"]); T0 = c["t0"]
    X = np.load(c["data"], mmap_mode="r"); oof = np.load(c["oof_local"]) if c["oof_local"] else None
    W_t, W_item, W_dl, W_dev = w["t"] + T0, w["item"], w["deadline"], w["device"]; n = len(W_t)
    o = ort.SessionOptions(); o.intra_op_num_threads = o.inter_op_num_threads = 1
    net = ort.InferenceSession(c["models"][0], o, providers=["CPUExecutionProvider"])
    local = lambda i: net.run(None, {"x": model_input(ds, np.asarray(X[i]))})[0][0]
    for i in range(20): local(i)
    probe = c["policy"] == "PROBE"; cal = json.load(open(c["calibration"]))
    policy = None if probe else POLICIES[c["policy"]](cal, **c["params"])
    if policy:                                                                   # run the rule once before timing starts
        dummy = {j: Tier(PAYLOAD[ds], 20e6, .05, .002, 5) for j in (1, 2)}
        POLICIES[c["policy"]](cal, **c["params"]).decide([0.0] * int(net.get_outputs()[0].shape[1]), 1.0, 0.0, dummy, 0)
    est = {j: Tier(PAYLOAD[ds], c["nominal_rate_bps"], c["nominal_rtt_s"][str(j)], c["nominal_service_s"], c["timeout_s"]) for j in (1, 2)}
    while now() < T0 + .5: time.sleep(.01)                                       # emulator and servers are up
    ep = select.epoll(); conns, hb = {}, {}; by_fd = {}
    ndev = 4 if probe else c["devices"]
    for d in range(ndev):
        for j in (1, 2): x = conns[d, j] = Conn(d, j, c["addr"][j], c, ep); by_fd[x.s.fileno()] = x
    for j in (1, 2): x = hb[j] = Conn(-1, j, c["addr"][j], c, ep); by_fd[x.s.fileno()] = x
    primed = 0; body = np.asarray(X[0]).tobytes()
    for x in conns.values(): x.send(PRIME, 0, body, np.inf, None)

    nan = np.nan; F = lambda v, k="f8": np.full(n, v, k)
    R = dict(t_gen=F(nan), t_local=F(nan), t_decide=F(nan), decide_s=F(nan), tier=F(0, "i1"), t_reply=F(nan), pred=F(-1, "i2"), conf=F(nan, "f4"),
             server_q=F(nan), server_s=F(nan), local_pred=F(-1, "i2"), local_conf=F(nan, "f4"), local_run_s=F(nan))
    started = np.full(n, nan); probes = []; usage = []
    heap = [(T0 + c["prime_s"], -1, BEAT, 0), (T0 + c["warmup_s"], -2, MARK, 0), (T0 + c["warmup_s"] + c["measure_s"], -3, MARK, 0)]
    if probe: heap.append((T0 + c["prime_s"], -4, PROBE, 0))
    else: heap.append((W_t[0], 0, ARRIVE, 0))
    heapq.heapify(heap); tfd = os.timerfd_create(time.CLOCK_MONOTONIC, flags=os.TFD_NONBLOCK); ep.register(tfd, select.EPOLLIN)
    end = T0 + c["warmup_s"] + c["measure_s"] + c["drain_s"]; last = W_t[-1]; seq = beat = 0; logits = {}; open_req = set(); lazy = policy and not policy.waits_for_local
    bpay, limit = PAYLOAD[ds], c["drop_unsent_at"]; dt = c["device_time_s"]; pr = dict(id=0, tier=1, t=0.0)

    def run_local(i, t):
        a = now(); z = local(W_item[i]); R["local_run_s"][i] = now() - a; R["t_local"][i] = max(W_t[i] + dt, now())
        if oof is not None: z = oof[W_item[i]]                                   # development runs: held-out logits, because the model has seen these people
        z = [float(v) for v in z]; m = max(z); R["local_pred"][i] = z.index(m); return z

    def transmit(i, j, t):
        R["tier"][i] = j; est[j].sent(i, t); open_req.add(i)
        conns[int(W_dev[i]), j].send(DATA, i, np.asarray(X[W_item[i]]).tobytes(), W_t[i] + (W_dl[i] if limit == "deadline" else c["timeout_s"]), started)

    gc.collect(); gc.disable()
    while True:
        t = now()
        while heap and heap[0][0] <= t:
            due, _, kind, i = heapq.heappop(heap)
            if kind == ARRIVE:
                R["t_gen"][i] = t
                if i + 1 < n: heapq.heappush(heap, (W_t[i + 1], i + 1, ARRIVE, i + 1))
                if lazy:
                    a = now(); j = policy.decide(None, W_t[i] + W_dl[i] - a, a, est, int(W_dev[i])); b = now(); R["t_decide"][i], R["decide_s"][i] = b, b - a
                    if j: transmit(i, j, b)
                    run_local(i, t)
                else: logits[i] = run_local(i, t); heapq.heappush(heap, (R["t_local"][i], i, DECIDE, i))
            elif kind == DECIDE:
                z = logits.pop(i); a = now(); j = policy.decide(z, W_t[i] + W_dl[i] - a, a, est, int(W_dev[i])); b = now()
                R["t_decide"][i], R["decide_s"][i] = b, b - a
                if j: transmit(i, j, b)
            elif kind == BEAT:
                beat += 1
                for j in (1, 2): est[j].heartbeat_sent(beat, t); hb[j].send(HEARTBEAT, beat, b"", np.inf, None)
                heapq.heappush(heap, (due + c["heartbeat_s"], -1, BEAT, 0))
            elif kind == MARK: u = resource.getrusage(resource.RUSAGE_SELF); usage.append([t, u.ru_utime + u.ru_stime, *link_bytes()])
            elif kind == PROBE and i in (0, pr["id"]) and t < end - c["drain_s"]:
                # oracle probes: one payload at a time, tiers alternate, next one 0.2 s after the reply or after 2 s without a reply
                pr["id"] += 1; k = pr["id"]; j = 1 + k % 2; probes.append([t, j, nan]); conns[k // 2 % ndev, j].send(DATA, k, body, np.inf, None)
                heapq.heappush(heap, (t + 2, -4, PROBE, k))
            t = now()
        if t >= end or (t > end - c["drain_s"] and not open_req and not heap_requests(heap) and not probe): break
        nxt = min(heap[0][0] if heap else end, end); os.timerfd_settime(tfd, initial=max(nxt, 1e-9), flags=os.TFD_TIMER_ABSTIME)
        for fd, ev in ep.poll():
            if fd == tfd:
                try: os.read(tfd, 8)
                except BlockingIOError: pass
                continue
            x = by_fd[fd]
            if ev & select.EPOLLIN:
                b = x.s.recv(65536); t = now()
                if not b: raise RuntimeError(f"tier {x.tier} closed a connection")
                x.buf += b
                while len(x.buf) >= REP.size:
                    kind, k, rid, p, q, s = REP.unpack_from(x.buf); del x.buf[:REP.size]
                    if kind == HEARTBEAT: est[x.tier].heartbeat_reply(rid, t)
                    elif kind == PRIME: primed += 1
                    elif probe: probes[rid - 1][2] = t; heapq.heappush(heap, (t + .2, -4, PROBE, rid))
                    else:
                        R["t_reply"][rid], R["pred"][rid], R["conf"][rid], R["server_q"][rid], R["server_s"][rid] = t, k, p, q / 1e6, s / 1e6
                        est[x.tier].reply(rid, t, (q + s) / 1e6); open_req.discard(rid)
            if ev & select.EPOLLOUT: x.flush()
            if ev & (select.EPOLLHUP | select.EPOLLERR) and not ev & select.EPOLLIN: raise RuntimeError(f"connection to tier {x.tier} failed")
    np.savez(c["out"] + ".device.npz", **R, t_start_tx=started, t=W_t, item=W_item, deadline=W_dl, device=W_dev, t0=T0, primed=primed,
             probes=np.array(probes).reshape(-1, 3), usage=np.array(usage), rss_kb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


def heap_requests(heap): return any(e[2] in (ARRIVE, DECIDE) for e in heap)


main()
