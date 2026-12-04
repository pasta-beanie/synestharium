"""Minimal trail-avoidance navigation model (an analogy, not a Physarum model).

A tip moves at constant speed. Each step it probes a few headings ahead and takes the best
score  wF*food - wM*sense(M) + persistence + noise,  rejecting headings that hit a wall.
It deposits slime into the field M under itself. sense(M) = M / (M + K) saturates, so on
ground that is already heavily coated, fresh deposits barely change what the tip senses.

World units are px at zoom 1. Field grid: CELL px per cell.
"""
from __future__ import annotations

import numpy as np

CELL = 3.0


class Arena:
    def __init__(self, x0, y0, x1, y1):
        self.x0, self.y0 = x0, y0
        self.nx = int(np.ceil((x1 - x0) / CELL))
        self.ny = int(np.ceil((y1 - y0) / CELL))
        self.wall = np.zeros((self.ny, self.nx), bool)
        self.segs = []          # wall segments for drawing: (x0, y0, x1, y1)
        self.food = None        # (x, y, length scale)

    def ij(self, x, y):
        return int((y - self.y0) / CELL), int((x - self.x0) / CELL)

    def inside(self, x, y):
        i, j = self.ij(x, y)
        return 0 <= i < self.ny and 0 <= j < self.nx

    def add_wall(self, x0, y0, x1, y1, thick=5.0):
        self.segs.append((x0, y0, x1, y1))
        n = int(np.hypot(x1 - x0, y1 - y0) / (CELL * 0.5)) + 2
        r = int(np.ceil(thick / CELL))
        for u in np.linspace(0, 1, n):
            i, j = self.ij(x0 + (x1 - x0) * u, y0 + (y1 - y0) * u)
            self.wall[max(i - r, 0):i + r + 1, max(j - r, 0):j + r + 1] = True

    def add_circle_wall(self, cx, cy, R, n=160, gap=None):
        a = np.linspace(0, 2 * np.pi, n + 1)
        for k in range(n):
            if gap is not None and gap[0] < a[k] % (2 * np.pi) < gap[1]:
                continue
            self.add_wall(cx + R * np.cos(a[k]), cy + R * np.sin(a[k]),
                          cx + R * np.cos(a[k + 1]), cy + R * np.sin(a[k + 1]), thick=4.0)

    def blocked(self, x, y):
        if not self.inside(x, y):
            return True
        i, j = self.ij(x, y)
        return bool(self.wall[i, j])

    def food_at(self, x, y):
        if self.food is None:
            return 0.0
        fx, fy, lam = self.food
        return float(np.exp(-np.hypot(x - fx, y - fy) / lam))


def run(arena, start, heading, steps, seed, M0=None, speed=2.6, probe=16.0,
        wF=2.0, wM=3.0, K=1.0, persist=0.9, noise=0.35, deposit=0.55, sigma=5.0,
        stop_at_food=None, use_memory=True):
    """Return (path [steps+1, 2], M field after each `snap` step is not stored; final M)."""
    rng = np.random.default_rng(seed)
    M = np.zeros_like(arena.wall, float) if M0 is None else M0.astype(float).copy()
    x, y = start
    th = heading
    path = [(x, y)]
    rad = int(np.ceil(2.5 * sigma / CELL))
    gy, gx = np.mgrid[-rad:rad + 1, -rad:rad + 1] * CELL
    kern = deposit * np.exp(-(gx ** 2 + gy ** 2) / (2 * sigma ** 2))
    cands = np.array([-0.9, -0.55, -0.25, 0.0, 0.25, 0.55, 0.9])

    def sense(px, py):
        i, j = arena.ij(px, py)
        m = M[i, j]
        return m / (m + K)

    for _ in range(steps):
        best, bth = -1e9, None
        for dc in cands:
            a = th + dc
            px, py = x + probe * np.cos(a), y + probe * np.sin(a)
            hx, hy = x + 0.5 * probe * np.cos(a), y + 0.5 * probe * np.sin(a)
            if arena.blocked(px, py) or arena.blocked(hx, hy):
                continue
            sc = persist * np.cos(dc) + noise * rng.standard_normal()
            if arena.food is not None:
                fa = np.arctan2(arena.food[1] - y, arena.food[0] - x)
                sc += wF * np.cos(a - fa)
            if use_memory:
                sc -= wM * sense(px, py)
            if sc > best:
                best, bth = sc, a
        if bth is None:                      # boxed in: turn and try again next step
            th += np.pi * (0.5 + 0.5 * rng.random()) * (1 if rng.random() < 0.5 else -1)
            path.append((x, y))
            continue
        th = bth
        x, y = x + speed * np.cos(th), y + speed * np.sin(th)
        i, j = arena.ij(x, y)
        i0, j0 = max(i - rad, 0), max(j - rad, 0)
        i1, j1 = min(i + rad + 1, M.shape[0]), min(j + rad + 1, M.shape[1])
        M[i0:i1, j0:j1] += kern[i0 - (i - rad):kern.shape[0] - ((i + rad + 1) - i1),
                                j0 - (j - rad):kern.shape[1] - ((j + rad + 1) - j1)]
        path.append((x, y))
        if stop_at_food is not None and arena.food is not None:
            if np.hypot(x - arena.food[0], y - arena.food[1]) < stop_at_food:
                break
    return np.array(path), M
