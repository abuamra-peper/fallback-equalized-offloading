"""Build <ds>_test_X.npy and <ds>_test_meta.npz for the final runs. Opens test people, so it is run once, after gates G4 and G5.
Usage: prepare_test_data.py wisdm|ucihar TEST_NPZ OUT_DIR    (TEST_NPZ from training/prep_sensor.py --split test)
       prepare_test_data.py speech RAW_DIR OUT_DIR           (official testing_list.txt, raw 16-bit audio)"""
import collections, hashlib, pathlib, sys, wave
import numpy as np

ds, src, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
if ds == "speech":
    raw = pathlib.Path(src); clips = sorted((raw / "testing_list.txt").read_text().split()); words = sorted({c.split("/")[0] for c in (raw / "validation_list.txt").read_text().split()}); assert len(words) == 35
    X = np.zeros((len(clips), 16000), "<i2")
    for i, rel in enumerate(clips):
        w = wave.open(str(raw / rel)); assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
        a = np.frombuffer(w.readframes(16000), "<i2"); X[i, :len(a)] = a
    spk = [c.split("/")[1].split("_nohash_")[0] for c in clips]; ids = {s: i for i, s in enumerate(sorted(set(spk)))}
    y, s = np.array([words.index(c.split("/")[0]) for c in clips]), np.array([ids[k] for k in spk])
else: d = np.load(src); X, y, s = d["X"], d["y"], d["s"]
g = collections.defaultdict(list)
for i, x in enumerate(X): g[hashlib.md5(x.tobytes()).hexdigest()].append(i)
dup = [v for v in g.values() if len(v) > 1]
np.save(out / f"{ds}_test_X.npy", X); np.savez(out / f"{ds}_test_meta.npz", y=y, s=s)
print(ds, "items", len(X), "people", len(set(s)), "classes", len(set(y)), "groups of identical inputs", len(dup), "with different labels", sum(len(set(y[v])) > 1 for v in dup), "across people", sum(len(set(s[v])) > 1 for v in dup))
