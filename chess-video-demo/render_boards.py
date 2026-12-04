import chess, chess.svg, cairosvg, sqlite3
con = sqlite3.connect("/home/hatch/workspace/chess-watch/puzzle-factory/puzzles.db")
gid, date, ply, played, best, cp, fen = con.execute(
    "SELECT game_id, date, ply, played, best, cp_loss, fen FROM puzzles WHERE id=109").fetchone()
print("Puzzle:", gid, date, "played", played, "best", best, "cp", cp)
board = chess.Board(fen)
m_best = board.parse_san(best)
m_played = board.parse_san(played)
# 1. Position, no arrows, side-to-move square highlighted
svg = chess.svg.board(board, size=1080)
open("board_position.svg","w").write(svg)
cairosvg.svg2png(url="board_position.svg", write_to="board_position.png", output_width=1080, output_height=1080)
# 2. Best move: green arrow g5->e6
svg = chess.svg.board(board, size=1080, arrows=[chess.svg.Arrow(m_best.from_square, m_best.to_square, color="#2f9e44")], lastmove=m_best)
open("board_best.svg","w").write(svg)
cairosvg.svg2png(url="board_best.svg", write_to="board_best.png", output_width=1080, output_height=1080)
# 3. Played move: red arrow g5->h3
svg = chess.svg.board(board, size=1080, arrows=[chess.svg.Arrow(m_played.from_square, m_played.to_square, color="#e03131")], lastmove=m_played)
open("board_played.svg","w").write(svg)
cairosvg.svg2png(url="board_played.svg", write_to="board_played.png", output_width=1080, output_height=1080)
print("boards done")
