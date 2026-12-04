#!/usr/bin/env python3
"""Puzzle factory for Maurice (chess.com).

Adapted from the "Build puzzle factory" blueprint (Lichess version):
  chess.com public API -> python-chess + Stockfish 17.1 -> SQLite -> Ollama briefs.

Differences from the Lichess blueprint:
  - No API token needed: chess.com's Published-Data API is public/read-only.
    A proper User-Agent header is required (default python-requests gets 403).
  - Games arrive as JSON with a PGN field per game (plus a /pgn download).
  - Maurice plays rapid, so we pull his most recent rapid games (not blitz).
  - Only HIS blunders become puzzles (the blueprint flags every big swing,
    including the opponent's). A puzzle is a position where Maurice blundered,
    with the engine's best move as the solution.

Usage:
  puzzle_factory.py [--max-games 50] [--depth 16] [--skip-briefs] [--briefs-only]
"""
import argparse
import io
import json
import os
import sqlite3
import sys
import time
import urllib.request

import chess
import chess.engine
import chess.pgn

USERNAME = "iamyourchallengersir"
API_BASE = "https://api.chess.com/pub"
USER_AGENT = "PuzzleFactory/1.0 (https://thepassive.ceo)"
BASE = os.path.dirname(os.path.abspath(__file__))
ENGINE_BIN = "/home/hatch/workspace/chess-watch/stockfish-ubuntu-x86-64-avx2"
DB_PATH = os.path.join(BASE, "puzzles.db")
BLUNDER_CP = 150
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_TAGS = "http://localhost:11434/api/tags"
OLLAMA_MODEL = "llama3.1:8b"
OLLAMA_BIN = os.path.join(BASE, "bin", "ollama")
OLLAMA_LOG = os.path.join(BASE, "ollama.log")


def http_get_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def pull_recent_rapid_games(max_games):
    """Most recent rapid games (standard chess only) from the monthly archives."""
    archives = http_get_json(f"{API_BASE}/player/{USERNAME}/games/archives")["archives"]
    games = []
    for month_url in reversed(archives):  # newest month first
        month = http_get_json(month_url)
        for g in month.get("games", []):
            if g.get("time_class") != "rapid":
                continue
            if g.get("rules") != "chess":
                continue
            games.append(g)
        if len(games) >= max_games:
            break
    games.sort(key=lambda g: g.get("end_time", 0), reverse=True)
    return games[:max_games]


def eval_cp(score_pov):
    """Centipawn value of a PovScore, with mates mapped to large values."""
    return score_pov.score(mate_score=10000)


def find_blunders(pgn_text, my_color, engine, depth):
    """Return puzzle dicts for 150cp+ blunders played by Maurice in one game."""
    game = chess.pgn.read_game(io.StringIO(pgn_text))
    if game is None:
        return []
    board = game.board()
    # Analyse every position before it is played; the next position's score
    # (from the next side to move) gives the mover's post-move score negated.
    positions = []  # (score_stm_cp, best_move) per ply, plus final position
    for move in game.mainline_moves():
        info = engine.analyse(board, chess.engine.Limit(depth=depth))
        score = info["score"].pov(board.turn)
        pv = info.get("pv", [])
        positions.append((eval_cp(score), pv[0] if pv else None))
        board.push(move)
    info = engine.analyse(board, chess.engine.Limit(depth=depth))
    final_score = info["score"].pov(board.turn)
    positions.append((eval_cp(final_score), None))

    puzzles = []
    board = game.board()
    for ply, move in enumerate(game.mainline_moves()):
        mover_is_maurice = (board.turn == my_color)
        pre_cp, best_move = positions[ply]
        post_cp_for_mover = -positions[ply + 1][0]
        if mover_is_maurice and best_move is not None:
            cp_loss = pre_cp - post_cp_for_mover
            if cp_loss >= BLUNDER_CP:
                puzzles.append({
                    "ply": ply,
                    "fen": board.fen(),
                    "played": board.san(move),
                    "best": board.san(best_move),
                    "cp_loss": cp_loss,
                })
        board.push(move)
    return puzzles


def ollama_available():
    try:
        req = urllib.request.Request(
            OLLAMA_TAGS, headers={"User-Agent": USER_AGENT}
        )
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.load(resp)
        models = [m.get("name", "") for m in data.get("models", [])]
        return any(OLLAMA_MODEL in m for m in models)
    except Exception:
        return False


def _ollama_port_open():
    """True if anything answers on the Ollama port (any response)."""
    try:
        req = urllib.request.Request(
            OLLAMA_TAGS, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=2):
            return True
    except Exception:
        return False


