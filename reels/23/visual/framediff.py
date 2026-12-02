"""Frame-to-frame change across a rendered video, including last -> first (the loop seam).
python3 reels/23/visual/framediff.py video.mp4"""
import subprocess, sys
import numpy as np
src = sys.argv[1]
w, h = 135, 240
raw = subprocess.run(["ffmpeg", "-v", "error", "-i", src, "-vf", f"scale={w}:{h}:flags=area", "-f", "rawvideo",
                      "-pix_fmt", "gray", "-"], capture_output=True).stdout
v = np.frombuffer(raw, np.uint8).reshape(-1, h, w).astype(np.float32)
fps = float(eval(subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                                 "stream=r_frame_rate", "-of", "csv=p=0", src], capture_output=True, text=True).stdout))
d = np.abs(np.diff(np.concatenate([v, v[:1]]), axis=0)).mean((1, 2))   # last entry = seam
n = len(v)
print(f"{n} frames @ {fps} fps; mean change {d[:-1].mean():.3f}, median {np.median(d[:-1]):.3f}")
seam = d[-1]
loc = np.concatenate([d[-11:-1], d[:10]])
print(f"seam (last->first) change {seam:.3f}; neighbours {loc.min():.3f}..{loc.max():.3f}")
# spikes: change much larger than its local median
med = np.array([np.median(d[max(0, i - 15):i + 15]) for i in range(len(d))])
ratio = d / (med + 0.05)
idx = np.argsort(ratio)[::-1][:12]
for i in sorted(idx):
    print(f"  t={i / fps:7.2f}s  change {d[i]:.3f}  local median {med[i]:.3f}  x{ratio[i]:.1f}")
