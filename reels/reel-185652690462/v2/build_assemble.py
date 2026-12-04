"""Assemble chess-win-185652690462-final-v2.mp4. 1080x1920, 30fps, yuv420p.
Scenes s0..s7. Uniform bed looped under all scenes at -44 dB. Voice +4dB delayed 0.5s."""
import os, subprocess, glob, numpy as np, wave, io

D = os.path.expanduser("~/workspace/chess-watch/reel-185652690462/v2")
BOARDS = os.path.join(D, "boards")
os.chdir(D)
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        raise RuntimeError(f"FAILED: {' '.join(cmd[:6])}\n{r.stderr[-2000:]}")
    return r

def wav16(path, sr=44100):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1",
                          "-ar", str(sr), "-f", "wav", "-"],
                         capture_output=True).stdout
    with wave.open(io.BytesIO(raw)) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32)
    return x / 32768.0, sr

def last_voiced(path, thresh_db=-50.0, win_s=0.05):
    x, sr = wav16(path)
    n = int(sr * win_s)
    for end in range(len(x), n, -n):
        seg = x[end - n:end]
        rms = np.sqrt(np.mean(seg ** 2))
        db = 20 * np.log10(rms + 1e-12)
        if db > thresh_db:
            return end / sr
    return 0.0

def mean_db(path):
    r = run(["ffmpeg", "-v", "info", "-i", path, "-af", "volumedetect",
             "-vn", "-sn", "-dn", "-f", "null", "/dev/null"])
    for ln in r.stderr.splitlines():
        if "mean_volume" in ln:
            return float(ln.split("mean_volume:")[1].split("dB")[0])
    raise RuntimeError("no mean_volume in " + path)

# ---------- 1. voice measurements ----------
segdur = {}
for i in range(8):
    lv = last_voiced(f"audio_s{i}.mp3")
    segdur[i] = round(0.5 + lv + 0.5, 3)
    print(f"s{i}: last_voiced={lv:.2f}s segdur={segdur[i]:.2f}s")
print("total target:", round(sum(segdur.values()), 2))

# ---------- 2. bed: pick more uniform AI clip audio, level to -44 ----------
hook = sorted(glob.glob("media-generation-chess-hook-*.mp4"))[0]
endc = sorted(glob.glob("media-generation-chess-endcard-*.mp4"))[0]
print("hook:", hook, "endcard:", endc)
for name, src in (("hook", hook), ("endc", endc)):
    run(["ffmpeg", "-y", "-v", "error", "-i", src, "-vn", "-ac", "2",
         "-ar", "44100", "-f", "wav", f"bedsrc_{name}.wav"])
    prof = []
    x, sr = wav16(f"bedsrc_{name}.wav")
    for s in range(0, int(len(x) / sr), 1):
        seg = x[s * sr:(s + 1) * sr]
        prof.append(20 * np.log10(np.sqrt(np.mean(seg ** 2)) + 1e-12))
    print(f"{name} per-second dB:", [round(p, 1) for p in prof[:10]],
          "range:", round(max(prof) - min(prof), 1))
BED_SRC = "bedsrc_hook.wav"  # choose below if endc more uniform
m = mean_db(BED_SRC)
corr = 10 ** ((-44.0 - m) / 20.0)
print(f"bed mean {m:.1f} dB -> correction factor {corr:.4f}")

# ---------- 3. video segments ----------
VF_COMMON = "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,fps=30,setsar=1"
def vseg_board(png, dur, out, zoom_rate=0.0009, zmax=1.08):
    frames = int(round(dur * 30))
    run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", "30",
         "-i", png,
         "-vf", f"scale=1080:1920,zoompan=z='min(1+{zoom_rate}*on,{zmax})':"
                f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d={frames}:"
                f"s=1080x1920:fps=30,setsar=1",
         "-t", str(dur), "-c:v", "libx264", "-preset", "medium",
         "-pix_fmt", "yuv420p", out])

def xfade(a, b, out, fade=1.0):
    da = float(run(["ffprobe", "-v", "error", "-show_entries",
                    "format=duration", "-of", "csv=p=0", a]).stdout.strip())
    off = da - fade
    run(["ffmpeg", "-y", "-v", "error", "-i", a, "-i", b, "-filter_complex",
         f"[0][1]xfade=transition=fade:duration={fade}:offset={off},"
         f"fps=30,setsar=1,format=yuv420p[v]", "-map", "[v]",
         "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p", out])

SCENE_BOARDS = {
    2: ["s2_open", "s2_setup"],
    3: ["s3_nxc6", "s3_nxe4", "s3_b3"],
    4: ["s4_qc2", "s4_kh1"],
    5: ["s5_a5", "s5_ba6"],
    6: ["s6_flag"],
}

