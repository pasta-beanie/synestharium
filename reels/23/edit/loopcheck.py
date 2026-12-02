#!/usr/bin/env python3
"""
Loop check for a finished reel 23 file: plays it back to back (decoded) and measures the join.

    python3 reels/23/edit/loopcheck.py reels/23/out/<file>.mp4 [--looped]

Video: mean change between the last and first frame vs neighbouring frame pairs.
Audio: sample step and click detector (2nd difference) across the join vs the rest of the
       file; momentary loudness (400 ms) just before and after the join.
--looped also writes <file>_x3.mp4 (three back-to-back plays, re-encoded) for watching.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np

src = Path(sys.argv[1])
SR = 48000


def run(cmd):
    return subprocess.run(cmd, capture_output=True, check=True).stdout


info = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
            "stream=width,height,r_frame_rate,nb_frames", "-of", "csv=p=0", str(src)]).decode().strip().split(",")
w, h, fps = int(info[0]), int(info[1]), eval(info[2])
print(f"{src.name}: {w}x{h} @ {fps:g} fps, {info[3]} frames")

# ---- video join
sw, sh = 270, 480
raw = run(["ffmpeg", "-v", "error", "-i", str(src), "-vf", f"scale={sw}:{sh}:flags=area",
           "-f", "rawvideo", "-pix_fmt", "gray", "-"])
v = np.frombuffer(raw, np.uint8).reshape(-1, sh, sw).astype(np.float32)
d = np.abs(np.diff(np.concatenate([v, v[:1]]), axis=0)).mean((1, 2))
seam = d[-1]
near = np.concatenate([d[-31:-1], d[:30]])
print(f"video  join change {seam:.3f}  | neighbouring pairs {np.median(near):.3f} median, "
      f"{near.max():.3f} max  | whole file 99th pct {np.percentile(d[:-1], 99):.3f}")

# ---- audio join
a = np.frombuffer(run(["ffmpeg", "-v", "error", "-i", str(src), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"]),
                  np.float32).reshape(-1, 2).astype(np.float64)
print(f"audio  {len(a)} samples = {len(a) / SR:.4f} s (video {len(v) / fps:.4f} s)")
loop = np.concatenate([a, a[:SR]])
j = len(a)
step = np.abs(np.diff(loop, axis=0)).max(1)
dd = np.abs(np.diff(loop, 2, axis=0)).max(1)
print(f"audio  join step {step[j - 2:j + 1].max():.2e} (file 99.99th pct {np.percentile(step[:j - 1], 99.99):.2e}); "
      f"click detector {dd[j - 3:j + 1].max():.2e} (file 99.99th pct {np.percentile(dd[:j - 2], 99.99):.2e})")
win = int(0.4 * SR)


def rms_db(x):
    return 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-12)


print(f"audio  level 400 ms before join {rms_db(a[-win:]):.1f} dBFS, after join {rms_db(a[:win]):.1f} dBFS; "
      f"head/tail 50 ms {rms_db(a[-2400:]):.1f} / {rms_db(a[:2400]):.1f} dBFS")

if "--looped" in sys.argv:
    out = src.with_name(src.stem + "_x3.mp4")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-stream_loop", "2", "-i", str(src), "-c:v", "libx264",
                    "-crf", "18", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "256k",
                    str(out)], check=True)
    print(f"wrote {out}")
