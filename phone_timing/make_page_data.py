"""Build the data file of the phone timing page: the local models (seed 1), synthetic inputs, and reference outputs for a correctness check.
Usage: make_page_data.py MODELS_DIR SOURCE_CODE_DIR OUT_JSON
The inputs are synthetic (sine waves plus noise, at the scale of the real sensors), so that no data set is redistributed.
The networks do the same operations for any input, so time does not depend on whether the input is real."""
import base64, hashlib, json, pathlib, sys
import numpy as np, onnxruntime as ort
models, src, out = pathlib.Path(sys.argv[1]), sys.argv[2], sys.argv[3]
sys.path.insert(0, src)
from features import SHAPE, model_input

N = 16                                                                   # different inputs per data set, used in turn
ASSUMED = {"wisdm/local": 50, "speech/local": 40, "ucihar/local": 40, "wisdm/local-small": 14, "speech/local-small": 15,
           "wisdm/local-large": 235, "speech/local-large": 275, "speech/local-BC": [190, 400]}   # ms, protocol Sections 7 and 14
SCALE = {"wisdm": 5.0, "ucihar": 0.5, "speech": 3000.0}
rng = np.random.default_rng(20261227)
b64 = lambda b: base64.b64encode(b).decode()


def synthetic(ds):
    shape = SHAPE[ds]; t = np.arange(shape[0])[:, None]; c = shape[1] if len(shape) > 1 else 1
    f = rng.uniform(.002, .05, (3, c)); p = rng.uniform(0, 6.28, (3, c)); a = rng.uniform(.2, 1, (3, c))
    x = (a[:, None] * np.sin(6.2832 * f[:, None] * t + p[:, None])).sum(0) + .2 * rng.standard_normal((shape[0], c))
    x = x * SCALE[ds]
    return x[:, 0].round().astype("<i2") if ds == "speech" else x.astype("<f4")


X = {ds: np.stack([synthetic(ds) for _ in range(N)]) for ds in SHAPE}
o = ort.SessionOptions(); o.intra_op_num_threads = o.inter_op_num_threads = 1
ms = []
for name, assumed in ASSUMED.items():
    ds, tier = name.split("/"); raw = (models / ds / "seed1" / f"{tier}.onnx").read_bytes()
    s = ort.InferenceSession(raw, o, providers=["CPUExecutionProvider"])
    ref = [[round(float(v), 5) for v in s.run(None, {"x": model_input(ds, x)})[0][0]] for x in X[ds]]
    ms.append(dict(name=name, dataset=ds, assumed_ms=assumed, sha256=hashlib.sha256(raw).hexdigest(), onnx=b64(raw), ref=ref))
json.dump(dict(inputs={ds: dict(shape=list(SHAPE[ds]), n=N, data=b64(X[ds].tobytes())) for ds in X}, models=ms), open(out, "w"))
print({m["name"]: m["sha256"][:8] for m in ms})
