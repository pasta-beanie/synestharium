"""Mono log-frequency spectrogram of a stretch of a wav, optionally across the loop seam.
python3 reels/23/sound/spectrogram.py in.wav out.png START END   (END < START wraps through the seam)"""
import subprocess, sys
import numpy as np
from PIL import Image, ImageDraw
src, dst, a, b = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
SR = 48000
x = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', src, '-f', 'f32le', '-ac', '1', '-ar', str(SR), '-'],
                                 capture_output=True).stdout, np.float32).astype(np.float64)
y = np.concatenate([x[int(a * SR):], x[:int(b * SR)]]) if b < a else x[int(a * SR):int(b * SR)]
n, hop = 8192, 2400
fr = np.lib.stride_tricks.sliding_window_view(y, n)[::hop] * np.hanning(n)
S = np.abs(np.fft.rfft(fr, axis=1)); f = np.fft.rfftfreq(n, 1 / SR); fl = np.geomspace(30, 8000, 420)
img = np.array([np.interp(fl, f, s) for s in S]).T[::-1]
db = 20 * np.log10(img + 1e-9); db -= db.max(); db = np.clip((db + 70) / 70, 0, 1)
im = Image.fromarray((db * 255).astype(np.uint8)).resize((1400, 420)); d = ImageDraw.Draw(im)
for hz in (55, 110, 220, 440, 880, 1760, 3520, 7040):
    yy = 420 - int(np.log(hz / 30) / np.log(8000 / 30) * 420); d.text((3, yy - 6), str(hz), fill=200)
if b < a:
    xs = int((len(x) / SR - a) * SR / hop / len(S) * 1400); d.line([(xs, 0), (xs, 420)], fill=128)
    d.text((xs + 4, 4), 'loop seam', fill=200)
im.save(dst); print(dst)
