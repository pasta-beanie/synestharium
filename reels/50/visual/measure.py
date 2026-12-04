"""Opening strength and title clearance of a rendered visual, as reel.py check measures them."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "prod-pipeline"))
import reel  # noqa: E402

v = Path(sys.argv[1] if len(sys.argv) > 1 else "reels/50/visual/out/preview_540x960.mp4")
tm = json.loads(Path("reels/50/_build/timing.json").read_text())
print("opening (lit %, motion):", reel.opening_metrics(v))
print("title (peak %, t, y0, y1):", reel.title_clearance(v, tm))
