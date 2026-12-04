"""sim.py: reel 48, You Carry the Pattern of the Collective. See brief.md.

Vocabulary (same look everywhere):
  ring      thin dim circle: a person
  phrase    bright closed Fourier loop with a head circling it: a way of speaking
  familiar  faint dotted symmetric rosette in a ring: what that person is used to
  thread    dim line ring to ring with a bright pulse running down it: a handoff

World units: ring radius 1. Camera = eased keyframes of (world centre y, px per unit,
screen y). Pure function of t; no randomness except fixed seeds.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REEL = HERE.parent
TIMING = json.loads((REEL / "_build" / "timing.json").read_text())
W, H = TIMING["width"], TIMING["height"]
DUR = TIMING["visual_s"]
CX = W / 2

TAU = 2 * np.pi
NSEG = 600
S = np.linspace(0, TAU, NSEG + 1)
HARM = np.array([n for n in range(-6, 8) if n != 0])
PERIOD = DUR / 13.0          # head circling period; divides DUR so the loop closes


# ---------------------------------------------------------------- helpers
def ss(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return float(ss((t - a) / (b - a)))


def env(t, keys):
    """Piecewise smoothstep through (time, value) keys."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * float(ss((t - t0) / (t1 - t0)))
    return keys[-1][1]


def coef(**kw):
    c = np.zeros(len(HARM), complex)
    for k, v in kw.items():
        n = int(k[1:]) * (-1 if k[0] == "m" else 1)
        c[list(HARM).index(n)] = v
    return c


def curve(c):
    z = (c[None, :] * np.exp(1j * np.outer(S, HARM))).sum(1)
    return z * (0.8 / np.abs(z).max())


def mix(a, b, u):
    return a + (b - a) * u


# ---------------------------------------------------------------- shapes
rng = np.random.default_rng(48)
ORIGIN = coef(p1=0.5, m2=0.30 * np.exp(0.7j), p3=0.16 * np.exp(2.1j), m3=0.14 * np.exp(-1.3j),
              p4=0.10 * np.exp(0.4j), m5=0.16 * np.exp(2.6j), p6=0.07 * np.exp(-0.8j),
              m6=0.06 * np.exp(1.9j), p7=0.05 * np.exp(1.1j))
FAM = [
    None,
    coef(p1=0.5, m4=0.36),                      # ring1: 5-fold, looped
    coef(p1=0.5, m5=0.30, p7=0.08),             # parent: 6-fold
    coef(p1=0.5, m4=0.30, p6=0.10),             # you: 5-fold variant
    coef(p1=0.5, m5=0.34),                      # next: 6-fold
]
ALPHA = [0, 0.5, 0.5, 0.15, 0.5]
SHP = [ORIGIN]
for i in range(1, 5):
    SHP.append(mix(SHP[-1], FAM[i], ALPHA[i]))
CUR = [curve(c) for c in SHP]
FAMC = [None] + [curve(c) for c in FAM[1:]]

YOU, PARENT, NEXT = 3, 2, 4
RING_POS = [(0.0, -7.8), (0.0, -5.2), (0.0, -2.6), (0.0, 0.0), (0.0, 2.6)]

