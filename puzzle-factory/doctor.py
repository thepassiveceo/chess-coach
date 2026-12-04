#!/usr/bin/env python3
"""Chess Opening Doctor for Maurice's puzzle factory.

Adapts the "Chess opening doctor" blueprint (Ollama + Stockfish stack) to
Maurice's actual setup:

  - Games come from his chess.com account (iamyourchallengersir, rapid,
    standard chess only) via the public chess.com API -- NOT the Lichess
    games API. He plays on chess.com, not Lichess.
  - The Lichess Masters explorer (public, no auth) is still used for
    Masters win/draw/loss stats, cached locally in SQLite.
  - Stockfish 17.1 (the binary already on this box) at depth 22, Threads 4,
    Hash 256, UCI_ShowWDL if accepted -- the blueprint's Stockfish 18 is
    not installed and not needed.
  - No n8n: the existing cron-style flow (Python -> Ollama -> SQLite) does
    the orchestration, same as the blunder factory.

What it does:
  1. Pulls his most recent rapid games (default 50, backfill with
     --max-games 200) and skips games already recorded in doctor_games,
     so later runs are incremental.
  2. For each of his moves within the first 12 full moves of a game (his
     moves among the first 24 plies), computes the centipawn loss exactly
     like the blunder factory (pre-move eval minus post-move eval negated
     back to the mover, mates mapped via mate_score=10000) and the
     Masters winrate for his color for the move played vs the top
     Masters alternative for his color.
  3. Flags an opening leak when cp_loss >= 100 OR the Masters winrate
     drop vs the top alternative is > 8 percentage points. Positions
     with no Masters data are flagged on centipawns only.
  4. DEFECT GUARD: a leak is never stored when the engine's best move
     equals the played move (several factory rows from Nov 2-3 showed this
     impossible pattern, indicating an inconsistent engine pv/score pair
     under multithreaded search). Only positions that would otherwise be
     flagged are counted as skipped_anomaly; a best==played position
     below the flag thresholds is simply not a leak and is not counted.
  5. Writes an Ollama llama3.1:8b fix brief per leak (3 bullets, trap to
     avoid, 5-move fix line, under 80 words) AFTER the engine has quit,
     so Stockfish never competes with Ollama for memory (same split as
     the blunder factory). A failed brief (3 tries) stays NULL and never
     stops the run; fill NULL briefs later with --briefs-only.
  6. ECO/opening come from the game's PGN headers; "Unknown"/"" when
     absent. No ECO-classification dependency is used.

Storage (new tables in puzzles.db; the existing `puzzles` table is never
touched):
  - opening_leaks: one row per flagged leak, UNIQUE(game_id, ply).
  - doctor_games: one row per analyzed game (makes runs incremental).
  - masters_cache: Lichess Masters explorer responses by FEN, refetched
    when older than 30 days.

Usage:
  doctor.py [--max-games N] [--depth 22] [--skip-briefs]
  doctor.py --briefs-only   (fill NULL briefs without re-analyzing)
  doctor.py --eco C50   (leak rate, worst 5 leaks, fix briefs for an ECO)
"""

import argparse
import io
import json
import os
import sqlite3
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone

import chess
import chess.engine
import chess.pgn

USERNAME = "iamyourchallengersir"
API_BASE = "https://api.chess.com/pub"
USER_AGENT = "PuzzleFactory/1.0 (https://thepassive.ceo)"
BASE = os.path.dirname(os.path.abspath(__file__))
ENGINE_BIN = "/home/hatch/workspace/chess-watch/stockfish-ubuntu-x86-64-avx2"
DB_PATH = os.path.join(BASE, "puzzles.db")
OLLAMA_URL = "http://localhost:11434/api/generate"
OLLAMA_TAGS = "http://localhost:11434/api/tags"
OLLAMA_MODEL = "llama3.1:8b"
OLLAMA_BIN = os.path.join(BASE, "bin", "ollama")
OLLAMA_LOG = os.path.join(BASE, "ollama.log")
MASTERS_URL = "https://explorer.lichess.ovh/masters"

