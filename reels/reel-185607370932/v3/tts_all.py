import subprocess, os
EL = os.path.expanduser("~/workspace/custom-connectors/custom.legacy-elevenlabs/bin/el")
ENV = dict(os.environ, PYTHONPATH="/opt/hatch/workflow-skills/custom-connector-setup/bin")
VOICE = "onwK4e9ZLuTAKqWW03F9"
OUT = os.path.expanduser("~/workspace/chess-watch/reel-185607370932/v3/audio")
os.makedirs(OUT, exist_ok=True)
TEXTS = {
 "t0": "The king walked up. Like he owned the board.",
 "h1": "Maurice is black, rated twelve ninety. Move forty-six... White resigns. This is the story of a king who refused to stay home.",
 "b1": "Move two. White brings the queen out early. Too early. The engine calls it an inaccuracy.",
 "b2": "Maurice stays calm. Knight to f-six. He develops... and hits the queen with tempo.",
 "b3": "Move eleven. Pawn to b-five. Queenside expansion. Then long castle. Opposite sides now. Battle lines drawn.",
 "b4": "Move twenty. White's rook steps to a-five. A mistake.",
 "b5": "Maurice finds the engine's best move. Knight to a-four. The trap is set.",
 "b6": "And then... the king walked up. King to b-six.",
 "b7": "Five moves later... takes on c-five. Deep in enemy territory. Like he owned the board.",
 "b8": "Move thirty-nine. White pushes h-five. A blunder.",
 "b9": "And Maurice... blunders right back. King to f-three? The engine hates it.",
 "b10": "Then king to f-two. Another slip. Even the winner stumbled.",
 "b11": "But the pawn kept marching. Move forty-four... e-one equals queen.",
 "b12": "White resigns on move forty-six. Three minutes on the clock. Under nine seconds a move.",
 "e1": "Think three moves deeper. The passive dot C E O.",
}
fails = 0
for name, text in TEXTS.items():
    out = os.path.join(OUT, name + ".mp3")
    if os.path.exists(out) and os.path.getsize(out) > 1000:
        print("skip", name, flush=True); continue
    for attempt in (1, 2):
        try:
            r = subprocess.run([EL, "tts", "--voice", VOICE, "--text", text, "--out", out],
                               env=ENV, capture_output=True, text=True, timeout=600)
        except Exception as e:
            print("EXC", name, e, flush=True); r = None
        if os.path.exists(out) and os.path.getsize(out) > 1000:
            print("OK", name, flush=True); break
        err = (r.stderr if r else "")[-300:]
        print("RETRY" if attempt == 1 else "FAIL", name, err, flush=True)
    else:
        fails += 1
print("TTS done, fails =", fails, flush=True)
