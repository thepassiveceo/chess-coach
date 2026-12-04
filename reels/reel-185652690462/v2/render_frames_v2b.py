"""v2 renderer for chess-win-185652690462. Static title card (frame 0 safe),
cinematic dark board frames with arrows + captions + watermark on every frame.
Maurice is White -> orientation=chess.WHITE. Never import render_frames.py."""
import json, os, textwrap
import chess
import chess.svg
import cairosvg
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
BG = (12, 12, 14)
GOLD = (212, 175, 105)
WHITE_TXT = (245, 245, 245)
GREY_TXT = (170, 170, 170)
RED_TXT = (229, 72, 77)
GREEN_TXT = (70, 183, 88)
BOARD_SIZE = 1000
BOARD_XY = (40, 560)
FONT_BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
FONT_REG = "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
OUT = os.path.expanduser("~/workspace/chess-watch/reel-185652690462/v2/boards")
os.makedirs(OUT, exist_ok=True)

a = json.load(open(os.path.expanduser(
    "~/workspace/chess-watch/analyses/185652690462.json")))
moves = a["moves"]
assert len(moves) == 31
assert moves[18]["san"] == "Nxc6"
assert moves[20]["san"] == "Nxe4"
assert moves[22]["san"] == "b3"
assert moves[26]["san"] == "Qc2"
assert moves[27]["san"] == "a5"
assert moves[28]["san"] == "Rad1"
assert moves[29]["san"] == "Ba6"
assert moves[30]["san"] == "Kh1"

# fens[k] = position after k plies
fens = [m["fen_before"] for m in moves]
b = chess.Board(fens[-1])
b.push_san(moves[-1]["san"])
fens.append(b.fen())
assert len(fens) == 32

DARK_COLORS = {
    "square light": "#5a5a63",
    "square dark": "#333338",
    "square light lastmove": "#7a7a63",
    "square dark lastmove": "#4a4a3a",
    "margin": "#0c0c0e",
    "coord": "#8a8a92",
}

def board_png(fen, arrows=()):
    board = chess.Board(fen)
    ar = [chess.svg.Arrow(chess.parse_square(t), chess.parse_square(h),
                          color="#e5484d") for t, h in arrows]
    svg = chess.svg.board(board, orientation=chess.WHITE, arrows=ar,
                          size=BOARD_SIZE, colors=DARK_COLORS,
                          coordinates=False)
    tmp = "/home/hatch/workspace/chess-watch/reel-185652690462/v2/_b.png"
    cairosvg.svg2png(bytestring=svg.encode(), write_to=tmp,
                     output_width=BOARD_SIZE, output_height=BOARD_SIZE)
    return Image.open(tmp).convert("RGB")

def wrap_fit(lines, max_w=1000, start=84, font_path=FONT_BOLD):
    """wrap-then-size: wrap lines first, then fit biggest size that holds."""
    d = ImageDraw.Draw(Image.new("RGB", (8, 8)))
    wrapped = []
    for ln in lines:
        wrapped.extend(textwrap.wrap(ln, width=26) or [""])
    size = start
    while size > 24:
        f = ImageFont.truetype(font_path, size)
        if all(d.textlength(ln, font=f) <= max_w for ln in wrapped):
            return f, size, wrapped
        size -= 4
    return ImageFont.truetype(font_path, 24), 24, wrapped

def text_block(draw, cx, y, lines, font, fill, spacing=12):
    for ln in lines:
        bb = draw.textbbox((0, 0), ln, font=font)
        w = bb[2] - bb[0]
        draw.text((cx - w / 2, y), ln, font=font, fill=fill)
        y += (bb[3] - bb[1]) + spacing
    return y

def watermark(d):
    fs = ImageFont.truetype(FONT_REG, 34)
    bb = d.textbbox((0, 0), "thepassive.ceo", font=fs)
    d.text((W / 2 - (bb[2] - bb[0]) / 2, 1830), "thepassive.ceo",
           font=fs, fill=(110, 110, 110))

