"""Random-weight ONNX models with the layer shapes of the real tiers, for timing only until the trained models arrive. Batch norm is
folded into the convolutions, as ONNX Runtime does. Usage: standin_models.py OUT_DIR"""
import pathlib, sys
import numpy as np, onnx
from onnx import TensorProto as T, helper as h, numpy_helper as nh


class G:
    def __init__(s, t, c, k, seed): s.n, s.w, s.r, s.i, s.t, s.c, s.k = [], [], np.random.default_rng(seed), 0, t, c, k; s.x = s.op("Transpose", ["x"], perm=[0, 2, 1])
    def op(s, kind, inp, **a): s.i += 1; o = f"v{s.i}"; s.n.append(h.make_node(kind, inp, [o], **a)); return o
    def p(s, *shape): s.i += 1; o = f"w{s.i}"; s.w.append(nh.from_array((s.r.normal(size=shape) * .1).astype("f4"), o)); return o
    def conv(s, x, i, o, k, st=1, g=1): return s.op("Conv", [x, s.p(o, i // g, k), s.p(o)], kernel_shape=[k], strides=[st], pads=[k // 2] * 2, group=g)
    def relu(s, x): return s.op("Relu", [x])
    def ds(s, x, i, o, st): return s.relu(s.conv(s.relu(s.conv(x, i, i, 7, st, i)), i, o, 1))
    def res(s, x, i, o, st): return s.relu(s.op("Add", [s.conv(s.relu(s.conv(x, i, o, 7, st)), o, o, 5), s.conv(x, i, o, 1, st)]))
    def done(s, x, w, path):
        x = s.op("Flatten", [s.op("GlobalAveragePool", [x])]); s.n.append(h.make_node("Gemm", [x, s.p(w, s.k), s.p(s.k)], ["logits"]))
        g = h.make_graph(s.n, "standin", [h.make_tensor_value_info("x", T.FLOAT, ["N", s.t, s.c])], [h.make_tensor_value_info("logits", T.FLOAT, ["N", s.k])], s.w)
        m = h.make_model(g, opset_imports=[h.make_opsetid("", 17)], ir_version=9); onnx.checker.check_model(m); path.parent.mkdir(parents=True, exist_ok=True); onnx.save(m, path)


for ds, t, c, k in (("wisdm", 200, 6, 18), ("speech", 98, 40, 35), ("ucihar", 128, 9, 6)):
    d = pathlib.Path(sys.argv[1]) / ds / "seed1"
    g = G(t, c, k, 1); w = (24, 40, 48, 56) if ds == "speech" else (20, 40, 56, 62)
    x = g.relu(g.conv(g.x, c, w[0], *((1, 1) if ds == "speech" else (7, 2))))
    for i in range(3): x = g.ds(x, w[i], w[i + 1], 2 if i < 2 else 1)
    g.done(x, w[3], d / "local.onnx")
    for name, L in (("edge", ((c, 32, 2), (32, 48, 2), (48, 64, 2))), ("cloud", ((c, 48, 2), (48, 96, 2), (96, 96, 1), (96, 144, 2), (144, 144, 1)))):
        g = G(t, c, k, 2); x = g.x
        for a, b, st in L: x = g.res(x, a, b, st)
        g.done(x, L[-1][1], d / f"{name}.onnx")
