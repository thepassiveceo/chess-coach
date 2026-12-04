"""Build v3 reel: segments -> voice -> final mix. Run from the v3 dir."""
import os, subprocess, wave, struct, json
import numpy as np

D = os.path.expanduser("~/workspace/chess-watch/reel-185607370932/v3")
FR = os.path.join(D, "frames"); AU = os.path.join(D, "audio")
SG = os.path.join(D, "segs"); VC = os.path.join(D, "voice")
WK = os.path.join(D, "work")
for p in (SG, VC): os.makedirs(p, exist_ok=True)
NAMES = ["t0", "h1", "b1", "b2", "b3", "b4", "b5", "b6",
         "b7", "b8", "b9", "b10", "b11", "b12", "e1"]
HOOK = os.path.join(WK, "media-generation-hook-king-walk-0-ada4b4ae-2e07-43a3-a8d1-e15d488083b7.mp4")
ENDC = os.path.join(WK, "media-generation-endcard-king-0-c76cc4be-4053-4961-9031-c66b0d9e054a.mp4")
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"


def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        print("FAILED:", " ".join(cmd[:6]), "...")
        print(r.stderr[-1500:])
        raise SystemExit(1)


def read_mono(mp3):
    tmp = os.path.join(WK, "_m.wav")
    run(["ffmpeg", "-v", "error", "-y", "-i", mp3, "-ar", "44100", "-ac", "1", tmp])
    w = wave.open(tmp); n = w.getnframes()
    x = np.array(struct.unpack("<%dh" % n, w.readframes(n)),
                 dtype=np.float64) / 32768.0
    w.close(); return x, w.getframerate()


def last_voiced(x, sr, thresh_db=-50, win_ms=50):
    wlen = int(sr * win_ms / 1000); thr = 10 ** (thresh_db / 20)
    for i in range(len(x) // wlen - 1, -1, -1):
        seg = x[i * wlen:(i + 1) * wlen]
        if np.sqrt(np.mean(seg ** 2)) > thr:
            return (i + 1) * wlen / sr
    return 0.0


segdur = {}
for nm in NAMES:
    x, sr = read_mono(os.path.join(AU, nm + ".mp3"))
    segdur[nm] = 0.5 + last_voiced(x, sr) + 0.5
json.dump(segdur, open(os.path.join(WK, "segdur.json"), "w"), indent=1)
print("segdurs:", {k: round(v, 2) for k, v in segdur.items()},
      "total=%.1f" % sum(segdur.values()), flush=True)

# ---- video segments ----
for nm in NAMES:
    out = os.path.join(SG, nm + ".mp4")
    sd = segdur[nm]; fr = int(round(sd * 30))
    if nm in ("h1", "e1"):
        src = HOOK if nm == "h1" else ENDC
        vf = ("scale=1080:1920:force_original_aspect_ratio=increase,"
              "crop=1080:1920,fps=30,setsar=1,"
              "drawtext=fontfile=%s:text='thepassive.ceo':fontsize=34:"
              "fontcolor=0x787878:x=(w-text_w)/2:y=h-80" % FONT)
        cmd = ["ffmpeg", "-v", "error", "-y"]
        if nm == "h1":  # 10s clip -> 11.05s: slow 10%% (imperceptible), no loop seam
            cmd += ["-i", src]
            vf = "setpts=1.105*PTS," + vf
        else:
            cmd += ["-i", src]
        cmd += ["-vf", vf, "-t", "%.3f" % sd, "-frames:v", str(fr),
                "-c:v", "libx264", "-preset", "medium", "-crf", "14",
                "-pix_fmt", "yuv420p", "-r", "30", "-an", out]
    else:
        vf = ("scale=2160:3840,zoompan=z='1+0.06*on/%d':d=%d:"
              "x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=30,"
              "setsar=1" % (fr, fr))
        cmd = ["ffmpeg", "-v", "error", "-y", "-loop", "1", "-framerate", "30",
               "-i", os.path.join(FR, nm + ".png"), "-vf", vf,
               "-frames:v", str(fr), "-t", "%.3f" % sd,
               "-c:v", "libx264", "-preset", "medium", "-crf", "14",
               "-pix_fmt", "yuv420p", "-r", "30", "-an", out]
    run(cmd)
    print("seg video", nm, "%.2fs" % sd, flush=True)

# ---- voice pieces: aformat stereo BEFORE adelay; +4dB after; pad to segdur ----
for nm in NAMES:
    out = os.path.join(VC, nm + ".wav")
    sd = segdur[nm]
    af = ("aformat=channel_layouts=stereo,adelay=500|500,volume=1.5849,"
          "apad=whole_dur=%.3f,aresample=44100,aformat=channel_layouts=stereo" % sd)
    run(["ffmpeg", "-v", "error", "-y", "-i", os.path.join(AU, nm + ".mp3"),
         "-af", af, "-t", "%.3f" % sd, "-ar", "44100", "-ac", "2", out])
    print("voice", nm, flush=True)

# ---- final assembly ----
TOTAL = sum(segdur.values())
inputs = []
for nm in NAMES: inputs += ["-i", os.path.join(SG, nm + ".mp4")]
for nm in NAMES: inputs += ["-i", os.path.join(VC, nm + ".wav")]
inputs += ["-i", os.path.join(WK, "bed_raw.wav")]
nv, na = len(NAMES), len(NAMES)
v_ins = "".join("[%d:v]" % i for i in range(nv))
a_ins = "".join("[%d:a]" % (nv + i) for i in range(na))
bed_i = nv + na
fc = (v_ins + "concat=n=%d:v=1:a=0[vcat];" % nv +
      a_ins + "concat=n=%d:v=0:a=1[voice];" % na +
      "[%d:a]volume=0.0537,aloop=loop=-1:size=264600,atrim=0:%.3f,"
      "aresample=44100,aformat=channel_layouts=stereo[bed];" % (bed_i, TOTAL) +
      "[voice][bed]amix=inputs=2:normalize=0,atrim=0:%.3f,"
      "aresample=44100,aformat=channel_layouts=stereo[aout]" % TOTAL)
final = os.path.join(D, "chess-win-185607370932-final-v3.mp4")
run(["ffmpeg", "-v", "error", "-y"] + inputs +
    ["-filter_complex", fc, "-map", "[vcat]", "-map", "[aout]",
     "-c:v", "libx264", "-preset", "medium", "-crf", "18",
     "-pix_fmt", "yuv420p", "-movflags", "+faststart",
     "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2",
     "-t", "%.3f" % TOTAL, final])
print("FINAL:", final, "total=%.1fs" % TOTAL, flush=True)
