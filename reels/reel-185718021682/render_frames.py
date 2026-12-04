"""Render 9:16 reel frames for game 185718021682 (Maurice Black 1284 vs user8z6ei 1193).
Story: 8.g4/9.h4 weaken White; 9...Nxg4 punishes; 10...Nxe7 clean recapture;
12.Nxf7?? the knight sac that wasn't -> 12...Bxf7, 13...Kxf7 king walks up;
19...Qg4+ then 20.Kh1?? traps the queen -> 20...Qxh5, resignation.
Maurice is Black -> orientation=chess.BLACK."""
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

OUT = os.path.expanduser("~/workspace/chess-watch/reel-185718021682/frames")
os.makedirs(OUT, exist_ok=True)

a = json.load(open(os.path.expanduser(
    "~/workspace/chess-watch/analyses/185718021682.json")))
moves = a["moves"]
assert len(moves) == 40, len(moves)
assert moves[14]["san"] == "g4", moves[14]["san"]      # 8.g4
assert moves[16]["san"] == "h4", moves[16]["san"]      # 9.h4
assert moves[17]["san"] == "Nxg4", moves[17]["san"]    # 9...Nxg4
assert moves[19]["san"] == "Nxe7", moves[19]["san"]    # 10...Nxe7
assert moves[22]["san"] == "Nxf7", moves[22]["san"]    # 12.Nxf7??
assert moves[23]["san"] == "Bxf7", moves[23]["san"]    # 12...Bxf7
assert moves[25]["san"] == "Kxf7", moves[25]["san"]    # 13...Kxf7
assert moves[37]["san"] == "Qg4+", moves[37]["san"]    # 19...Qg4+
assert moves[38]["san"] == "Kh1", moves[38]["san"]     # 20.Kh1??
assert moves[39]["san"] == "Qxh5", moves[39]["san"]    # 20...Qxh5

# fens[k] = position after k plies (fen_before of move k; fens[40] = final)
fens = [m["fen_before"] for m in moves]
b = chess.Board(fens[-1])
b.push_san(moves[-1]["san"])
fens.append(b.fen())
assert len(fens) == 41, len(fens)

def board_png(fen, arrows=()):
    board = chess.Board(fen)
    ar = [chess.svg.Arrow(chess.parse_square(t), chess.parse_square(h),
                          color="#e5484d") for t, h in arrows]
    svg = chess.svg.board(board, orientation=chess.BLACK, arrows=ar,
                          size=BOARD_SIZE)
    tmp = "/tmp/_board_185718021682.png"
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

def watermark(draw):
    fs = ImageFont.truetype(FONT_REG, 34)
    bb = draw.textbbox((0, 0), "thepassive.ceo", font=fs)
    draw.text((W / 2 - (bb[2] - bb[0]) / 2, 1700), "thepassive.ceo",
              font=fs, fill=(120, 120, 120))

def frame_board(fen, arrows, caption_lines, sub_lines=(), accent=None):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    fb, _ = fit_font(caption_lines, 1000, 60)
    fr = ImageFont.truetype(FONT_REG, 42)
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
    watermark(d)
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
    watermark(d)
    return img

beats = [
    ("card", dict(big_lines=["THE KNIGHT SAC", "THAT WASN'T."],
                  sub_lines=["Maurice, Black, vs user8z6ei.",
                             "20 moves. Resignation."])),
    ("board", dict(fen=fens[18], arrows=[("f6", "g4")],
                   caption_lines=["9...Nxg4.", "PUNISH THE WEAKNESS."],
                   sub_lines=["After 8.g4 and 9.h4 — a mistake."])),
    ("board", dict(fen=fens[20], arrows=[("g8", "e7")],
                   caption_lines=["10...Nxe7.", "CLEAN RECAPTURE."],
                   sub_lines=["No drama. Just the piece."])),
    ("board", dict(fen=fens[24], arrows=[("g6", "f7")],
                   caption_lines=["12.Nxf7??", "THE SAC THAT WASN'T."],
                   sub_lines=["A blunder. 12... Bxf7."])),
    ("board", dict(fen=fens[26], arrows=[("e8", "f7")],
                   caption_lines=["13...Kxf7.", "THE KING WALKS UP."],
                   sub_lines=["No fear."])),
    ("board", dict(fen=fens[38], arrows=[("d7", "g4")],
                   caption_lines=["19...Qg4+.", "THEN THE TRAP."],
                   sub_lines=["20.Kh1?? — the queen is lost."])),
    ("board", dict(fen=fens[40], arrows=[("g4", "h5")],
                   caption_lines=["20...Qxh5.", "GAME OVER."],
                   sub_lines=["White resigns in 20 moves."],
                   accent="thepassive.ceo")),
    ("card", dict(big_lines=["THINK THREE", "MOVES DEEPER."],
                  sub_lines=["thepassive.ceo — link in bio"])),
]

for i, (kind, kw) in enumerate(beats):
    img = frame_card(**kw) if kind == "card" else frame_board(**kw)
    p = os.path.join(OUT, "beat%d.png" % i)
    img.save(p)
    print("wrote", p, img.size)
