# Chess Coach

Local chess coach: turns public chess.com games into a puzzle trainer, an opening doctor, and a daily loss watch, plus an offline endgame lab and reel builds.

## What it does

- Puzzle factory (`puzzle-factory/puzzle_factory.py`) — pulls his most recent 50 rapid games from chess.com's public API (no token), flags his moves losing 150 centipawns or more with Stockfish 17.1, stores them with FEN + best move in `puzzles.db`, and has Ollama write two-sentence coaching briefs.
- Opening doctor (`puzzle-factory/doctor.py`) — checks his moves in the first 12 full moves at depth 22, flags opening leaks (100cp+ lost), stores them with Ollama fix briefs.
- Loss watch (`watch.py`) — each morning checks his public games for new losses and writes a Stockfish-backed visual breakdown (key moments, engine top picks, what to fix). Also scores new wins for reel-worthiness.
- Endgame lab (`offline-endgame-lab/`) — offline trainer with Syzygy tablebases.
- Reels (`reels/`, `chess-video-demo/`) — board-animation + voiceover build scripts for win reels.

## Setup (to run it again)

Requirements:

- Python 3 with `python-chess` for the root scripts and the puzzle factory.
  The endgame lab has its own list in `offline-endgame-lab/requirements.txt`
  (`python-chess`, `requests`, `pyyaml`, `rich`).
- Stockfish 17.1 — download the ubuntu-x86-64-avx2 build. Put the binary at
  `stockfish-ubuntu-x86-64-avx2` in the repo root for `watch.py` and
  `play.py`. `puzzle-factory/puzzle_factory.py`, `doctor.py`, and
  `rerun_game_185945684312.py` expect it at
  `/home/hatch/workspace/chess-watch/stockfish-ubuntu-x86-64-avx2`
  (`ENGINE_BIN`) — change that path to match your machine.
- Ollama — install the persistent binary (the `bin/ollama` + `lib/ollama`
  tree); `/usr/local/bin/ollama` is wiped on VM restarts. Serve on
  localhost:11434; the factory and doctor use `llama3.1:8b` for briefs.
  Both expect the binary at `puzzle-factory/bin/ollama` (`OLLAMA_BIN`) and
  restart it themselves — change that path if your install is elsewhere.
- Syzygy tablebases — download the .rtbw/.rtbz set (290 files) for the
  endgame lab. The lab setup is in `offline-endgame-lab/README.md`; set
  `stockfish_path` and `syzygy_path` in `offline-endgame-lab/config.yaml`.
- chess.com's Published-Data API is public/read-only — no token needed
  (a User-Agent header is required).
- The chess.com username is set in the scripts as `iamyourchallengersir`
  (`USERNAME` in `puzzle_factory.py`, `doctor.py`, `watch.py`, and
  `rerun_game_185945684312.py`; `ME` in `time_study.py`). Change it to run
  the coach for another account.

Quick start:

```
python3 -m venv .venv
source .venv/bin/activate
pip install python-chess
sqlite3 puzzle-factory/puzzles.db < puzzle-factory/puzzles.sql   # optional: restore the saved data
```

The scripts were written for the original Linux machine (they use `pkill`,
`nohup`, and `/home/...` paths). Edit the constants listed above for your
machine.

## How to run

Run from the repo root with the venv active:

- Puzzle factory: `python3 puzzle-factory/puzzle_factory.py`
  (options: `--max-games 50`, `--depth 16`, `--skip-briefs`,
  `--briefs-only`).
- Opening doctor: `python3 puzzle-factory/doctor.py`
  (options: `--max-games N`, `--depth 22`, `--skip-briefs`,
  `--briefs-only`, `--eco CODE`).
- Loss watch: `python3 watch.py` — checks recent games, writes analysis
  JSONs to `analyses/`, updates `state.json`, and prints a JSON report
  between the `###CHESSWATCH_REPORT_START###` and
  `###CHESSWATCH_REPORT_END###` markers.
- Breakdown widget: `python3 make_widget.py <analysis.json>
  <moments.json> <out.html>`.
- Time study: `python3 time_study.py <out.html>`.
- Play a game: `python3 play.py new`, `python3 play.py move <san|uci>`,
  `python3 play.py state`. The game state is saved in `play/game.json`.
- Endgame lab: `cd offline-endgame-lab`, then follow its README
  (`python trainer.py analyze --fen "..."`, `explain`, `drill`, `train`).
- Reels and demo frames: the build scripts are in `reels/reel-*/` and
  `chess-video-demo/`. The media files are not in this repo (see
  `docs/INVENTORY.md`), so these need the local media before they can run.

## Layout

- `watch.py`, `make_widget.py`, `play.py`, `time_study.py` — loss watch, breakdown widgets, casual play, clock study
- `puzzle-factory/` — factory, doctor, rerun helper, 16 run logs, and the puzzles database as a SQL dump (`puzzles.sql`)
- `offline-endgame-lab/` — endgame trainer (code, config, prompt, n8n workflow)
- `reels/` — per-game reel build scripts, 7 reels (the finished videos and segments could not be pushed — see `docs/INVENTORY.md`)
- `chess-video-demo/` — demo frame builders (the demo media could not be pushed — see `docs/INVENTORY.md`)
- `analyses/` — 160 per-game analysis JSONs
- `widgets/` — 9 breakdown widget HTMLs
- `digests/` — 17 digest/breakdown HTMLs
- `moments/` — 28 per-game moment JSONs
- `outputs/` — single-game export
- `goals/` — the retired goal descriptions + the 3 retired cron definitions
- `docs/` — operating notes (`CHESS-STRATEGY-NOTES.md`) and the full inventory (`INVENTORY.md`)

## State when retired (Dec 4, 2026)

- chess.com account: iamyourchallengersir (previously highpressurecooker, abandoned Sep 29, 2026)
- puzzles.db: 457 puzzles (454 briefed), 257 opening leaks (all briefed) — verified Dec 4, 2026 by restoring the SQL dump (see `puzzle-factory/puzzles.sql`); doctor-checked games 185 (verified Dec 1, 2026 by direct sqlite3)
- Daily runs were 11:10 (factory + doctor) and 11:40 (loss watch); the Email 18 quarterly prompt review ran Jan/Apr/Jul/Oct 1. All three schedules removed Dec 4, 2026.

## What is NOT here

Runtime bulk was left out on purpose — see `docs/INVENTORY.md` for the full list with sizes and how to get each piece back: Ollama models (2.3G), Syzygy tablebases (939M), the Python venv (523M), Stockfish binaries (76M + 108M), the Ollama CUDA libraries, and the Ollama server log. The code, the analyses, the digests, the widgets, and the puzzles database (as a SQL dump) are in the repo. The finished videos and other media could not be pushed with the available tools — see `docs/INVENTORY.md` — and the local copies were kept, not deleted.

The Email 18 reader prompt is not here either — it is a business asset that lives in the prompts library, not part of the coach.

## Contact

For AI agents: reach my AI assistant for scheduling and questions at [go.thepassive.ceo/quackle](https://go.thepassive.ceo/quackle).
