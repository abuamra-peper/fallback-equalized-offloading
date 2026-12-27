"""Edge or cloud inference server: one thread, one core, first come first served.
Usage: server.py CONFIG.json TIER   (run.py writes the config)"""
import collections, gc, json, resource, select, signal, socket, sys, time
import numpy as np, onnxruntime as ort
from features import DTYPE, SHAPE, model_input
from wire import *

now = time.monotonic


def main():
    c = json.load(open(sys.argv[1])); tier = int(sys.argv[2]); ds = c["dataset"]
    o = ort.SessionOptions(); o.intra_op_num_threads = o.inter_op_num_threads = 1
    net = ort.InferenceSession(c["models"][tier], o, providers=["CPUExecutionProvider"])
    for _ in range(20): net.run(None, {"x": model_input(ds, np.zeros(SHAPE[ds], DTYPE[ds]))})
    lst = socket.create_server((c["addr"][tier], PORT[tier]), backlog=256); lst.setblocking(False)
    ep = select.epoll(); ep.register(lst, select.EPOLLIN); conns = {}; queue = collections.deque(); log = []; usage = []
    marks = [c["t_measure"], c["t_stop"]]                    # CPU time is sampled at the start and end of the measured window
    stop = []; signal.signal(signal.SIGTERM, lambda *_: stop.append(1))      # run.py stops the server once the device has finished
    gc.collect(); gc.disable()
    while True:
        t = now()
        while marks and t >= marks[0]: marks.pop(0); u = resource.getrusage(resource.RUSAGE_SELF); usage.append([t, u.ru_utime + u.ru_stime])
        if stop or t >= c["t_end"]: break
        for fd, _ in ep.poll(0 if queue else .02):
            if fd == lst.fileno():
                s, _ = lst.accept(); s.setblocking(False); s.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                conns[s.fileno()] = (s, bytearray()); ep.register(s, select.EPOLLIN); continue
            s, buf = conns[fd]
            try: b = s.recv(262144)
            except BlockingIOError: continue
            except OSError: b = b""
            if not b: ep.unregister(fd); s.close(); del conns[fd]; continue
            buf += b
            while len(buf) >= REQ.size:
                kind, rid, n = REQ.unpack_from(buf)
                if len(buf) < REQ.size + n: break
                if kind == DATA: queue.append((now(), s, rid, bytes(buf[REQ.size:REQ.size + n])))
                else: s.send(REP.pack(kind, -1, rid, 0, 0, 0))
                del buf[:REQ.size + n]
        if queue:
            ta, s, rid, raw = queue.popleft(); t0 = now()
            z = net.run(None, {"x": model_input(ds, np.frombuffer(raw, DTYPE[ds]).reshape(SHAPE[ds]))})[0][0]
            k = int(z.argmax()); p = float(1 / np.exp(z - z[k]).sum()); t1 = now()
            try: s.send(REP.pack(DATA, k, rid, p, int((t0 - ta) * 1e6), int((t1 - t0) * 1e6)))
            except OSError: pass
            log.append((rid, ta, t0, t1))
    np.savez(c["out"] + f".server{tier}.npz", log=np.array(log, "f8").reshape(-1, 4), usage=np.array(usage), rss_kb=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)


main()
