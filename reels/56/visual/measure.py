"""Measure the preview's opening strength and title clearance with reel.py's own checks."""
import importlib.util
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "prod-pipeline"))
spec = importlib.util.spec_from_file_location("reelmod", HERE.parents[1] / "prod-pipeline" / "reel.py")
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
tm = json.loads((HERE.parent / "_build" / "timing.json").read_text())
v = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "out" / "preview_540x960.mp4"
print("opening (lit %, motion):", m.opening_metrics(v))
print("title (peak %, t, y0, y1):", m.title_clearance(v, tm))