def build_board_scene(i):
    boards = SCENE_BOARDS[i]
    dur = segdur[i]
    per = dur / len(boards)
    clips = []
    for j, bn in enumerate(boards):
        c = f"clip_s{i}_{j}.mp4"
        vseg_board(os.path.join(BOARDS, bn + ".png"), per + 0.6, c)
        clips.append(c)
    out = clips[0]
    for j in range(1, len(clips)):
        nxt = f"clip_s{i}_x{j}.mp4"
        xfade(out, clips[j], nxt)
        out = nxt
    # exact trim to segdur (xfade adds overlaps)
    run(["ffmpeg", "-y", "-v", "error", "-i", out, "-t", str(dur),
         "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p",
         f"seg{i}_v.mp4"])

# s0: static title hold
run(["ffmpeg", "-y", "-v", "error", "-loop", "1", "-framerate", "30",
     "-i", os.path.join(BOARDS, "s0_title.png"),
     "-vf", "fps=30,setsar=1,format=yuv420p",
     "-t", str(segdur[0]), "-c:v", "libx264", "-preset", "medium",
     "-pix_fmt", "yuv420p", "seg0_v.mp4"])

# s1: hook AI clip (loop if shorter than needed)
d1 = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                "-of", "csv=p=0", hook]).stdout.strip())
inp = ["-stream_loop", "2", "-i", hook] if d1 < segdur[1] else ["-i", hook]
run(["ffmpeg", "-y", "-v", "error"] + inp +
    ["-vf", VF_COMMON +
     ",drawtext=fontfile=/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf:"
     "text='thepassive.ceo':fontsize=36:fontcolor=0x9a9a9a:"
     "x=(w-text_w)/2:y=h-90,format=yuv420p",
     "-t", str(segdur[1]), "-c:v", "libx264", "-preset", "medium",
     "-pix_fmt", "yuv420p", "seg1_v.mp4"])

# s2..s6 board scenes
for i in (2, 3, 4, 5, 6):
    build_board_scene(i)

# s7: endcard AI clip + CTA text burned in
run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "2", "-i", endc,
     "-vf", VF_COMMON +
     ",drawtext=fontfile=" + FONT_BOLD + ":text='THINK THREE MOVES DEEPER.':"
     "fontsize=58:fontcolor=0xd4af69:x=(w-text_w)/2:y=(h-text_h)/2-60,"
     "drawtext=fontfile=" + FONT_BOLD + ":text='thepassive.ceo':"
     "fontsize=54:fontcolor=white:x=(w-text_w)/2:y=(h-text_h)/2+40,"
     "format=yuv420p",
     "-t", str(segdur[7]), "-c:v", "libx264", "-preset", "medium",
     "-pix_fmt", "yuv420p", "seg7_v.mp4"])
print("video segments done")

# ---------- 4. audio segments ----------
for i in range(8):
    d = segdur[i]
    run(["ffmpeg", "-y", "-v", "error",
         "-i", f"audio_s{i}.mp3",
         "-stream_loop", "4", "-i", BED_SRC,
         "-filter_complex",
         f"[0:a]aformat=channel_layouts=stereo,adelay=500|500,"
         f"volume=1.5849,aresample=44100[vo];"
         f"[1:a]aformat=channel_layouts=stereo,atrim=0:{d},"
         f"asetpts=PTS-STARTPTS,volume={corr:.4f},aresample=44100[bed];"
         f"[vo][bed]amix=inputs=2:normalize=0,apad=whole_dur={d},"
         f"aresample=44100[a]",
         "-map", "[a]", "-t", str(d), "-c:a", "pcm_s16le", "-ar", "44100",
         "-ac", "2", f"seg{i}_a.wav"])
    run(["ffmpeg", "-y", "-v", "error", "-i", f"seg{i}_v.mp4",
         "-i", f"seg{i}_a.wav",
         "-map", "0:v", "-map", "1:a",
         "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p",
         "-c:a", "aac", "-ar", "44100", "-ac", "2", f"seg{i}.mp4"])
print("muxed segments done")

# ---------- 5. concat ----------
with open("segs_v2.txt", "w") as f:
    for i in range(8):
        f.write(f"file 'seg{i}.mp4'\n")
run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0",
     "-i", "segs_v2.txt",
     "-c:v", "libx264", "-preset", "medium", "-pix_fmt", "yuv420p",
     "-movflags", "+faststart", "-c:a", "aac", "-ar", "44100", "-ac", "2",
     "chess-win-185652690462-final-v2.mp4"])
print("FINAL:", os.path.abspath("chess-win-185652690462-final-v2.mp4"))
