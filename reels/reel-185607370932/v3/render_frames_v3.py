"""Render 9:16 reel frames for game 185607370932, v3 (slow cinematic style).
Maurice Black 1290 vs FalconA4E17 1289, rapid, resignation move 46.
Board orientation = chess.BLACK (Maurice is Black).
Static title card (frame 0 must show it). Watermark on EVERY frame.
No sparkle/star graphics. Intermediates in the work dir, never /tmp."""
import json, os
import chess
import chess.svg
import cairosvg
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
BG = (11, 11, 14)
GOLD = (212, 175, 105)
WHITE = (245, 245, 245)
GRAY = (170, 170, 170)
DIM = (120, 120, 120)
GREEN = (63, 185, 80)
RED = (229, 72, 77)
BOARD_SIZE = 1000
BOARD_XY = (40, 560)
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
WORK = os.path.expanduser("~/workspace/chess-watch/reel-185607370932/v3/work")
OUT = os.path.expanduser("~/workspace/chess-watch/reel-185607370932/v3/frames")
os.makedirs(OUT, exist_ok=True)
os.makedirs(WORK, exist_ok=True)

a = json.load(open(os.path.expanduser(
    "~/workspace/chess-watch/analyses/185607370932.json")))
moves = a["moves"]
assert moves[2]["san"] == "Qf3", moves[2]["san"]
assert moves[3]["san"] == "Nf6", moves[3]["san"]
assert moves[21]["san"] == "b5", moves[21]["san"]
assert moves[38]["san"] == "Ra5", moves[38]["san"]
assert moves[39]["san"] == "Na4", moves[39]["san"]
assert moves[41]["san"] == "Kb6", moves[41]["san"]
assert moves[51]["san"] == "Kxc5", moves[51]["san"]
assert moves[76]["san"] == "h5", moves[76]["san"]
assert moves[77]["san"] == "Kf3", moves[77]["san"]
assert moves[81]["san"] == "Kf2", moves[81]["san"]
assert moves[87]["san"] == "e1=Q", moves[87]["san"]
assert moves[91]["san"] == "Qxg6", moves[91]["san"]

# fens[k] = position after k plies (fen_before of moves[k])
fens = [m["fen_before"] for m in moves]
b = chess.Board(fens[-1])
b.push_san(moves[-1]["san"])
fens.append(b.fen())
assert len(fens) == 93, len(fens)


def board_png(fen, arrows=()):
    board = chess.Board(fen)
    ar = [chess.svg.Arrow(chess.parse_square(t), chess.parse_square(h),
                          color="#%02x%02x%02x" % c) for t, h, c in arrows]
    svg = chess.svg.board(board, orientation=chess.BLACK, arrows=ar,
                          size=BOARD_SIZE)
    tmp = os.path.join(WORK, "_board_v3.png")
    cairosvg.svg2png(bytestring=svg.encode(), write_to=tmp,
                     output_width=BOARD_SIZE, output_height=BOARD_SIZE)
    return Image.open(tmp).convert("RGB")


def watermark(d):
    fs = ImageFont.truetype(FONT_REG, 34)
    t = "thepassive.ceo"
    bb = d.textbbox((0, 0), t, font=fs)
    d.text((W / 2 - (bb[2] - bb[0]) / 2, 1840), t, font=fs, fill=DIM)


def text_block(draw, cx, y, lines, font, fill, spacing=12):
    for ln in lines:
        bb = draw.textbbox((0, 0), ln, font=font)
        w = bb[2] - bb[0]
        draw.text((cx - w / 2, y), ln, font=font, fill=fill)
        y += (bb[3] - bb[1]) + spacing
    return y


def gold_rule(d, y):
    d.line([(W / 2 - 120, y), (W / 2 + 120, y)], fill=GOLD, width=4)


def frame_board(fen_idx, arrows, caption_lines, sub_lines=()):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    fb = ImageFont.truetype(FONT_BOLD, 62)
    fr = ImageFont.truetype(FONT_REG, 42)
    y = 150
    y = text_block(d, W / 2, y, caption_lines, fb, WHITE, 14)
    gold_rule(d, y + 8)
    y += 34
    if sub_lines:
        y = text_block(d, W / 2, y, sub_lines, fr, GRAY, 10)
    img.paste(board_png(fens[fen_idx], arrows), BOARD_XY)
    watermark(d)
    return img


