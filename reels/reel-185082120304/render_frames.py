"""Render 9:16 reel frames for game 185082120304 (Maurice White vs JoeDGrace).
The queen heist: 19...Qa5?? 20.Qxa5! 21.Rxc8 22.Rxf8+! 23.Nxc6, resignation
after 28.Rxa7. NOTE: Maurice is White here -> orientation=chess.WHITE."""
import json, os
import chess
import chess.svg
import cairosvg
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
BG = (16, 16, 16)
BOARD_SIZE = 1000
BOARD_XY = (40, 560)
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"

OUT = os.path.expanduser("~/workspace/chess-watch/reel-185082120304/frames")
os.makedirs(OUT, exist_ok=True)

a = json.load(open(os.path.expanduser(
    "~/workspace/chess-watch/analyses/185082120304.json")))
moves = a["moves"]
assert moves[37]["san"] == "Qa5", moves[37]["san"]     # 19...Qa5??
assert moves[38]["san"] == "Qxa5", moves[38]["san"]    # 20.Qxa5!
assert moves[40]["san"] == "Rxc8", moves[40]["san"]    # 21.Rxc8
assert moves[42]["san"] == "Rxf8+", moves[42]["san"]   # 22.Rxf8+!
assert moves[44]["san"] == "Nxc6", moves[44]["san"]    # 23.Nxc6
assert moves[54]["san"] == "Rxa7", moves[54]["san"]   # 28.Rxa7

# fens[k] = position after k plies
fens = [m["fen_before"] for m in moves]
b = chess.Board(fens[-1])
b.push_san(moves[-1]["san"])
fens.append(b.fen())
assert len(fens) == 56, len(fens)

def board_png(fen, arrows=()):
    board = chess.Board(fen)
    ar = [chess.svg.Arrow(chess.parse_square(t), chess.parse_square(h),
                          color="#e5484d") for t, h in arrows]
    svg = chess.svg.board(board, orientation=chess.WHITE, arrows=ar,
                          size=BOARD_SIZE)
    tmp = "/tmp/_board2.png"
    cairosvg.svg2png(bytestring=svg.encode(), write_to=tmp,
                     output_width=BOARD_SIZE, output_height=BOARD_SIZE)
    return Image.open(tmp).convert("RGB")

def text_block(draw, cx, y, lines, font, fill, spacing=12):
    for ln in lines:
        bb = draw.textbbox((0, 0), ln, font=font)
        w = bb[2] - bb[0]
        draw.text((cx - w / 2, y), ln, font=font, fill=fill)
        y += (bb[3] - bb[1]) + spacing
    return y

def frame_board(fen, arrows, caption_lines, sub_lines=()):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    fb = ImageFont.truetype(FONT_BOLD, 60)
    fr = ImageFont.truetype(FONT_REG, 42)
    fs = ImageFont.truetype(FONT_REG, 34)
    y = 150
    y = text_block(d, W / 2, y, caption_lines, fb, (245, 245, 245), 14)
    if sub_lines:
        y += 10
        text_block(d, W / 2, y, sub_lines, fr, (170, 170, 170), 10)
    img.paste(board_png(fen, arrows), BOARD_XY)
    bb = d.textbbox((0, 0), "thepassive.ceo", font=fs)
    d.text((W / 2 - (bb[2] - bb[0]) / 2, 1700), "thepassive.ceo",
           font=fs, fill=(120, 120, 120))
    return img

def frame_card(big_lines, sub_lines=(), accent=None):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    fb = ImageFont.truetype(FONT_BOLD, 72)
    fr = ImageFont.truetype(FONT_REG, 44)
    y = 700
    y = text_block(d, W / 2, y, big_lines, fb, (245, 245, 245), 18)
    if sub_lines:
        y += 24
        text_block(d, W / 2, y, sub_lines, fr, (170, 170, 170), 12)
    if accent:
        fa = ImageFont.truetype(FONT_BOLD, 56)
        bb = d.textbbox((0, 0), accent, font=fa)
        d.text((W / 2 - (bb[2] - bb[0]) / 2, y + 60), accent,
               font=fa, fill=(70, 183, 88))
    return img

beats = [
    ("card", dict(big_lines=["THE QUEEN", "HEIST."],
                  sub_lines=["Maurice, White, vs JoeDGrace.", "28 moves."])),
    ("board", dict(fen=fens[38], arrows=[("a4", "a5")],
                   caption_lines=["19...Qa5??"],
                   sub_lines=["He hung the queen."])),
    ("board", dict(fen=fens[39], arrows=[],
                   caption_lines=["20.Qxa5!", "QUEEN WON."],
                   sub_lines=["From dead even to plus six.", "One move."])),
    ("board", dict(fen=fens[41], arrows=[("c1", "c8")],
                   caption_lines=["21.Rxc8!", "AND THE ROOK TOO."],
                   sub_lines=["Black never recaptured."])),
    ("board", dict(fen=fens[43], arrows=[("c8", "f8")],
                   caption_lines=["22.Rxf8+!", "NO MERCY."],
                   sub_lines=["Check. The king has to take."])),
    ("board", dict(fen=fens[45], arrows=[],
                   caption_lines=["23.Nxc6.", "COLLECTING."],
                   sub_lines=["Up a mountain of material."])),
    ("board", dict(fen=fens[55], arrows=[],
                   caption_lines=["28 MOVES.", "BLACK RESIGNS."])),
    ("card", dict(big_lines=["4.7 SECONDS", "A MOVE."],
                  sub_lines=["467 seconds left on the clock.",
                             "Poetry in motion."],
                  accent="thepassive.ceo")),
]

for i, (kind, kw) in enumerate(beats):
    img = frame_card(**kw) if kind == "card" else frame_board(**kw)
    p = os.path.join(OUT, "beat%d.png" % i)
    img.save(p)
    print("wrote", p, img.size)
