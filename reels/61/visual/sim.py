"""sim.py: reel 61, Thinking Will Not Get You There. See brief.md.

Vocabulary (same look everywhere):
  plan   fine dashed curves (8-petal rose, construction layers): understanding; never lights the ring
  point  one bright dot: the practitioner, the only thing that travels the figure
  trace  a solid line exactly where the point has travelled: what has been practised
  ring   thin circle at the petal tips: an arc lights only where a traced tip touched it

One continuous shot, centre (540, 900). Pure function of t.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REEL = HERE.parent
TIMING = json.loads((REEL / "_build" / "timing.json").read_text())
WORDS = json.loads((REEL / "_build" / "words.json").read_text())["words"]

W, H = TIMING["width"], TIMING["height"]
DUR = TIMING["visual_s"]
CX, CY = 540.0, 925.0
R = 320.0                                   # ring radius = petal tip radius (0.64 x 500)


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_LESSON = word_time("lesson")
T_PHIL = word_time("philosopher")
T_THINK = word_time("thinking")
T_UNITE = word_time("unite")
T_DIVINE = word_time("divine")
T_THEURGY = word_time("theurgy")
T_DEPEND = word_time("did", after=17.0)
T_UNDERST = word_time("understanding", after=19.0)
T_EXPLAIN = word_time("explaining")
T_UNDERGO = word_time("undergo")
T_APOLOGY = word_time("apology")
T_STRUGGLE = word_time("struggle")
T_KNOWING = word_time("knowing")
T_UNTOUCHED = word_time("untouched")
T_YET = word_time("yet")
T_PRACTISE = WORDS[-1]["s"]


def ss(a, b, x):
    x = np.clip((np.asarray(x, dtype=float) - a) / (b - a), 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ease_out(a, b, x):
    x = np.clip((np.asarray(x, dtype=float) - a) / (b - a), 0.0, 1.0)
    return 1 - (1 - x) ** 2


# ---------------------------------------------------------------- geometry
NPET = 8
PHI = -np.pi / 2 + 2 * np.pi * np.arange(NPET) / NPET     # petal k points here (clockwise from top)
HALF = np.pi / NPET                                         # half angular width of a petal


def petal_xy(k, s, phase=0.0, scale=1.0):
    """Petal k of the rose r = R cos(4(theta - phi_k)), s in 0..1 out and back (tip at 0.5)."""
    s = np.asarray(s, dtype=float)
    th = PHI[k] + phase - HALF + 2 * HALF * s
    r = R * scale * np.cos(NPET / 2 * (th - PHI[k] - phase))
    return CX + r * np.cos(th), CY + r * np.sin(th)


NSEG = 96                                   # segments per petal; even ones are the dashes
_SS = np.linspace(0.0, 1.0, NSEG + 1)


def dashed_petal(k, upto, inten, phase=0.0, scale=1.0, hw=1.3, shift=0.0):
    """Dashes of petal k drawn up to parameter `upto` (0..1); `shift` (in dash periods)
    makes the dashes crawl along the petal."""
    if upto <= 0 or inten <= 0.004:
        return None
    j = np.arange(-1, NSEG // 2 + 1)
    a = (2 * j + 2 * (shift % 1.0)) / NSEG
    b = a + 1.0 / NSEG
    a, b = np.clip(a, 0, 1), np.clip(b, 0, 1)
    keep = (b - a > 1e-4) & ((a + b) / 2 <= upto)
    a, b = a[keep], b[keep]
    if not len(a):
        return None
    x0, y0 = petal_xy(k, a, phase, scale)
    x1, y1 = petal_xy(k, b, phase, scale)
    fade = ss(0.0, 0.04, upto - (a + b) / 2)               # dashes fade in behind the head
    return np.stack([x0, y0, x1, y1, inten * fade, np.full(len(a), hw)], 1)


def dashed_circle(radius, upto, inten, start=-np.pi / 2, n=160, hw=1.2):
    if upto <= 0 or inten <= 0.004:
        return None
    a = start + 2 * np.pi * np.arange(n + 1) / n
    x, y = CX + radius * np.cos(a), CY + radius * np.sin(a)
    i = np.arange(0, n, 2)
    frac = (i + 0.5) / n
    keep = frac <= upto
    i = i[keep]
    if not len(i):
        return None
    fade = ss(0.0, 0.03, upto - frac[keep])
    return np.stack([x[i], y[i], x[i + 1], y[i + 1], inten * fade, np.full(len(i), hw)], 1)


def dashed_ray(phi, upto, inten, r0=0.0, r1=R, n=24, hw=1.0):
    if upto <= 0 or inten <= 0.004:
        return None
    rr = np.linspace(r0, r1, n + 1)
    x, y = CX + rr * np.cos(phi), CY + rr * np.sin(phi)
    i = np.arange(0, n, 2)
    frac = (i + 0.5) / n
    keep = frac <= upto
    i = i[keep]
    if not len(i):
        return None
    return np.stack([x[i], y[i], x[i + 1], y[i + 1], np.full(len(i), inten), np.full(len(i), hw)], 1)


# ---------------------------------------------------------------- plan (understanding)
P0 = 0.34                                   # opening: petals already part-drawn on frame one


def plan_draw(t):
    """How far the base plan petals are drawn (0..1)."""
    return P0 + (1 - P0) * ease_out(0.0, T_LESSON + 0.3, t)


def plan_alpha(t):
    """Brightness of the base plan: bright while drawing, fades when the doing takes over,
    returns faintly to explain the rest, leaves at the end."""
    a = 0.30 + 0.25 * (1 - ss(1.4, 4.0, t))
    a = a * (1 - ss(T_DEPEND, T_UNDERST + 0.4, t))
    a = a + 0.10 * ss(T_EXPLAIN - 0.1, T_EXPLAIN + 0.7, t)
    a = a * (1 - ss(T_PRACTISE + 0.9, T_PRACTISE + 2.2, t))
    return float(a)


LAYERS_OUT = (T_THEURGY - 0.6, T_THEURGY + 0.4)


def plan_lines(t):
    out = []
    a = plan_alpha(t)
    d = plan_draw(t)
    for k in range(NPET):
        if k == 7:
            continue
        out.append(dashed_petal(k, d, a))
    # the last petal: same as the others until it is drawn again, bright, to "explain" it
    a7 = a
    redraw = ease_out(T_EXPLAIN + 0.1, T_UNDERGO + 0.4, t)
    if t >= T_EXPLAIN + 0.1:
        a7 = 0.42 + 0.25 * ss(T_KNOWING, T_KNOWING + 0.8, t) * (1 - ss(T_UNTOUCHED, T_UNTOUCHED + 1.5, t))
        a7 = a7 * (1 - ss(T_PRACTISE + 0.9, T_PRACTISE + 2.2, t))
        crawl = 0.55 * (t - T_EXPLAIN) * (0.4 + 0.6 * ss(T_UNDERGO, T_APOLOGY, t))
        out.append(dashed_petal(7, redraw, a7, hw=1.5, shift=crawl))
    else:
        out.append(dashed_petal(7, d, a))

    # construction layers: thinking more, drawing more, nothing lights
    lay = 1 - ss(*LAYERS_OUT, t)
    if lay > 0:
        out.append(dashed_circle(R * 0.5, ease_out(T_PHIL, T_PHIL + 1.4, t), 0.24 * lay))
        rose2 = ease_out(T_THINK, T_THINK + 1.5, t)
        for k in range(NPET):
            out.append(dashed_petal(k, rose2, 0.2 * lay, phase=HALF, scale=0.72))
        rays = ease_out(T_UNITE, T_UNITE + 1.0, t)
        for j in range(16):
            out.append(dashed_ray(-np.pi / 2 + j * np.pi / 8, rays, 0.15 * lay, r0=R * 0.08, r1=R * 0.97))
        out.append(dashed_circle(R * 0.71, ease_out(T_UNITE + 0.3, T_UNITE + 1.6, t), 0.18 * lay,
                                 start=np.pi / 2))
    return [o for o in out if o is not None]


def plan_heads(t):
    """Drawing heads while the plan petals are being drawn (opening and the last petal)."""
    pts = []
    vis = 1 - ss(T_LESSON + 0.05, T_LESSON + 0.45, t)
    if vis > 0:
        d = plan_draw(t)
        for k in range(NPET):
            x, y = petal_xy(k, d)
            pts.append([x, y, 1.15 * vis, 6.0])
    if T_EXPLAIN + 0.1 <= t <= T_UNDERGO + 0.8:
        d7 = ease_out(T_EXPLAIN + 0.1, T_UNDERGO + 0.4, t)
        v7 = ss(T_EXPLAIN + 0.1, T_EXPLAIN + 0.3, t) * (1 - ss(T_UNDERGO + 0.35, T_UNDERGO + 0.8, t))
        x, y = petal_xy(7, d7)
        pts.append([x, y, 0.75 * v7, 4.5])
    return pts


# ---------------------------------------------------------------- ring
NR = 360
RING_A = -np.pi / 2 + 2 * np.pi * np.arange(NR) / NR


def ring_lines(t):
    base = 0.10 + 0.06 * np.exp(-((t - T_DIVINE - 0.4) / 0.6) ** 2)
    lvl = np.full(NR, base) + ring_level(t)
    a0, a1 = RING_A, RING_A + 2 * np.pi / NR
    x0, y0 = CX + R * np.cos(a0), CY + R * np.sin(a0)
    x1, y1 = CX + R * np.cos(a1), CY + R * np.sin(a1)
    return [np.stack([x0, y0, x1, y1, lvl, np.full(NR, -1.3)], 1)]


# ---------------------------------------------------------------- point and its strokes
CAD = 2.6                                   # ritual cadence: one petal out and back
T0 = T_THEURGY + 0.32                       # the first step
# (start, duration, petal, how far: 1 = full petal, <0.5 = a start that turns back)
STROKES = [(T0 + CAD * k, CAD, k, 1.0) for k in range(7)]
STROKES += [(T_APOLOGY - 1.1, 1.7, 7, 0.20),
            (T_STRUGGLE - 0.9, 2.0, 7, 0.30),
            (T_YET - 0.45, 2.1, 7, 1.0)]
TIPS = [(st + du / 2, k) for st, du, k, m in STROKES if m >= 1.0]       # tip lands mid-stroke


def stroke_s(t, st, du, m):
    """Parameter along the petal at time t for one stroke (0 before; never past 1)."""
    x = float(np.clip((t - st) / du, 0.0, 1.0))
    if m >= 1.0:
        return float(ss(0.0, 1.0, x))
    return m * (1 - np.cos(2 * np.pi * x)) / 2       # out to m and back the same way


def point_xy(t):
    for st, du, k, m in STROKES:
        if st <= t <= st + du:
            s = stroke_s(t, st, du, m)
            if m >= 1.0:
                return petal_xy(k, s)
            return petal_xy(k, s)
    return CX, CY


def traced(t):
    """Per petal, how far the trace reaches (0..1); partial starts leave a short stub."""
    done = np.zeros(NPET)
    for st, du, k, m in STROKES:
        if t < st:
            continue
        x = np.clip((t - st) / du, 0.0, 1.0)
        if m >= 1.0:
            done[k] = max(done[k], stroke_s(t, st, du, m))
        else:
            done[k] = max(done[k], m if x >= 0.5 else stroke_s(t, st, du, m))
    return done


def trace_lines(t):
    out = []
    done = traced(t)
    glow = 0.25 * ss(T_PRACTISE + 0.6, T_PRACTISE + 1.4, t) * (0.85 + 0.15 * np.cos(2 * np.pi * (t - T_PRACTISE) / 2.2))
    for k in range(NPET):
        if done[k] <= 0:
            continue
        n = max(int(220 * done[k]), 2)
        sx = np.linspace(0.0, done[k], n + 1)
        x, y = petal_xy(k, sx)
        out.append(np.stack([x[:-1], y[:-1], x[1:], y[1:], np.full(n, 0.74 + glow), np.full(n, -1.9)], 1))
    return out


def ring_level(t):
    """Per ring segment: lit arcs grow outward from where a traced tip touched."""
    lvl = np.zeros(NR)
    for tt, k in TIPS:
        if t < tt:
            continue
        age = t - tt
        dang = np.abs(np.angle(np.exp(1j * (RING_A + np.pi / NR - PHI[k]))))
        reach = (HALF + 0.012) * ease_out(0.0, 0.7, age) + 1e-4
        on = ss(0.0, 0.02, reach - dang)
        front = np.exp(-((dang - reach) / 0.05) ** 2) * np.exp(-age / 0.5)      # the spreading flash
        lvl = np.maximum(lvl, 0.68 * on) + 1.1 * front * (dang <= HALF + 0.05) + 0.9 * np.exp(-age / 0.25) * np.exp(-(dang / 0.06) ** 2)
    # the closing: one flash all the way round from the last tip
    tl, kl = TIPS[-1]
    if t >= tl:
        age = t - tl
        dang = np.abs(np.angle(np.exp(1j * (RING_A - PHI[kl]))))
        reach = np.pi * ease_out(0.2, 1.3, age)
        lvl = lvl + 0.8 * np.exp(-((dang - reach) / 0.12) ** 2) * ss(0.1, 0.3, age) * np.exp(-max(age - 1.3, 0.0) / 0.4)
        lvl = lvl + 0.12 * ss(0.8, 1.6, age)
    return lvl


def lines(t):
    out = plan_lines(t) + trace_lines(t) + ring_lines(t)
    return np.concatenate(out, 0)


def dots(t):
    x, y = point_xy(t)
    breathe = 1.0 + 0.08 * np.sin(2 * np.pi * t / 2.4)
    pts = [[x, y, 1.15 * breathe, 7.5]] + plan_heads(t)
    return np.array(pts, dtype=float), 1.0


BEATS = [
    (T_LESSON + 0.3, 0.5),
    (T_THINK, 0.35),
    (T0, 0.5),
] + [(tt, 0.8 if i == 0 else 0.55) for i, (tt, k) in enumerate(TIPS[:-1]) if i in (0, 1, 2, 4, 6)] + [
    (T_UNDERGO + 0.4, 0.4),
    (TIPS[-1][0], 1.0),
]
CONTACT_T = [0.0, 1.6, 9.6, 14.6, 15.4, 16.5, 19.0, 22.0, 27.0, 31.5, 33.5, 36.4, 38.8, 42.0, 44.5, 47.0, 47.9, 49.0, 50.8]
LOOK_PARAMS = {"trail_s": 0.22}
