"""Tile disc crops of full-res stills: python3 reels/22/visual/crops.py 1.5,13,24.5"""
import sys, subprocess
from pathlib import Path
from PIL import Image
ts = sys.argv[1]
subprocess.run(["python3", "reels/prod-pipeline/render_visual.py", "reels/22", "--stills", ts, "--full-res"], check=True, capture_output=True)
out = Path("reels/22/visual/out")
ims = []
for t in ts.split(","):
    p = out / f"still_{float(t):05.1f}_full.png"
    ims.append(Image.open(p).crop((160, 500, 920, 1300)).resize((380, 400)))
sheet = Image.new("RGB", (380 * len(ims), 400))
for i, im in enumerate(ims):
    sheet.paste(im, (380 * i, 0))
sheet.save(out / "crops.png")
print(out / "crops.png")
