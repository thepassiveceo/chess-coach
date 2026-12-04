# Inventory — what was where, Dec 4, 2026

Everything the chess coach touched, inventoried before the repo was built and the local copies removed. "In repo" means the file (or its exact contents) was pushed into this repo; "blocked" means it could not be pushed with the available tools and the local copy was kept; "excluded" means it stays out because it is regenerable, with how to get it back.

## Totals

- `~/workspace/chess-watch`: 3.2G
- `~/workspace/chess`: 1.1G (all `offline-endgame-lab`)
- `~/workspace/goals/daily-chess-loss-breakdowns`: 12K
- `~/workspace/goals/chess-puzzle-factory`: 28K
- `~/workspace/chess-video-demo`: 11M
- `~/workspace/chess-game-184103714610.html`: 20K

## In the repo (316 text files, 8.84 MiB — pushed as one snapshot)

| Path | Size | Notes |
|---|---|---|
| `watch.py` | 21K | loss watch |
| `make_widget.py` | 9K | breakdown widgets |
| `play.py` | 5K | |
| `time_study.py` | 7K | |
| `puzzle-factory/puzzle_factory.py` | 12K | factory |
| `puzzle-factory/doctor.py` | 28K | opening doctor |
| `puzzle-factory/rerun_game_185945684312.py` | 3K | one-off rerun |
| `puzzle-factory/logs/` | ~60K | 16 run logs (Nov 3–21, 2026) |
| `puzzle-factory/puzzles.sql` | 629K | Full SQL dump of puzzles.db — restores exactly (verified Dec 4: 457 puzzles, 454 briefed; 257 leaks, all briefed) |
| `offline-endgame-lab/trainer.py` | 10K | endgame trainer |
| `offline-endgame-lab/requirements.txt`, `config.yaml`, `ollama_prompt.txt`, `n8n_workflow.json`, `README.md` | 4K each | lab config + docs |
| `reels/reel-*/**/*.py` | 19 files | per-game reel build scripts (7 reels) |
| `chess-video-demo/build_frames.py`, `build_combo_frames.py` | 3K each | demo frame builders |
| `analyses/` | 3.5M | 160 per-game analysis JSONs |
| `widgets/` | 1.5M | 9 breakdown widget HTMLs |
| `digests/` | ~3.4M | 17 digest/breakdown HTMLs |
| `moments/` | ~60K | 28 per-game moment JSONs |
| `outputs/chess-game-184103714610.html` | 20K | single-game export |
| `goals/` | | both GOAL.md files + the 3 retired cron definitions |
| `docs/CHESS-STRATEGY-NOTES.md` | | operating manual, from the strategy chat |
| `README.md` | | this repo's readme |

No secrets anywhere in it (scanned Dec 4, 2026 — the only match is a comment in `puzzle_factory.py` saying no API token is needed).

## Blocked — not in the repo, local copies KEPT (nothing deleted)

350 media files, ~227M. The GitHub connector's push-files validates UTF-8 text only (16 MiB per snapshot) and rejects binary content; plain-git SSH is blocked by the egress proxy (connection reset by peer); no git credentials exist on the box and starting a new auth flow is forbidden. So the media could not be pushed, and per the job's own rule nothing was deleted.

| What | Size | Notes |
|---|---|---|
| Reel videos + segments (mp4) | ~210M | Finished win-reel videos and segments in `reels/` (largest single file 28.8M — under GitHub's 100MB file limit, but the connector cannot carry binary content at all) |
| Audio (wav, mp3) | ~8M | Voice clips and beds in `reels/` + `chess-video-demo/` |
| Images (png, jpg) | ~9M | Board frames, covers, thumbnails in `reels/` + `chess-video-demo/` |
| `puzzle-factory/puzzles.db` | 700K | The live SQLite file — its full contents ARE in the repo as `puzzle-factory/puzzles.sql` (verified by restore Dec 4); only the binary file itself could not be pushed |

To finish the repo: push these 350 files from a machine with git access to GitHub (or via the GitHub web upload), then the local copies can be removed. Until then the local chess directories stay in place.

## Excluded — regenerable bulk (not in the repo, documented)

| Path | Size | Why excluded / how to get it back |
|---|---|---|
| `chess-watch/puzzle-factory/lib/ollama` | 2.3G | Ollama model store (incl. 100MB+ CUDA .so files) — reinstall Ollama and pull llama3.1:8b |
| `chess-watch/puzzle-factory/bin/ollama` | 42M | Ollama binary — reinstall from the persistent install |
| `chess-watch/chessenv` | 523M | Python venv — recreate from requirements + python-chess |
| `chess-watch/stockfish-ubuntu-x86-64-avx2` | 76M | Stockfish 17.1 binary — download the ubuntu-x86-64-avx2 build |
| `chess/offline-endgame-lab/bin/stockfish` | 108M | Stockfish binary (Jan 31, 2026) — download again |
| `chess/offline-endgame-lab/syzygy` | 939M | 290 Syzygy .rtbw/.rtbz tablebase files — download the set |
| `chess-watch/puzzle-factory/ollama.log` | 6.9M | Ollama server log — runtime noise |
| `__pycache__/` | | Regenerated on run |

## Retired schedules (to be removed — HELD until the repo is complete)

- `chess-puzzle-factory-daily` — daily 11:10, owner goal:chess-puzzle-factory
- `chess-loss-watch-daily` — daily 11:40, owner goal:daily-chess-loss-breakdowns
- `email-18-prompt-quarterly-review` — yearly Jan/Apr/Jul/Oct 1, 08:29, owner goal:chess-puzzle-factory

The Email 18 prompt file itself was NOT touched and is NOT in this repo — it is a business asset in the prompts library.

## Retired goals (to be closed — HELD until the repo is complete)

- `goal_79dcf8eb04a6` daily-chess-loss-breakdowns
- `goal_47988e8c89dc` chess-puzzle-factory (chess-only — verified from its description)

## Retired chat (to be deleted — HELD until the repo is complete)

- Chess strategy side chat `a026c9af-6e6a-441c-9289-735d53c56d09` — its operating notes are preserved in `docs/CHESS-STRATEGY-NOTES.md`. (The archived Chess Play Chat `9ffb4915-8e2f-4abf-9e93-74045d771303`, the old breakdown delivery target, was left as-is — it was already archived and outside the deletion order.)
