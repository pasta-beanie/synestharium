"""Render 540x960 stills at the given times and tile them: python3 reels/54/visual/montage.py 13.7,14.85 [out.png] [--crop y0,y1]"""
import subprocess, sys
from pathlib import Path
from PIL import Image, ImageDraw
times = sys.argv[1]
out = Path(sys.argv[2] if len(sys.argv) > 2 and not sys.argv[2].startswith("--") else "reels/54/visual/out/montage.png")
crop = None
if "--crop" in sys.argv:
    crop = tuple(int(v) for v in sys.argv[sys.argv.index("--crop") + 1].split(","))
subprocess.run(["python3", "reels/prod-pipeline/render_visual.py", "reels/54", "--stills", times],
               check=True, capture_output=True)
ims = []
for t in times.split(","):
    p = Path(f"reels/54/visual/out/still_{float(t):05.1f}.png")
    im = Image.open(p).convert("RGB")
    if crop:
        im = im.crop((0, crop[0], 540, crop[1]))
    ImageDraw.Draw(im).text((8, 8), f"{float(t):.2f}s", fill=(160, 160, 160))
    ims.append(im)
W = sum(i.width for i in ims) + 4 * (len(ims) - 1)
m = Image.new("RGB", (W, ims[0].height), (40, 40, 40))
x = 0
for i in ims:
    m.paste(i, (x, 0)); x += i.width + 4
m.save(out)
print(out)
