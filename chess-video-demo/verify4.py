import chess, sqlite3
con = sqlite3.connect("/home/hatch/workspace/chess-watch/puzzle-factory/puzzles.db")
for pid in (108, 109, 950, 110):
    gid, date, ply, played, best, cp, fen = con.execute(
        "SELECT game_id, date, ply, played, best, cp_loss, fen FROM puzzles WHERE id=?", (pid,)).fetchone()
    b = chess.Board(fen)
    m1, m2 = b.parse_san(played), b.parse_san(best)
    print(f"ID {pid} ply {ply} played {played} {chess.square_name(m1.from_square)}->{chess.square_name(m1.to_square)} | best {best} {chess.square_name(m2.from_square)}->{chess.square_name(m2.to_square)} cp {cp} turn {'White' if b.turn else 'Black'}")
