"""Look-up tables for the simulator: answers of every model on every test item, logits of all local models, refitted calibration, server times.
answers.py MODELS DATA TUNING_RUNS SUMMARIES OUT      TUNING_RUNS is 10_Tuning, with the logs in <dataset>/runs/"""
import glob, json, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np, onnxruntime as ort
import calibrate
from features import model_input

models, data, tune, summ, out = map(pathlib.Path, sys.argv[1:6])


def logits(k):
    ds, s, m = k; o = ort.SessionOptions(); o.intra_op_num_threads = o.inter_op_num_threads = 1; net = ort.InferenceSession(str(models / ds / f"seed{s}" / f"{m}.onnx"), o, providers=["CPUExecutionProvider"])
    X = np.load(data / f"{ds}_test_X.npy", mmap_mode="r"); return k, np.array([net.run(None, {"x": model_input(ds, np.asarray(x))})[0][0] for x in X], "f4")


if __name__ == "__main__":
    logs = {(ds, j): sorted(glob.glob(str(tune / ds / "runs" / f"{ds}_MIX_B4.c*.server{j}.npz")))[:30] for ds in ("wisdm", "speech") for j in (1, 2)}
    for k, f in logs.items(): assert f, f"no tuning logs of server {k[1]} in {tune / k[0] / 'runs'}"
    out.mkdir(exist_ok=True, parents=True); A = {k: v for k, v in np.load(summ / "test_predictions.npz").items()}
    K = [(ds, s, m) for ds, L in (("wisdm", ("local", "local-small", "local-large")), ("speech", ("local", "local-small", "local-large", "local-BC"))) for s in range(1, 6) for m in L]
    with ProcessPoolExecutor(4) as ex:
        for (ds, s, m), z in ex.map(logits, K):
            A[f"{ds}_seed{s}_{m}_logits"] = z; p = z.argmax(1).astype("i2")
            if m == "local": assert (p == A[f"{ds}_seed{s}_local"]).all()
            A[f"{ds}_seed{s}_{m}"] = p
            if m != "local":
                q = np.load(models / ds / f"seed{s}" / "oof.npz"); l = "logits_edge" if m == "local-large" else "logits_" + m.replace("-", "_")
                json.dump(calibrate.fit(*(q[n].astype("f8") for n in (l, "logits_edge", "logits_cloud")), q["y"]), open(out / f"{ds}_{m}_cal_seed{s}.json", "w"))
    np.savez(out / "test_answers.npz", **A)
    np.savez(out / "service_times.npz", **{f"{ds}_{j}": np.concatenate([(lambda l: l[:, 3] - l[:, 2])(np.load(f)["log"]) for f in F]) for (ds, j), F in logs.items()})
