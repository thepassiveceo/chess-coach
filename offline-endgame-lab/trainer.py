"""
Offline Endgame Trainer - Stockfish 18 + Syzygy + Ollama
Fully local. No API keys. No cloud.

Usage:
  python trainer.py analyze --fen "8/5k2/3p4/1p1Pp2p/pP2Pp1P/P4P1K/8/8 b - - 0 1"
  python trainer.py drill --type "KQvK" --count 5
  python trainer.py drill --type "KRvK" --interactive
  python trainer.py train --session "rook-endgames"
  python trainer.py explain --fen "..." --ollama-model qwen2.5:14b
"""
import argparse, json, random, sys, os, yaml, chess, chess.engine, chess.syzygy, requests
from pathlib import Path

def load_config():
    p = Path(__file__).parent / "config.yaml"
    if p.exists():
        return yaml.safe_load(open(p))
    return {}
CFG = load_config()
STOCKFISH = os.environ.get("STOCKFISH_PATH", CFG.get("stockfish_path", "./bin/stockfish"))
SYZYGY = os.environ.get("SYZYGY_PATH", CFG.get("syzygy_path", "./syzygy"))
OLLAMA_HOST = CFG.get("ollama", {}).get("host", "http://localhost:11434")
OLLAMA_MODEL = CFG.get("ollama", {}).get("model", "qwen2.5:14b")

_tb = None
def get_tablebase():
    global _tb
    if _tb is None:
        try:
            _tb = chess.syzygy.open_tablebase(SYZYGY)
            print(f"[Syzygy] Loaded from {SYZYGY}")
        except Exception as e:
            print(f"[Syzygy] Not found at {SYZYGY}: {e}")
            print("  Tip: Start with 3-4-5 man (~30GB). 6-man ~1.2TB, 7-man 18.4TB.")
            _tb = None
    return _tb

def probe_syzygy(board: chess.Board):
    tb = get_tablebase()
    if not tb:
        return None
    try:
        wdl = tb.probe_wdl(board)
        dtz = tb.probe_dtz(board)
        return {"wdl": wdl, "dtz": dtz, "wdl_label": {-2:"Loss", -1:"Blessed Loss", 0:"Draw", 1:"Blessed Win", 2:"Win"}[wdl]}
    except KeyError:
        return {"wdl": None, "dtz": None, "wdl_label": "Not in tablebase (too many pieces / not downloaded)"}
    except Exception as e:
        return {"wdl": None, "dtz": None, "wdl_label": f"Probe error: {e}"}

def analyze(board: chess.Board, depth=None, multipv=None):
    depth = depth or CFG.get("engine", {}).get("depth", 24)
    multipv = multipv or CFG.get("engine", {}).get("multipv", 3)
    eng_cfg = CFG.get("engine", {})
    try:
        engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH)
    except FileNotFoundError:
        print(f"[ERROR] Stockfish not found at {STOCKFISH}")
        print("Download from https://stockfishchess.org/download/ -> AVX2 build -> bin/stockfish")
        sys.exit(1)
    engine.configure({
        "Threads": eng_cfg.get("threads", 4),
        "Hash": eng_cfg.get("hash_mb", 1024),
        "SyzygyPath": SYZYGY,
        "SyzygyProbeLimit": eng_cfg.get("syzygy_probe_limit", 7),
        "SyzygyProbeDepth": eng_cfg.get("syzygy_probe_depth", 1),
        "MultiPV": multipv,
    })
    info = engine.analyse(board, chess.engine.Limit(depth=depth))
    engine.quit()
    return info

def format_analysis(board, info, syzygy):
    lines = []
    lines.append(f"\n=== {board.fen()} ===")
    lines.append(f"Turn: {'White' if board.turn else 'Black'}")
    if syzygy and syzygy.get("wdl") is not None:
        lines.append(f"SYZYGY (TRUTH): {syzygy['wdl_label']} | WDL={syzygy['wdl']} | DTZ={syzygy['dtz']} plies to zeroing move")
        if syzygy["wdl"] == 2:
            lines.append(f"  -> Forced win in ~{syzygy['dtz']} plies. Don't allow 50-move draw.")
        elif syzygy["wdl"] == 0:
            lines.append(f"  -> Perfect play = draw. Find the ONLY drawing moves.")
    else:
        lines.append(f"SYZYGY: {syzygy['wdl_label'] if syzygy else 'Not loaded'}")
    for i, pv in enumerate(info):
        score = pv["score"].pov(board.turn)
        mate = score.mate()
        cp = score.score(mate_score=100000) if mate is None else None
        score_str = f"M{mate}" if mate else f"{cp/100:+.2f}"
        tmp = board.copy()
        san_pv = []
        for m in pv["pv"][:10]:
            san_pv.append(tmp.san(m)); tmp.push(m)
        lines.append(f"  PV{i+1}: {score_str} | {' '.join(san_pv)}")
    return "\n".join(lines)

OLLAMA_SYSTEM = """You are an elite endgame coach. You NEVER invent evaluations.
You are given: FEN, Syzygy WDL/DTZ (ground truth), Stockfish 18 SFNNv10 PVs.
Translate numbers into a plain-English plan a 1600 can execute.
Rules: If Win, explain method. If Draw, explain fortress. Name 1-2 principles (opposition, Lucena, Philidor, etc). Warn about ONE common blunder (stalemate, 50-move). Keep to Plan, Key Move, What NOT to do, Training line."""

