#!/usr/bin/env python3
"""Daily loss watch for chess.com user iamyourchallengersir.

Fetches recent monthly archives from the public chess.com API, finds newly
completed losses, analyzes each with Stockfish, updates state.json, and prints
a JSON report between ###CHESSWATCH_REPORT_START### / ###CHESSWATCH_REPORT_END###.

Never invents games: if chess.com is unreachable or the account's games are
private/gone, it reports that plainly and changes nothing.
"""
import io
import json
import os
import sys
import time
import urllib.request
import urllib.error
import datetime

BASE = os.path.dirname(os.path.abspath(__file__))
ENGINE_BIN = os.path.join(BASE, "stockfish-ubuntu-x86-64-avx2")
STATE_PATH = os.path.join(BASE, "state.json")
ANALYSES_DIR = os.path.join(BASE, "analyses")
USERNAME = "iamyourchallengersir"
UA = {"User-Agent": "MuseChessWatch/1.0"}
ARCHIVE_MONTHS = 6
NEW_WINDOW_DAYS = 30  # used only when there is no previous check on record
SCAN_DEPTH = 14
SCAN_TIME = 0.25
DEEP_DEPTH = 22


def utcnow():
    return datetime.datetime.now(datetime.timezone.utc)


def api(url):
    req = urllib.request.Request(url, headers=UA)
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            return json.load(r), None
    except urllib.error.HTTPError as e:
        return None, "http_%d" % e.code
    except Exception as e:  # URLError, timeout, JSON errors
        return None, "error_%s" % type(e).__name__


def load_state():
    if os.path.exists(STATE_PATH):
        with open(STATE_PATH) as f:
            return json.load(f)
    return {"last_check": None, "seen": {}, "analyzed": {},
            "mistake_log": [], "status": "ok"}


def save_state(s):
    tmp = STATE_PATH + ".tmp"
    with open(tmp, "w") as f:
        json.dump(s, f, indent=1)
    os.replace(tmp, STATE_PATH)


def game_id(url):
    return url.rstrip("/").split("/")[-1]


def outcome(g):
    w, b = g["white"], g["black"]
    me_white = w["username"].lower() == USERNAME
    me, opp = (w, b) if me_white else (b, w)
    if me["result"] == "win":
        r = "win"
    elif opp["result"] == "win":
        r = "loss"
    else:
        r = "draw"
    return r, me_white, me, opp


TERM = {"checkmated": "checkmate", "resigned": "resignation",
        "timeout": "time", "stalemate": "stalemate",
        "agreed": "draw agreement", "repetition": "repetition",
        "insufficient": "insufficient material", "50move": "fifty-move rule",
        "abandoned": "abandonment"}


def cp_of(pov_score):
    """White-pov centipawns; mates map to +/-100000."""
    return pov_score.score(mate_score=100000)


def is_mate_cp(v):
    return v is not None and abs(v) >= 100000 - 2000


def classify(loss):
    if loss <= 25:
        return "best"
    if loss <= 60:
        return "good"
    if loss <= 130:
        return "inaccuracy"
    if loss <= 260:
        return "mistake"
    return "blunder"


def move_label(idx):
    n = idx // 2 + 1
    return ("%d. " % n) if idx % 2 == 0 else ("%d... " % n)


def net_material(board, me):
    vals = {1: 100, 2: 320, 3: 330, 4: 500, 5: 900, 6: 0}
    mine = sum(vals[p.piece_type] for p in board.piece_map().values()
               if p.color == me)
    theirs = sum(vals[p.piece_type] for p in board.piece_map().values()
                 if p.color != me)
    return mine - theirs


