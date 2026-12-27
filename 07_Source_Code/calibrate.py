"""Everything the policies learn offline, from out-of-fold development predictions only: temperature, gain curves, tier accuracies."""
import numpy as np

GRID = np.linspace(0, 1, 201)


def softmax(z, T=1.0):
    z = np.asarray(z, "f8") / T; e = np.exp(z - z.max(-1, keepdims=True)); return e / e.sum(-1, keepdims=True)


def fit_temperature(z, y):
    """Temperature that minimises negative log-likelihood (golden-section search on log T)."""
    f = lambda a: -np.log(softmax(z, np.exp(a))[np.arange(len(y)), y] + 1e-12).mean()
    lo, hi, g = np.log(.2), np.log(10), (5 ** .5 - 1) / 2
    a, b = hi - g * (hi - lo), lo + g * (hi - lo); fa, fb = f(a), f(b)
    for _ in range(40):
        if fa < fb: hi, b, fb = b, a, fa; a = hi - g * (hi - lo); fa = f(a)
        else: lo, a, fa = a, b, fb; b = lo + g * (hi - lo); fb = f(b)
    return float(np.exp((lo + hi) / 2))


def fit_gain(c, local_ok, tier_ok, width=.05):
    """Expected gain in correctness as a function of calibrated confidence: kernel average over confidence ranks,
    stored on a fixed grid. width is the kernel standard deviation as a share of the data."""
    o = np.argsort(c, kind="stable"); u = (np.arange(len(c)) + .5) / len(c); d = (tier_ok.astype("f8") - local_ok)[o]
    q = np.interp(GRID, c[o], u); out = np.empty(len(GRID))
    for i, v in enumerate(q): w = np.exp(-.5 * ((u - v) / width) ** 2); out[i] = (w * d).sum() / w.sum()
    return out


def fit(z_local, z_edge, z_cloud, y):
    ok = [z.argmax(1) == y for z in (z_local, z_edge, z_cloud)]; T = fit_temperature(z_local, y); c = softmax(z_local, T).max(1)
    return dict(temperature=T, accuracy=[float(k.mean()) for k in ok], gain=[None] + [fit_gain(c, ok[0], k).tolist() for k in ok[1:]], confidences=np.quantile(c, GRID).tolist())
