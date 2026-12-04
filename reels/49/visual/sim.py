"""sim.py: reel 49, Memory Does Not Require a Brain. See brief.md.

Vocabulary (same look everywhere):
  tip     bright head with a short bright body: the exploring slime mould
  trail   dim silver stipple left under the tip, persistent: deposited slime
  walls   thin static lines: obstacles
  food    soft pulsing cluster: attractant

Navigation is model.py (one rule everywhere). Four arenas sit in a 2x2 world grid; the
camera = eased keyframes of (world x, world y, zoom, screen y).
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from model import Arena, run  # noqa: E402
import ymaze  # noqa: E402
import utrap  # noqa: E402

REEL = HERE.parent
TIMING = json.loads((REEL / "_build" / "timing.json").read_text())
W, H = TIMING["width"], TIMING["height"]
DUR = TIMING["visual_s"]
CX = W / 2
TAU = 2 * np.pi
RATE = 45.0                       # sim steps per second of screen time
PARAMS = dict(wF=1.0, wM=6.0, deposit=1.0, sigma=7.0, persist=0.6, noise=0.3)


# ---------------------------------------------------------------- helpers
def ss(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return float(ss((t - a) / (b - a)))


def env(t, keys):
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * float(ss((t - t0) / (t1 - t0)))
    return keys[-1][1]


# ---------------------------------------------------------------- arenas + sims
A1C = np.array([-280.0, -230.0])
A1R = 200.0


def make_a1():
    A = Arena(-215, -215, 215, 215)
    A.add_circle_wall(0, 0, A1R)
    return A


A1 = make_a1()
PRE1 = 16.0                                     # seconds of trail already laid at frame one
P1, _ = run(A1, (60.0, 90.0), -2.4, int((PRE1 + 20.0) * RATE), 7, **PARAMS)


def trail_dots(path, seed, n_per=2, jitter=4.5):
    """Two seeded jittered stipple dots per step (world-local)."""
    r = np.random.default_rng(seed)
    k = len(path)
    off = r.normal(0, jitter, (k, n_per, 2))
    return (path[:, None, :] + off).reshape(-1, 2), n_per


def smooth(path, k=7):
    """Display-only smoothing of a sim path (the model's decisions are unchanged)."""
    pad = np.vstack([np.repeat(path[:1], k, 0), path, np.repeat(path[-1:], k, 0)])
    ker = np.ones(2 * k + 1) / (2 * k + 1)
    return np.stack([np.convolve(pad[:, i], ker, "valid") for i in (0, 1)], 1)


P1 = smooth(P1)
T1_DOTS, T1_N = trail_dots(P1, 101, n_per=3, jitter=5.0)

# scene 2: Y-maze, left arm pre-marked, even pull up the maze
YC = np.array([-280.0, 230.0])
AY = ymaze.make()
MY = ymaze.marked_left(AY)
PY, _ = run(AY, (0.0, 185.0), -np.pi / 2, 140, 0, M0=MY, **PARAMS)
PY = PY[: int(np.argmax(PY[:, 1] < -135)) + 1 if (PY[:, 1] < -135).any() else len(PY)]
PY = smooth(PY, 4)
K_TURN = int(np.argmax((PY[:, 0] > 14) & (PY[:, 1] < 40)))
T_TURN = 23.16
RATE_Y = 45.0
T_Y0 = T_TURN - K_TURN / RATE_Y
TY_DOTS, TY_N = trail_dots(PY, 202, n_per=3, jitter=5.0)
_r = np.random.default_rng(203)
_u = np.sort(_r.uniform(0.12, 1.0, 420))
_d = ymaze.L - ymaze.J
_n = np.array([-_d[1], _d[0]]) / np.linalg.norm(_d)
MARK_DOTS = ymaze.J + _u[:, None] * _d + _r.normal(0, 11, (420, 1)) * _n
MARK_U = _u
FOOD_Y = [ymaze.L + (ymaze.J - ymaze.L) * 0.12, ymaze.R + (ymaze.J - ymaze.R) * 0.12]
_t = np.random.default_rng(204)
FOOD_SHAPE = _t.normal(0, 6, (14, 2))
TALLY = [np.array([20 + 9 * (k % 13), 236 + 9 * (k // 13)]) for k in range(39)] + [np.array([-30.0, 245.0])]


# scene 3: two identical U-traps, same rule and seed; lower floor pre-coated
UA = np.array([280.0, -160.0])
UB = np.array([280.0, 160.0])
AU, AUc = utrap.make(), utrap.make()
PU, MU = run(AU, utrap.START, utrap.HEAD, 900, 3, stop_at_food=18, **PARAMS)
N_ESC = len(PU) - 1
PUc, _ = run(AUc, utrap.START, utrap.HEAD, N_ESC + 260, 3,
             M0=np.full_like(AUc.wall, utrap.COAT, float), **PARAMS)
# scene 4: the upper tip carries on from its last coordinate, food gone, same field
AU.food = None
PU4, _ = run(AU, tuple(PU[-1]), float(np.arctan2(*(PU[-1] - PU[-2])[::-1])), 260, 1, M0=MU, **PARAMS)
PU, PUc, PU4 = smooth(PU, 4), smooth(PUc, 4), smooth(PU4, 4)
T_U0, T_UFOOD = 27.6, 35.0
T_BACK, T_MOVE = 43.9, 45.08
TU4_DOTS, TU4_N = trail_dots(PU4, 304, n_per=3, jitter=5.0)
RATE_U = N_ESC / (T_UFOOD - T_U0)
TU_DOTS, TU_N = trail_dots(PU, 301, n_per=3, jitter=5.0)
TUc_DOTS, TUc_N = trail_dots(PUc, 302, n_per=3, jitter=5.0)
_c = np.random.default_rng(303)
COAT_DOTS = np.stack([_c.uniform(-utrap.BX + 4, utrap.BX - 4, 1500), _c.uniform(utrap.BY0 + 4, utrap.BY1 - 4, 1500)], 1)
COAT_DOTS = COAT_DOTS[np.argsort(COAT_DOTS[:, 0])]
FOOD_U = np.array(utrap.FOOD)


def sense_u(p):
    i, j = AU.ij(*p)
    if not (0 <= i < AU.ny and 0 <= j < AU.nx) or AU.wall[i, j]:
        return 1.0
    m = MU[i, j]
    return m / (m + 1.0)


def sense_y(p):
    i, j = AY.ij(*p)
    if not (0 <= i < AY.ny and 0 <= j < AY.nx):
        return 1.0
    m = MY[i, j]
    return m / (m + 1.0)


# ---------------------------------------------------------------- camera
CAM = [  # (t, world x, world y, zoom, screen y)
    (0.0, *A1C, 1.5, 960), (3.3, *A1C, 1.5, 960), (4.8, *A1C, 1.7, 800),
    (13.4, *A1C, 1.7, 800), (15.2, *YC, 1.6, 800), (24.6, *YC, 1.6, 800),
    (26.2, 280.0, -20.0, 1.6, 800), (36.2, 280.0, -20.0, 1.6, 800),
    (37.6, *(UA + np.array([0.0, -20.0])), 2.5, 800), (43.6, *(UA + np.array([0.0, -40.0])), 2.85, 800),
    (46.6, *(UA + np.array([0.0, -40.0])), 2.85, 800),
    (48.8, 10.0, 12.0, 0.9, 800), (53.6, 10.0, 12.0, 0.9, 800), (55.8, *A1C, 1.5, 960),
]


def camera(t):
    keys = CAM
    if t <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = float(ss((t - a[0]) / (b[0] - a[0])))
            z = np.exp(np.log(a[3]) + (np.log(b[3]) - np.log(a[3])) * u)
            return (a[1] + (b[1] - a[1]) * u, a[2] + (b[2] - a[2]) * u, z, a[4] + (b[4] - a[4]) * u)
    return keys[-1][1:]


# ---------------------------------------------------------------- drawing
_L, _D = [], []


def to_screen(p, cam):
    wx, wy, z, sy = cam
    p = np.asarray(p, float)
    return CX + (p[..., 0] - wx) * z, sy + (p[..., 1] - wy) * z


def poly(x, y, w, hw, step=None):
    """Smooth stroke: capsules much shorter than the glow, scaled by L / (2 hw)."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    w = np.broadcast_to(np.asarray(w, float), x.shape)
    if len(x) < 2:
        return
    c = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
    total = c[-1]
    if total < 0.5:
        return
    step = step or max(0.7, 0.6 * hw)
    n = max(1, int(np.ceil(total / step)))
    u = np.linspace(0, total, n + 1)
    X, Y, I = np.interp(u, c, x), np.interp(u, c, y), np.interp(u, c, w)
    L = total / n
    im = 0.5 * (I[:-1] + I[1:]) * min(1.0, L / (2 * hw))
    _L.append(np.stack([X[:-1], Y[:-1], X[1:], Y[1:], im, np.full(n, hw)], 1))


def draw_walls(arena, origin, cam, inten, hw=1.4, grow=1.0):
    if inten <= 1e-3 or grow <= 1e-3:
        return
    for (x0, y0, x1, y1) in arena.segs:
        a, b = np.array([x0, y0]), np.array([x1, y1])
        X, Y = to_screen(np.array([a, a + (b - a) * grow]) + origin, cam)
        poly(X, Y, inten, hw)


def draw_food(p, origin, cam, inten, t):
    if inten <= 1e-3:
        return
    pul = 0.75 + 0.25 * np.sin(TAU * t / 1.6)
    X, Y = to_screen(FOOD_SHAPE * 0.8 + p + origin, cam)
    _D.append(np.stack([X, Y, np.full(len(X), 0.45 * inten * pul), np.full(len(X), 2.6)], 1))


def path_upto(path, f):
    """Path points up to fractional step f (last point interpolated)."""
    n = int(np.clip(np.floor(f), 0, len(path) - 1))
    if n >= len(path) - 1:
        return path
    u = f - n
    last = path[n] + (path[n + 1] - path[n]) * u
    return np.vstack([path[:n + 1], last[None]])


def draw_trail(dots, n_per, f, origin, cam, inten, rs=1.0):
    k = int(np.clip(f, 0, len(dots) // n_per)) * n_per
    if k <= 0 or inten <= 1e-3:
        return
    X, Y = to_screen(dots[:k] + origin, cam)
    r = 1.3 * rs * max(0.7, cam[2] / 1.4)
    _D.append(np.stack([X, Y, np.full(k, inten), np.full(k, r)], 1))


def draw_tip(path, f, origin, cam, inten, body=40):
    if inten <= 1e-3:
        return
    pts = path_upto(path, f)[-body:]
    X, Y = to_screen(pts + origin, cam)
    w = inten * (0.15 + 0.85 * np.linspace(0, 1, len(X)) ** 1.5)
    hw = 2.2 * max(0.7, cam[2] / 1.5)
    poly(X, Y, w, hw)
    _D.append([[X[-1], Y[-1], 1.5 * inten, 5.0 * max(0.7, cam[2] / 1.5)]])


# ---------------------------------------------------------------- frame
def focus(name, t):
    """Arenas out of focus dim to 0.3; all come back for the overview."""
    back = env(t, [(47.0, 0.0), (48.4, 1.0)])
    keys = {
        "a1": [(13.0, 1.0), (14.6, 0.3)],
        "y": [(13.0, 0.3), (14.0, 1.0), (24.8, 1.0), (26.0, 0.3)],
        "ua": [(24.8, 0.3), (25.6, 1.0)],
        "ub": [(24.8, 0.3), (25.6, 1.0), (36.2, 1.0), (37.2, 0.08)],
    }[name]
    v = env(t, keys)
    v = v + (1 - v) * back
    if name != "a1":
        v *= env(t, [(53.6, 1.0), (55.4, 0.0)])
    return v


_TG = np.linspace(-2.0, DUR + 1.0, 8000)
_RG = RATE * (1.0 + 1.2 * (1 - ss((_TG - 2.8) / 2.0)))       # fast crawl until the title clears
_RG = np.where(_TG > DUR - 3.0, RATE * (1.0 + 1.2 * ss((_TG - (DUR - 3.0)) / 2.0)), _RG)
_SG = np.concatenate([[0.0], np.cumsum(0.5 * (_RG[1:] + _RG[:-1]) * np.diff(_TG))])
_SG += PRE1 * RATE - np.interp(0.0, _TG, _SG)


def step1(t):
    return float(np.interp(t, _TG, _SG))


def frame(t):
    _L.clear()
    _D.clear()
    cam = camera(t)

    # scene 1: open arena
    a1 = focus("a1", t)
    draw_walls(A1, A1C, cam, 0.35 * a1)
    f1 = step1(t)
    flash = 1 + 0.8 * np.exp(-max(0.0, t - 1.96) / 0.5) * (t >= 1.96)
    endu = ramp(t, 53.8, 55.8)              # last 2 s: settle back to frame one
    f0 = step1(0.0)
    if endu > 0:
        draw_trail(T1_DOTS, T1_N, f0, A1C, cam, 0.26 * a1, rs=1.5)
        rest = T1_DOTS[int(f0) * T1_N:int(min(f1, len(P1) - 1)) * T1_N]
        if len(rest) and endu < 1:
            X, Y = to_screen(rest + A1C, cam)
            _D.append(np.stack([X, Y, np.full(len(X), 0.26 * a1 * (1 - endu)),
                                np.full(len(X), 1.95 * max(0.7, cam[2] / 1.4))], 1))
        draw_tip(P1, f0 + (t - DUR) * RATE * 2.2, A1C, cam, endu)
    else:
        draw_trail(T1_DOTS, T1_N, f1, A1C, cam, 0.26 * a1 * flash, rs=1.5)
    draw_tip(P1, f1, A1C, cam, env(t, [(12.8, 1.0), (13.8, 0.0)]))

    # scene 2: Y-maze
    fy_ = focus("y", t)
    draw_walls(AY, YC, cam, 0.4 * fy_, grow=ramp(t, 13.96, 15.3))
    fo = ramp(t, 16.9, 17.6) * fy_
    for fp in FOOD_Y:
        draw_food(fp, YC, cam, fo * (1 + 1.2 * np.exp(-max(0.0, t - 24.3) / 0.5) * (t >= 24.3) * (fp[0] > 0)), t)
    mk = ramp(t, 19.24, 20.0)
    if mk > 0:
        k = int(len(MARK_DOTS) * min(1.0, (t - 19.24) / 0.7))
        X, Y = to_screen(MARK_DOTS[:k] + YC, cam)
        _D.append(np.stack([X, Y, np.full(k, 0.2 * fy_), np.full(k, 1.3 * cam[2] / 1.4)], 1))
    fy = (t - T_Y0) * RATE_Y
    if fy > -12:
        tip_a = ramp(fy, -12, 0)
        fyc = max(fy, 0.0)
        draw_trail(TY_DOTS, TY_N, fyc, YC, cam, 0.24 * fy_, rs=1.4)
        draw_tip(PY, fyc, YC, cam, tip_a * env(t, [(24.6, 1.0), (25.6, 0.0)]))
        pr = env(t, [(22.2, 0.0), (22.6, 1.0), (23.3, 1.0), (23.8, 0.0)])
        if pr > 1e-3:
            tp = path_upto(PY, fyc)[-1]
            for ang in (-np.pi / 2 - 0.75, -np.pi / 2, -np.pi / 2 + 0.75):
                e = tp + 30 * np.array([np.cos(ang), np.sin(ang)])
                q = 0.15 + 0.85 * (1 - sense_y(e))
                X, Y = to_screen(np.array([tp, tp + (e - tp) * pr]) + YC, cam)
                poly(X, Y, 0.9 * q * pr, 1.3)
                _D.append([[X[-1], Y[-1], 0.9 * q * pr, 2.6]])
    ta = env(t, [(23.6, 0.0), (24.0, 1.0)])
    if ta > 0:
        for k, slot in enumerate(TALLY):
            u = ramp(t, 23.6 + 0.02 * k, 23.95 + 0.02 * k)
            if u <= 0:
                continue
            p0 = np.array([0.0, 245.0])
            X, Y = to_screen((p0 + (slot - p0) * u + YC)[None], cam)
            _D.append([[X[0], Y[0], 0.55 * u * fy_, 2.2]])

    # scene 3: paired U-traps
    gw = ramp(t, 25.0, 26.0)
    fa, fb = focus("ua", t), focus("ub", t)
    for org, ar, fc in ((UA, AU, fa), (UB, AUc, fb)):
        draw_walls(ar, org, cam, 0.4 * fc, grow=gw)
        draw_food(FOOD_U, org, cam, fc * ramp(t, 25.6, 26.3) * (env(t, [(36.4, 1.0), (37.4, 0.0)]) if org is UA else 1) * (1 + 1.5 * np.exp(-max(0.0, t - T_UFOOD) / 0.6)
                                                           * (t >= T_UFOOD) * (org is UA)), t)
    cu = (t - 25.98) / 0.7
    if cu > 0:
        k = int(len(COAT_DOTS) * min(1.0, cu))
        X, Y = to_screen(COAT_DOTS[:k] + UB, cam)
        _D.append(np.stack([X, Y, np.full(k, 0.16 * fb), np.full(k, 1.3 * cam[2] / 1.4)], 1))
    fu = (t - T_U0) * RATE_U
    if fu > -15:
        ta_ = ramp(fu, -15, 0)
        fuc = max(fu, 0.0)
        swell = 1 + 1.0 * env(t, [(41.8, 0.0), (42.6, 1.0), (43.6, 1.0), (44.6, 0.0)])
        draw_trail(TU_DOTS, TU_N, min(fuc, N_ESC), UA, cam, 0.24 * fa * swell, rs=1.4)
        draw_trail(TUc_DOTS, TUc_N, min(fuc, len(PUc) - 1), UB, cam, 0.24 * fb, rs=1.4)
        draw_tip(PU, min(fuc, N_ESC), UA, cam, ta_ * env(t, [(36.8, 1.0), (37.8, 0.0)]))
        # scene 4: tip returns at its last coordinate, probes read the field, it moves on
        back = env(t, [(T_BACK, 0.0), (T_BACK + 0.6, 1.0)]) * fa
        if back > 1e-3:
            f4 = max(0.0, (t - T_MOVE) * RATE)
            draw_trail(TU4_DOTS, TU4_N, f4, UA, cam, 0.24 * fa, rs=1.4)
            draw_tip(PU4, f4, UA, cam, back)
            pr = env(t, [(44.0, 0.0), (44.6, 1.0), (45.3, 1.0), (45.9, 0.0)])
            if pr > 1e-3:
                tp = PU4[0]
                h0 = float(np.arctan2(*(PU4[min(12, len(PU4) - 1)] - PU4[0])[::-1]))
                for dang in (-1.1, -0.55, 0.0, 0.55, 1.1):
                    e = tp + 26 * np.array([np.cos(h0 + dang), np.sin(h0 + dang)])
                    q = 0.12 + 0.88 * (1 - sense_u(e))
                    X, Y = to_screen(np.array([tp, tp + (e - tp) * pr]) + UA, cam)
                    poly(X, Y, 0.9 * q * pr, 1.3)
                    _D.append([[X[-1], Y[-1], 0.9 * q * pr, 2.6]])
        draw_tip(PUc, min(fuc, len(PUc) - 1), UB, cam, ta_ * fb)

    lines = np.concatenate(_L, 0) if _L else np.zeros((0, 6))
    dots = np.concatenate([np.asarray(d, float) for d in _D], 0) if _D else np.zeros((0, 4))
    return dots, lines


_cache = {}


def _get(t):
    if t not in _cache:
        _cache.clear()
        _cache[t] = frame(t)
    return _cache[t]


def dots(t):
    return _get(t)[0].astype("f4"), 1.0


def lines(t):
    return _get(t)[1].astype("f4")


BEATS = [(1.96, 0.6), (10.78, 0.5), (13.96, 0.6), (19.24, 0.8), (23.16, 1.0), (25.98, 0.7), (35.0, 1.0),
         (37.48, 0.6), (45.08, 0.9), (48.08, 0.8)]
CONTACT_T = [0.0, 6.0, 10.8, 17.8, 20.0, 23.4, 26.6, 30.5, 34.2, 35.3, 38.5, 42.4, 44.8, 46.2, 49.5, 54.0, 56.7]
