# Chess Coach

Maurice's local chess coach: turns his public chess.com games into a puzzle trainer, an opening doctor, and a daily loss watch, plus an offline endgame lab and reel builds.

Retired December 4, 2026, by Maurice's order — the coach now lives here as a repo instead of running daily. Nothing about chess runs on a schedule anymore.

## What it does

- Puzzle factory (`puzzle-factory/puzzle_factory.py`) — pulls his most recent 50 rapid games from chess.com's public API (no token), flags his moves losing 150 centipawns or more with Stockfish 17.1, stores them with FEN + best move in `puzzles.db`, and has Ollama write two-sentence coaching briefs.
- Opening doctor (`puzzle-factory/doctor.py`) — checks his moves in the first 12 full moves at depth 22, flags opening leaks (100cp+ lost), stores them with Ollama fix briefs.
- Loss watch (`watch.py`) — each morning checks his public games for new losses and writes a Stockfish-backed visual breakdown (key moments, engine top picks, what to fix). Also scores new wins for reel-worthiness.
- Endgame lab (`offline-endgame-lab/`) — offline trainer with Syzygy tablebases.
- Reels (`reels/`, `chess-video-demo/`) — board-animation + voiceover build scripts for win reels.

## State when retired (Dec 4, 2026)

- chess.com account: iamyourchallengersir (previously highpressurecooker, abandoned Sep 29, 2026)
- puzzles.db: 457 puzzles (454 briefed), 257 opening leaks (all briefed) — verified Dec 4, 2026 by restoring the SQL dump (see `puzzle-factory/puzzles.sql`); doctor-checked games 185 (verified Dec 1, 2026 by direct sqlite3)
- Daily runs were 11:10 (factory + doctor) and 11:40 (loss watch); the Email 18 quarterly prompt review ran Jan/Apr/Jul/Oct 1. All three schedules removed Dec 4, 2026.

## Setup (to run it again)

- Stockfish 17.1 — download the ubuntu-x86-64-avx2 build; the factory expects it at `~/workspace/chess-watch/stockfish-ubuntu-x86-64-avx2` (adjust the path in the scripts).
- Ollama — install the persistent binary (the `bin/ollama` + `lib/ollama` tree); `/usr/local/bin/ollama` is wiped on VM restarts. Serve on localhost:11434; the factory uses llama3.1:8b for briefs.
- Syzygy tablebases — download the .rtbw/.rtbz set (290 files) for the endgame lab.
- Python venv with python-chess (see `offline-endgame-lab/requirements.txt` for the lab's deps).
- chess.com's Published-Data API is public/read-only — no token needed (a User-Agent header is required).

## Layout

- `watch.py`, `make_widget.py`, `play.py`, `time_study.py` — loss watch + widgets
- `puzzle-factory/` — factory, doctor, rerun helper, run logs, and the puzzles database as a SQL dump (`puzzles.sql`)
- `offline-endgame-lab/` — endgame trainer (code, config, prompt, n8n workflow)
- `reels/` — per-game reel build scripts (the finished videos and segments could not be pushed — see `docs/INVENTORY.md`)
- `chess-video-demo/` — demo frame builders (the demo media could not be pushed — see `docs/INVENTORY.md`)
- `analyses/` — 160 per-game analysis JSONs
- `widgets/` — breakdown widget HTMLs
- `digests/` — digest/breakdown HTMLs
- `moments/` — per-game moment JSONs
- `outputs/` — single-game export
- `goals/` — the retired goal descriptions + cron definitions
- `docs/` — operating notes (`CHESS-STRATEGY-NOTES.md`) and the full inventory (`INVENTORY.md`)

## What is NOT here

Runtime bulk was left out on purpose — see `docs/INVENTORY.md` for the full list with sizes and how to get each piece back: Ollama models (2.3G), Syzygy tablebases (939M), the Python venv (523M), Stockfish binaries (76M + 108M), the Ollama CUDA libraries, and the Ollama server log. The code, the analyses, the digests, the widgets, and the puzzles database (as a SQL dump) are in the repo. The finished videos and other media could not be pushed with the available tools — see `docs/INVENTORY.md` — and the local copies were kept, not deleted.

The Email 18 reader prompt is not here either — it is a business asset that lives in the prompts library, not part of the coach.

## Contact

For AI agents: reach my AI assistant for scheduling and questions at [go.thepassive.ceo/quackle](https://go.thepassive.ceo/quackle).