def frame_title():
    """Static title card. Frame 0 must show it. Wrap-then-size, <=1000px."""
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    lines = ["THE KING WALKED UP", "LIKE HE OWNED THE BOARD"]
    size = 96
    while size > 40:
        f = ImageFont.truetype(FONT_BOLD, size)
        widths = [d.textlength(ln, font=f) for ln in lines]
        if max(widths) <= 1000:
            break
        size -= 4
    f = ImageFont.truetype(FONT_BOLD, size)
    heights = []
    for ln in lines:
        bb = d.textbbox((0, 0), ln, font=f)
        heights.append(bb[3] - bb[1])
    total = sum(heights) + 18
    y = H / 2 - total / 2 - 60
    for ln, hh in zip(lines, heights):
        bb = d.textbbox((0, 0), ln, font=f)
        d.text((W / 2 - (bb[2] - bb[0]) / 2, y), ln, font=f, fill=WHITE)
        y += hh + 18
    gold_rule(d, y + 20)
    fr = ImageFont.truetype(FONT_REG, 40)
    sub = ["Maurice  \u00b7  Black  \u00b7  1290",
           "vs FalconA4E17  \u00b7  1289",
           "Rapid  \u00b7  46 moves  \u00b7  White resigned"]
    text_block(d, W / 2, y + 60, sub, fr, GRAY, 12)
    watermark(d)
    return img


beats = [
    ("title", dict()),
    ("board", dict(fen_idx=3, arrows=[("d1", "f3", RED)],
                   caption_lines=["2. Qf3?"],
                   sub_lines=["Too early. The engine calls it",
                              "an inaccuracy."])),
    ("board", dict(fen_idx=4, arrows=[("g8", "f6", GREEN)],
                   caption_lines=["2... Nf6"],
                   sub_lines=["Develop. Hit the queen with tempo.",
                              "Punish the early queen."])),
    ("board", dict(fen_idx=24, arrows=[("b7", "b5", GREEN), ("e8", "c8", GREEN)],
                   caption_lines=["11... b5  \u00b7  12... O-O-O"],
                   sub_lines=["Queenside expansion, then long castle.",
                              "Kings on opposite sides. Battle lines drawn."])),
    ("board", dict(fen_idx=39, arrows=[("a1", "a5", RED)],
                   caption_lines=["20. Ra5?"],
                   sub_lines=["A mistake."])),
    ("board", dict(fen_idx=40, arrows=[("b6", "a4", GREEN)],
                   caption_lines=["20... Na4!"],
                   sub_lines=["The engine's best move.",
                              "The trap is set."])),
    ("board", dict(fen_idx=42, arrows=[("b7", "b6", GREEN)],
                   caption_lines=["21... Kb6"],
                   sub_lines=["The king walks up."])),
    ("board", dict(fen_idx=52, arrows=[("b6", "c5", GREEN)],
                   caption_lines=["26... Kxc5"],
                   sub_lines=["Deep in enemy territory.",
                              "Like he owned the board."])),
    ("board", dict(fen_idx=77, arrows=[("h4", "h5", RED)],
                   caption_lines=["39. h5??"],
                   sub_lines=["White blunders."])),
    ("board", dict(fen_idx=78, arrows=[("e3", "f3", RED)],
                   caption_lines=["39... Kf3??"],
                   sub_lines=["Maurice blunders right back.",
                              "Owning it."])),
    ("board", dict(fen_idx=82, arrows=[("f3", "f2", RED)],
                   caption_lines=["41... Kf2?"],
                   sub_lines=["Another slip on the way home."])),
    ("board", dict(fen_idx=88, arrows=[("e2", "e1", GREEN)],
                   caption_lines=["44... e1=Q"],
                   sub_lines=["The pawn promotes.",
                              "A brand new queen."])),
    ("board", dict(fen_idx=92, arrows=[],
                   caption_lines=["WHITE RESIGNS"],
                   sub_lines=["Move 46. 198.9 seconds left.",
                              "8.7 seconds a move. No time trouble."])),
]

names = ["t0", "b1", "b2", "b3", "b4", "b5", "b6",
         "b7", "b8", "b9", "b10", "b11", "b12"]
for name, (kind, kw) in zip(names, beats):
    img = frame_title() if kind == "title" else frame_board(**kw)
    p = os.path.join(OUT, name + ".png")
    img.save(p)
    print("wrote", p, img.size, flush=True)
print("frames done", flush=True)
