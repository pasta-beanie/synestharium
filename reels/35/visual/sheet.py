"""Contact sheet at chosen times: python3 reels/35/visual/sheet.py 0,1,2 [name]"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import render  # noqa: E402

times = [float(x) for x in sys.argv[1].split(",")]
name = sys.argv[2] if len(sys.argv) > 2 else "sheet"
render.contact(times, render.OUT / f"{name}.png")
