"""Tile stills into a grid: python3 reels/53/visual/tile.py 5.5,6.6,... [cols] [crop_top crop_bot]"""
import subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
ts = sys.argv[1]
cols = int(sys.argv[2]) if len(sys.argv) > 2 else 6
top = int(sys.argv[3]) if len(sys.argv) > 3 else 150
bot = int(sys.argv[4]) if len(sys.argv) > 4 else 720
subprocess.run([sys.executable, "reels/prod-pipeline/render_visual.py", "reels/53", "--stills", ts],
               check=True, capture_output=True)
ims = []
for t in ts.split(","):
    p = HERE / "out" / f"still_{float(t):05.1f}.png"
    im = Image.open(p).convert("RGB").crop((0, top, 540, bot))
    ImageDraw.Draw(im).text((8, 8), f"{float(t):.1f}s", fill=(200, 200, 200))
    ims.append(im)
w, h = ims[0].size
rows = (len(ims) + cols - 1) // cols
sheet = Image.new("RGB", (cols * (w + 6), rows * (h + 6)), (40, 40, 40))
for i, im in enumerate(ims):
    sheet.paste(im, ((i % cols) * (w + 6), (i // cols) * (h + 6)))
out = HERE / "out" / "tiles.png"
sheet.save(out)
print(out)