def board_frame(fen, arrows, caption_lines, sub_lines=(), accent=None,
                accent_fill=GREEN_TXT, name="frame"):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    fb, _, cap = wrap_fit(caption_lines, 1000, 62)
    fr = ImageFont.truetype(FONT_REG, 42)
    y = 150
    y = text_block(d, W / 2, y, cap, fb, WHITE_TXT, 14)
    if sub_lines:
        y += 10
        _, _, subs = wrap_fit(sub_lines, 1000, 42, FONT_REG)
        text_block(d, W / 2, y, subs, fr, GREY_TXT, 10)
    img.paste(board_png(fen, arrows), BOARD_XY)
    if accent:
        fa, _, acc = wrap_fit([accent], 1000, 52)
        bb = d.textbbox((0, 0), acc[0], font=fa)
        d.text((W / 2 - (bb[2] - bb[0]) / 2, 1650), acc[0],
               font=fa, fill=accent_fill)
    watermark(d)
    p = os.path.join(OUT, name + ".png")
    img.save(p)
    print("wrote", p)
    return p

def title_card(name="title"):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    # cinematic: gold rule lines
    d.rectangle([180, 640, 900, 646], fill=GOLD)
    d.rectangle([180, 1330, 900, 1336], fill=GOLD)
    fb, _, lines = wrap_fit(["HE RAN OUT OF TIME.", "MAURICE DIDN'T."],
                            1000, 96)
    y = 760
    for i, ln in enumerate(lines):
        fill = GOLD if i == 0 else WHITE_TXT
        y = text_block(d, W / 2, y, [ln], fb, fill, 22)
    fr = ImageFont.truetype(FONT_REG, 40)
    _, _, subs = wrap_fit(["Rapid chess. Maurice, White.", "16 moves. A flag falls."], 1000, 40, FONT_REG)
    text_block(d, W / 2, 1420, subs, fr, GREY_TXT, 10)
    watermark(d)
    p = os.path.join(OUT, name + ".png")
    img.save(p)
    print("wrote", p)
    return p

if __name__ == "__main__":
    title_card("s0_title")
    # S2: opening — QGD structure then castled setup
    board_frame(fens[4], [], ["THE QUEEN'S GAMBIT", "DECLINED."],
                ["2... e6. Classical. Solid from move one."],
                name="s2_open")
    board_frame(fens[17], [("g1", "g1")], ["KNIGHTS OUT.", "KING SAFE."],
                ["9. O-O. Nothing loose. Nothing to attack."],
                name="s2_setup")
    # S3: the squeeze
    board_frame(fens[19], [("e5", "c6")], ["10. Nxc6."],
                ["The first knight capture."], accent="BEST MOVE",
                name="s3_nxc6")
    board_frame(fens[21], [("c6", "e4")], ["11. Nxe4."],
                ["Again. Back-to-back. Black's center is gone."],
                accent="BEST MOVE", name="s3_nxe4")
    board_frame(fens[23], [("b2", "b3")], ["12. b3."],
                ["The clamp. Black has no air left."],
                accent="BEST MOVE - THREE IN A ROW", name="s3_b3")
    # S4: honest mistakes
    board_frame(fens[27], [("d1", "c2")], ["14. Qc2."],
                ["Not engine-clean. Maurice owns it."],
                accent="MISTAKE", accent_fill=RED_TXT, name="s4_qc2")
    board_frame(fens[31], [("g1", "h1")], ["16. Kh1."],
                ["Another one. Steady, not clean."],
                accent="MISTAKE", accent_fill=RED_TXT, name="s4_kh1")
    # S5: opponent cracking
    board_frame(fens[28], [("a6", "a5")], ["14... a5."],
                ["De-lena cracks under the pressure."],
                accent="OPPONENT MISTAKE", accent_fill=RED_TXT,
                name="s5_a5")
    board_frame(fens[30], [("c8", "a6")], ["15... Ba6."],
                ["Two mistakes in three moves. The clock eats her alive."],
                accent="OPPONENT MISTAKE", accent_fill=RED_TXT,
                name="s5_ba6")
    # S6: the flag
    board_frame(fens[31], [], ["THE FLAG FELL."],
                ["Move 16. 421.9 seconds left on Maurice's clock.",
                 "11.1 seconds a move. Win on time."],
                accent="1 - 0", name="s6_flag")
