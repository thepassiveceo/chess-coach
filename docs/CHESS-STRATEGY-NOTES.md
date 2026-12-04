# Chess Strategy — operating notes

Preserved from the Chess strategy side chat and the daily run records, December 4, 2026. This is how the coach ran, day to day.

## Accounts

- chess.com: iamyourchallengersir (switched from highpressurecooker on Sep 29, 2026; the old account is abandoned).
- chess.com's Published-Data API is public/read-only — no login, no token. A User-Agent header is required.

## Daily puzzle factory (11:10 AM Detroit)

1. Make sure Ollama is serving so coaching briefs can be written: check `curl -s http://localhost:11434/api/tags`. If it fails, start it from the persistent install with `nohup ~/workspace/chess-watch/puzzle-factory/bin/ollama serve >> ~/workspace/chess-watch/puzzle-factory/ollama.log 2>&1 &` and wait ~10s (that path survives restarts; do not rely on `/usr/local/bin/ollama`, which gets wiped). If the persistent binary is missing entirely, run the script with `--skip-briefs` and note Ollama is still pending — do not reinstall anything on your own.
2. Run: `~/workspace/chess-watch/chessenv/bin/python ~/workspace/chess-watch/puzzle-factory/puzzle_factory.py --max-games 50 --depth 16`. The script pulls his most recent 50 rapid games, flags his 150cp+ blunders with Stockfish 17.1, stores them in `puzzles.db` (INSERT OR IGNORE, so reruns never duplicate), and writes Ollama briefs for puzzles lacking one.
3. Verify with a direct foreground sqlite3 count query against puzzles.db — never trust the script's printed counts alone.
4. Run the opening doctor for games not yet doctor-checked: `~/workspace/chess-watch/chessenv/bin/python ~/workspace/chess-watch/puzzle-factory/doctor.py`. It checks only games not yet in doctor_games (incremental), analyzes his moves in the first 12 full moves at depth 22, flags opening leaks (100cp+ lost), stores them in opening_leaks with Ollama fix briefs, and never touches the puzzles table. Masters stats stay engine-only (Lichess explorer returns 401 anonymous) unless a token is added later. Verify with a direct foreground sqlite3 count query (doctor_games, opening_leaks, briefs non-NULL) — never trust the script's printed counts alone. If the doctor run is interrupted, do not rerun the whole backfill — the next day's incremental run picks up unanalyzed games and unbriefed leaks automatically.
5. Report only if new puzzles > 0 OR new doctor leaks > 0: the count of new puzzles, the total in the database, and one example (the biggest cp-loss puzzle: game link, move played, best move); plus, when new leaks exist, the count of new leaks, the total leaks, and one example (the biggest cp-loss leak: game link, move played, best move). If zero new puzzles and zero new leaks, stay silent.

State Dec 1, 2026 (last verified run): 453 puzzles (452 briefed, 1 unbriefed — Ollama OOM-killed the brief), 257 opening leaks (all briefed), 185 doctor-checked games. Known quirk: a played==best row (game 187940622140, 378cp) appears 7 times — do not touch it.

## Daily loss watch (11:40 AM Detroit)

Run: `/home/hatch/workspace/chess-watch/chessenv/bin/python /home/hatch/workspace/chess-watch/watch.py`

The script prints a JSON report between `###CHESSWATCH_REPORT_START###` and `###CHESSWATCH_REPORT_END###`. Rules:

- status "ok": hand back the full new_losses entries verbatim — game URL, date, opponent, both ratings, Maurice's color, time class, termination, and the analysis file path for each game. Also hand back the new_wins entries verbatim with their reel_worthy flag, reel_reasons, and shots. If new_losses is empty, report "no new losses". If no new wins either, nothing needs to reach Maurice beyond that.
- status "unreachable", "private_or_gone", or "script_error": hand back the status and the note verbatim. The watch pauses in these cases instead of guessing.
- Never invent games or results. Never edit state.json by hand — the script manages it (use `watch.py deliver <game_id> <widget_id>` to mark delivery). If the script reports an analysis error for a game, include it; the Chess strategy agent decides how to handle it.

Clock check (added Oct 6, 2026, at Maurice's request): each analysis carries a "clock" section computed from the PGN timestamps. When clock.time_trouble is true (finished with under 60 seconds left), the breakdown widget renders a "Clock check" callout automatically — mention the time-left figure in the delivery message (e.g. "finished with 12s left, 17s/move average").

## Reel workflow (Maurice's standing order, Oct 7, 2026)

The watch analyzes new wins too and scores each with reel_verdict — the GerhardSova bar: a win with signature tactical shots (engine-best moves winning 200+ net material), total shot material +600 or more, clean conversion once winning (never slipped under +100 after hitting +200), and 2+ minutes left on the clock. Chess.com doesn't expose its brilliant/great tags in the public API, so the agent judges with this engine bar instead — Maurice delegated the call ("you be the judge, since you are the mentor"). For every new win with reel_worthy=true, report it to Maurice for review. Nothing is built or posted without his explicit go-ahead on that exact video — review-before-schedule always.

VIDEO PAUSE (Oct 26, 2026, standing): no builds and no new posts until he lifts it. Local pipeline when building: real board animation + TTS voiceover, 9:16 — Pixmo cannot render accurate chess positions. Facebook Stories are not supported by the posting tool. Posting rule: every post carries thepassive.ceo, never just a Muse link.

Pause checklist (Oct 12, 2026): before a reel is posted, check Maurice's current platform pauses and never post to a paused platform. State as of Oct 12: Threads paused; Instagram skipped for this workflow while the IG pause/rate-limit cap applies. A 429 mid-post stops that platform entirely — no partial posts. Re-check the current pauses on every run; do not treat the snapshot as permanent.

## History

- Oct 30, 2026: first factory run (Maurice's go-ahead) — 50 most recent rapid games, 171 puzzles across 42 games (Oct 9–28, 2026). Ollama briefs complete: 185/185 briefed.
- Nov 27, 2026: Maurice ordered the Chess strategy agent to own all chess work — factory + doctor + loss watch moved there; nothing about chess lands in Alfred's Log anymore.
- Dec 1, 2026: factory 453 puzzles / 257 leaks; new puzzle game 188384473622 (Bxe6+ vs Qxe6+, 782cp) — same game as the Nov 30 win that also produced that day's 2 opening leaks.
- Dec 4, 2026: retired by Maurice's order. The coach was turned into this repo; the schedules, goals, and strategy chat were removed.
