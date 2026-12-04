"""Compose full-res stills side by side at half size: python3 reels/58/visual/strip.py 0,1.9,5.6"""
import subprocess
import sys
from pathlib import Path

from PIL import Image

HERE = Path(__file__).resolve().parent
ts = [float(x) for x in sys.argv[1].split(",")]
subprocess.run([sys.executable, "reels/prod-pipeline/render_visual.py", str(HERE.parent),
                "--stills", sys.argv[1], "--full-res"], check=True, capture_output=True)
ims = [Image.open(HERE / "out" / f"still_{t:05.1f}_full.png") for t in ts]
w, h = ims[0].size
out = Image.new("RGB", (w // 2 * len(ims) + 8 * (len(ims) - 1), h // 2), (60, 60, 60))
for k, im in enumerate(ims):
    out.paste(im.resize((w // 2, h // 2)), (k * (w // 2 + 8), 0))
dst = HERE / "out" / "strip.png"
out.save(dst)
print(dst)