def ask_ollama(board, syzygy, info, model=None):
    model = model or OLLAMA_MODEL
    pvs = []
    for pv in info[:2]:
        b2 = board.copy()
        san = []
        for m in pv["pv"][:6]:
            san.append(b2.san(m)); b2.push(m)
        pvs.append(f"{pv['score'].pov(board.turn)}: {' '.join(san)}")
    prompt = f"{OLLAMA_SYSTEM}\n\nFEN: {board.fen()}\nTurn: {'White' if board.turn else 'Black'}\nSyzygy: {json.dumps(syzygy)}\nStockfish PVs:\n{chr(10).join(pvs)}\n\nReturn JSON: {{\"verdict\": \"...\", \"plan\": [...], \"key_move\": \"...\", \"why_it_works\": \"...\", \"common_blunder\": \"...\", \"training_line\": \"...\"}}"
    try:
        r = requests.post(f"{OLLAMA_HOST}/api/generate", json={"model": model, "prompt": prompt, "stream": False, "options": {"temperature": 0.2}}, timeout=120)
        r.raise_for_status()
        txt = r.json().get("response", "")
        start = txt.find("{"); end = txt.rfind("}")+1
        if start>=0 and end>start:
            return json.loads(txt[start:end])
        return {"raw": txt}
    except Exception as e:
        return {"error": f"Ollama not reachable at {OLLAMA_HOST} - is ollama serve running? Did you ollama pull {model}? Error: {e}"}

DRILL_LIBRARY = {
    "KQvK": ["8/8/8/8/8/5K2/8/2Q1k3 w - - 0 1", "8/8/8/8/8/8/5KQ1/5k2 w - - 0 1"],
    "KRvK": ["8/8/8/8/8/5K2/8/2R1k3 w - - 0 1", "8/8/8/8/8/8/6K1/1R2k3 w - - 0 1"],
    "KBNvK": ["8/8/8/8/8/5K2/8/2BNk3 w - - 0 1"],
    "KRPvKR": ["8/8/8/8/8/5K2/5P2/4k1r1 w - - 0 1"],
    "KPvK": ["8/8/8/8/8/5K2/5P2/4k3 w - - 0 1"],
    "KQvKR": ["8/8/8/8/8/5K2/8/2Q1k1r1 w - - 0 1"],
}

def generate_drill(drill_type, interactive=False, use_ollama=True):
    fens = DRILL_LIBRARY.get(drill_type)
    if not fens:
        print(f"Available: {list(DRILL_LIBRARY.keys())}")
        return
    fen = random.choice(fens)
    board = chess.Board(fen)
    print(f"\nDRILL: {drill_type} - You are White.")
    print(board)
    print(f"FEN: {fen}")
    syzygy = probe_syzygy(board)
    info = analyze(board, depth=22, multipv=2)
    print(format_analysis(board, info, syzygy))
    if use_ollama:
        print("\n--- OLLAMA COACH ---")
        print(json.dumps(ask_ollama(board, syzygy, info), indent=2))
    if interactive:
        print("\nYour move? Type SAN (e.g. Qd5) or 'hint' or 'quit'")
        while True:
            mv = input("> ").strip()
            if mv.lower() in ("quit","exit"): break
            if mv.lower()=="hint":
                print(f"Hint: Best is {board.san(info[0]['pv'][0])}")
                continue
            try:
                move = board.parse_san(mv)
                board.push(move)
                new_syz = probe_syzygy(board)
                print(f"Played {mv}. New Syzygy: {new_syz}")
                # probe_wdl is from the side-to-move's perspective. After your
                # move it's Black to move, so negate to read it as White.
                wdl_white = -new_syz["wdl"] if new_syz and new_syz.get("wdl") is not None else None
                if wdl_white in (2, 1):
                    print("Still winning! Keep going.")
                elif wdl_white == 0:
                    print("You just threw the win - now draw. Popping your move.")
                    board.pop()
                elif wdl_white in (-2, -1):
                    print("That move threw the win - Black is winning now. Popping your move.")
                    board.pop()
                else:
                    print(board)
                    reply_info = analyze(board, depth=18, multipv=1)
                    reply = reply_info[0]["pv"][0]
                    print(f"Engine replies: {board.san(reply)}")
                    board.push(reply)
                    print(board)
            except Exception as e:
                print(f"Illegal: {e}")

def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("analyze"); a.add_argument("--fen", required=True); a.add_argument("--depth", type=int, default=24)
    d = sub.add_parser("drill"); d.add_argument("--type", default="KQvK"); d.add_argument("--count", type=int, default=1); d.add_argument("--interactive", action="store_true"); d.add_argument("--no-ollama", action="store_true")
    e = sub.add_parser("explain"); e.add_argument("--fen", required=True); e.add_argument("--ollama-model", default=None)
    t = sub.add_parser("train"); t.add_argument("--session", default="mixed"); t.add_argument("--count", type=int, default=5)
    args = ap.parse_args()
    if args.cmd=="analyze":
        board = chess.Board(args.fen)
        syz = probe_syzygy(board)
        info = analyze(board, depth=args.depth)
        print(format_analysis(board, info, syz))
    elif args.cmd=="drill":
        for _ in range(args.count):
            generate_drill(args.type, interactive=args.interactive, use_ollama=not args.no_ollama)
    elif args.cmd=="explain":
        board = chess.Board(args.fen)
        syz = probe_syzygy(board)
        info = analyze(board, depth=22)
        print(format_analysis(board, info, syz))
        print("\n--- OLLAMA COACH ---")
        print(json.dumps(ask_ollama(board, syz, info, model=args.ollama_model), indent=2))
    elif args.cmd=="train":
        types = ["KQvK","KRvK","KPvK","KRPvKR"] if args.session=="mixed" else [args.session]
        for i in range(args.count):
            generate_drill(random.choice(types), interactive=False, use_ollama=True)
            print("\n" + "="*60 + "\n")

if __name__=="__main__":
    main()
