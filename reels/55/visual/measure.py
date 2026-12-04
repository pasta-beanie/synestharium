"""Opening metrics the way reel.py check measures them, from full-res stills of sim.py."""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

REEL = Path(__file__).resolve().parent.parent
ts = [0.03, 0.5, 1.0, 1.5]
subprocess.run([sys.executable, "reels/prod-pipeline/render_visual.py", str(REEL), "--stills",
                ",".join(map(str, ts)), "--full-res"], check=True, capture_output=True)
fr = [np.asarray(Image.open(REEL / f"visual/out/still_{t:05.1f}_full.png").convert("L"), float)
      for t in ts]
lit = (fr[0] > 40).mean() * 100
motion = np.mean([np.abs(fr[i + 1] - fr[i]).mean() for i in range(3)])
title = max((f[386:568] > 40).mean() * 100 for f in fr)
print(f"lit {lit:.2f}%  motion {motion:.3f}  title band lit {title:.2f}%")
