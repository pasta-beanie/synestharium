"""Print the readout's answer at the reel's key moments (a test, not part of the render)."""
import json, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import field as F
T = json.loads((Path(__file__).resolve().parents[1] / "_build" / "timing.json").read_text())
lat = np.array([[0.0, 0.0], [100.0, 50.0]])
t0 = time.time()
z = F.precompute(T["visual_s"], lat)
print(f"  ({time.time() - t0:.0f}s) held-out accuracy {float(z['acc'])*100:.1f}%  w={np.round(z['w'],2)}")
raw, gate = z["raw"], z["gate"]
for t in [12.5, 14, 16, 20, 23, 25, 27, 29.6, 30.5, 31.78, 33.9, 35.5, 37, 38.9, 41, 43, 44.78, 46, 50, 55.4, 56.0, 57]:
    k = int(t * 60)
    print(f"  t={t:5.2f}  readout {raw[k]:+.2f}  gate {gate[k]:.2f}  ->  {raw[k]*gate[k]:+.2f}  (log E {np.log(z['tots'][k]+1e-12):.1f})")
