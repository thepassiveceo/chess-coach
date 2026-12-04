---
id: chess-puzzle-factory-daily
title: Chess puzzle factory daily run
enabled: true
owner: goal:chess-puzzle-factory
mode: task
schedule:
  kind: daily
  timezone: '@user.current'
  time: 11:10:00
timeout_secs: 3600
delivery:
  - chat_id: a026c9af-6e6a-441c-9289-735d53c56d09
metadata:
  tags: [cron:exact-time]
  originating_chat_context_json: '{"chat_id":"82ec5031-9632-4051-a528-b3537a34f3f7","origin_provider":"main","chat_kind":"direct","event_kind":"message","require_mention":false,"device_id":"8d8a6c9b13a671db"}'
  presentation_locale: en-US
---
Daily chess puzzle factory run (Maurice's chess.com account, iamyourchallengersir).

1. Make sure Ollama is serving so coaching briefs can be written: check `curl -s http://localhost:11434/api/tags`. If it fails, start it from the persistent install with `nohup ~/workspace/chess-watch/puzzle-factory/bin/ollama serve >> ~/workspace/chess-watch/puzzle-factory/ollama.log 2>&1 &` and wait ~10s (that path survives restarts; do not rely on /usr/local/bin/ollama, which gets wiped). If the persistent binary is missing entirely, run the script with --skip-briefs and note Ollama is still pending — do not reinstall anything on your own.
2. Run: `~/workspace/chess-watch/chessenv/bin/python ~/workspace/chess-watch/puzzle-factory/puzzle_factory.py --max-games 50 --depth 16`
   The script pulls his most recent 50 rapid games from chess.com's public API, flags his 150cp+ blunders with Stockfish 17.1, stores them in ~/workspace/chess-watch/puzzle-factory/puzzles.db (INSERT OR IGNORE, so reruns never duplicate), and writes Ollama briefs for puzzles lacking one.
3. Verify with a direct foreground sqlite3 count query against puzzles.db — never trust the script's printed counts alone.
4. Run the opening doctor check for any games not yet doctor-checked: `~/workspace/chess-watch/chessenv/bin/python ~/workspace/chess-watch/puzzle-factory/doctor.py`
   The script checks only games not yet in doctor_games (incremental), analyzes Maurice's moves in the first 12 full moves at depth 22, flags opening leaks (100cp+ lost), stores them in opening_leaks with Ollama fix briefs, and never touches the puzzles table. Masters stats stay engine-only (Lichess explorer returns 401 anonymous) unless a token is added later. Verify with a direct foreground sqlite3 count query against puzzles.db (doctor_games, opening_leaks, briefs non-NULL) — never trust the script's printed counts alone. If the doctor run is interrupted, do not rerun the whole backfill — the next day's incremental run picks up unanalyzed games and unbriefed leaks automatically.
5. Report to this chat ONLY if new_puzzles > 0 OR new doctor leaks > 0: the count of new puzzles, the total in the database, and one example (the biggest cp-loss puzzle: game link, move played, best move); plus, when new leaks exist, the count of new leaks, the total leaks, and one example (the biggest cp-loss leak: game link, move played, best move). If zero new puzzles and zero new leaks, stay silent.
