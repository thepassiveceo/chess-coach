import subprocess, numpy as np, sys
def load(f):
    p = subprocess.run(["ffmpeg","-v","error","-i",f,"-ac","1","-ar","16000","-f","f32le","-"], capture_output=True)
    return np.frombuffer(p.stdout, dtype=np.float32)
def median_f0(x, sr=16000):
    frame, hop = int(sr*0.05), int(sr*0.025)
    f0s = []
    for s in range(0, len(x)-frame, hop):
        seg = x[s:s+frame]
        if np.sqrt(np.mean(seg**2)) < 0.02: continue
        seg = seg - seg.mean()
        ac = np.correlate(seg, seg, mode="full")[frame-1:]
        ac /= (ac[0] + 1e-12)
        lo, hi = int(sr/300), int(sr/60)
        lag = np.argmax(ac[lo:hi]) + lo
        if ac[lag] > 0.5: f0s.append(sr/lag)
    return float(np.median(f0s)) if f0s else 0.0
for f in ["c_title.mp3","c1_best.mp3","c1_played.mp3","c2_best.mp3","c2_played.mp3","c3_best.mp3","c3_played.mp3","c4_best.mp3","c4_played.mp3","c_end.mp3"]:
    print(f, "median F0 =", round(median_f0(load(f)),1), "Hz  (Daniel band 93-183)")
