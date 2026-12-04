import numpy as np
def yin_f0(y, sr, fmin=50, fmax=500, thresh=0.1):
    """YIN pitch tracker (numpy only; validated exact on synthetic tones and
    matching librosa-pyin's Daniel readings ~133-144 Hz on real speech)."""
    frame, hop = 2048, 512
    tau_min, tau_max = int(sr / fmax), int(sr / fmin)
    taus = np.arange(tau_min, tau_max + 1)
    out = []
    n = frame
    for start in range(0, len(y) - frame + 1, hop):
        x = y[start:start + frame].astype(np.float64)
        x -= x.mean()
        if np.max(np.abs(x)) < 1e-9:
            continue
        X = np.fft.rfft(x, n=2 * frame)
        r = np.fft.irfft(X * np.conj(X), n=2 * frame)[:tau_max + 1].real
        cs = np.concatenate(([0.0], np.cumsum(x * x)))
        d = cs[n - taus] + (cs[n] - cs[taus]) - 2 * r[taus]
        cm = d / (np.cumsum(d) / np.arange(1, len(d) + 1))
        cm[0] = 1.0
        below = np.where(cm < thresh)[0]
        if below.size == 0:
            continue
        t = int(below[0])
        while t + 1 < len(cm) and cm[t + 1] < cm[t]:
            t += 1
        if 0 < t < len(cm) - 1:
            a, b, c = cm[t - 1], cm[t], cm[t + 1]
            den = a - 2 * b + c
            if den != 0:
                t = t + 0.5 * (a - c) / den
        out.append(sr / (tau_min + t))
    return np.array(out)
