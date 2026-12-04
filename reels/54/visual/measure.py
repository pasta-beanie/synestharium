"""Lit % (>40) of full-res stills, and lit % in the title band + margins."""
import sys, json
from pathlib import Path
import numpy as np
from PIL import Image
tm = json.loads(Path("reels/54/_build/timing.json").read_text())
y0, y1 = tm["title_band_px"][0] - 30, tm["title_band_px"][1] + 45
for p in sys.argv[1:]:
    a = np.asarray(Image.open(p).convert("L"), float)
    if a.shape[0] != 1920:
        a = np.asarray(Image.open(p).convert("L").resize((1080, 1920)), float)
    print(f"{Path(p).name}: lit {100*(a>40).mean():.2f}%  title band {100*(a[y0:y1]>40).mean():.2f}%")
if len(sys.argv) == 5:   # motion like reel.py check: frames at 0.03, 0.5, 1.0, 1.5
    fr = [np.asarray(Image.open(p).convert("L"), float) for p in sys.argv[1:]]
    print("motion", round(float(np.mean([np.abs(fr[i + 1] - fr[i]).mean() for i in range(3)])), 3))
