#!/usr/bin/env python3
"""Build the visual loss-breakdown widget HTML.

Usage: make_widget.py <analysis.json> <moments.json> <out.html>

analysis.json comes from watch.py. moments.json is authored per game:
{
  "takeaways": ["...", ...],
  "pattern_note": "...",          # optional
  "moments": [                     # where it went wrong (with boards)
    {"idx": 37, "chip": "Blunder", "headline": "...", "body": "...",
     "engine_note": "..."}],
  "went_right": [                  # with boards
    {"idx": 15, "headline": "...", "body": "..."}]
}
"""
import json
import sys
import html as htmlmod

import chess
import chess.svg


def pawns(cp):
    if cp is None:
        return "?"
    if abs(cp) >= 99900:
        mate_in = (100000 - abs(cp)) // 1000 + 1
        return ("#" + str(mate_in)) if cp > 0 else ("-#" + str(mate_in))
    return "%+.1f" % (cp / 100.0)


CHIP_COLORS = {
    "Blunder": "#e5484d",
    "Mistake": "#f76b15",
    "Inaccuracy": "#ffd60a",
    "Best": "#46a758",
}


def board_svg(fen, orientation, arrows):
    b = chess.Board(fen)
    svg_arrows = []
    for uci, color in arrows:
        m = chess.Move.from_uci(uci)
        svg_arrows.append(chess.svg.Arrow(m.from_square, m.to_square,
                                         color=color))
    return chess.svg.board(b, orientation=orientation, arrows=svg_arrows,
                           size=340)


