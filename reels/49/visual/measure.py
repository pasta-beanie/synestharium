import json, sys
sys.path.insert(0, "reels/prod-pipeline")
import reel
tm = json.load(open("reels/49/_build/timing.json"))
v = sys.argv[1] if len(sys.argv) > 1 else "reels/49/visual/out/preview_540x960.mp4"
print("opening", reel.opening_metrics(v))
print("title", reel.title_clearance(v, tm))
