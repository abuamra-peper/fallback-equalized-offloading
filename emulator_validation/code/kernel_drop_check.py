"""Post hoc: kernel-side drop counter at the highest planned load (10 s, other cores busy)."""
from harness import *
e = Emulator([x for k in range(4) for x in link(k, rate=20e6 if k < 2 else 100e6, delay=5 if k < 2 else 20, queue=256000)], 40, "K")
burn = [subprocess.Popen(["taskset", "-c", str(c), "python3", "-c", "while True: pass"]) for c in (0, 2, 3)]
try: (s, r), = probes(e, [("dev", "cloud", 5001, 1500, 27500, 8000, "poisson", 22, 4)], "K", tail=1)
finally:
    for b in burn: b.kill()
st = e.stop(); l = st["links"][0]
print(json.dumps(dict(sent=len(s), read_by_emulator=l["in"], received=len(r), queue_drops=l["drop_queue"], kernel_dropped=st["kernel_dropped"], write_fail=st["write_fail"])))