def eval_chart(curve):
    W, H, PAD = 720, 170, 8
    n = len(curve)
    if n < 2:
        return ""
    def x(i):
        return PAD + i * (W - 2 * PAD) / (n - 1)
    def y(v):
        v = max(-800, min(800, v))
        return PAD + (800 - v) * (H - 2 * PAD) / 1600
    pts = " ".join("%.1f,%.1f" % (x(i), y(v)) for i, v in enumerate(curve))
    zero_y = y(0)
    # move-number ticks every 10 plies
    ticks = []
    for i in range(0, n, 10):
        ticks.append(
            '<text x="%.1f" y="%d" fill="#8a8a8a" font-size="11">%d</text>'
            % (x(i), H - 2, i // 2 + 1))
    return (
        '<svg viewBox="0 0 %d %d" style="width:100%%;height:auto;'
        'background:#141414;border-radius:10px">'
        '<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#555" '
        'stroke-dasharray="4,4"/>'
        '<polygon points="%s %.1f,%.1f %.1f,%.1f" fill="#46a758" '
        'fill-opacity="0.12"/>'
        '<polyline points="%s" fill="none" stroke="#e8e8e8" '
        'stroke-width="2.5"/>%s</svg>'
        % (W, H, PAD, zero_y, W - PAD, zero_y, pts, x(0), zero_y,
           x(n - 1), zero_y, pts, "".join(ticks)))


def moment_card(m, move, orientation):
    b = chess.Board(move["fen_before"])
    played_uci = move_uci(move)
    arrows = [(played_uci, "#e5484d")]
    try:
        best_move = b.parse_san(move["best_san"])
        if best_move.uci() != played_uci:
            arrows.append((best_move.uci(), "#46a758"))
    except Exception:
        pass
    svg = board_svg(move["fen_before"], orientation, arrows)
    chip = m.get("chip", "Mistake")
    color = CHIP_COLORS.get(chip, "#f76b15")
    delta = m.get("delta", "")
    body = htmlmod.escape(m.get("body", ""))
    engine_note = htmlmod.escape(m.get("engine_note", ""))
    headline = htmlmod.escape(m.get("headline", move["label"]))
    return (
        '<div style="background:#1c1c1c;border:1px solid #2e2e2e;'
        'border-radius:12px;padding:14px;margin:12px 0">'
        '<div style="display:flex;align-items:center;gap:8px;'
        'margin-bottom:8px;flex-wrap:wrap">'
        '<span style="background:%s;color:#111;font-weight:700;'
        'font-size:12px;padding:3px 10px;border-radius:20px">%s %s</span>'
        '<span style="font-weight:700;font-size:16px">%s</span></div>'
        '<div style="max-width:340px;margin:0 auto">%s</div>'
        '<div style="display:flex;gap:10px;justify-content:center;'
        'font-size:12px;color:#aaa;margin-top:6px">'
        '<span><span style="color:#e5484d">\u25b6</span> played</span>'
        '<span><span style="color:#46a758">\u25b6</span> engine pick</span>'
        '</div>'
        '<p style="margin:10px 0 6px;line-height:1.5">%s</p>'
        '<p style="margin:0;color:#9ecbff;line-height:1.5">'
        '<b>Engine:</b> %s</p></div>'
        % (color, chip, htmlmod.escape(delta), headline, svg, body,
           engine_note))


def move_uci(move):
    # recover UCI of the played move from fen_before + san
    b = chess.Board(move["fen_before"])
    return b.parse_san(move["san"]).uci()


def right_card(m, move, orientation):
    svg = board_svg(move["fen_before"], orientation,
                    [(move_uci(move), "#46a758")])
    headline = htmlmod.escape(m.get("headline", move["label"]))
    body = htmlmod.escape(m.get("body", ""))
    return (
        '<div style="background:#16241a;border:1px solid #2a4a33;'
        'border-radius:12px;padding:14px;margin:12px 0">'
        '<div style="font-weight:700;font-size:15px;margin-bottom:8px">'
        '<span style="color:#46a758">\u2713</span> %s</div>'
        '<div style="max-width:300px;margin:0 auto">%s</div>'
        '<p style="margin:10px 0 0;line-height:1.5">%s</p></div>'
        % (headline, svg, body))


def build(analysis, moments, won=False):
    me_white = analysis["my_color"] == "white"
    orientation = chess.WHITE if me_white else chess.BLACK
    moves = {m["idx"]: m for m in analysis["moves"]}
    opp = htmlmod.escape(analysis["opp"])
    date = analysis["date_iso"][:10]
    tc = htmlmod.escape(str(analysis.get("time_class") or ""))
    term = htmlmod.escape(analysis.get("termination") or "")
    title = "Win breakdown" if won else "Loss breakdown"
    outcome_txt = ("won by " if won else "lost by ") + term

    parts = []
    parts.append(
        '<div style="font-family:-apple-system,Segoe UI,Roboto,sans-serif;'
        'color:#eee;max-width:760px;margin:0 auto;padding:6px">'
        '<h2 style="margin:6px 0">%s</h2>'
        '<div style="color:#aaa;margin-bottom:10px">vs <b style="color:#eee">'
        '%s</b> (%d) &middot; %s &middot; %s &middot; you played %s '
        '(%d) &middot; %s</div>'
        % (title, opp, analysis["opp_rating"], date, tc,
           analysis["my_color"], analysis["my_rating"], outcome_txt))
    parts.append(
        '<div style="font-size:13px;color:#aaa;margin-bottom:4px">'
        'Evaluation from your side of the board, move by move</div>')
    parts.append(eval_chart(analysis["eval_curve_mpov"]))

    clock = analysis.get("clock") or {}
    if clock.get("time_trouble"):
        left = clock["time_left_end_s"]
        left_txt = ("%d:%02d" % (int(left // 60), int(left % 60))
                    if left >= 60 else "%ds" % int(left))
        won = analysis.get("final_eval_mpov", 0) > 150
        tail = (" in a <b>winning position</b>." if won
                else ". The 2:00 rule: under 2 minutes, stop calculating — checks, captures, trades.")
        parts.append(
            '<div style="background:#2a1a1a;border:1px solid #7a2e2e;'
            'border-radius:12px;padding:12px 14px;margin:12px 0;'
            'line-height:1.6"><b>Clock check:</b> finished with '
            '<b>%s</b> left &middot; %ss/move average &middot; longest think '
            '%ss on %s%s</div>'
            % (left_txt, clock["avg_sec_per_move"], clock["max_think_s"],
               htmlmod.escape(clock["max_think_move"]), tail))

    where_txt = ("Where you won it" if won else "Where it went wrong")
    parts.append('<h3 style="margin:18px 0 4px">%s</h3>' % where_txt)
    for m in moments.get("moments", []):
        mv = moves.get(m["idx"])
        if mv is None:
            continue
        parts.append(moment_card(m, mv, orientation))

    if moments.get("went_right"):
        parts.append('<h3 style="margin:18px 0 4px">Where you went right</h3>')
        for m in moments["went_right"]:
            mv = moves.get(m["idx"])
            if mv is None:
                continue
            parts.append(right_card(m, mv, orientation))

    parts.append('<h3 style="margin:18px 0 4px">What to improve</h3><ul '
                 'style="line-height:1.7;padding-left:20px">')
    for t in moments.get("takeaways", []):
        parts.append("<li>%s</li>" % htmlmod.escape(t))
    parts.append("</ul>")

    if moments.get("pattern_note"):
        parts.append(
            '<div style="background:#2a2118;border:1px solid #6b4e2a;'
            'border-radius:12px;padding:12px 14px;margin:12px 0;'
            'line-height:1.5"><b>Pattern watch:</b> %s</div>'
            % htmlmod.escape(moments["pattern_note"]))

    parts.append(
        '<div style="color:#777;font-size:12px;margin-top:14px">'
        'Analyzed with Stockfish 17.1 &middot; '
        '<a style="color:#9ecbff" href="%s">view game on chess.com</a></div>'
        "</div>" % htmlmod.escape(analysis["url"]))
    return "".join(parts)


def main():
    analysis = json.load(open(sys.argv[1]))
    moments = json.load(open(sys.argv[2]))
    out = sys.argv[3]
    won = analysis.get("result") == "win"
    with open(out, "w") as f:
        f.write(build(analysis, moments, won=won))
    print("wrote", out)


if __name__ == "__main__":
    main()
