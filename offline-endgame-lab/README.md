# Offline Endgame Lab - Stockfish 18 + Syzygy + Ollama
Fully local. No API keys. No cloud fees.

## Architecture
FEN -> Syzygy (TRUTH: WDL/DTZ) -> Stockfish 18 SFNNv10 (PV + score) -> Ollama (plain-English plan)
     -> n8n orchestrates: pick drill -> run trainer.py -> Ollama -> SQLite

Why this order matters: Ollama hallucinates evaluations. Syzygy doesn't. Probe Syzygy FIRST, then Stockfish confirms, then Ollama translates - never invents.

## 1. Install (10 min)
pip install -r requirements.txt

# Stockfish 18 (SFNNv10, released Jan 30 2026)
mkdir -p bin
# Download from https://stockfishchess.org/download/ - pick AVX2 (most CPUs) or AVX512
# Unzip -> bin/stockfish && chmod +x bin/stockfish
./bin/stockfish uci

# Ollama
curl -fsSL https://ollama.com/install.sh | sh
ollama pull qwen2.5:14b
ollama serve  # localhost:11434

# n8n (optional)
docker run -d --name n8n -p 5678:5678 -v n8n_data:/home/node/.n8n n8nio/n8n
# Import n8n_workflow.json

## 2. Syzygy - Reality Check
3-4-5 man: ~30 GB - START HERE. Covers 95% of drills.
6-man: ~1.2 TB - Good if you have 1-2TB SSD
7-man: 18.4 TB total - Only if you have NAS/RAID. WDL ~8.5TB, DTZ ~8.3TB

Download: https://syzygy-tables.info/
Set in config.yaml: syzygy_path and syzygy_probe_limit to match what you actually downloaded (5, 6, or 7).

## 3. Run
python trainer.py analyze --fen "8/5k2/3p4/1p1Pp2p/pP2Pp1P/P4P1K/8/8 b - - 0 1"
python trainer.py explain --fen "8/8/8/8/8/5K2/8/2R1k3 w - - 0 1"
python trainer.py drill --type KRvK --interactive
python trainer.py train --session mixed --count 10

## 4. WDL / DTZ
WDL: -2 Loss, -1 Blessed Loss, 0 Draw, 1 Blessed Win, 2 Win. Blessed = 50-move rule risk.
DTZ: Distance To Zeroing - plies until next pawn push / capture.
Stockfish 18 SFNNv10 adds threat inputs - sees attacks/defenses directly.

## 5. n8n Ideas
- Daily 7am: 5 drills -> Ollama -> SQLite -> Telegram
- Spaced repetition: failed KRvK yesterday -> re-queue today
- Weekly report: accuracy by endgame type

## Troubleshooting
Stockfish not found -> check config.yaml stockfish_path + chmod +x
Ollama not reachable -> ollama serve + ollama pull qwen2.5:14b
Syzygy KeyError -> position has more pieces than you downloaded, or path wrong.
