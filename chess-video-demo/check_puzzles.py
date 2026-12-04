import chess, chess.svg, sqlite3, sys
db = "/home/hatch/workspace/chess-watch/puzzle-factory/puzzles.db"
con = sqlite3.connect(db)
for pid in (109, 46, 57):
    row = con.execute("SELECT game_id, date, ply, played, best, cp_loss, fen, brief FROM puzzles WHERE id=?", (pid,)).fetchone()
    gid, date, ply, played, best, cp, fen, brief = row
    print("="*70)
    print(f"ID {pid} game {gid} {date} ply {ply} played {played} best {best} cp {cp}")
    print("BRIEF:", brief)
    b = chess.Board(fen)
    print("Side to move:", "White" if b.turn else "Black")
    try:
        m1 = b.parse_san(played); print("played legal:", b.san(m1), "from", chess.square_name(m1.from_square), "to", chess.square_name(m1.to_square), "capture:", b.piece_at(m1.to_square))
    except Exception as e:
        print("played parse FAIL:", e)
    try:
        m2 = b.parse_san(best); print("best legal:", b.san(m2), "from", chess.square_name(m2.from_square), "to", chess.square_name(m2.to_square), "capture:", b.piece_at(m2.to_square))
    except Exception as e:
        print("best parse FAIL:", e)
    b2 = chess.Board(fen)
    try:
        b2.push_san(best)
        print("after best: check:", b2.is_check(), "checkmate:", b2.is_checkmate())
    except Exception as e:
        print("push best FAIL:", e)
