"""sim.py: reel 27, "Is Authenticity Always Worth the Cost?". See brief.md.

Vocabulary (same look everywhere):
  self    5 nested organic contours of drifting dots. Each layer i bends toward the
          current frame's shape by k * w_i, w_i = exp(-i / depth). Small depth: only the
          surface adapts. Large depth (habit): the bend reaches the core.
  frame   a sparse dotted outline (circle / triangle / square): an audience asking a shape
  ghost   a faint static trace of the self's own outline: what you'd have said freely
  line    one thin horizontal stage line (scene 2)

All coordinates are full-res scene px. Pure function of t and fixed seeds.
dots(t) -> (array[N,4] x, y, intensity, radius px), gain
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REEL = HERE.parent
TIMING = json.loads((REEL / "_build" / "timing.json").read_text())
WORDS = json.loads((REEL / "_build" / "words.json").read_text())["words"]

W, H = TIMING["width"], TIMING["height"]
DUR = TIMING["visual_s"]
CX, CY = 540.0, 760.0
R0 = 230.0

TAU = 2 * math.pi
LAYER_C = np.array([1.0, 0.8, 0.62, 0.46, 0.31])
LAYER_N = [560, 420, 320, 230, 150]
LAYER_I = np.array([0.95, 0.62, 0.48, 0.40, 0.36])
LAYER_R = np.array([1.35, 1.15, 1.05, 1.0, 1.0])
LAYER_W = np.array([0.050, -0.065, 0.080, -0.095, 0.11])   # drift rad/s


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_OLDEST = word_time("oldest")
T_BOSS = word_time("boss")
T_BOTH = word_time("both")
T_1956 = word_time("1956")
T_THEATRE = word_time("theater")
T_ON = word_time("on")
T_BACK = word_time("backstage")
T_DROP = word_time("drop")
T_HE = word_time("he")
T_PRETEND = word_time("pretending")
T_ADJ = word_time("adjusting")
T_CARE = word_time("care")
T_DISC = word_time("discretion")
T_SAFE = word_time("safety")
T_ACCESS = word_time("access")
T_BUT = word_time("but")
T_REPEAT = word_time("repeated")
T_CHOICE = word_time("choice")
T_LOSE = word_time("lose")
T_FREELY = word_time("freely")
T_REFUSE = word_time("refusing")
T_COST = word_time("cost")
T_CARELESS = word_time("careless")
T_WHAT = word_time("what", after=55.0)
T_CHOOSE = word_time("choose")
T_PERFORM = word_time("perform")
T_END = WORDS[-1]["e"]


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, d):
    return float(smooth((t - a) / d))


def lerp(a, b, u):
    return a + (b - a) * u


def spring(t, a, amp=0.18, f=1.6, decay=2.4):
    """Damped wobble starting at t=a: 0 before, decays to 0."""
    if t < a:
        return 0.0
    x = t - a
    return amp * math.sin(TAU * f * x) * math.exp(-decay * x)


# ---------------------------------------------------------------- shapes

def r_self(th, t):
    return (1.0 + 0.15 * np.sin(3 * th + 0.5) + 0.085 * np.sin(5 * th + 2.1)
            + 0.05 * np.cos(2 * th + 1.0) + 0.018 * np.sin(4 * th - 0.35 * t))


def r_poly(th, n, rot):
    a = TAU / n
    x = np.mod(th - rot, a) - a / 2
    return math.cos(math.pi / n) / np.cos(x)


def r_shape(th, name):
    if isinstance(name, (list, tuple)):
        tot = sum(w for _, w in name) or 1.0
        return sum(w * r_shape(th, n) for n, w in name) / tot
    if name == "circle":
        return np.ones_like(th)
    if name == "square":
        return 0.90 / math.cos(math.pi / 4) * r_poly(th, 4, math.pi / 4)
    if name == "triangle":
        return 1.3 * r_poly(th, 3, -math.pi / 2)
    raise KeyError(name)


# ---------------------------------------------------------------- drift phase

_DT = 1 / 240


def speed(t):
    """Global drift speed multiplier."""
    if t < 48.5:
        return 1.0 - 0.75 * ramp(t, 44.4, 2.0)
    if t < 55.8:
        return 0.25 * (1 - ramp(t, 48.55, 0.3))
    return ramp(t, 55.8, 1.4) * (1 - 0.7 * ramp(t, 61.5, 2.5))


_TT = np.arange(0, DUR + 1, _DT)
_PH = np.concatenate([[0], np.cumsum([speed(x) for x in _TT[:-1]]) * _DT])


def phase(t):
    return float(np.interp(t, _TT, _PH))


# ---------------------------------------------------------------- element builders

def self_dots(t, cx, cy, s, shape="circle", k=0.0, depth=0.8, bright=1.0, inner=1.0, ph=None):
    ph = phase(t) if ph is None else ph
    out = []
    for i in range(5):
        n = LAYER_N[i]
        th = np.arange(n) * TAU / n + LAYER_W[i] * ph * 10
        w = math.exp(-i / max(depth, 1e-3))
        kk = k * w
        r = s * LAYER_C[i] * lerp(r_self(th, t), r_shape(th, shape), kk)
        x = cx + r * np.cos(th)
        y = cy + r * np.sin(th)
        a = LAYER_I[i] * bright * (1.0 if i == 0 else inner)
        out.append(np.stack([x, y, np.full(n, a), np.full(n, LAYER_R[i])], 1))
    return np.concatenate(out)


def ghost_dots(t, cx, cy, s, alpha):
    if alpha <= 0.002:
        return np.zeros((0, 4))
    n = 300
    th = np.arange(n) * TAU / n
    r = s * r_self(th, t)
    return np.stack([cx + r * np.cos(th), cy + r * np.sin(th),
                     np.full(n, 0.22 * alpha), np.full(n, 0.8)], 1)


def frame_dots(cx, cy, s, shape, draw=1.0, alpha=1.0, rot=0.0, n=84, scatter=0.0, seed=0):
    """Frame outline, drawn clockwise from the top as draw goes 0->1."""
    if alpha <= 0.002 or draw <= 0.0:
        return np.zeros((0, 4))
    j = np.arange(n)
    th = -math.pi / 2 + j * TAU / n + rot
    r = s * r_shape(th - rot, shape) * 1.06
    x = cx + r * np.cos(th)
    y = cy + r * np.sin(th)
    vis = np.clip((draw * n - j) / 3.0, 0, 1)
    if scatter > 0:
        rng = np.random.default_rng(seed)
        ang = np.arctan2(y - CY, x - CX) + rng.normal(0, 0.45, n)
        dist = rng.uniform(50, 340, n) * scatter
        x = x + np.cos(ang) * dist
        y = y + np.sin(ang) * dist
        vis = vis * (1 + 0.8 * bump(scatter, 0.35) - 0.55 * scatter)
    return np.stack([x, y, 0.75 * alpha * vis, np.full(n, 1.9)], 1)


def line_dots(y, x0, x1, draw, alpha):
    if alpha <= 0.002 or draw <= 0:
        return np.zeros((0, 4))
    xs = np.arange(x0, x1, 3.0)
    vis = np.clip((x0 + draw * (x1 - x0) - xs) / 30.0, 0, 1)
    return np.stack([xs, np.full(len(xs), y), 0.30 * alpha * vis, np.full(len(xs), 0.7)], 1)


# ---------------------------------------------------------------- scenes

def scene1(t):
    """Two versions: friend (loose circle) and boss (tight square). 0 - 7.9 s."""
    parts = []
    split = ramp(t, T_OLDEST - 0.2, 1.4) * (1 - ramp(t, 6.3, 1.5))
    s = lerp(R0, 160.0, split)
    xl, xr = lerp(CX, 300.0, split), lerp(CX, 780.0, split)
    both = 1.0 + 0.4 * (ramp(t, T_BOTH - 0.1, 0.4) - ramp(t, T_BOTH + 0.9, 1.0))
    fade = 1 - ramp(t, 6.0, 1.0)
    # friend: loose circle, barely bends
    kl = 0.22 * ramp(t, 2.2, 1.0) * fade
    # boss: square closes in, outer layer snaps
    fs = lerp(1.45, 1.0, ramp(t, T_BOSS - 0.5, 0.6))
    kr = (ramp(t, T_BOSS - 0.1, 0.35) + spring(t, T_BOSS + 0.25, 0.12)) * fade
    parts.append(self_dots(t, xl, CY, s, "circle", kl, 0.8, both / (1 + split * 0.3)))
    parts.append(self_dots(t, xr, CY, s, "square", kr, 0.8, both / (1 + split * 0.3)))
    parts.append(frame_dots(xl, CY, s * 1.28, "circle", ramp(t, 1.7, 1.0), fade))
    parts.append(frame_dots(xr, CY, s * fs, "square", ramp(t, 2.7, 0.7), fade))
    parts.append(ghost_dots(t, xr, CY, s, ramp(t, T_BOSS, 0.6) * fade))
    return parts


def scene2(t):
    """Stage: front / back, spring back, core intact. 7.9 - 29.3 s."""
    LY, FY, BY, S = 895.0, 640.0, 1130.0, 160.0
    parts = []
    # position: centre -> back, back -> front (on stage), -> back, -> front, -> centre
    down0 = ramp(t, 8.3, 2.0)
    up1 = ramp(t, T_ON - 0.1, 1.2) - ramp(t, T_BACK - 0.1, 1.1)
    up2 = ramp(t, T_HE, 1.3)
    end = ramp(t, 27.7, 1.6)
    y = lerp(lerp(CY, BY, down0), FY, max(up1, up2) * (1 - end))
    y = lerp(y, CY, end)
    s = lerp(lerp(R0, S, down0), R0, end)
    # bend: first on stage, dropped with a spring at "drop"; second time stays until end
    k1 = ramp(t, T_ON + 0.9, 0.8) * (1 - ramp(t, T_DROP - 0.05, 0.35)) + spring(t, T_DROP + 0.25, 0.16)
    k2 = ramp(t, T_HE + 1.1, 0.9) * (1 - end)
    k = k1 + k2
    inner = 1.0 + 0.9 * (ramp(t, T_PRETEND - 0.1, 0.35) - 0.6 * ramp(t, T_PRETEND + 0.6, 1.2)) * (1 - end)
    parts.append(self_dots(t, CX, y, s, "square", k, 0.8, 1.0, inner))
    ga = min(1.0, max(k1, k2) * 1.2) * (1 - end)
    parts.append(ghost_dots(t, CX, y, s, ga))
    lin_a = ramp(t, 8.0, 0.4) * (1 - ramp(t, 27.4, 1.2))
    parts.append(line_dots(LY, 120.0, 960.0, ramp(t, T_1956, T_THEATRE - T_1956), lin_a))
    fa = ramp(t, T_ON, 0.4) * (1 - end)
    parts.append(frame_dots(CX, FY, S * 1.02, "square", ramp(t, T_ON + 0.1, 0.8), fa))
    return parts


def scene3(t):
    """Adapting is fluent: circle, triangle, square; no full access. 29.3 - 39.7 s."""
    parts = []
    wc = ramp(t, T_CARE - 0.4, 0.6) * (1 - ramp(t, T_DISC - 0.1, 0.6))
    wt = ramp(t, T_DISC - 0.1, 0.6) * (1 - ramp(t, T_SAFE - 0.1, 0.6))
    wsq = ramp(t, T_SAFE - 0.1, 0.6)
    shape = [("circle", wc + 1e-4), ("triangle", wt), ("square", wsq)]
    k = ramp(t, T_CARE - 0.2, 0.8) * (1 - 0.6 * ramp(t, 38.4, 1.2))
    inner = 1.0 - 0.75 * ramp(t, T_ACCESS - 1.0, 1.2) * (1 - ramp(t, 38.6, 1.0))
    parts.append(self_dots(t, CX, CY, R0, shape, k, 0.8, 1.0, inner))
    parts.append(ghost_dots(t, CX, CY, R0, k))
    parts.append(frame_dots(CX, CY, R0, "circle", ramp(t, T_ADJ + 0.6, 0.9), wc))
    parts.append(frame_dots(CX, CY, R0, "triangle", ramp(t, T_DISC - 0.4, 0.6), wt))
    parts.append(frame_dots(CX, CY, R0, "square", ramp(t, T_SAFE - 0.4, 0.6), wsq))
    return parts


PULSES = [39.95, 40.62, 41.32, 42.05, 42.78]


def bump(x, d=0.6):
    if x < 0 or x > d:
        return 0.0
    return math.sin(math.pi * x / d) ** 2


def scene4(t):
    """Habit: each squeeze bends one layer deeper; the ghost fades. 39.7 - 48.5 s."""
    parts = []
    n = sum(ramp(t, p + 0.25, 0.3) for p in PULSES)
    spike = sum(bump(t - p) for p in PULSES)
    res = float(np.interp(n, range(6), [0.4, 0.5, 0.62, 0.75, 0.88, 1.0]))
    depth = float(np.interp(n, range(6), [0.8, 1.1, 1.6, 2.5, 4.0, 7.0]))
    depth = lerp(depth, 40.0, ramp(t, T_LOSE - 0.3, 1.8))
    k = min(1.0, res + (1 - res) * spike)
    fs = lerp(1.0, 1.2, ramp(t, 39.7, 0.25)) - 0.2 * spike
    fs = lerp(fs, 1.0, ramp(t, 43.3, 1.0))
    breath = 1.0 + 0.012 * math.sin(TAU * (t - 44.0) / 3.2) * ramp(t, 45.0, 1.0)
    ga = 1.0 - ramp(t, T_LOSE - 0.2, T_FREELY - T_LOSE + 0.2)
    parts.append(self_dots(t, CX, CY, R0 * breath, "square", k, depth, 1.0 - 0.15 * ramp(t, 45, 2)))
    parts.append(ghost_dots(t, CX, CY, R0, ga))
    parts.append(frame_dots(CX, CY, R0 * fs * breath, "square", 1.0, 1.0))
    return parts


def moving_frame(t, tc, shape, side, seed, size=0.75):
    """A frame sliding in from one side; scatters on contact at tc."""
    xc = CX - side * R0 * 1.85
    if t < tc:
        x = xc - side * 420.0 * (tc - t)
    else:
        x = xc + side * 120.0 * (1 - math.exp(-(t - tc)))
    sc = ramp(t, tc - 0.05, 1.6)
    a = ramp(t, tc - 1.6, 0.6) * (1 - ramp(t, tc + 0.8, 1.2))
    return frame_dots(x, CY, R0 * size, shape, 1.0, a, scatter=sc, seed=seed)


def scene5(t):
    """Refusal scatters frames; then one frame, a chosen bend, settle. 48.5 - end."""
    parts = []
    snap = ramp(t, T_REFUSE, 0.3)
    k1 = (1 - snap) + spring(t, T_REFUSE + 0.3, 0.14, f=2.2)
    depth = lerp(40.0, 0.8, snap)
    rigid = ramp(t, T_REFUSE, 0.3) * (1 - ramp(t, T_WHAT, 1.4))
    k2 = ramp(t, T_CHOOSE - 0.3, 1.0) * (1 - 0.5 * ramp(t, T_PERFORM + 0.2, 2.2))
    k = k1 + k2
    push = 1 + 0.035 * sum(bump(t - c, 0.5) for c in (T_REFUSE, T_COST, T_COST + 1.6, T_CARELESS))
    parts.append(self_dots(t, CX, CY, R0 * push, "square", k, depth, 1.0 + 0.3 * rigid))
    parts.append(ghost_dots(t, CX, CY, R0, min(1.0, k2 * 1.2)))
    # the habit square is burst by the snap
    parts.append(frame_dots(CX, CY, R0, "square", 1.0, 1 - ramp(t, T_REFUSE + 0.4, 1.4),
                            scatter=ramp(t, T_REFUSE, 1.6), seed=1))
    parts.append(moving_frame(t, T_COST, "circle", 1, 2))
    parts.append(moving_frame(t, T_COST + 1.6, "triangle", -1, 3))
    # careless: a square closes in and bursts
    fs = lerp(1.75, 1.04, ramp(t, T_CARELESS - 1.3, 1.3))
    parts.append(frame_dots(CX, CY, R0 * fs, "square", 1.0,
                            ramp(t, T_CARELESS - 1.6, 0.5) * (1 - ramp(t, T_CARELESS + 0.6, 1.4)),
                            scatter=ramp(t, T_CARELESS, 1.8), seed=4, n=120))
    # the closing question: one frame, a chosen bend
    parts.append(frame_dots(CX, CY, R0, "square", ramp(t, T_WHAT + 0.5, 1.0), ramp(t, T_WHAT + 0.4, 0.5)))
    return parts


SCENES = [(0.0, scene1), (7.9, scene2), (29.3, scene3), (39.7, scene4), (48.5, scene5)]


def dots(t):
    fn = SCENES[0][1]
    for a, f in SCENES:
        if t >= a:
            fn = f
    parts = [p for p in fn(t) if len(p)]
    return np.concatenate(parts), 1.0