# the collective: next fans out to 2, 4, 8 smaller rings below (scene 4 turn)
GEN = [  # (y, r, xs, pulse lands)
    (5.0, 0.80, [-1.5, 1.5], 41.60),
    (7.1, 0.55, [-2.25, -0.75, 0.75, 2.25], 42.50),
    (8.75, 0.36, [-2.8, -2.0, -1.2, -0.4, 0.4, 1.2, 2.0, 2.8], 43.40),
]
TREE = []   # dicts: pos, r, parent (pos, r), land time, curve, phase offset
_prev = [(complex(*RING_POS[NEXT]), 1.0, SHP[YOU])]
for gi, (gy, gr, xs, tl) in enumerate(GEN):
    cur = []
    for j, gx in enumerate(xs):
        par = _prev[j * len(_prev) // len(xs)]
        m = int(rng.integers(4, 8))
        fam = coef(p1=0.5, **{f"m{m - 1}": float(rng.uniform(0.25, 0.38))}) if m - 1 <= 6 else coef(p1=0.5, m6=0.3)
        c = mix(par[2], fam, 0.3)
        TREE.append(dict(pos=complex(gx, gy), r=gr, ppos=par[0], pr=par[1], land=tl + 0.08 * j / len(xs),
                         z=curve(c), off=float(rng.uniform(0, TAU))))
        cur.append((complex(gx, gy), gr, c))
    _prev = cur

# ---------------------------------------------------------------- camera
CAM = [  # (t, world centre y, px per unit, screen y)
    (0.0, 0.0, 240, 960), (3.3, 0.0, 240, 960), (4.8, 0.0, 190, 760),
    (14.2, 0.0, 190, 760), (16.0, -1.3, 150, 760), (17.6, -1.3, 150, 760),
    (19.6, -2.6, 78, 825), (31.0, -2.6, 78, 825), (33.0, 1.3, 150, 760),
    (40.4, 1.3, 150, 760), (42.8, 4.0, 95, 790), (44.4, 4.0, 95, 790),
    (45.8, -0.3, 125, 810), (49.8, -0.3, 125, 810), (51.8, 0.0, 240, 960),
]


def camera(t):
    keys = CAM
    if t <= keys[0][0]:
        k = keys[0]
        return k[1], k[2], k[3]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = float(ss((t - a[0]) / (b[0] - a[0])))
            # zoom in log space
            z = np.exp(np.log(a[2]) + (np.log(b[2]) - np.log(a[2])) * u)
            return a[1] + (b[1] - a[1]) * u, z, a[3] + (b[3] - a[3]) * u
    k = keys[-1]
    return k[1], k[2], k[3]


# ---------------------------------------------------------------- per-ring state
# Bartlett replay: pulse lands on ring i at TA[i]; it draws what it received, then bends it.
TA = {1: 21.44, 2: 22.95, 3: 24.30, 4: 25.90}
T_STORY = 19.96


def draw_keys(i):
    if i == 0:
        return [(T_STORY, 0.0), (T_STORY + 0.8, 1.0), (31.7, 1.0), (33.0, 1.0)]
    k = []
    if i in (PARENT, YOU):
        k += [(0.0, 1.0), (19.0, 1.0), (19.8, 0.0)]
    else:
        k += [(0.0, 0.0)]
    k += [(TA[i], 0.0), (TA[i] + 0.55, 1.0)]
    if i == NEXT:
        k += [(33.3, 1.0), (34.2, 0.0), (37.6, 0.0), (38.2, 1.0), (45.0, 1.0), (46.0, 0.0)]
    if i == YOU:
        k += [(41.6, 1.0), (42.8, 0.0), (45.3, 0.0), (46.0, 1.0)]
    return k


def shape_of(i, t):
    if i == 0:
        return CUR[0]
    if i == NEXT and t > 36.0:
        return CUR[YOU]                      # next now holds your version
    if t < 19.8 or t > 33.0:
        return CUR[i]
    m = ramp(t, TA[i] + 0.55, TA[i] + 1.4)
    return curve(mix(SHP[i - 1], SHP[i], m))


def ring_alpha(i, t):
    if i == YOU:
        return 1.0
    if i == PARENT:
        return env(t, [(14.6, 0.0), (15.6, 1.0), (40.6, 1.0), (41.8, 0.0), (44.4, 0.0), (45.2, 1.0),
                        (50.0, 1.0), (51.2, 0.0)])
    if i == NEXT:
        return env(t, [(18.4, 0.0), (19.4, 1.0), (50.0, 1.0), (51.2, 0.0)])
    return env(t, [(18.2, 0.0), (19.3, 1.0), (31.7, 1.0), (33.0, 0.0)])


def ring_bright(i, t):
    flare = env(t, [(27.4, 0.0), (28.4, 1.0), (30.2, 1.0), (31.4, 0.0)])
    b = 1.0
    if i in (0, NEXT):
        b += 0.35 * flare
    else:
        b -= 0.55 * flare
    if i == NEXT:
        b += 0.3 * env(t, [(39.6, 0.0), (40.2, 1.0), (43.0, 1.0), (44.0, 0.0)])
    return b


def fam_alpha(i, t):
    if i == 0:
        return 0.0
    a = env(t, [(22.3, 0.0), (23.0, 0.45), (27.9, 0.45), (28.5, 1.0), (31.0, 1.0), (32.4, 0.0)])
    if i == NEXT:
        a = max(a, env(t, [(48.4, 0.0), (49.0, 0.6), (50.0, 0.6), (51.0, 0.0)]))
    if i >= 1 and TA.get(i) and TA[i] + 0.4 < t < TA[i] + 1.6:   # glows while it pulls
        a = max(a, 0.45 + 0.55 * float(np.sin(np.pi * (t - TA[i] - 0.4) / 1.2)))
    return a


def ring_state(i, t):
    """alpha, draw fraction, curve (world-local), brightness."""
    return ring_alpha(i, t), env(t, draw_keys(i)), shape_of(i, t), ring_bright(i, t)


def head_phase(t, off=0.0):
    return (TAU * t / PERIOD + off) % TAU


# ---------------------------------------------------------------- drawing
_L, _D = [], []


def to_screen(z, cam):
    cy, k, sy = cam
    return CX + z.real * k, sy + (z.imag - cy) * k


def poly(x, y, w, hw, step=None):
    """Continuous-looking polyline through screen points (x, y), per-point intensity w.
    Capsules much shorter than the glow, each scaled by L / (2 hw), so their sum reads as one
    smooth stroke with a single capsule's brightness (long capsules bead at the joints)."""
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


def add_circle(cx, cy, r_px, inten, hw=1.0, n=160):
    a = np.linspace(0, TAU, n + 1)
    poly(cx + r_px * np.cos(a), cy + r_px * np.sin(a), inten, hw)


def add_phrase(z, cam, ofs, k, inten, draw, phase, hw=2.0, scale=1.0):
    """z: world-local curve; ofs: complex world offset of ring centre."""
    if inten <= 1e-3 or draw <= 1e-3:
        return
    x, y = to_screen(ofs + z * scale, cam)
    behind = (phase - S) % TAU
    trail = np.exp(-behind / 1.4) * (draw ** 4)
    w = inten * (0.42 + 1.0 * trail)
    m = int(np.ceil(draw * NSEG)) + 1
    m = min(m, NSEG + 1)
    if draw < 0.999:
        # draw-on: ends at the tip; fine step so short arcs stay smooth
        poly(x[:m], y[:m], w[:m], hw)
        j = min(int(draw * NSEG), NSEG)
        _D.append([[x[j], y[j], 1.5 * inten, 4.5]])
    else:
        poly(x, y, w, hw)
        j = int(phase / TAU * NSEG) % NSEG
        _D.append([[x[j], y[j], 1.4 * inten, 4.0]])


def add_echo(z, cam, ofs, t, t0, inten=0.7, dur=1.1, grow=0.55, hw=1.4):
    u = (t - t0) / dur
    if 0 <= u <= 1 and inten > 1e-3:
        x, y = to_screen(ofs + z * (1 + grow * (1 - (1 - u) ** 2)), cam)
        poly(x, y, inten * (1 - u) ** 1.5, hw)


# opening voice: echoes leave the figure on a fixed grid; the same grid shifted by DUR
# repeats at the end so the last frame matches frame one
ECHO_DUR, ECHO_DT = 1.4, 0.35
_g = np.arange(-ECHO_DUR, 3.0, ECHO_DT)
ECHO_T = list(_g) + [DUR + e for e in _g if -2.8 <= e < 0.0] + [DUR + e for e in np.arange(-2.8, -ECHO_DUR, ECHO_DT)]


def add_thread(p0, p1, cam, inten, grow=1.0, pulse=None, hw=0.9, r0=1.0, r1=1.0):
    """p0, p1 world ring centres; line between ring edges. pulse in [0,1] along it."""
    d = (p1 - p0) / abs(p1 - p0)
    a, b = p0 + d * r0, p1 - d * r1
    if inten > 1e-3 and grow > 1e-3:
        e = a + (b - a) * grow
        x0, y0 = to_screen(a, cam)
        x1, y1 = to_screen(e, cam)
        poly([x0, x1], [y0, y1], inten, hw)
    if pulse is not None and 0 <= pulse <= 1:
        for k, fall in enumerate((1.0, 0.45, 0.2)):
            q = max(0.0, pulse - 0.04 * k)
            x, y = to_screen(a + (b - a) * q, cam)
            _D.append([[x, y, 1.5 * fall, 5.0 - k]])


def pulse_u(t, t0, t1):
    if t < t0 or t > t1 + 0.05:
        return None
    return float(ss((t - t0) / (t1 - t0)))


# ---------------------------------------------------------------- scenes
def rotate(z, ang):
    return z * np.exp(1j * ang)


def frame(t):
    _L.clear()
    _D.clear()
    cam = camera(t)
    k = cam[1]
    for i, (px, py) in enumerate(RING_POS):
        a, draw, z, bright = ring_state(i, t)
        if a <= 1e-3:
            continue
        c = complex(px, py)
        sx, sy = to_screen(c, cam)
        add_circle(sx, sy, k, 0.22 * a)
        add_phrase(z, cam, c, k, a * bright, draw, head_phase(t, 0.6 * i))
        fa = fam_alpha(i, t) * a
        if fa > 1e-3 and FAMC[i] is not None:
            q = FAMC[i][::10]
            fx, fy = to_screen(c + q, cam)
            _D.append(np.stack([fx, fy, np.full(len(q), 0.32 * fa), np.full(len(q), 1.7)], 1))

    you = complex(*RING_POS[YOU])
    # opening: the figure keeps speaking -- echoes leave it every 0.55 s until ~3.6 s
    for e0 in ECHO_T:
        g = env(e0, [(2.4, 1.0), (3.0, 0.0)]) if e0 < DUR / 2 else env(e0, [(DUR - 2.6, 0.0), (DUR - 1.6, 1.0)])
        add_echo(CUR[YOU], cam, you, t, e0, 0.8 * g, dur=ECHO_DUR, grow=0.8, hw=1.8)
    add_echo(CUR[YOU], cam, you, t, 1.9, 0.9)
    add_echo(CUR[YOU], cam, you, t, 6.54, 0.5)
    # scene 2: twin of the parent's figure inside your ring
    tw = env(t, [(7.4, 0.0), (8.8, 0.5), (15.6, 0.5), (16.2, 0.0)])
    if tw > 1e-3:
        ang = env(t, [(7.4, 1.9), (10.54, 0.0)])
        ph_off = env(t, [(7.4, np.pi), (12.46, np.pi), (12.62, 0.0)])
        flash = 1 + 0.8 * np.exp(-max(0, t - 10.54) / 0.25) * (t >= 10.54) \
            + 0.8 * np.exp(-max(0, t - 12.62) / 0.25) * (t >= 12.62)
        add_phrase(rotate(CUR[PARENT], ang), cam, you, k, tw * flash, 1.0,
                   head_phase(t, 0.6 * YOU + ph_off), hw=1.3)
    # thread parent -> you, pulse lands on "learned"
    par = complex(*RING_POS[PARENT])
    th = env(t, [(15.0, 0.0), (15.6, 0.15)])
    th = th * env(t, [(40.6, 1.0), (41.8, 0.0), (44.4, 0.0), (45.2, 1.0), (50.0, 1.0), (51.0, 0.0)])
    add_thread(par, you, cam, th, grow=env(t, [(15.0, 0.0), (15.7, 1.0)]),
               pulse=pulse_u(t, 15.5, 16.1))
    if t >= 16.1:
        add_echo(CUR[YOU], cam, you, t, 16.1, 0.6)

    # scene 3: chain threads, the story's pulses
    P = [complex(*p) for p in RING_POS]
    up = env(t, [(18.4, 0.0), (19.4, 0.15), (31.7, 0.15), (33.0, 0.0)])
    for j in (0, 1):
        add_thread(P[j], P[j + 1], cam, up, grow=env(t, [(18.4, 0.0), (19.4, 1.0)]))
    nx = env(t, [(18.4, 0.0), (19.4, 0.15), (44.6, 0.15), (45.4, 0.0), (47.9, 0.0), (48.4, 0.18),
                 (50.0, 0.18), (51.0, 0.0)])
    add_thread(P[YOU], P[NEXT], cam, nx, grow=1.0 if t < 47.0 else env(t, [(47.9, 0.0), (48.4, 1.0)]))
    for j in (1, 2, 3, 4):
        add_thread(P[j - 1], P[j], cam, 0.0, pulse=pulse_u(t, TA[j] - 0.6, TA[j]))

    # scene 4: parent -> you -> next (your version), then the collective
    add_thread(P[PARENT], P[YOU], cam, 0.0, pulse=pulse_u(t, 35.0, 35.6))
    add_echo(CUR[YOU], cam, P[YOU], t, 35.6, 0.6)
    add_thread(P[YOU], P[NEXT], cam, 0.0, pulse=pulse_u(t, 37.0, 37.6))
    add_echo(CUR[YOU], cam, P[NEXT], t, 40.14, 0.6)
    tf = env(t, [(44.6, 1.0), (45.6, 0.0)])
    for R in TREE:
        tl = R["land"]
        if t < tl - 0.5 or tf <= 1e-3:
            continue
        add_thread(R["ppos"], R["pos"], cam, 0.13 * tf * ramp(t, tl - 0.5, tl - 0.2),
                   pulse=pulse_u(t, tl - 0.5, tl) if t <= tl + 0.05 else None,
                   r0=R["pr"], r1=R["r"], hw=0.8)
        ra = ramp(t, tl - 0.3, tl) * tf
        sx, sy = to_screen(R["pos"], cam)
        add_circle(sx, sy, k * R["r"], 0.22 * ra)
        add_phrase(R["z"] * R["r"], cam, R["pos"], k, ra, env(t, [(tl, 0.0), (tl + 0.5, 1.0)]),
                   head_phase(t, R["off"]), hw=1.6)

    # scene 5: old voice again, then the unanswered handoff
    add_thread(P[PARENT], P[YOU], cam, 0.0, pulse=pulse_u(t, 44.7, 45.3))
    add_echo(CUR[YOU], cam, P[YOU], t, 46.1, 0.8)
    if 48.3 <= t <= 50.9:
        q = 0.5 * float(ss((t - 48.3) / 1.0))
        hold = env(t, [(48.3, 1.0), (49.9, 1.0), (50.8, 0.0)])
        breath = 1 + 0.25 * np.sin(TAU * (t - 49.3) / 1.2) * (t > 49.3)
        a, b = P[YOU] + 1j, P[NEXT] - 1j
        for kk, fall in enumerate((1.0, 0.45, 0.2)):
            x, y = to_screen(a + (b - a) * max(0.0, q - 0.03 * kk), cam)
            _D.append([[x, y, 1.5 * fall * hold * breath, 5.0 - kk]])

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


BEATS = [(1.90, 0.6), (10.54, 1.0), (12.62, 0.8), (16.10, 0.9), (21.44, 0.6), (24.30, 0.7), (29.26, 1.0), (37.60, 0.8), (41.60, 0.6), (42.50, 0.8), (46.10, 0.9)]
CONTACT_T = [0.0, 2.0, 6.0, 10.7, 12.8, 16.2, 20.4, 23.6, 26.4, 29.3, 35.4, 38.4, 42.0, 43.8, 46.4, 49.4, 51.0, 52.5]
