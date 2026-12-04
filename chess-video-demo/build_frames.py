from PIL import Image, ImageDraw, ImageFont
import textwrap

W, H = 1080, 1920
BG = (20, 20, 20)
WHITE = (255, 255, 255)
GREEN = (47, 158, 68)
RED = (224, 49, 49)
GREY = (170, 170, 170)

def font(size, bold=True):
    p = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"
    return ImageFont.truetype(p, size)

def fit_lines(draw, text, max_w, start_size):
    size = start_size
    while size > 30:
        f = font(size)
        words, lines, cur = text.split(), [], ""
        for w in words:
            t = (cur + " " + w).strip()
            if draw.textlength(t, font=f) <= max_w: cur = t
            else: lines.append(cur); cur = w
        if cur: lines.append(cur)
        if len(lines) <= 3: return lines, f
        size -= 4
    return lines, font(size)

def draw_centered(draw, lines, f, y, fill, spacing=14):
    for line in lines:
        w = draw.textlength(line, font=f)
        draw.text(((W - w) / 2, y), line, font=f, fill=fill)
        y += f.size + spacing
    return y

def scene(board_png, header, header_color, footer, footer_color, out):
    img = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(img)
    lines, f = fit_lines(d, header, 1000, 72)
    draw_centered(d, lines, f, 90, header_color)
    if board_png:
        b = Image.open(board_png).convert("RGB")
        img.paste(b, (0, 420))
    flines, ff = fit_lines(d, footer, 1000, 56)
    draw_centered(d, flines, ff, 1580, footer_color)
    img.save(out)
    print("saved", out)

# Title card (no board): big title + subtitle
img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)
lines, f = fit_lines(d, "The pawn was free.", 1000, 110)
draw_centered(d, lines, f, 700, WHITE)
lines2, f2 = fit_lines(d, "A puzzle from your October 11th game", 1000, 52)
draw_centered(d, lines2, f2, 1000, GREY)
img.save("frame_title.png"); print("saved frame_title.png")

scene("board_position.png", "Your game, October 11th. White to move.", WHITE,
      "Knight on g5. Black's pawn on e6 is just sitting there.", GREY, "frame_position.png")
scene("board_best.png", "Knight takes e6.", GREEN,
      "The engine move. You win the pawn.", GREEN, "frame_best.png")
scene("board_played.png", "You played knight to h3.", RED,
      "The knight goes to the edge. The pawn lives.", RED, "frame_played.png")
# End card (no board)
img = Image.new("RGB", (W, H), BG)
d = ImageDraw.Draw(img)
lines, f = fit_lines(d, "That move cost 384 centipawns.", 1000, 88)
draw_centered(d, lines, f, 700, WHITE)
lines2, f2 = fit_lines(d, "Nearly four pawns of advantage. Next time, take the free pawn.", 1000, 56)
draw_centered(d, lines2, f2, 1020, GREY)
img.save("frame_end.png"); print("saved frame_end.png")
