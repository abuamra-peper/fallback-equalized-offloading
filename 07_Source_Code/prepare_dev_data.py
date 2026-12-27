"""Build data/<dataset>_dev.npz with development people only.
Usage: prepare_dev_data.py wisdm|ucihar PREP_NPZ OUT_DIR     (PREP_NPZ from pilot prep.py)
       prepare_dev_data.py speech RAW_DIR OUT_DIR            (validation speakers, raw 16-bit audio)
Row order equals the pilot's out-of-fold files, so row i of X belongs to row i of the logits."""
import pathlib, sys, wave
import numpy as np

ds, src, out = sys.argv[1], sys.argv[2], pathlib.Path(sys.argv[3])
if ds == "speech":
    raw = pathlib.Path(src); val = sorted((raw / "validation_list.txt").read_text().split())
    X = np.zeros((len(val), 16000), "<i2")
    for i, rel in enumerate(val):
        w = wave.open(str(raw / rel)); assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (16000, 1, 2)
        a = np.frombuffer(w.readframes(16000), "<i2"); X[i, :len(a)] = a
    np.savez(out / "speech_dev.npz", X=X, clip=np.array(val))
else:
    d = np.load(src)
    if ds == "wisdm":
        subs = np.array(sorted(set(d["s"]))); test = np.random.default_rng(20261222).choice(subs, 15, replace=False); m = ~np.isin(d["s"], test)
    else:
        m = d["official"] == 0
    np.savez(out / f"{ds}_dev.npz", X=d["X"][m], y=d["y"][m], s=d["s"][m])
