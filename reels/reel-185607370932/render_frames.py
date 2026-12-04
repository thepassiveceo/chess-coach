"""Render 9:16 reel frames for game 185607370932 (Maurice Black 1290 vs FalconA4E17 1289).
The king walk: early 2.Qf3 punished, 11...b5 expansion, 20...Na4!, 21...Kb6
and 26...Kxc5 king walk, 44...e1=Q promotion, resignation on 46. Maurice is
Black -> orientation=chess.BLACK."""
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

OUT = os.path.expanduser("~/workspace/chess-watch/reel-185607370932/frames")
os.makedirs(OUT, exist_ok=True)

a = json.load(open(os.path.expanduser(
    "~/workspace/chess-watch/analyses/185607370932.json")))
moves = a["moves"]
assert moves[2]["san"] == "Qf3", moves[2]["san"]      # 2.Qf3 inaccuracy
assert moves[3]["san"] == "Nf6", moves[3]["san"]       # 2...Nf6
assert moves[21]["san"] == "b5", moves[21]["san"]       # 11...b5
assert moves[39]["san"] == "Na4", moves[39]["san"]      # 20...Na4!
assert moves[41]["san"] == "Kb6", moves[41]["san"]      # 21...Kb6
assert moves[51]["san"] == "Kxc5", moves[51]["san"]     # 26...Kxc5
assert moves[87]["san"] == "e1=Q", moves[87]["san"]     # 44...e1=Q
assert moves[91]["san"] == "Qxg6", moves[91]["san"]     # 46...Qxg6

# fens[k] = position after k plies
fens = [m["fen_before"] for m in moves]
b = chess.Board(fens[-1])
b.push_san(moves[-1]["san"])
fens.append(b.fen())
assert len(fens) == 93, len(fens)

def board_png(fen, arrows=()):
    board = chess.Board(fen)
    ar = [chess.svg.Arrow(chess.parse_square(t), chess.parse_square(h),
                          color="#e5484d") for t, h in arrows]
    svg = chess.svg.board(board, orientation=chess.BLACK, arrows=ar,
                          size=BOARD_SIZE)
    tmp = "/tmp/_board_185607370932.png"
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

def frame_board(fen, arrows, caption_lines, sub_lines=(), accent=None):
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
    if accent:
        fa = ImageFont.truetype(FONT_BOLD, 52)
        bb = d.textbbox((0, 0), accent, font=fa)
        d.text((W / 2 - (bb[2] - bb[0]) / 2, 1640), accent,
               font=fa, fill=(70, 183, 88))
    else:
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
    ("card", dict(big_lines=["THE KING WALKED UP",
                             "LIKE HE OWNED THE BOARD."],
                  sub_lines=["Maurice, Black, vs FalconA4E17.",
                             "46 moves. White resigned."])),
    ("board", dict(fen=fens[4], arrows=[("g8", "f6")],
                   caption_lines=["2...Nf6.", "PUNISH THE EARLY QUEEN."],
                   sub_lines=["2.Qf3 was an inaccuracy.",
                              "Maurice develops with tempo."])),
    ("board", dict(fen=fens[22], arrows=[("b7", "b5")],
                   caption_lines=["11...b5.", "QUEENSIDE EXPANSION."],
                   sub_lines=["Maurice takes control",
                              "of the queenside."])),
    ("board", dict(fen=fens[40], arrows=[("b6", "a4")],
                   caption_lines=["20...Na4!", "THE ENGINE'S BEST MOVE."],
                   sub_lines=["The trap is set."])),
    ("board", dict(fen=fens[52], arrows=[("b7", "b6"), ("b6", "c5")],
                   caption_lines=["THE KING WALKS UP.", "Kb6. Kxc5."],
                   sub_lines=["Deep in enemy territory.",
                              "Like he owns the board."])),
    ("board", dict(fen=fens[88], arrows=[("e2", "e1")],
                   caption_lines=["44...e1=Q.", "A NEW QUEEN."],
                   sub_lines=["The pawn promotes.",
                              "Game over."])),
    ("board", dict(fen=fens[92], arrows=[],
                   caption_lines=["46 MOVES.", "WHITE RESIGNS."],
                   sub_lines=["Under nine seconds a move.",
                              "Over three minutes left on the clock."],
                   accent="thepassive.ceo")),
]

for i, (kind, kw) in enumerate(beats):
    img = frame_card(**kw) if kind == "card" else frame_board(**kw)
    p = os.path.join(OUT, "beat%d.png" % i)
    img.save(p)
    print("wrote", p, img.size)
