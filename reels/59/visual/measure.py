"""Opening strength and title clearance of the low-res preview (reel.py's own measures)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, "reels/prod-pipeline")
import reel  # noqa: E402

v = "reels/59/visual/out/preview_540x960.mp4"
tm = json.loads(Path("reels/59/_build/timing.json").read_text())
print("opening (lit %, motion):", reel.opening_metrics(v))
print("title (peak %, t, y0, y1):", reel.title_clearance(v, tm))