def restart_ollama(timeout=60):
    """Stop the persistent-install `ollama serve` and start it fresh.

    A stale server can hold a partial/failed model load in memory; the
    Nov 21 500s were the kernel OOM-killing the llama-server child
    mid-load ("signal: killed"). Restarting first frees that memory so
    the next load starts from a clean slate with maximum free RAM.
    Handles "not running" gracefully (just starts it). Returns True if
    /api/tags answers with the brief model listed afterwards.
    """
    if not os.path.exists(OLLAMA_BIN):
        print("WARN: persistent Ollama binary missing; cannot restart",
              file=sys.stderr)
        return False
    # Match only the persistent install's server, not any other ollama.
    # The [e] bracket trick keeps pkill from matching its own shell.
    pattern = "puzzle-factory/bin/ollama serv[e]"
    os.system(f"pkill -f '{pattern}'")
    deadline = time.time() + 10
    while time.time() < deadline:
        if not _ollama_port_open():
            break
        time.sleep(1)
    if _ollama_port_open():
        os.system(f"pkill -9 -f '{pattern}'")
        deadline = time.time() + 5
        while time.time() < deadline:
            if not _ollama_port_open():
                break
            time.sleep(1)
    os.system(f"nohup {OLLAMA_BIN} serve >> {OLLAMA_LOG} 2>&1 &")
    deadline = time.time() + timeout
    while time.time() < deadline:
        if ollama_available():
            return True
        time.sleep(2)
    print("WARN: Ollama not serving after restart; briefs will be NULL",
          file=sys.stderr)
    return False


def ollama_brief(fen, played, best, cp_loss):
    prompt = (
        f"FEN: {fen}\n"
        f"Player played {played} losing {cp_loss} centipawns. "
        f"The best move was {best}.\n"
        "Explain in 2 sentences: what was the threat, "
        "and what should the player have done instead?"
    )
    payload = json.dumps({
        "model": OLLAMA_MODEL, "prompt": prompt, "stream": False,
    }).encode()
    req = urllib.request.Request(
        OLLAMA_URL, data=payload,
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.load(resp)["response"].strip()


def init_db(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS puzzles (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game_id TEXT NOT NULL,
            game_url TEXT NOT NULL,
            date TEXT,
            ply INTEGER NOT NULL,
            fen TEXT NOT NULL,
            played TEXT NOT NULL,
            best TEXT NOT NULL,
            cp_loss INTEGER NOT NULL,
            brief TEXT,
            created_at TEXT NOT NULL,
            next_review TEXT,
            interval_days INTEGER DEFAULT 1,
            reps INTEGER DEFAULT 0,
            UNIQUE(game_id, ply)
        )
    """)
    conn.commit()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-games", type=int, default=50)
    ap.add_argument("--depth", type=int, default=16)
    ap.add_argument("--skip-briefs", action="store_true")
    ap.add_argument("--briefs-only", action="store_true")
    args = ap.parse_args()

    conn = sqlite3.connect(DB_PATH)
    init_db(conn)
    now = time.strftime("%Y-%m-%dT%H:%M:%S")
    summary = {"games_pulled": 0, "games_analyzed": 0,
               "new_puzzles": 0, "briefs_written": 0,
               "ollama_available": ollama_available()}

    if not args.briefs_only:
        games = pull_recent_rapid_games(args.max_games)
        summary["games_pulled"] = len(games)
        engine = chess.engine.SimpleEngine.popen_uci(ENGINE_BIN)
        engine.configure({"Threads": 4, "Hash": 256})
        try:
            for g in games:
                url = g["url"]
                game_id = url.rstrip("/").split("/")[-1]
                white = g["white"]["username"].lower()
                my_color = chess.WHITE if white == USERNAME else chess.BLACK
                date = time.strftime(
                    "%Y-%m-%d",
                    time.gmtime(g.get("end_time", 0))) if g.get("end_time") else ""
                try:
                    puzzles = find_blunders(
                        g["pgn"], my_color, engine, args.depth)
                except Exception as exc:
                    print(f"WARN: analysis failed for {game_id}: {exc}",
                          file=sys.stderr)
                    continue
                summary["games_analyzed"] += 1
                for p in puzzles:
                    cur = conn.execute(
                        """INSERT OR IGNORE INTO puzzles
                           (game_id, game_url, date, ply, fen, played, best,
                            cp_loss, created_at, next_review)
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (game_id, url, date, p["ply"], p["fen"], p["played"],
                         p["best"], p["cp_loss"], now, now[:10]))
                    if cur.rowcount:
                        summary["new_puzzles"] += 1
                conn.commit()
        finally:
            engine.quit()

    if not args.skip_briefs:
        # Fresh server before any brief: a stale/partial model load is
        # what the OOM killer hits (Nov 21 500s). Restart also starts
        # Ollama when it is not running at all; the pre-analysis
        # availability check is no longer the gate.
        if not restart_ollama():
            summary["ollama_available"] = False
        else:
            summary["ollama_available"] = True
            restart_used = False  # at most one failure-triggered restart/run
            rows = conn.execute(
                "SELECT id, fen, played, best, cp_loss FROM puzzles "
                "WHERE brief IS NULL ORDER BY id").fetchall()
            for pid, fen, played, best, cp_loss in rows:
                brief = None
                for attempt in range(3):
                    try:
                        brief = ollama_brief(fen, played, best, cp_loss)
                        break
                    except Exception as exc:
                        print(f"WARN: brief attempt {attempt + 1} failed for puzzle {pid}: {exc}",
                              file=sys.stderr)
                        if not restart_used:
                            restart_used = True
                            print("INFO: restarting Ollama once after brief failure",
                                  file=sys.stderr)
                            restart_ollama()
                        time.sleep(10)
                if not brief:
                    continue
                conn.execute("UPDATE puzzles SET brief = ? WHERE id = ?",
                             (brief, pid))
                conn.commit()
                summary["briefs_written"] += 1

    total = conn.execute("SELECT COUNT(*) FROM puzzles").fetchone()[0]
    summary["total_puzzles"] = total
    conn.close()
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
