"""Render 9:16 reel frames for game 185652690462 (Maurice White 1298 vs De-lena 1299).
Story: 10.Nxc6 and 11.Nxe4 back-to-back knight captures seize the center;
15.Rad1 pressure; 16.Kh1; De-lena flags with Maurice holding 421s.
Maurice is White -> orientation=chess.WHITE."""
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

OUT = os.path.expanduser("~/workspace/chess-watch/reel-185652690462/frames")
os.makedirs(OUT, exist_ok=True)

a = json.load(open(os.path.expanduser(
    "~/workspace/chess-watch/analyses/185652690462.json")))
moves = a["moves"]
assert len(moves) == 31, len(moves)
assert moves[18]["san"] == "Nxc6", moves[18]["san"]   # 10.Nxc6
assert moves[20]["san"] == "Nxe4", moves[20]["san"]   # 11.Nxe4
assert moves[28]["san"] == "Rad1", moves[28]["san"]   # 15.Rad1
assert moves[30]["san"] == "Kh1", moves[30]["san"]    # 16.Kh1

# fens[k] = position after k plies
fens = [m["fen_before"] for m in moves]
b = chess.Board(fens[-1])
b.push_san(moves[-1]["san"])
fens.append(b.fen())
assert len(fens) == 32, len(fens)

def board_png(fen, arrows=()):
    board = chess.Board(fen)
    ar = [chess.svg.Arrow(chess.parse_square(t), chess.parse_square(h),
                          color="#e5484d") for t, h in arrows]
    svg = chess.svg.board(board, orientation=chess.WHITE, arrows=ar,
                          size=BOARD_SIZE)
    tmp = "/tmp/_board_185652690462.png"
    cairosvg.svg2png(bytestring=svg.encode(), write_to=tmp,
                     output_width=BOARD_SIZE, output_height=BOARD_SIZE)
    return Image.open(tmp).convert("RGB")

def fit_font(lines, max_w=1000, start=84):
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    size = start
    while size > 24:
        f = ImageFont.truetype(FONT_BOLD, size)
        if all((d.textbbox((0, 0), ln, font=f)[2]
                - d.textbbox((0, 0), ln, font=f)[0]) <= max_w for ln in lines):
            return f, size
        size -= 4
    return ImageFont.truetype(FONT_BOLD, 24), 24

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
    fb, _ = fit_font(caption_lines, 1000, 60)
    fr = ImageFont.truetype(FONT_REG, 42)
    fs = ImageFont.truetype(FONT_REG, 34)
    y = 150
    y = text_block(d, W / 2, y, caption_lines, fb, (245, 245, 245), 14)
    if sub_lines:
        y += 10
        text_block(d, W / 2, y, sub_lines, fr, (170, 170, 170), 10)
    img.paste(board_png(fen, arrows), BOARD_XY)
    if accent:
        fa, _ = fit_font([accent], 1000, 52)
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
    fb, size = fit_font(big_lines, 1000, 84)
    fr = ImageFont.truetype(FONT_REG, 44)
    y = 700
    y = text_block(d, W / 2, y, big_lines, fb, (245, 245, 245), 18)
    if sub_lines:
        y += 24
        text_block(d, W / 2, y, sub_lines, fr, (170, 170, 170), 12)
    if accent:
        fa, _ = fit_font([accent], 1000, 56)
        bb = d.textbbox((0, 0), accent, font=fa)
        d.text((W / 2 - (bb[2] - bb[0]) / 2, y + 60), accent,
               font=fa, fill=(70, 183, 88))
    return img

beats = [
    ("card", dict(big_lines=["BACK-TO-BACK KNIGHTS.",
                             "SEVEN MINUTES LEFT."],
                  sub_lines=["Maurice, White, vs De-lena.",
                             "16 moves. Black flagged on time."])),
    ("board", dict(fen=fens[19], arrows=[("c3", "c6")],
                   caption_lines=["10.Nxc6.", "SEIZE THE CENTER."],
                   sub_lines=["The first knight capture."])),
    ("board", dict(fen=fens[21], arrows=[("e5", "e4")],
                   caption_lines=["11.Nxe4.", "AGAIN. BACK-TO-BACK."],
                   sub_lines=["Black's center is gone."])),
    ("board", dict(fen=fens[29], arrows=[("a1", "d1")],
                   caption_lines=["15.Rad1.", "PRESSURE ON THE FILE."],
                   sub_lines=["Maurice keeps squeezing."])),
    ("board", dict(fen=fens[31], arrows=[],
                   caption_lines=["16.Kh1.", "THEN THE FLAG FELL."],
                   sub_lines=["Black's time ran out."])),
    ("board", dict(fen=fens[31], arrows=[],
                   caption_lines=["16 MOVES.", "BLACK FLAGGED."],
                   sub_lines=["Seven minutes left on Maurice's clock.",
                              "Eleven seconds a move. No time trouble."],
                   accent="thepassive.ceo")),
]

for i, (kind, kw) in enumerate(beats):
    img = frame_card(**kw) if kind == "card" else frame_board(**kw)
    p = os.path.join(OUT, "beat%d.png" % i)
    img.save(p)
    print("wrote", p, img.size)
