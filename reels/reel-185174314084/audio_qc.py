import librosa
import numpy as np
from pathlib import Path

for f in sorted(Path("audio").glob("scene*.mp3")):
    y, sr = librosa.load(str(f), sr=22050)
    f0, _, _ = librosa.pyin(y, fmin=50, fmax=500, sr=sr)
    med = float(np.nanmedian(f0)) if np.any(~np.isnan(f0)) else 0.0
    status = "OK" if 150 <= med <= 260 else ("DEAD" if med == 0 else "OUT-OF-RANGE")
    print(f"{f.name}: median F0 {med:.1f} Hz -> {status}")
