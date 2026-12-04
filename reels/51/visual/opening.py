"""Measure the opening like reel.py check: lit % of frame one, mean change over 1.5 s."""
import subprocess, sys
from pathlib import Path
import numpy as np
from PIL import Image
out = Path(__file__).parent / "out"
ts = [0.03, 0.5, 1.0, 1.5]
subprocess.run([sys.executable, "reels/prod-pipeline/render_visual.py", "reels/51", "--stills",
                ",".join(map(str, ts)), "--full-res"], check=True, capture_output=True)
fr = [np.asarray(Image.open(out / f"still_{t:05.1f}_full.png").convert("L")).astype(float) for t in ts]
lit = (fr[0] > 40).mean() * 100
motion = np.mean([np.abs(fr[i + 1] - fr[i]).mean() for i in range(3)])
print(f"lit {lit:.2f}%  motion {motion:.3f}  title zone max {max(f[386:568].max() for f in fr):.0f}")
