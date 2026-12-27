import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1])); sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import numpy as np, analysis as A


def test_holm_known(): assert np.allclose(A.holm([.01, .04, .03, .005]), [.03, .06, .06, .02])
def test_boot_estimate_and_identity():
    g = np.random.default_rng(0); n = g.poisson(20, (5, 15)).astype(float); W = A.draws(5, 15, 1, 500); e, v = A.boot(2 * n, n, W); assert e == 2 and np.allclose(v, 2)
def test_boot_matches_loop():
    g = np.random.default_rng(1); x, n = g.normal(size=(5, 9)), g.poisson(9, (5, 9)) + 1.; W = A.draws(5, 9, 2, 20); _, v = A.boot(x, n, W)
    for b in range(20):
        r, p = np.repeat(np.arange(5), W[0][b].astype(int)), np.repeat(np.arange(9), W[1][b].astype(int)); assert np.isclose(v[b], x[np.ix_(r, p)].sum() / n[np.ix_(r, p)].sum())
def test_labels():
    s = np.random.default_rng(2).normal(size=20000); assert [A.label(m, m + k * s) for m, k in ((2, .3), (-2, .3), (0, .3), (.8, .2), (2, 2), (.95, .01))] == ["win", "loss", "tie", "unresolved", "unresolved", "tie"]
def test_p_agrees_with_interval():
    g = np.random.default_rng(3)
    for m in np.linspace(0, 4, 41): v = g.normal(m, 1, 10000); assert abs(A.p_dir(v) - .05) < .004 or (A.p_dir(v) < .05) == (A.ci(v)[0] > 0)
def test_tail_weights():
    x = [np.full(10, i, float) for i in range(5)]; e, v, w = A.tail(x); assert len(v) == 126 and np.isclose(w.sum(), 1) and e == 4 and np.isclose(w[v == 0].sum(), 1 / 5 ** 5)
