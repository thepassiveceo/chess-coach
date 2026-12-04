"""Render 9:16 reel frames for game 185114087456 (Maurice Black vs Barotseguy).
The counterpunch: 15...Nf3+! 16...Nxd4+! 17...O-O into the attack, 24...Qxf4,
28...e3!, 32...Bxg1!, resignation after 33...Qf2+. Maurice is Black ->
orientation=chess.BLACK."""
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

OUT = os.path.expanduser("~/workspace/chess-watch/reel-185114087456/frames")
os.makedirs(OUT, exist_ok=True)

a = json.load(open(os.path.expanduser(
    "~/workspace/chess-watch/analyses/185114087456.json")))
moves = a["moves"]
assert moves[22]["san"] == "h4", moves[22]["san"]       # 12.h4
assert moves[29]["san"] == "Nf3+", moves[29]["san"]     # 15...Nf3+!
assert moves[31]["san"] == "Nxd4+", moves[31]["san"]    # 16...Nxd4+!
assert moves[33]["san"] == "O-O", moves[33]["san"]      # 17...O-O
assert moves[47]["san"] == "Qxf4", moves[47]["san"]     # 24...Qxf4
assert moves[55]["san"] == "e3", moves[55]["san"]       # 28...e3!
assert moves[63]["san"] == "Bxg1", moves[63]["san"]     # 32...Bxg1!
assert moves[65]["san"] == "Qf2+", moves[65]["san"]     # 33...Qf2+

# fens[k] = position after k plies
fens = [m["fen_before"] for m in moves]
b = chess.Board(fens[-1])
b.push_san(moves[-1]["san"])
fens.append(b.fen())
assert len(fens) == 67, len(fens)

def board_png(fen, arrows=()):
    board = chess.Board(fen)
    ar = [chess.svg.Arrow(chess.parse_square(t), chess.parse_square(h),
                          color="#e5484d") for t, h in arrows]
    svg = chess.svg.board(board, orientation=chess.BLACK, arrows=ar,
                          size=BOARD_SIZE)
    tmp = "/tmp/_board_barot.png"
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
    ("card", dict(big_lines=["THE", "COUNTERPUNCH."],
                  sub_lines=["Maurice, Black, vs Barotseguy.",
                             "33 moves."])),
    ("board", dict(fen=fens[23], arrows=[],
                   caption_lines=["THE STORM."],
                   sub_lines=["9.g4, 10.g5, 12.h4.",
                              "White lunges. Maurice absorbs it."])),
    ("board", dict(fen=fens[32], arrows=[("f3", "d4")],
                   caption_lines=["16...Nxd4+!", "THE SHOT."],
                   sub_lines=["15...Nf3+! first. Then the knight",
                              "sacrifice onto d4."])),
    ("board", dict(fen=fens[34], arrows=[],
                   caption_lines=["17...O-O.", "INTO THE ATTACK."],
                   sub_lines=["Castling while White storms.",
                              "No fear."])),
    ("board", dict(fen=fens[48], arrows=[("d4", "f4")],
                   caption_lines=["24...Qxf4.", "THE QUEEN COLLECTS."],
                   sub_lines=["The material starts falling."])),
    ("board", dict(fen=fens[56], arrows=[("e4", "e3")],
                   caption_lines=["28...e3!", "THE STEAMROLLER."],
                   sub_lines=["Maurice thought longest here.",
                              "The pawn that ended it."])),
    ("board", dict(fen=fens[64], arrows=[("e3", "g1")],
                   caption_lines=["32...Bxg1!", "NO ESCAPE."],
                   sub_lines=["The bishop takes everything."])),
    ("board", dict(fen=fens[66], arrows=[],
                   caption_lines=["33 MOVES.", "WHITE RESIGNS."],
                   sub_lines=["The counterpunch lands."],
                   accent="thepassive.ceo")),
]

for i, (kind, kw) in enumerate(beats):
    img = frame_card(**kw) if kind == "card" else frame_board(**kw)
    p = os.path.join(OUT, "beat%d.png" % i)
    img.save(p)
    print("wrote", p, img.size)
