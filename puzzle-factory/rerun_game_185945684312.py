#!/usr/bin/env python3
"""One-off re-analysis of chess.com game 185945684312 (Maurice's account).

Replicates puzzle_factory.find_blunders exactly (depth 16, Threads=4,
Hash=256) so the result is comparable with the factory's stored rows.
Prints every flagged puzzle plus the ply-53 detail regardless of threshold.
Does NOT touch puzzles.db.
"""
import io
import json
import sys
import urllib.request

import chess
import chess.engine
import chess.pgn

USERNAME = "iamyourchallengersir"
API_BASE = "https://api.chess.com/pub"
USER_AGENT = "PuzzleFactory/1.0 (https://thepassive.ceo)"
ENGINE_BIN = "/home/hatch/workspace/chess-watch/stockfish-ubuntu-x86-64-avx2"
TARGET = "185945684312"
BLUNDER_CP = 150


def http_get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def eval_cp(score_pov):
    return score_pov.score(mate_score=10000)


def main():
    month = http_get_json(f"{API_BASE}/player/{USERNAME}/games/2026/10")
    game_json = None
    for g in month.get("games", []):
        if g.get("url", "").rstrip("/").endswith("/" + TARGET):
            game_json = g
            break
    if game_json is None:
        print("GAME NOT FOUND in 2026/10 archive")
        sys.exit(1)
    white = game_json["white"]["username"].lower()
    my_color = chess.WHITE if white == USERNAME else chess.BLACK
    print(f"maurice_color={'white' if my_color == chess.WHITE else 'black'}")
    print(f"opponent={game_json['black']['username'] if my_color == chess.WHITE else game_json['white']['username']}")

    game = chess.pgn.read_game(io.StringIO(game_json["pgn"]))
    engine = chess.engine.SimpleEngine.popen_uci(ENGINE_BIN)
    engine.configure({"Threads": 4, "Hash": 256})
    try:
        board = game.board()
        positions = []
        for move in game.mainline_moves():
            info = engine.analyse(board, chess.engine.Limit(depth=16))
            score = info["score"].pov(board.turn)
            pv = info.get("pv", [])
            positions.append((eval_cp(score), pv[0] if pv else None))
            board.push(move)
        info = engine.analyse(board, chess.engine.Limit(depth=16))
        positions.append((eval_cp(info["score"].pov(board.turn)), None))

        board = game.board()
        for ply, move in enumerate(game.mainline_moves()):
            pre_cp, best_move = positions[ply]
            post_cp_for_mover = -positions[ply + 1][0]
            if board.turn == my_color:
                cp_loss = pre_cp - post_cp_for_mover
                played = board.san(move)
                best = board.san(best_move) if best_move else None
                if cp_loss >= BLUNDER_CP or ply == 53:
                    print(f"ply={ply} played={played} best={best} cp_loss={cp_loss} flagged={cp_loss >= BLUNDER_CP}")
            board.push(move)
    finally:
        engine.quit()


if __name__ == "__main__":
    main()
