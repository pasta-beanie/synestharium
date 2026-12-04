"""Opening strength and title clearance of a rendered visual (reel.py's own measures)."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "prod-pipeline"))
import reel  # noqa: E402

tm = json.loads(Path("reels/52/_build/timing.json").read_text())
v = sys.argv[1] if len(sys.argv) > 1 else "reels/52/visual/out/preview_540x960.mp4"
print("opening (lit %, motion):", reel.opening_metrics(v))
print("title (peak %, t, y0, y1):", reel.title_clearance(v, tm))
