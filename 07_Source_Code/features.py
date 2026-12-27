"""Log-mel input for the speech models. Same computation as the training code (prep_speech.py), including the float16 rounding."""
import numpy as np

SR, N, H, M = 16000, 400, 160, 40


def _filters():
    mel = lambda f: 2595 * np.log10(1 + f / 700)
    p = 700 * (10 ** (np.linspace(mel(20), mel(7600), M + 2) / 2595) - 1); f = np.linspace(0, SR / 2, 257)
    return np.stack([np.clip(np.minimum((f - p[i]) / (p[i + 1] - p[i]), (p[i + 2] - f) / (p[i + 2] - p[i + 1])), 0, None) for i in range(M)]).astype("f4")


FB_T, WIN = _filters().T.copy(), np.hanning(N).astype("f4")


def logmel(audio):
    x = np.asarray(audio, "f4") / 32768
    fr = np.lib.stride_tricks.sliding_window_view(x, N)[::H] * WIN
    return np.log(np.abs(np.fft.rfft(fr, 512)) ** 2 @ FB_T + 1e-6).astype("f2").astype("f4")


def model_input(dataset, raw):
    """raw: one item as stored in the data file (or received from the network) -> array of shape [1, time, channels]."""
    return logmel(raw)[None] if dataset == "speech" else raw[None]


SHAPE = {"wisdm": (200, 6), "ucihar": (128, 9), "speech": (16000,)}
DTYPE = {"wisdm": "<f4", "ucihar": "<f4", "speech": "<i2"}
PAYLOAD = {k: int(np.prod(SHAPE[k])) * np.dtype(DTYPE[k]).itemsize for k in SHAPE}   # 4800, 4608, 32000 bytes