OPENING_PLIES = 24          # first 12 full moves
CP_THRESHOLD = 100          # centipawns
MASTERS_DROP_THRESHOLD = 8.0  # percentage points
MASTERS_MAX_AGE_DAYS = 30
MASTERS_SLEEP = 0.2
BRIEF_RETRIES = 3
BRIEF_RETRY_PAUSE = 10
_masters_warn_count = 0
_BRIEF_RESTART_USED = False  # at most one failure-triggered Ollama restart per run


def _masters_warn(msg):
    global _masters_warn_count
    if _masters_warn_count < 3:
        print(f"WARN: {msg}", file=sys.stderr)
        _masters_warn_count += 1


def http_get_json(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.load(resp)


def pull_recent_rapid_games(max_games):
    """Most recent rapid games (standard chess only), newest first."""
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


def init_db(conn):
    conn.execute("""
        CREATE TABLE IF NOT EXISTS opening_leaks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            game_id TEXT NOT NULL,
            game_url TEXT NOT NULL,
            date TEXT,
            eco TEXT,
            opening TEXT,
            ply INTEGER NOT NULL,
            fen TEXT NOT NULL,
            played TEXT NOT NULL,
            best TEXT NOT NULL,
            cp_loss INTEGER NOT NULL,
            masters_played TEXT,
            masters_best TEXT,
            masters_drop REAL,
            brief TEXT,
            next_review TEXT,
            interval_days INTEGER DEFAULT 1,
            reps INTEGER DEFAULT 0,
            UNIQUE(game_id, ply)
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS doctor_games (
            game_id TEXT PRIMARY KEY,
            eco TEXT,
            moves_checked INTEGER NOT NULL,
            leaks_found INTEGER NOT NULL,
            checked_at TEXT NOT NULL
        )
    """)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS masters_cache (
            fen TEXT PRIMARY KEY,
            payload TEXT NOT NULL,
            fetched_at TEXT NOT NULL
        )
    """)
    conn.commit()


def _cache_fresh(fetched_at):
    try:
        dt = datetime.fromisoformat(fetched_at)
    except (TypeError, ValueError):
        return False
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    age = datetime.now(timezone.utc) - dt
    return age.days < MASTERS_MAX_AGE_DAYS


def masters_fetch(fen, conn):
    """Return (parsed Masters payload or None, fetched_over_network bool).

    Serves from masters_cache when the entry is fresher than 30 days;
    otherwise fetches over the network (polite 0.2s sleep, one retry
    after a 429) and caches the response. Failures return (None, False)
    and are never cached, so the position falls back to centipawn-only
    flagging.
    """
    row = conn.execute(
        "SELECT payload, fetched_at FROM masters_cache WHERE fen = ?",
        (fen,)).fetchone()
    if row and _cache_fresh(row[1]):
        try:
            return json.loads(row[0]), False
        except (TypeError, ValueError):
            pass  # corrupt cache entry: refetch below
    url = f"{MASTERS_URL}?fen={urllib.parse.quote(fen, safe='')}&moves=12"
    time.sleep(MASTERS_SLEEP)
    for attempt in range(2):
        try:
            data = http_get_json(url)
            conn.execute(
                "INSERT OR REPLACE INTO masters_cache (fen, payload, fetched_at)"
                " VALUES (?, ?, ?)",
                (fen, json.dumps(data),
                 datetime.now(timezone.utc).isoformat()))
            conn.commit()
            return data, True
        except urllib.error.HTTPError as exc:
            if exc.code == 429 and attempt == 0:
                time.sleep(5)
                continue
            _masters_warn(f"masters fetch failed for fen {fen[:40]}...: {exc}")
            return None, False
        except Exception as exc:  # network error, bad JSON, ...
            _masters_warn(f"masters fetch failed for fen {fen[:40]}...: {exc}")
            return None, False
    return None, False


def masters_stats(payload, played_uci, my_color):
    """Winrate comparison for the played move vs the top Masters move.

    Returns (played_str, best_str, drop_pp) where the strings are
    "SAN: white/draws/black" and drop_pp is the winrate drop in
    percentage points, or None when the drop cannot be computed
    (played move not in the explorer's top-12 list, or no data).
    """
    if not payload:
        return None, None, None
    moves = payload.get("moves") or []

    def winrate(m):
        total = m.get("white", 0) + m.get("draws", 0) + m.get("black", 0)
        if total <= 0:
            return None
        if my_color == chess.WHITE:
            return m.get("white", 0) / total
        return m.get("black", 0) / total

    scored = []
    for m in moves:
        wr = winrate(m)
        if wr is not None:
            scored.append((wr, m))
    if not scored:
        return None, None, None
    top_wr, top_m = max(scored, key=lambda t: t[0])
    best_str = (f"{top_m.get('san', top_m.get('uci', '?'))}: "
                f"{top_m.get('white', 0)}/{top_m.get('draws', 0)}/"
                f"{top_m.get('black', 0)}")
    played = None
    for m in moves:
        if m.get("uci") == played_uci:
            played = m
            break
    if played is None:
        return None, best_str, None
    played_wr = winrate(played)
    if played_wr is None:
        return None, best_str, None
    played_str = (f"{played.get('san', played_uci)}: "
                  f"{played.get('white', 0)}/{played.get('draws', 0)}/"
                  f"{played.get('black', 0)}")
    return played_str, best_str, (top_wr - played_wr) * 100.0


def ollama_available():
    try:
        req = urllib.request.Request(
            OLLAMA_TAGS, headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.load(resp)
        models = [m.get("name", "") for m in data.get("models", [])]
        return any(OLLAMA_MODEL in m for m in models)
    except Exception:
        return False


def ensure_ollama():
    """Make sure Ollama serves from the persistent install, if possible."""
    if ollama_available():
        return True
    if not os.path.exists(OLLAMA_BIN):
        print("WARN: persistent Ollama binary missing; briefs will be NULL",
              file=sys.stderr)
        return False
    os.system(
        f"nohup {OLLAMA_BIN} serve >> {OLLAMA_LOG} 2>&1 &")
    time.sleep(10)
    ok = ollama_available()
    if not ok:
        print("WARN: Ollama still not serving after restart; briefs NULL",
              file=sys.stderr)
    return ok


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


def ollama_brief(fen, played, best, cp_loss, masters_text):
    prompt = (
        f"Position (FEN): {fen}\n"
        f"Move played: {played}\n"
        f"Best move: {best}\n"
        f"Centipawn loss: {cp_loss}\n"
        f"Masters stats: {masters_text}\n\n"
        f"You are a chess opening coach. Explain in 3 bullets why {best} "
        f"is better than {played} here, and what trap to avoid. Then give "
        f"a 5-move fix line to memorize. Rules: keep the whole brief under "
        f"80 words. The fix line must be a legal continuation from the "
        f"position above, written in SAN starting with the side to move "
        f"— never restart from the opening and never give a generic "
        f"opening sequence. Write out all 5 moves completely, then end "
        f"with a complete sentence. Never stop mid-move or mid-word."
    )
    payload = json.dumps({
        "model": OLLAMA_MODEL, "prompt": prompt, "stream": False,
        # Cap high enough to finish the fix line and a closing sentence;
        # the old 160 cap truncated briefs mid-move. 256 still bounds
        # run time on this CPU box.
        "options": {"num_predict": 256},
    }).encode()
    req = urllib.request.Request(
        OLLAMA_URL, data=payload,
        headers={"Content-Type": "application/json", "User-Agent": USER_AGENT},
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        return json.load(resp)["response"].strip()


def write_brief(fen, played, best, cp_loss, masters_text):
    """Ollama brief with retries; returns None if all tries fail.

    On the first generate failure of the run, restart Ollama once and
    retry (the Nov 21 500s were an OOM-killed model load; a fresh
    server frees that memory). At most one failure-triggered restart
    per run; later failures just retry and stay NULL.
    """
    global _BRIEF_RESTART_USED
    for attempt in range(BRIEF_RETRIES):
        try:
            text = ollama_brief(fen, played, best, cp_loss, masters_text)
            if text:
                return text
        except Exception as exc:
            print(f"WARN: brief attempt {attempt + 1} failed: {exc}",
                  file=sys.stderr)
            if not _BRIEF_RESTART_USED:
                _BRIEF_RESTART_USED = True
                print("INFO: restarting Ollama once after brief failure",
                      file=sys.stderr)
                restart_ollama()
        if attempt < BRIEF_RETRIES - 1:
            time.sleep(BRIEF_RETRY_PAUSE)
    return None


def fill_briefs(conn, summary):
    """Write Ollama briefs for leaks with brief IS NULL.

    Runs after the engine has quit, so Stockfish never competes with
    Ollama for memory (same split as the blunder factory). Updates
    summary in place. Briefs that still fail after retries stay NULL
    and are retried by a later run.
    """
    global _BRIEF_RESTART_USED
    # Fresh server before any brief: a stale/partial model load is what
    # the OOM killer hits (Nov 21 500s). Restart also starts Ollama
    # when it is not running at all.
    if not restart_ollama():
        summary["ollama_available"] = False
        return
    summary["ollama_available"] = True
    rows = conn.execute(
        "SELECT id, fen, played, best, cp_loss, masters_played, "
        "masters_best, masters_drop FROM opening_leaks "
        "WHERE brief IS NULL ORDER BY id").fetchall()
    consecutive_failed = 0
    for n, (lid, fen, played, best, cp_loss, mp, mb, drop) in enumerate(rows, 1):
        if mp is not None:
            drop_str = f"{drop:.1f}pp" if drop is not None else "n/a"
            masters_text = (f"played {mp}, top alternative {mb}, "
                            f"winrate drop {drop_str}")
        elif mb is not None:
            masters_text = (f"played move not in Masters top 12, "
                            f"top alternative {mb}")
        else:
            masters_text = "no Masters data"
        brief = write_brief(fen, played, best, cp_loss, masters_text)
        if brief is not None:
            consecutive_failed = 0
            summary["briefs_written"] += 1
            conn.execute("UPDATE opening_leaks SET brief = ? WHERE id = ?",
                         (brief, lid))
        else:
            consecutive_failed += 1
            if consecutive_failed >= 3:
                # Server may have died mid-phase; try to revive it
                # once before continuing (failed briefs stay NULL).
                # Guarded by the same once-per-run flag as write_brief,
                # so this never causes a second failure restart.
                if not _BRIEF_RESTART_USED:
                    _BRIEF_RESTART_USED = True
                    restart_ollama()
                consecutive_failed = 0
        if n % 5 == 0 or n == len(rows):
            conn.commit()
            print(f"[briefs {n}/{len(rows)}]")
    conn.commit()


def eco_report(conn, eco):
    row = conn.execute(
        "SELECT COUNT(*), COALESCE(SUM(moves_checked), 0), "
        "COALESCE(SUM(leaks_found), 0) FROM doctor_games WHERE eco = ?",
        (eco,)).fetchone()
    if not row or row[0] == 0:
        row = conn.execute(
            "SELECT COUNT(*), COALESCE(SUM(moves_checked), 0), "
            "COALESCE(SUM(leaks_found), 0) FROM doctor_games WHERE eco = ?",
            (eco.upper(),)).fetchone()
        if not row or row[0] == 0:
            print(f"No data for ECO {eco}.")
            return
        eco = eco.upper()
    games, moves, leaks = row
    rate = (leaks / moves * 100.0) if moves else 0.0
    print(f"ECO {eco}: {games} game(s), {moves} opening move(s) checked, "
          f"{leaks} leak(s), leak rate {rate:.1f}%")
    worst = conn.execute(
        "SELECT game_id, game_url, ply, played, best, cp_loss, brief "
        "FROM opening_leaks WHERE eco = ? ORDER BY cp_loss DESC LIMIT 5",
        (eco,)).fetchall()
    if not worst:
        print("No leaks recorded for this ECO.")
        return
    print("Worst 5 leaks:")
    for gid, url, ply, played, best, cp, brief in worst:
        print(f"  - {url} ply {ply}: played {played}, best {best}, "
              f"{cp} cp lost")
        if brief:
            print(f"    Fix: {brief}")
        else:
            print("    Fix: (no brief)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--max-games", type=int, default=50)
    ap.add_argument("--depth", type=int, default=22)
    ap.add_argument("--skip-briefs", action="store_true")
    ap.add_argument("--briefs-only", action="store_true")
    ap.add_argument("--eco", type=str, default=None)
    args = ap.parse_args()

    conn = sqlite3.connect(DB_PATH)
    init_db(conn)

    if args.eco:
        eco_report(conn, args.eco)
        return

    now = time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime())
    today = time.strftime("%Y-%m-%d", time.gmtime())
    summary = {"games_pulled": 0, "games_checked": 0, "moves_checked": 0,
               "leaks_found": 0, "briefs_written": 0, "briefs_null": 0,
               "masters_fetched": 0, "skipped_anomaly": 0,
               "skipped_no_pv": 0, "wdl_enabled": False,
               "ollama_available": False}

    if args.briefs_only:
        fill_briefs(conn, summary)
        summary["briefs_null"] = conn.execute(
            "SELECT COUNT(*) FROM opening_leaks WHERE brief IS NULL"
        ).fetchone()[0]
        print(json.dumps(summary))
        return

    games = pull_recent_rapid_games(args.max_games)
    summary["games_pulled"] = len(games)
    checked = {r[0] for r in conn.execute(
        "SELECT game_id FROM doctor_games").fetchall()}
    todo = []
    for g in games:
        gid = g["url"].rstrip("/").split("/")[-1]
        if gid not in checked:
            todo.append((gid, g))
    print(f"Pulled {len(games)} games, {len(todo)} not yet doctor-checked.")

    if not todo:
        print(json.dumps(summary))
        return

    # Pass 1: parse games, collect his opening-move positions.
    parsed = []  # (gid, url, date, eco, opening, my_color, moves, fens, sans, turns)
    needed_fens = set()
    for gid, g in todo:
        url = g["url"]
        white = g["white"]["username"].lower()
        my_color = chess.WHITE if white == USERNAME else chess.BLACK
        date = time.strftime(
            "%Y-%m-%d",
            time.gmtime(g.get("end_time", 0))) if g.get("end_time") else ""
        game = chess.pgn.read_game(io.StringIO(g["pgn"]))
        if game is None:
            print(f"WARN: could not parse PGN for {gid}", file=sys.stderr)
            continue
        eco = game.headers.get("ECO", "") or "Unknown"
        opening = game.headers.get("Opening", "") or ""
        moves = list(game.mainline_moves())
        k = min(OPENING_PLIES, len(moves))
        board = game.board()
        fens, sans, turns = [], [], []
        for i in range(k):
            fens.append(board.fen())
            sans.append(board.san(moves[i]))
            turns.append(board.turn)
            board.push(moves[i])
        fens.append(board.fen())  # position after the last walked ply
        parsed.append((gid, url, date, eco, opening, my_color,
                       moves[:k], fens, sans, turns))
        for i in range(k):
            if turns[i] == my_color:
                needed_fens.add(fens[i])

    # Pass 2: Masters cache fill (deduplicated FENs first).
    masters_cache_rows_before = conn.execute(
        "SELECT COUNT(*) FROM masters_cache").fetchone()[0]
    masters_data = {}
    for fen in sorted(needed_fens):
        payload, fetched = masters_fetch(fen, conn)
        if fetched:
            summary["masters_fetched"] += 1
        masters_data[fen] = payload
    print(f"Masters: {len(needed_fens)} unique opening FENs needed, "
          f"{summary['masters_fetched']} fetched new "
          f"(cache had {masters_cache_rows_before} rows).")

    # Pass 3: engine analysis + flagging. Leaks are stored with
    # brief=NULL here; briefs are written in phase B after the engine
    # quits (see fill_briefs), so Stockfish never competes with Ollama.
    engine = chess.engine.SimpleEngine.popen_uci(ENGINE_BIN)
    engine.configure({"Threads": 4, "Hash": 256})
    try:
        engine.configure({"UCI_ShowWDL": True})
        summary["wdl_enabled"] = True
    except Exception:
        print("NOTE: UCI_ShowWDL not accepted; proceeding on cp evals only",
              file=sys.stderr)
    fen_cache = {}  # fen -> (eval_cp, pv0 move or None)
    try:
        for idx, (gid, url, date, eco, opening, my_color,
                  moves, fens, sans, turns) in enumerate(parsed, 1):
            k = len(moves)

            def analyze(fen):
                if fen not in fen_cache:
                    info = engine.analyse(chess.Board(fen),
                                          chess.engine.Limit(depth=args.depth))
                    score = info["score"].pov(chess.Board(fen).turn)
                    pv = info.get("pv", [])
                    fen_cache[fen] = (eval_cp(score), pv[0] if pv else None)
                return fen_cache[fen]

            moves_checked = 0
            leaks_found = 0
            for i in range(k):
                if turns[i] != my_color:
                    continue
                moves_checked += 1
                pre_cp, best_move = analyze(fens[i])
                post_cp = -analyze(fens[i + 1])[0]
                cp_loss = pre_cp - post_cp
                played = sans[i]
                if best_move is None:
                    summary["skipped_no_pv"] += 1
                    continue
                best = chess.Board(fens[i]).san(best_move)
                payload = masters_data.get(fens[i])
                played_str, best_str, drop = masters_stats(
                    payload, moves[i].uci(), my_color)
                flag = cp_loss >= CP_THRESHOLD
                if drop is not None and drop > MASTERS_DROP_THRESHOLD:
                    flag = True
                if not flag:
                    continue
                if best == played:
                    # Flagged yet best == played: inconsistent pv/score
                    # pair. Never store it; count it as an anomaly.
                    summary["skipped_anomaly"] += 1
                    continue
                # Brief is written in phase B (after engine.quit);
                # store NULL here so an interrupted brief phase can be
                # resumed with --briefs-only.
                brief = None
                cur = conn.execute(
                    """INSERT OR IGNORE INTO opening_leaks
                       (game_id, game_url, date, eco, opening, ply, fen,
                        played, best, cp_loss, masters_played, masters_best,
                        masters_drop, brief, next_review)
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (gid, url, date, eco, opening, i, fens[i], played, best,
                     cp_loss, played_str, best_str, drop, brief, today))
                leaks_found += 1
            conn.execute(
                "INSERT OR IGNORE INTO doctor_games "
                "(game_id, eco, moves_checked, leaks_found, checked_at) "
                "VALUES (?, ?, ?, ?, ?)",
                (gid, eco, moves_checked, leaks_found, now))
            conn.commit()
            summary["games_checked"] += 1
            summary["moves_checked"] += moves_checked
            summary["leaks_found"] += leaks_found
            print(f"[{idx}/{len(parsed)}] {gid} eco={eco} "
                  f"moves={moves_checked} leaks={leaks_found}")
    finally:
        engine.quit()

    # Phase B: briefs (engine is quit by now).
    if not args.skip_briefs:
        fill_briefs(conn, summary)
    summary["briefs_null"] = conn.execute(
        "SELECT COUNT(*) FROM opening_leaks WHERE brief IS NULL"
    ).fetchone()[0]
    summary["masters_cache_rows"] = conn.execute(
        "SELECT COUNT(*) FROM masters_cache").fetchone()[0]
    print(json.dumps(summary))


if __name__ == "__main__":
    main()
