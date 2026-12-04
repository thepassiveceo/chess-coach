"""Final assembly only: concat 15 seg videos + 15 voice wavs + bed -> final mix."""
import os, subprocess, json

D = os.path.expanduser("~/workspace/chess-watch/reel-185607370932/v3")
SG = os.path.join(D, "segs"); VC = os.path.join(D, "voice"); WK = os.path.join(D, "work")
NAMES = ["t0", "h1", "b1", "b2", "b3", "b4", "b5", "b6",
         "b7", "b8", "b9", "b10", "b11", "b12", "e1"]
segdur = json.load(open(os.path.join(WK, "segdur.json")))
TOTAL = sum(segdur[n] for n in NAMES)
print("TOTAL=%.3f" % TOTAL, flush=True)

inputs = []
for nm in NAMES: inputs += ["-i", os.path.join(SG, nm + ".mp4")]
for nm in NAMES: inputs += ["-i", os.path.join(VC, nm + ".wav")]
inputs += ["-i", os.path.join(WK, "bed_raw.wav")]
nv = len(NAMES)
v_ins = "".join("[%d:v]" % i for i in range(nv))
a_ins = "".join("[%d:a]" % (nv + i) for i in range(nv))
bed_i = 2 * nv
fc = (v_ins + "concat=n=%d:v=1:a=0[vcat];" % nv +
      a_ins + "concat=n=%d:v=0:a=1[voice];" % nv +
      "[%d:a]volume=0.0537,aloop=loop=-1:size=264600,atrim=0:%.3f,"
      "aresample=44100,aformat=channel_layouts=stereo[bed];" % (bed_i, TOTAL) +
      "[voice][bed]amix=inputs=2:normalize=0,atrim=0:%.3f,"
      "aresample=44100,aformat=channel_layouts=stereo[aout]" % TOTAL)
final = os.path.join(D, "chess-win-185607370932-final-v3.mp4")
if os.path.exists(final): os.remove(final)
r = subprocess.run(
    ["ffmpeg", "-y"] + inputs +
    ["-filter_complex", fc, "-map", "[vcat]", "-map", "[aout]",
     "-c:v", "libx264", "-preset", "medium", "-crf", "18",
     "-pix_fmt", "yuv420p", "-movflags", "+faststart",
     "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2",
     "-t", "%.3f" % TOTAL, final],
    capture_output=True, text=True)
print("returncode:", r.returncode, flush=True)
print(r.stderr[-2000:], flush=True)
print("FINAL:", final, "exists:", os.path.exists(final), flush=True)
