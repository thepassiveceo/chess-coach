"""Pitch QC for Daniel voice: median F0 via autocorrelation, numpy-only.
Daniel band: 93-183 Hz. Exit 0 if all pass, 1 if any fail."""
import sys, glob
import numpy as np

def wav_f0(path, sr=44100, fmin=60, fmax=400):
    import subprocess, wave, io
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path,
                          "-ac", "1", "-ar", str(sr), "-f", "wav", "-"],
                         capture_output=True).stdout
    with wave.open(io.BytesIO(raw)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
    x = x / max(1e-9, np.abs(x).max())
    N = int(sr * 0.03)  # 30ms windows
    hop = int(sr * 0.01)
    med = []
    for s in range(0, len(x) - N, hop):
        fr = x[s:s + N] * np.hanning(N)
        if np.abs(fr).max() < 0.02:
            continue
        ac = np.correlate(fr, fr, mode="full")[N - 1:]
        lo, hi = int(sr / fmax), int(sr / fmin)
        if hi >= len(ac):
            continue
        seg = ac[lo:hi]
        peak = lo + int(np.argmax(seg))
        if seg[peak - lo] < 0.3 * ac[0]:
            continue
        med.append(sr / peak)
    return np.median(med) if med else 0.0

ok = True
for p in sorted(glob.glob("audio_s*.mp3")):
    f0 = wav_f0(p)
    status = "PASS" if 93 <= f0 <= 183 else "FAIL"
    if status == "FAIL":
        ok = False
    print(f"{p}: median F0 = {f0:.1f} Hz [{status}]")
sys.exit(0 if ok else 1)
