import sys
sys.path.insert(0, "reels/49/visual")
import numpy as np
from model import run
import ymaze
P = dict(wF=1.0, wM=6.0, deposit=1.0, sigma=7.0, persist=0.6, noise=0.3)
right = 0; cnt = {"R": 0, "L": 0, "?": 0}
for seed in range(40):
    A = ymaze.make()
    p, _ = run(A, (0.0, 185.0), -np.pi / 2, 300, seed, M0=ymaze.marked_left(A), **P)
    k = np.argmax(p[:, 1] < -40) if (p[:, 1] < -40).any() else -1
    side = "R" if k >= 0 and p[k, 0] > 0 else ("L" if k >= 0 else "?")
    right += side == "R"; cnt[side] += 1
    if seed < 6: print(seed, side, k)
print(cnt)
A = ymaze.make()
print("segs", [tuple(np.round(np.r_[a, b])) for a, b in ymaze.walls()])
