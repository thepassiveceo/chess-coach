import os, subprocess, wave, struct
import numpy as np

D = os.path.expanduser("~/workspace/chess-watch/reel-185607370932/v3/audio")
names = ["t0","h1","b1","b2","b3","b4","b5","b6","b7","b8","b9","b10","b11","b12","e1"]

def wav_of(mp3):
    out = mp3.replace(".mp3","_q.wav")
    subprocess.run(["ffmpeg","-v","error","-y","-i",mp3,"-ar","44100","-ac","1",out],
                   check=True)
    return out

def read_wav(p):
    w = wave.open(p)
    n = w.getnframes(); sr = w.getframerate()
    raw = w.readframes(n); w.close()
    fmt = "<%dh" % n
    return np.array(struct.unpack(fmt, raw), dtype=np.float64)/32768.0, sr

def last_voiced(x, sr, thresh_db=-50, win_ms=50):
    wlen = int(sr*win_ms/1000)
    thr = 10**(thresh_db/20)
    nwin = len(x)//wlen
    for i in range(nwin-1, -1, -1):
        seg = x[i*wlen:(i+1)*wlen]
        rms = np.sqrt(np.mean(seg**2))
        if rms > thr:
            return (i+1)*wlen/sr
    return 0.0

def ac_f0(x, sr, fmin=60, fmax=300):
    # voiced middle section only
    n = len(x)
    seg = x[int(n*0.15):int(n*0.85)]
    win = int(sr*0.03)
    f0s = []
    step = win
    for s in range(0, len(seg)-win, step):
        fr = seg[s:s+win] * np.hanning(win)
        if np.sqrt(np.mean(fr**2)) < 0.02: continue
        ac = np.correlate(fr, fr, mode="full")[win-1:]
        ac /= (ac[0] + 1e-12)
        lo, hi = int(sr/fmax), int(sr/fmin)
        if hi >= len(ac): continue
        k = lo + np.argmax(ac[lo:hi])
        if ac[k] < 0.35: continue
        f0s.append(sr/k)
    return float(np.median(f0s)) if f0s else 0.0

print(f"{'scene':>5} {'dur':>7} {'last_voiced':>11} {'segdur':>7} {'f0_ac':>8}  band93-183")
tot = 0.0
for nm in names:
    mp3 = os.path.join(D, nm+".mp3")
    wav = wav_of(mp3)
    x, sr = read_wav(wav)
    dur = len(x)/sr
    lv = last_voiced(x, sr)
    seg = 0.5 + lv + 0.5
    f0 = ac_f0(x, sr)
    ok = "OK" if 93 <= f0 <= 183 else "CHECK"
    print(f"{nm:>5} {dur:7.2f} {lv:11.2f} {seg:7.2f} {f0:8.1f}  {ok}")
    tot += seg
print("estimated total (sum segdur): %.1f s" % tot)
