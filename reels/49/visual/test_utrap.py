"""Seed sweep: U-trap escape with a readable trail vs pre-coated ground vs memory ignored."""
import sys
sys.path.insert(0, "reels/49/visual")
import numpy as np
from model import Arena, run


def utrap():
    A = Arena(-260, -220, 260, 220)
    # outer box
    A.add_wall(-250, -210, 250, -210); A.add_wall(250, -210, 250, 210)
    A.add_wall(250, 210, -250, 210); A.add_wall(-250, 210, -250, -210)
    # U opening downward-facing toward start: base at top (y=-40), arms down to y=90
    U = eval(sys.argv[2]) if len(sys.argv) > 2 else (60, 40)
    A.add_wall(-U[0], -40, U[0], -40)
    A.add_wall(-U[0], -40, -U[0], -40 + U[1])
    A.add_wall(U[0], -40, U[0], -40 + U[1])
    A.food = (0, -170, 140)
    return A


STEPS = 2500
KW = eval(sys.argv[1]) if len(sys.argv) > 1 else {}
res = {}
for cond in ("trail", "coated"):
    times = []
    for seed in range(20):
        A = utrap()
        M0 = np.full_like(A.wall, 8.0, float) if cond == "coated" else None
        p, _ = run(A, (0, -15), -np.pi / 2, STEPS, seed, M0=M0, stop_at_food=22,
                   use_memory=(cond != "nomem"), **KW)
        times.append(len(p) - 1 if len(p) - 1 < STEPS else STEPS)
    res[cond] = times
    t = np.array(times)
    print(f"{cond:7s} escaped {np.mean(t < STEPS) * 100:5.1f}%  median {np.median(t):6.0f}")
