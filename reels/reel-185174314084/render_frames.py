"""Render 9:16 reel frames for game 185174314084 (Maurice Black vs Azizbek_2019).
The king march: 7...Bxd1! wins the queen, then the black king walks
Kf8-Ke8-Kf7-Kxf6-Kxf5-Kf4-Kg3 through White's territory, resignation after
32...Nxg5. Maurice is Black -> orientation=chess.BLACK."""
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

OUT = os.path.expanduser("~/workspace/chess-watch/reel-185174314084/frames")
os.makedirs(OUT, exist_ok=True)

a = json.load(open(os.path.expanduser(
    "~/workspace/chess-watch/analyses/185174314084.json")))
moves = a["moves"]
assert moves[12]["san"] == "Nxe5", moves[12]["san"]     # 7.Nxe5??
assert moves[13]["san"] == "Bxd1", moves[13]["san"]     # 7...Bxd1!
assert moves[15]["san"] == "Kf8", moves[15]["san"]       # 8...Kf8
assert moves[19]["san"] == "Rxg8", moves[19]["san"]     # 10...Rxg8
assert moves[23]["san"] == "Ke8", moves[23]["san"]       # 12...Ke8
assert moves[39]["san"] == "Qxe3+", moves[39]["san"]    # 20...Qxe3+!
assert moves[43]["san"] == "Qxe1+", moves[43]["san"]    # 22...Qxe1+!
assert moves[45]["san"] == "Kf7", moves[45]["san"]       # 23...Kf7
assert moves[47]["san"] == "Kxf6", moves[47]["san"]     # 24...Kxf6
assert moves[49]["san"] == "Kxf5", moves[49]["san"]     # 25...Kxf5
assert moves[53]["san"] == "Kf4", moves[53]["san"]       # 27...Kf4
assert moves[59]["san"] == "Kg3", moves[59]["san"]       # 30...Kg3
assert moves[63]["san"] == "Nxg5", moves[63]["san"]     # 32...Nxg5

# fens[k] = position after k plies
fens = [m["fen_before"] for m in moves]
b = chess.Board(fens[-1])
b.push_san(moves[-1]["san"])
fens.append(b.fen())
assert len(fens) == 65, len(fens)

def board_png(fen, arrows=()):
    board = chess.Board(fen)
    ar = [chess.svg.Arrow(chess.parse_square(t), chess.parse_square(h),
                          color="#e5484d") for t, h in arrows]
    svg = chess.svg.board(board, orientation=chess.BLACK, arrows=ar,
                          size=BOARD_SIZE)
    tmp = "/tmp/_board_aziz.png"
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
    ("card", dict(big_lines=["THE", "KING MARCH."],
                  sub_lines=["Maurice, Black, vs Azizbek_2019.",
                             "32 moves."])),
    ("board", dict(fen=fens[14], arrows=[("h5", "d1")],
                   caption_lines=["7...Bxd1!", "THE QUEEN FALLS."],
                   sub_lines=["7.Nxe5?? hung the queen.",
                              "Maurice took it on the spot."])),
    ("board", dict(fen=fens[24], arrows=[("f8", "e8")],
                   caption_lines=["THE KING STARTS WALKING."],
                   sub_lines=["Kf8. Ke8.",
                              "The king leaves home."])),
    ("board", dict(fen=fens[50], arrows=[("f7", "f6"), ("f6", "f5")],
                   caption_lines=["Kf7. Kxf6. Kxf5.", "THROUGH THE CENTER."],
                   sub_lines=["The king hunts in White's territory."])),
    ("board", dict(fen=fens[44], arrows=[("e4", "e1")],
                   caption_lines=["22...Qxe1+!", "THE QUEEN JOINS IN."],
                   sub_lines=["20...Qxe3+! first.",
                              "Then the exchange."])),
    ("board", dict(fen=fens[54], arrows=[("f5", "f4")],
                   caption_lines=["27...Kf4.", "DEEPER."],
                   sub_lines=["The king keeps marching."])),
    ("board", dict(fen=fens[60], arrows=[("f4", "g3")],
                   caption_lines=["30...Kg3.", "NEXT TO THE ENEMY KING."],
                   sub_lines=["The black king stands on g3.",
                              "White's king cowers on g1."])),
    ("board", dict(fen=fens[64], arrows=[],
                   caption_lines=["32 MOVES.", "WHITE RESIGNS."],
                   sub_lines=["The king march ends."],
                   accent="thepassive.ceo")),
]

for i, (kind, kw) in enumerate(beats):
    img = frame_card(**kw) if kind == "card" else frame_board(**kw)
    p = os.path.join(OUT, "beat%d.png" % i)
    img.save(p)
    print("wrote", p, img.size)
