#!/usr/bin/env python3
"""Casual chat chess vs Maurice. He plays White, Alfred (Stockfish @ ~1100) plays Black.

Usage:
  play.py new            -> start/restart a game, prints state JSON
  play.py move <san|uci> -> play Maurice's move, engine replies, prints state JSON
  play.py state          -> print current state JSON

State JSON: {fen, moves:[san...], turn, over, result, last: {human, engine}}
"""
import chess
import chess.engine
import json
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
PLAY_DIR = os.path.join(BASE, "play")
STATE_PATH = os.path.join(PLAY_DIR, "game.json")
ENGINE_BIN = os.path.join(BASE, "stockfish-ubuntu-x86-64-avx2")
ELO = 1100


def load():
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH) as f:
            return json.load(f)
    return None


def save(s):
    os.makedirs(PLAY_DIR, exist_ok=True)
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(s, f, indent=1)
    os.replace(tmp, STATE_PATH)


def new_game():
    s = {"fen": chess.STARTING_FEN, "moves": [], "over": False,
         "result": None, "last": {}}
    save(s)
    return s


def engine_move(board):
    eng = chess.engine.SimpleEngine.popen_uci(ENGINE_BIN)
    try:
        eng.configure({"UCI_Elo": ELO, "UCI_LimitStrength": True,
                       "Threads": 2, "Hash": 128})
    except Exception:
        pass
    try:
        res = eng.play(board, chess.engine.Limit(time=1.0))
        return res.move
    finally:
        try:
            eng.quit()
        except Exception:
            pass


def describe(board):
    if board.is_checkmate():
        winner = "black" if board.turn == chess.WHITE else "white"
        return True, "checkmate", ("Alfred wins!" if winner == "black"
                                   else "Maurice wins!")
    if board.is_stalemate():
        return True, "stalemate", "Stalemate — draw."
    if board.is_insufficient_material():
        return True, "draw", "Draw — insufficient material."
    if board.is_seventyfive_moves() or board.is_fivefold_repetition():
        return True, "draw", "Draw."
    return False, None, None


def do_move(san):
    s = load()
    if not s:
        return {"error": "no_game"}
    if s["over"]:
        return {"error": "game_over", "result": s["result"]}
    board = chess.Board(s["fen"])
    if board.turn != chess.WHITE:
        return {"error": "not_your_turn"}
    try:
        try:
            mv = board.parse_san(san)
        except ValueError:
            mv = chess.Move.from_uci(san.strip())
            if mv not in board.legal_moves:
                raise ValueError("illegal")
    except ValueError:
        legal = sorted(board.legal_moves, key=lambda m: board.san(m))
        return {"error": "illegal_move",
                "legal_sans": [board.san(m) for m in legal][:12]}
    san_clean = board.san(mv)
    board.push(mv)
    s["moves"].append(san_clean)
    s["last"] = {"human": san_clean}
    over, kind, msg = describe(board)
    if over:
        s.update({"fen": board.fen(), "over": True,
                  "result": {"kind": kind, "msg": msg}})
        save(s)
        return s
    emv = engine_move(board)
    esan = board.san(emv)
    board.push(emv)
    s["moves"].append(esan)
    s["last"]["engine"] = esan
    over, kind, msg = describe(board)
    if over:
        s.update({"fen": board.fen(), "over": True,
                  "result": {"kind": kind, "msg": msg}})
    else:
        s["fen"] = board.fen()
    save(s)
    return s


def render_html(s, out_path):
    import chess.svg
    board = chess.Board(s["fen"])
    svg = chess.svg.board(board, orientation=chess.WHITE, size=360)
    moves = s["moves"]
    pairs = []
    for i in range(0, len(moves), 2):
        n = i // 2 + 1
        w = moves[i]
        b = moves[i + 1] if i + 1 < len(moves) else ""
        pairs.append(f"<tr><td>{n}</td><td>{w}</td><td>{b}</td></tr>")
    last = ""
    if s.get("last"):
        h, e = s["last"].get("human", ""), s["last"].get("engine", "")
        last = f"<p style='color:#aaa'>You: <b>{h}</b> &nbsp;·&nbsp; Alfred: <b>{e}</b></p>" if e else ""
    over = f"<p><b>{s['result']['msg']}</b></p>" if s.get("over") else "<p style='color:#aaa'>Your move — reply with a move like <b>e4</b> or <b>Nf3</b>.</p>"
    html = f"""<div style="box-sizing:border-box;max-width:420px;padding:8px;color:var(--hatch-widget-text)">
<div style="text-align:center">{svg}</div>
{last}
<table style="margin:8px auto;border-collapse:collapse;font-size:13px">
<tr><th style="padding:2px 8px">#</th><th style="padding:2px 8px">White (you)</th><th style="padding:2px 8px">Black (Alfred)</th></tr>
{"".join(pairs)}
</table>
<div style="text-align:center">{over}</div>
</div>"""
    with open(out_path, "w") as f:
        f.write(html)
    return out_path


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "state"
    if cmd == "new":
        print(json.dumps(new_game()))
    elif cmd == "move":
        print(json.dumps(do_move(sys.argv[2] if len(sys.argv) > 2 else "")))
    elif cmd == "state":
        s = load() or new_game()
        print(json.dumps(s))
    elif cmd == "render":
        s = load() or new_game()
        out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(PLAY_DIR, "board.html")
        print(render_html(s, out))


if __name__ == "__main__":
    main()
