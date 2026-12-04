from PIL import Image, ImageDraw, ImageFont
W, H = 1080, 1920
BG, WHITE, GREEN, RED, GREY = (20,20,20), (255,255,255), (47,158,68), (224,49,49), (170,170,170)
def font(size, bold=True):
    return ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", size)
def fit_lines(draw, text, max_w, start_size):
    size = start_size
    while size > 30:
        f = font(size); words, lines, cur = text.split(), [], ""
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
def scene(board_png, header, hcolor, footer, fcolor, out):
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    lines, f = fit_lines(d, header, 1000, 72); draw_centered(d, lines, f, 90, hcolor)
    img.paste(Image.open(board_png).convert("RGB"), (0, 420))
    flines, ff = fit_lines(d, footer, 1000, 56); draw_centered(d, flines, ff, 1580, fcolor)
    img.save(out); print("saved", out)
def card(title, tcolor, sub, scol, out):
    img = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(img)
    lines, f = fit_lines(d, title, 1000, 96)
    # shrink until the title fits 2 lines max, so it can never reach the subtitle
    while len(lines) > 2:
        f = font(f.size - 4)
        lines, f = fit_lines(d, title, 1000, f.size)
    end_y = draw_centered(d, lines, f, 700, tcolor)
    lines2, f2 = fit_lines(d, sub, 1000, 52); draw_centered(d, lines2, f2, end_y + 48, scol)
    img.save(out); print("saved", out)
card("Four misses, one game.", WHITE, "Four puzzles from your October 11th game", GREY, "combo_title.png")
scene("c1_best.png", "Puzzle 1 — Engine: pawn takes d5", GREEN, "The engine move.", GREEN, "combo_c1_best.png")
scene("c1_played.png", "Puzzle 1 — You played: pawn to e4", RED, "Cost: 190 centipawns.", RED, "combo_c1_played.png")
scene("c2_best.png", "Puzzle 2 — Engine: knight takes e6", GREEN, "The engine move.", GREEN, "combo_c2_best.png")
scene("c2_played.png", "Puzzle 2 — You played: knight to h3", RED, "Cost: 384 centipawns.", RED, "combo_c2_played.png")
scene("c3_best.png", "Puzzle 3 — Engine: pawn to d5", GREEN, "The engine move.", GREEN, "combo_c3_best.png")
scene("c3_played.png", "Puzzle 3 — You played: knight to g1", RED, "Cost: 159 centipawns.", RED, "combo_c3_played.png")
scene("c4_best.png", "Puzzle 4 — Engine: queen to a4", GREEN, "The engine move.", GREEN, "combo_c4_best.png")
scene("c4_played.png", "Puzzle 4 — You played: bishop to g2", RED, "Cost: 187 centipawns.", RED, "combo_c4_played.png")
card("Four puzzles. 920 centipawns.", WHITE, "Check the engine move before you move.", GREY, "combo_end.png")
