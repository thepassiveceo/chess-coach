import chess, chess.svg, cairosvg, sqlite3, shutil
con = sqlite3.connect("/home/hatch/workspace/chess-watch/puzzle-factory/puzzles.db")
jobs = [(108,"c1"), (950,"c3"), (110,"c4")]
for pid, tag in jobs:
    played, best, fen = con.execute("SELECT played, best, fen FROM puzzles WHERE id=?", (pid,)).fetchone()
    b = chess.Board(fen)
    mb, mp = b.parse_san(best), b.parse_san(played)
    svg = chess.svg.board(b, size=1080, arrows=[chess.svg.Arrow(mb.from_square, mb.to_square, color="#2f9e44")], lastmove=mb)
    open(f"{tag}_best.svg","w").write(svg)
    cairosvg.svg2png(url=f"{tag}_best.svg", write_to=f"{tag}_best.png", output_width=1080, output_height=1080)
    svg = chess.svg.board(b, size=1080, arrows=[chess.svg.Arrow(mp.from_square, mp.to_square, color="#e03131")], lastmove=mp)
    open(f"{tag}_played.svg","w").write(svg)
    cairosvg.svg2png(url=f"{tag}_played.svg", write_to=f"{tag}_played.png", output_width=1080, output_height=1080)
    print(tag, "done", played, best)
shutil.copy("board_best.png", "c2_best.png"); shutil.copy("board_played.png", "c2_played.png")
print("c2 reused from demo")
