"""Contact sheets / stills at chosen times, using render.py (reel 21's renderer, unchanged).

  python3 reels/23/visual/sheet.py 0,5,10 name          -> visual/out/name.png
  python3 reels/23/visual/sheet.py 0,5 name --still     -> one 540x960 still per time
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402

times = [float(x) for x in sys.argv[1].split(",")]
name = sys.argv[2]
if "--still" in sys.argv:
    render.stills(times, "--full" in sys.argv)
else:
    render.contact(times, render.OUT / f"{name}.png")
