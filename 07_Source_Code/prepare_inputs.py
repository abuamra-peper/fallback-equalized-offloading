"""Turn data and out-of-fold predictions into the files run.py reads.
Usage: prepare_inputs.py DATASET DEV_NPZ OUT_DIR MODEL_SEED oof.npz                    (final models)
       prepare_inputs.py DATASET DEV_NPZ OUT_DIR MODEL_SEED LOCAL.npz EDGE.npz CLOUD.npz  (pilot predictions)
Writes <ds>_dev_X.npy, <ds>_dev_meta.npz (label, person), <ds>_oof_local_seedK.npy, <ds>_oof_pred_seedK.npy (class per tier), <ds>_cal_seedK.json"""
import json, pathlib, sys
import numpy as np
import calibrate

ds, dev, out, seed, files = sys.argv[1], np.load(sys.argv[2]), pathlib.Path(sys.argv[3]), sys.argv[4], [np.load(f) for f in sys.argv[5:]]
if len(files) == 1: z = [files[0]["logits_" + k] for k in ("local", "edge", "cloud")]
else: z = [f["logits"] for f in files]; assert all((f["y"] == files[0]["y"]).all() and (f["s"] == files[0]["s"]).all() for f in files)
y, s, X = files[0]["y"], files[0]["s"], dev["X"]; assert len(X) == len(y)
if "y" in dev: assert (dev["y"] == y).all() and (dev["s"] == s).all()
np.save(out / f"{ds}_dev_X.npy", X); np.savez(out / f"{ds}_dev_meta.npz", y=y, s=s)
np.save(out / f"{ds}_oof_local_seed{seed}.npy", z[0]); np.save(out / f"{ds}_oof_pred_seed{seed}.npy", np.stack([v.argmax(1) for v in z], 1).astype("i2"))
cal = calibrate.fit(*z, y); json.dump(cal, open(out / f"{ds}_cal_seed{seed}.json", "w"))
print(ds, "rows", len(y), "T", round(cal["temperature"], 3), "accuracy", [round(a, 4) for a in cal["accuracy"]],
      "gain edge/cloud at confidence quantiles 5,25,50,75,95%:", [[round(float(np.interp(np.interp(q, calibrate.GRID, cal["confidences"]), calibrate.GRID, g)), 3) for q in (.05, .25, .5, .75, .95)] for g in cal["gain"][1:]])
