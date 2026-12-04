import sys
sys.path.insert(0, "reels/49/visual")
import numpy as np
from model import run
import utrap
P = dict(wF=1.0, wM=6.0, deposit=1.0, sigma=7.0, persist=0.6, noise=0.3)
for seed in range(20):
    A = utrap.make()
    p, _ = run(A, utrap.START, utrap.HEAD, 900, seed, stop_at_food=18, **P)
    B = utrap.make()
    q, _ = run(B, utrap.START, utrap.HEAD, len(p) - 1, seed, M0=np.full_like(B.wall, utrap.COAT, float), stop_at_food=18, **P)
    print(seed, "trail steps", len(p) - 1, "coated reached food:", len(q) - 1 < len(p) - 1, "coated y-range", round(q[:, 1].min()), round(q[:, 1].max()))
