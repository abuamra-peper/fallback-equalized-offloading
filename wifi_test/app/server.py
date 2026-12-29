"""Edge computer of the Wi-Fi test: serves the phone page, runs the edge models, and stores what the phone measured.
Start it with run_test.bat (Windows). Accepts devices of the local network only, and only with the random key in the address.
One thread, first come first served, ONNX Runtime with one thread, as in 07_Source_Code/server.py."""
import asyncio, ctypes, http, ipaddress, json, os, pathlib, platform, secrets, socket, subprocess, sys, time, webbrowser
import numpy as np, onnxruntime as ort, segno
from websockets.asyncio.server import serve
from websockets.datastructures import Headers
from websockets.http11 import Response
from features import DTYPE, SHAPE, model_input
from wire import REQ, REP, DATA

HERE = pathlib.Path(__file__).resolve().parent; WEB = HERE / "web"; OUT = HERE.parent / "wifi_results.jsonl"
PORT = int(os.environ.get("WIFI_TEST_PORT", 8765)); KEY = os.environ.get("WIFI_TEST_KEY") or secrets.token_hex(4); now = time.perf_counter
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript", ".mjs": "text/javascript", ".json": "application/json", ".wasm": "application/wasm"}
state = dict(phone=False, blocks=0, position=None, finished=[])


def load_models():
    o = ort.SessionOptions(); o.intra_op_num_threads = o.inter_op_num_threads = 1; nets = {}
    for ds in ("wisdm", "speech"):
        nets[ds] = ort.InferenceSession((HERE / "models" / f"{ds}_edge.onnx").read_bytes(), o, providers=["CPUExecutionProvider"])
        for _ in range(20): nets[ds].run(None, {"x": model_input(ds, np.zeros(SHAPE[ds], DTYPE[ds]))})
    return nets


def computer():
    """Hardware description for the paper. No names, addresses or network identifiers."""
    d = dict(system=platform.platform(), cores=os.cpu_count(), processor=platform.processor(), onnxruntime=ort.__version__, python=platform.python_version())
    if os.name == "nt":
        q = "$c=Get-CimInstance Win32_Processor|select -First 1 Name,NumberOfCores,NumberOfLogicalProcessors,MaxClockSpeed;$m=(Get-CimInstance Win32_ComputerSystem).TotalPhysicalMemory;" \
            "$i=(Get-NetRoute -DestinationPrefix '0.0.0.0/0'|sort RouteMetric|select -First 1).ifIndex;$n=Get-NetAdapter -InterfaceIndex $i|select InterfaceDescription,LinkSpeed,NdisPhysicalMedium;" \
            "@{cpu=$c;memory=$m;network=$n}|ConvertTo-Json -Depth 3 -Compress"
        try: d["windows"] = json.loads(subprocess.run(["powershell", "-NoProfile", "-Command", q], capture_output=True, text=True, timeout=40).stdout)
        except Exception as e: d["windows"] = f"not read: {type(e).__name__}"
    return d


def addresses():
    """Own addresses in the local network, the one of the default route first. The socket is never used, so nothing is sent."""
    found = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try: s.connect(("192.0.2.1", 9)); found.append(s.getsockname()[0])
        except OSError: pass
    try: found += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError: pass
    return [a for a in dict.fromkeys(found) if ipaddress.ip_address(a).is_private and not a.startswith(("127.", "169.254."))]


def local(peer):
    a = ipaddress.ip_address(peer[0].split("%")[0]); a = getattr(a, "ipv4_mapped", None) or a
    return a.is_loopback or a.is_private or a.is_link_local


def reply(status, body, kind="text/plain; charset=utf-8"):
    s = http.HTTPStatus(status); return Response(s.value, s.phrase, Headers([("Content-Type", kind), ("Content-Length", str(len(body))), ("Cache-Control", "no-store"), ("Connection", "close")]), body)


def on_request(ws, req):
    if not local(ws.remote_address): return reply(403, b"local network only")
    path = req.path.split("?")[0]; pre = f"/{KEY}/"
    if not path.startswith(pre): return reply(404, b"not found")
    name = path[len(pre):] or "index.html"
    if req.headers.get("Upgrade", "").lower() == "websocket": return None
    if name == "status": return reply(200, json.dumps(state).encode(), TYPES[".json"])
    if name == "pc":
        urls = [f"http://{a}:{PORT}/{KEY}/" for a in addresses()]; page = (HERE / "pc.html").read_text("utf-8")
        page = page.replace("%QR%", segno.make(urls[0]).svg_inline(scale=7, border=3, dark="#06222e", light="#fff") if urls else "").replace("%URL%", urls[0] if urls else "لا توجد شبكة محلية").replace("%MORE%", " · ".join(urls[1:]))
        return reply(200, page.encode(), TYPES[".html"])
    if name == "wifi_results.jsonl": return reply(200, OUT.read_bytes() if OUT.exists() else b"", "application/octet-stream")
    f = (WEB / name).resolve()
    if WEB not in f.parents or not f.is_file(): return reply(404, b"not found")
    if name == "index.html": state["phone"] = state["phone"] or not ipaddress.ip_address(ws.remote_address[0]).is_loopback
    return reply(200, f.read_bytes(), TYPES.get(f.suffix, "application/octet-stream"))


def save(record):
    with open(OUT, "a", encoding="utf-8") as f: f.write(json.dumps(record) + "\n"); f.flush(); os.fsync(f.fileno())


async def main():
    nets = load_models(); hw = computer(); save(dict(type="computer", at=time.strftime("%Y-%m-%dT%H:%M:%S%z"), **hw))

    async def handler(ws):
        path = ws.request.path.split("/")[-1]
        if path == "results":
            async for m in ws:
                r = json.loads(m); save(r)
                if r["type"] == "block": state["blocks"] += 1; state["position"] = r["position"]
                if r["type"] == "end": state["finished"].append(r["position"])
                await ws.send("saved")
            return
        async for m in ws:                                                       # path is the data set, or "heartbeat"
            ta = now(); kind, rid, n = REQ.unpack_from(m)
            if kind != DATA: await ws.send(REP.pack(kind, -1, rid, 0, 0, 0)); continue
            raw = m[REQ.size:REQ.size + n]; t0 = now(); z = nets[path].run(None, {"x": model_input(path, np.frombuffer(raw, DTYPE[path]).reshape(SHAPE[path]))})[0][0]
            k = int(z.argmax()); p = float(1 / np.exp(z - z[k]).sum()); t1 = now()
            await ws.send(REP.pack(DATA, k, rid, p, int((t0 - ta) * 1e6), int((t1 - t0) * 1e6)))

    if os.name == "nt": ctypes.windll.kernel32.SetThreadExecutionState(0x80000001)   # keep the computer awake while this runs
    async with serve(handler, "0.0.0.0", PORT, process_request=on_request, compression=None, max_size=50_000_000, ping_interval=None):
        url = f"http://127.0.0.1:{PORT}/{KEY}/pc"; print("Running. Keep this window open.\n" + url, flush=True)
        if not os.environ.get("WIFI_TEST_QUIET"): webbrowser.open(url)
        await asyncio.Future()


if __name__ == "__main__":
    try: asyncio.run(main())
    except KeyboardInterrupt: pass