def reel_verdict(analysis):
    """Maurice's bar (2026-10-07): a win only gets a reel if it's as great
    as the GerhardSova game — signature tactical shots, clean conversion,
    clock control. Returns {reel_worthy, shots, reasons}."""
    import chess
    if analysis.get("result") != "win":
        return {"reel_worthy": False, "shots": [],
                "reasons": ["not a win"]}
    me_white = analysis["my_color"] == "white"
    me = chess.WHITE if me_white else chess.BLACK
    mpov = 1 if me_white else -1
    moves = analysis.get("moves", [])
    shots = []
    opp_to = None
    for m in moves:
        b = chess.Board(m["fen_before"])
        if (m["idx"] % 2 == 0) == me_white:
            n0 = net_material(b, me)
            try:
                mv = b.parse_san(m["san"])
            except Exception:
                opp_to = None
                continue
            cap_sq = mv.to_square if b.is_capture(mv) else None
            b.push(mv)
            mswing = net_material(b, me) - n0
            recap = cap_sq is not None and cap_sq == opp_to
            if m.get("loss_cp", 9999) <= 25 and mswing >= 200:
                shots.append({"label": m["label"], "san": m["san"],
                              "net": mswing, "recapture": recap,
                              "idx": m["idx"]})
            opp_to = None
        else:
            try:
                opp_to = b.parse_san(m["san"]).to_square
            except Exception:
                opp_to = None
    sig = [s for s in shots if not s["recapture"]]
    total_net = sum(s["net"] for s in shots)
    conv_ok = True
    curve = analysis.get("eval_curve_mpov", [])
    win_idx = next((i for i, v in enumerate(curve) if v >= 200), None)
    if win_idx is not None:
        tail = [v for i, v in enumerate(curve)
                if i > win_idx and i < len(moves)]
        conv_ok = not tail or min(tail) >= 100
    else:
        tail = curve[len(curve) * 2 // 3:]
        conv_ok = not tail or min(tail) >= 100
    clock = analysis.get("clock") or {}
    clock_ok = clock.get("time_left_end_s", 0) >= 120
    reasons = []
    if len(sig) < 1:
        reasons.append("no signature non-recapture shot")
    if total_net < 600:
        reasons.append("total shot material +%d < +600" % (total_net // 100))
    if not conv_ok:
        reasons.append("conversion wobbled after the shot")
    if not clock_ok:
        reasons.append("clock: finished under 2:00 left")
    worthy = not reasons
    if worthy:
        reasons = ["%d signature shot(s), +%d material, clean conversion, %ds left"
                   % (len(sig), total_net // 100,
                      int(clock.get("time_left_end_s", 0)))]
    return {"reel_worthy": worthy,
            "shots": [{"label": s["label"], "san": s["san"]}
                      for s in shots],
            "reasons": reasons}


def clock_stats(pgn_text, me_white, moves, time_control_s=600.0):
    """Maurice's clock usage from [%clk] PGN stamps.

    Returns None when stamps are missing. Otherwise:
    {time_left_end_s, avg_sec_per_move, max_think_s, max_think_move,
     moves_played, time_trouble} with time_trouble = under 60s left.
    """
    import re
    stamps = re.findall(r"\[%clk (\d+):(\d+):([\d.]+)\]", pgn_text)
    if len(stamps) < 4:
        return None
    rem = [int(h) * 3600 + int(m) * 60 + float(s) for h, m, s in stamps]
    n = min(len(rem), len(moves))
    rem = rem[:n]
    mine = [i for i in range(n) if (i % 2 == 0) == me_white]
    if not mine:
        return None
    prev = time_control_s
    spent = []
    max_i, max_s = mine[0], 0.0
    for i in mine:
        s = max(0.0, prev - rem[i])
        spent.append(s)
        if s > max_s:
            max_s, max_i = s, i
        prev = rem[i]
    left_end = rem[mine[-1]]
    return {
        "time_left_end_s": round(left_end, 1),
        "avg_sec_per_move": round(sum(spent) / len(spent), 1),
        "max_think_s": round(max_s, 1),
        "max_think_move": moves[max_i]["label"] if max_i < len(moves) else "",
        "moves_played": len(mine),
        "time_trouble": left_end < 60,
    }


def analyze_loss(gid, g):
    import chess
    import chess.engine
    import chess.pgn

    if not os.path.exists(ENGINE_BIN):
        return None, "engine_missing"
    game = chess.pgn.read_game(io.StringIO(g["pgn"]))
    if game is None:
        return None, "pgn_parse_failed"
    me_white = game.headers.get("White", "").lower() == USERNAME

    engine = chess.engine.SimpleEngine.popen_uci(ENGINE_BIN)
    try:
        engine.configure({"Threads": 2, "Hash": 256})
    except Exception:
        pass
    try:
        board = game.board()
        plies = []
        for mv in game.mainline_moves():
            info = engine.analyse(
                board, chess.engine.Limit(depth=SCAN_DEPTH, time=SCAN_TIME))
            sc = info["score"].white()
            pv = info.get("pv") or [mv]
            plies.append({
                "uci": mv.uci(),
                "fen_before": board.fen(),
                "eval_w": cp_of(sc),
                "best_uci": pv[0].uci(),
            })
            board.push(mv)
        finfo = engine.analyse(
            board, chess.engine.Limit(depth=SCAN_DEPTH, time=SCAN_TIME))
        fsc = finfo["score"].white()
        final_eval_w = cp_of(fsc)

        n = len(plies)
        moves = []
        for i, p in enumerate(plies):
            side = "w" if i % 2 == 0 else "b"
            maurice = (side == "w") == me_white
            eval_after_w = plies[i + 1]["eval_w"] if i + 1 < n else final_eval_w
            b = chess.Board(p["fen_before"])
            mv = chess.Move.from_uci(p["uci"])
            san = b.san(mv)
            best_san = b.san(chess.Move.from_uci(p["best_uci"]))
            if side == "w":
                loss = p["eval_w"] - eval_after_w
            else:
                loss = eval_after_w - p["eval_w"]
            b.push(mv)
            moves.append({
                "idx": i,
                "label": move_label(i) + san,
                "side": side,
                "maurice": maurice,
                "san": san,
                "fen_before": p["fen_before"],
                "fen_after": b.fen(),
                "eval_w": p["eval_w"],
                "eval_after_w": eval_after_w,
                "best_san": best_san,
                "loss_cp": loss,
                "class": classify(loss),
            })

        mpov = 1 if me_white else -1

        def deep(plies_idx, depth):
            out = []
            for i in plies_idx:
                m = moves[i]
                b = chess.Board(m["fen_before"])
                info = engine.analyse(
                    b, chess.engine.Limit(depth=depth, time=1.5))
                sc = info["score"].white()
                pv = info.get("pv") or []
                line = []
                bb = b.copy()
                for pmv in pv[:5]:
                    try:
                        line.append(bb.san(pmv))
                    except Exception:
                        break
                    bb.push(pmv)
                out.append({
                    "idx": i,
                    "label": m["label"],
                    "san": m["san"],
                    "played_eval_w": m["eval_w"],
                    "best_san": b.san(pv[0]) if pv else m["best_san"],
                    "best_eval_w": cp_of(sc),
                    "loss_cp": m["loss_cp"],
                    "class": m["class"],
                    "pv_line": line,
                    "fen_before": m["fen_before"],
                })
            return out

        maurice_moves = [m for m in moves if m["maurice"]]
        mistakes = sorted(
            (m for m in maurice_moves if m["loss_cp"] >= 90),
            key=lambda m: -m["loss_cp"])[:6]
        my_mistakes = deep([m["idx"] for m in mistakes], DEEP_DEPTH)

        opp_moves = [m for m in moves if not m["maurice"]]
        gifts = sorted(
            (m for m in opp_moves if m["loss_cp"] >= 180),
            key=lambda m: -m["loss_cp"])[:3]
        opp_gifts = deep([m["idx"] for m in gifts], 18)

        cands = [m for m in maurice_moves
                 if m["class"] == "best" and abs(m["eval_w"]) <= 250
                 and (m["idx"] // 2 + 1) > 6]
        cands.sort(key=lambda m: -abs(m["eval_w"]))
        my_best = [{"idx": m["idx"], "label": m["label"],
                    "eval_w": m["eval_w"], "fen_before": m["fen_before"]}
                   for m in cands[:4]]

        eval_curve = []
        for m in moves:
            v = m["eval_after_w"] * mpov
            v = max(-800, min(800, v))
            eval_curve.append(v)

        r, _, me, opp = outcome(g)
        loser = me if r == "loss" else opp
        termination = TERM.get(loser["result"], loser["result"])
        try:
            tc_s = float(str(game.headers.get("TimeControl", "600"))
                         .split("+")[0])
        except ValueError:
            tc_s = 600.0
        analysis = {
            "id": gid,
            "url": g["url"],
            "date_iso": datetime.datetime.fromtimestamp(
                g["end_time"], datetime.timezone.utc).isoformat(),
            "time_class": g.get("time_class"),
            "time_control": g.get("time_control"),
            "rated": g.get("rated"),
            "eco": g.get("eco"),
            "my_color": "white" if me_white else "black",
            "my_rating": me["rating"],
            "opp": opp["username"],
            "opp_rating": opp["rating"],
            "result": r,
            "termination": termination,
            "moves": moves,
            "my_mistakes": my_mistakes,
            "my_best": my_best,
            "opp_gifts": opp_gifts,
            "eval_curve_mpov": eval_curve,
            "final_eval_mpov": max(-800, min(800, final_eval_w * mpov)),
            "clock": clock_stats(g["pgn"], me_white, moves, tc_s),
        }
        return analysis, None
    finally:
        try:
            engine.quit()
        except Exception:
            pass


def main():
    max_analyze = None
    for a in sys.argv[1:]:
        if a.startswith("--max-analyze="):
            max_analyze = int(a.split("=", 1)[1])
    if len(sys.argv) >= 4 and sys.argv[1] == "deliver":
        # usage: watch.py deliver <game_id> <widget_id>
        # script-owned state change: mark an analysis as delivered
        gid, wid = sys.argv[2], sys.argv[3]
        state = load_state()
        entry = state["analyzed"].get(gid)
        if not entry:
            print("not_analyzed")
            return 1
        entry["delivered"] = True
        entry["widget"] = wid
        entry["delivered_at"] = utcnow().isoformat()
        save_state(state)
        print("delivered")
        return None
    report = {"status": "ok", "checked_at": utcnow().isoformat()}
    try:
        state = load_state()
        prof, err = api("https://api.chess.com/pub/player/" + USERNAME)
        if err:
            report["status"] = ("private_or_gone"
                                if err == "http_404" else "unreachable")
            report["note"] = ("chess.com profile for %s returned %s; "
                              "pausing the watch instead of guessing."
                              % (USERNAME, err))
            state["status"] = report["status"]
            save_state(state)
            return report
        arch, err = api(
            "https://api.chess.com/pub/player/%s/games/archives" % USERNAME)
        if err or not arch or not arch.get("archives"):
            report["status"] = "unreachable"
            report["note"] = ("could not reach the games archive (%s); "
                              "pausing instead of guessing." % err)
            state["status"] = "unreachable"
            save_state(state)
            return report

        archives = arch["archives"][-ARCHIVE_MONTHS:]
        games = []
        for a in archives:
            data, err = api(a)
            if err or not data:
                continue
            games.extend(data.get("games", []))
        games.sort(key=lambda g: g["end_time"])
        report["games_scanned"] = len(games)

        if state["last_check"]:
            window_start = datetime.datetime.fromisoformat(
                state["last_check"]).timestamp()
        else:
            window_start = time.time() - NEW_WINDOW_DAYS * 86400
        report["window_days"] = round((time.time() - window_start) / 86400, 1)

        os.makedirs(ANALYSES_DIR, exist_ok=True)
        new_games = 0
        new_losses = []
        new_wins = []
        recent_losses = []
        loss_candidates = []
        win_candidates = []
        for g in games:
            gid = game_id(g["url"])
            r, me_white, me, opp = outcome(g)
            if gid not in state["seen"]:
                state["seen"][gid] = {"end": g["end_time"], "result": r}
                new_games += 1
            if r == "loss" and g["end_time"] >= window_start:
                recent_losses.append({
                    "id": gid,
                    "date": datetime.datetime.fromtimestamp(
                        g["end_time"], datetime.timezone.utc).isoformat(),
                    "opp": opp["username"],
                    "opp_rating": opp["rating"],
                    "my_color": "white" if me_white else "black",
                    "time_class": g.get("time_class"),
                })
            if (r == "loss" and g["end_time"] >= window_start
                    and gid not in state["analyzed"]):
                loss_candidates.append((g["end_time"], gid, g))
            if (r == "win" and g["end_time"] >= window_start
                    and gid not in state["analyzed"]):
                win_candidates.append((g["end_time"], gid, g))
        # most recent first; cap how many get full engine analysis
        loss_candidates.sort(key=lambda x: x[0], reverse=True)
        if max_analyze is not None:
            skipped = loss_candidates[max_analyze:]
            loss_candidates = loss_candidates[:max_analyze]
            for _, gid, _ in skipped:
                state["seen"][gid]  # already recorded; stays unanalyzed
        for _, gid, g in loss_candidates:
            analysis, aerr = analyze_loss(gid, g)
            if aerr:
                report.setdefault("analysis_errors", []).append(
                    {"id": gid, "error": aerr})
                continue
            apath = os.path.join(ANALYSES_DIR, gid + ".json")
            with open(apath, "w") as f:
                json.dump(analysis, f)
            state["analyzed"][gid] = {"at": utcnow().isoformat(),
                                     "delivered": False}
            state["mistake_log"].append({
                "game_id": gid,
                "date": analysis["date_iso"],
                "top": [{"move": m["label"], "played": m["san"],
                         "best": m["best_san"], "loss_cp": m["loss_cp"],
                         "label": ""}
                        for m in analysis["my_mistakes"][:3]],
            })
            new_losses.append({
                "id": gid,
                "url": g["url"],
                "date": analysis["date_iso"],
                "opp": analysis["opp"],
                "opp_rating": analysis["opp_rating"],
                "my_rating": analysis["my_rating"],
                "my_color": analysis["my_color"],
                "time_class": analysis["time_class"],
                "termination": analysis["termination"],
                "analysis": apath,
            })
        # most recent first
        new_losses.sort(key=lambda x: x["date"], reverse=True)
        recent_losses.sort(key=lambda x: x["date"], reverse=True)
        # wins: analyze for the reel bar (cap 3 per run; losses first)
        win_candidates.sort(key=lambda x: x[0], reverse=True)
        for _, gid, g in win_candidates[:3]:
            analysis, aerr = analyze_loss(gid, g)
            if aerr:
                report.setdefault("analysis_errors", []).append(
                    {"id": gid, "error": aerr})
                continue
            apath = os.path.join(ANALYSES_DIR, gid + ".json")
            with open(apath, "w") as f:
                json.dump(analysis, f)
            state["analyzed"][gid] = {"at": utcnow().isoformat(),
                                     "delivered": False}
            verdict = reel_verdict(analysis)
            new_wins.append({
                "id": gid,
                "url": g["url"],
                "date": analysis["date_iso"],
                "opp": analysis["opp"],
                "opp_rating": analysis["opp_rating"],
                "my_rating": analysis["my_rating"],
                "my_color": analysis["my_color"],
                "time_class": analysis["time_class"],
                "termination": analysis["termination"],
                "analysis": apath,
                "reel_worthy": verdict["reel_worthy"],
                "reel_reasons": verdict["reasons"],
                "shots": verdict["shots"],
            })
        new_wins.sort(key=lambda x: x["date"], reverse=True)

        state["last_check"] = utcnow().isoformat()
        state["status"] = "ok"
        save_state(state)
        report["new_games"] = new_games
        report["new_losses"] = new_losses
        report["new_wins"] = new_wins
        report["recent_losses_in_window"] = recent_losses
        report["note"] = ("analyzed %d new loss(es) and %d new win(s); "
                          "most recent first."
                          % (len(new_losses), len(new_wins)))
        return report
    except Exception as e:
        report["status"] = "script_error"
        report["note"] = "watch script failed: %s: %s" % (
            type(e).__name__, e)
        return report


if __name__ == "__main__":
    rep = main()
    if rep is not None:
        print("###CHESSWATCH_REPORT_START###")
        print(json.dumps(rep, indent=1))
        print("###CHESSWATCH_REPORT_END###")
