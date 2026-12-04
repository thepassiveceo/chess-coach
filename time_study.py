#!/usr/bin/env python3
"""Time-usage analysis for Maurice's clock trouble.

Reads [%clk] stamps from chess.com PGNs, computes time spent per Maurice move,
and renders an HTML widget with clock charts for the two flagged games plus
aggregate stats across recent rapid games.

Usage: time_study.py <out.html>
"""
import io
import json
import re
import html as htmlmod

import chess.pgn

ME = "iamyourchallengersir"
START = 600.0  # 10|0


def clk_seconds(s):
    h, m, sec = s.split(":")
    return int(h) * 3600 + int(m) * 60 + float(sec)


def analyze_game(g):
    """Return dict with Maurice's per-move time use, or None if no clocks."""
    pgn = g.get("pgn", "")
    stamps = re.findall(r"\[%clk (\d+:\d+:[\d.]+)\]", pgn)
    if len(stamps) < 4:
        return None
    game = chess.pgn.read_game(io.StringIO(pgn))
    if game is None:
        return None
    moves = list(game.mainline_moves())
    if len(moves) != len(stamps):
        # tolerate mismatch by truncating
        n = min(len(moves), len(stamps))
        moves, stamps = moves[:n], stamps[:n]
    me_white = game.headers.get("White", "").lower() == ME
    board = game.board()
    sans = []
    for mv in moves:
        sans.append(board.san(mv))
        board.push(mv)
    rem = [clk_seconds(s) for s in stamps]
    # Maurice's plies: even idx if he's white, odd if black
    mine = [i for i in range(len(moves)) if (i % 2 == 0) == me_white]
    spent, left = [], []
    prev = START
    for i in mine:
        s = prev - rem[i]
        spent.append(max(0.0, s))
        left.append(rem[i])
        prev = rem[i]
    move_nos = [i // 2 + 1 for i in mine]
    return {
        "id": g["url"].rstrip("/").split("/")[-1],
        "opp": (g["black"] if me_white else g["white"])["username"],
        "me_white": me_white,
        "termination": g.get("termination", ""),
        "sans": [sans[i] for i in mine],
        "move_nos": move_nos,
        "spent": spent,
        "left": left,
        "total_spent": sum(spent),
    }


def chart_svg(t, title, subtitle):
    W, H, PADL, PADR, PADT, PADB = 680, 220, 46, 14, 18, 30
    n = len(t["spent"])
    if n == 0:
        return ""
    max_spent = max(max(t["spent"]), 1)
    max_left = START
    iw, ih = W - PADL - PADR, H - PADT - PADB

    def x(i):
        return PADL + (i / max(1, n - 1)) * iw

    def y_left(v):
        return PADT + ih - (v / max_left) * ih

    def y_spent(v):
        return PADT + ih - (v / max(60, max_spent)) * ih

    parts = [f'<div style="margin:14px 0"><b>{htmlmod.escape(title)}</b>'
             f'<div style="color:#888;font-size:12px">{htmlmod.escape(subtitle)}</div>']
    parts.append(f'<svg viewBox="0 0 {W} {H}" style="width:100%;max-width:700px">')
    # gridlines for clock
    for frac, lab in [(0.25, "7:30"), (0.5, "5:00"), (0.75, "2:30")]:
        yy = PADT + ih - frac * ih
        parts.append(f'<line x1="{PADL}" y1="{yy}" x2="{W-PADR}" y2="{yy}" stroke="#333" stroke-dasharray="4 3"/>'
                     f'<text x="{PADL-6}" y="{yy+4}" fill="#888" font-size="10" text-anchor="end">{lab}</text>')
    # clock-remaining area
    pts = " ".join(f"{x(i):.1f},{y_left(v):.1f}" for i, v in enumerate(t["left"]))
    parts.append(f'<polygon points="{PADL},{PADT+ih} {pts} {x(n-1):.1f},{PADT+ih}" fill="#1d4ed822"/>')
    parts.append(f'<polyline points="{pts}" fill="none" stroke="#60a5fa" stroke-width="2"/>')
    # spent bars
    bw = max(2, iw / max(1, n) * 0.55)
    for i, s in enumerate(t["spent"]):
        bx = x(i) - bw / 2
        by = y_spent(s)
        col = "#e5484d" if s >= 45 else ("#f76b15" if s >= 25 else "#3a3a3a")
        parts.append(f'<rect x="{bx:.1f}" y="{by:.1f}" width="{bw:.1f}" height="{PADT+ih-by:.1f}" fill="{col}" opacity="0.85">'
                     f'<title>Move {t["move_nos"][i]} {t["sans"][i]}: {s:.0f}s spent, {t["left"][i]/60:.1f} min left</title></rect>')
        if s >= 45:
            parts.append(f'<text x="{x(i):.1f}" y="{by-5:.1f}" fill="#e5484d" font-size="10" text-anchor="middle">{t["sans"][i]} {s:.0f}s</text>')
    parts.append(f'<text x="{PADL}" y="{H-8}" fill="#888" font-size="10">your moves →</text>')
    parts.append(f'<text x="{W-PADR}" y="{H-8}" fill="#888" font-size="10" text-anchor="end">blue = time left · bars = seconds spent (red ≥45s)</text>')
    parts.append('</svg></div>')
    return "".join(parts)


def main():
    import sys
    out = sys.argv[1]
    games = []
    for path in ("/tmp/oct.json", "/tmp/sep.json"):
        try:
            d = json.load(open(path))
        except Exception:
            continue
        for g in d.get("games", []):
            if g.get("time_class") != "rapid":
                continue
            t = analyze_game(g)
            if t:
                games.append(t)
    games.sort(key=lambda t: t["id"])
    flagged = [t for t in games if t["id"] in ("184871948308", "184581760176")]
    # aggregate: avg seconds per Maurice move, and avg in last 10 moves of each game
    all_spent = [s for t in games for s in t["spent"]]
    late_spent = [s for t in games for s in t["spent"][-10:]]
    avg_all = sum(all_spent) / max(1, len(all_spent))
    avg_late = sum(late_spent) / max(1, len(late_spent))
    big = [(t["id"], t["move_nos"][i], t["sans"][i], s)
           for t in games for i, s in enumerate(t["spent"]) if s >= 60]
    big.sort(key=lambda r: -r[3])

    html = ['<div style="box-sizing:border-box;max-width:720px;padding:10px;color:var(--hatch-widget-text)">',
            '<h3 style="margin:4px 0">Where your time goes</h3>',
            f'<p style="color:#aaa;font-size:13px">Across your last {len(games)} rapid games you average '
            f'<b>{avg_all:.0f}s</b> per move — but <b>{avg_late:.0f}s</b> per move in the last 10 moves of games. '
            f'The tank empties exactly when the position gets critical.</p>']
    for t in flagged:
        res = "flagged" if t["id"] == "184871948308" else "flagged"
        title = f'vs {t["opp"]} — {res} in a winning position'
        sub = ("10|0 rapid · blue line is your remaining clock · red bars are moves where you spent 45s+")
        html.append(chart_svg(t, title, sub))
    if big:
        html.append('<h4 style="margin:14px 0 4px">Biggest single-move time burns (60s+)</h4><ul style="font-size:13px;line-height:1.7">')
        for gid, mn, san, s in big[:8]:
            t = next(x for x in games if x["id"] == gid)
            html.append(f"<li>vs {htmlmod.escape(t['opp'])}: move {mn} <b>{htmlmod.escape(san)}</b> — {s:.0f}s</li>")
        html.append("</ul>")
    html.append('<h4 style="margin:14px 0 4px">Three rules for 10|0</h4><ol style="font-size:13px;line-height:1.8">'
                '<li><b>2:00 is the floor.</b> If your clock shows under 2 minutes and you\'re winning, stop calculating — checks, captures, trades, repeat.</li>'
                '<li><b>Budget 15s a move.</b> 10 minutes / ~40 moves. One 90-second think is fine; three in a row is how flags happen.</li>'
                '<li><b>Simplify when ahead.</b> Every queen trade is time you don\'t have to spend. Winning +6 slowly is worse than winning +2 quickly.</li>'
                '</ol>')
    html.append('<div style="color:#777;font-size:12px;margin-top:10px">Clock data from chess.com PGN timestamps · 10|0 rapid</div></div>')
    with open(out, "w") as f:
        f.write("".join(html))
    print("wrote", out, "| games:", len(games), "| flagged charts:", len(flagged))


if __name__ == "__main__":
    main()
