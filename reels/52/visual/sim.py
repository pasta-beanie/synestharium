"""sim.py: reel 52, When Does Empathy Become Self-Erasure? See brief.md.

Vocabulary (same look everywhere):
  source    bright point, pulses once per ripple it sends: a person
  ripple    expanding ring carrying its source's state from the moment it left
            (rhythm, roughness, dent, brightness); it stays centred on its source
  dent      V-notch in every ripple sent after a strike: a hurt
  boundary  fine circle that draws itself around you; ripples from outside stop at it
  strike    one fast, bright, jagged arc aimed at a source

World units: you at (0, 0), them at (420, 0). Camera = eased keyframes of
(world x, world y, zoom, screen y). Every track is periodic over DUR (rings at t < 0 come
from the end of the reel), so the last frame is frame one.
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
V = 52.0            # ripple speed, world px / s
NTH = 240           # points per ring
HW = 1.4            # ripple half-width, full-res px
RNG = np.random.default_rng(52)
SCALE = 0.8         # Ben, checkpoint 2: whole visual 0.8x around the focal point (on top of the 0.8 default)


# ---------------------------------------------------------------- helpers
def ss(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def track(keys, t):
    """Eased keyframes [(t, v), ...]: holds outside, smoothstep between consecutive keys."""
    t = np.asarray(t, float)
    out = np.full(t.shape, float(keys[0][1]))
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        u = ss((t - a) / (b - a)) if b > a else (t >= a).astype(float)
        out = np.where(t >= a, va + (vb - va) * u, out)
    return out


def bump(t, tc, amp=1.0, rise=0.12, fall=0.9):
    t = np.asarray(t, float)
    up = ss((t - (tc - rise)) / rise)
    return amp * np.where(t < tc, up, np.exp(-(t - tc) / fall))


def wrap(a):
    return (a + np.pi) % TAU - np.pi


def per(t):
    """Periodic state time."""
    return np.mod(t, DUR)


# ---------------------------------------------------------------- jag table
NH = 10
HARM = np.arange(5, 5 + NH)                       # harmonics 5..14
AMP = HARM ** -0.5
AMP = AMP / (AMP.sum() * 0.55)
SHIM = TAU * RNG.integers(14, 34, NH) / DUR       # whole cycles over DUR: loop-safe


def jag_shape(ids, theta, t, table):
    """[nr, NTH] roughness profile in about [-1, 1], sharpened."""
    ph = table[ids % len(table)]                                  # [nr, NH]
    arg = HARM[None, :, None] * theta[None, None, :] + ph[:, :, None] + SHIM[None, :, None] * t
    j = np.einsum("h,rht->rt", AMP, np.sin(arg))
    return np.sign(j) * np.abs(j) ** 0.75


# ---------------------------------------------------------------- emission
TG = np.linspace(0.0, DUR, int(DUR * 600) + 1)


def emissions(freq, phase0=0.0):
    """Emission times (extended one period back) and ring ids for a frequency track."""
    f = np.broadcast_to(np.asarray(freq, float), TG.shape)
    phi = np.concatenate([[0.0], np.cumsum(0.5 * (f[1:] + f[:-1]) * np.diff(TG))])
    K = max(1, int(round(phi[-1])))
    phi *= K / phi[-1]
    k = np.arange(K)
    te = np.interp(k + phase0, phi, TG)
    return np.concatenate([te - DUR, te]), np.concatenate([k, k]), K


# ---------------------------------------------------------------- tracks
D0 = 420.0
T_HIT = 1.68                          # "hurt"
T_STRIKE0 = -0.05
F_YOU, F_THEM = 1 / 1.25, 1 / 0.9

YOU_X = [(0, 0.0), (39.3, 0.0), (40.7, 250.0), (41.4, 250.0), (42.6, 0.0), (47.0, 0.0), (48.5, -320.0),
         (50.5, -320.0), (55.5, 0.0)]
YOU_E = [(0, 0.0), (19.6, 0.0), (24.0, 1.0), (25.9, 1.0), (26.5, 0.0),     # resonance: 0 = yourself,
         (39.3, 0.0), (40.9, 0.75), (41.4, 0.75), (42.3, 0.0)]               # 1 = a copy of them
YOU_BRIGHT = [(0, 1.0), (23.0, 1.0), (24.5, 0.06), (26.2, 0.06), (26.45, 2.2), (27.0, 1.25), (27.6, 1.25),
              (28.2, 1.6), (31.0, 1.45), (34.0, 1.1), (40.0, 1.0)]
YOU_REACH = [(0, 330.0), (3.3, 330.0), (5.0, 430.0), (10.0, 430.0), (12.2, 640.0), (19.6, 640.0), (23.2, 300.0),
             (24.6, 40.0), (26.2, 40.0), (26.4, 720.0), (30.0, 720.0), (32.5, 900.0), (38.6, 900.0), (40.2, 640.0),
             (47.0, 640.0), (48.4, 250.0), (50.5, 250.0), (55.5, 330.0)]
YOU_DENT = [(0, 0.0), (T_HIT - 0.04, 0.0), (T_HIT + 0.06, 1.0), (48.0, 1.0), (53.0, 0.0)]
THEM_REACH = [(0, 330.0), (3.3, 330.0), (4.0, 560.0), (5.6, 520.0), (20.0, 520.0), (24.6, 800.0), (26.4, 800.0),
              (28.6, 560.0), (30.0, 560.0), (32.5, 470.0), (38.6, 470.0),
              (40.2, 520.0), (47.0, 520.0), (48.4, 250.0), (50.5, 250.0), (55.5, 330.0)]

BOUND_PROG = [(0, 0.0), (3.55, 0.0), (4.05, 1.0), (4.75, 1.0), (5.55, 0.0), (36.9, 0.0), (37.5, 1.0),
              (38.6, 1.0), (39.4, 0.0), (52.6, 0.0), (53.5, 0.6), (55.2, 0.6), (56.4, 0.0)]
BOUND_R = [(0, 170.0), (37.3, 170.0), (37.9, 340.0), (38.4, 220.0), (38.9, 290.0), (39.4, 170.0)]
BOUND_A0 = np.pi                      # draws from the side away from them


def you_flinch(t):
    u = np.asarray(t, float) - T_HIT
    return np.where(u > 0, -20.0 * (1 - np.exp(-30 * np.maximum(u, 0))) * np.exp(-3.5 * np.maximum(u, 0)), 0.0)


def you_pos(t, flinch=True):
    t = np.asarray(t, float)
    x = track(YOU_X, t) + (you_flinch(t) if flinch else 0.0)
    return np.stack([x, np.zeros_like(x)], -1)


T_EXPLAIN, T_HURT2, T_HIST, T_NEEDS, T_ELSE = 7.68, 14.20, 16.82, 53.20, 54.30


def you_glow(t):
    return (bump(t, T_HIT + 0.05, 1.2, 0.08, 1.2) + bump(t, T_HURT2 + 0.05, 1.0, 0.3, 1.0)
            + bump(t, T_HIST + 0.05, 1.0, 0.2, 0.9) + bump(t, T_NEEDS + 0.05, 0.8, 0.3, 0.9))


def them_glow(t):
    return (bump(t, T_EXPLAIN + 0.05, 1.3, 0.08, 1.2) + bump(t, T_HIST + 0.05, 1.0, 0.2, 0.9)
            + bump(t, T_ELSE + 0.05, 0.8, 0.3, 0.9))


class Source:
    def __init__(self, name, freq, base, pos, jag, dent, dent_ang, bright, reach, glow,
                 rot=0.0, blockable=True, dot_r=5.0, phase0=0.3, field=None, wipes=()):
        self.wipes = wipes                         # at tw, every ring sent before tw is gone
        self.field = field or (lambda t: 1.0)     # render-time fade of the whole field
        self.name, self.base, self.rot, self.blockable, self.dot_r = name, base, rot, blockable, dot_r
        self.pos, self.jag, self.dent, self.dent_ang = pos, jag, dent, dent_ang
        self.bright, self.reach, self.glow = bright, reach, glow
        self.te, self.ids, self.K = emissions(freq, phase0)
        self.table = RNG.uniform(0, TAU, (self.K, NH))


YOU_FREQ = F_YOU + (F_THEM - F_YOU) * track(YOU_E, TG)

YOU = Source(
    "you", YOU_FREQ, 0.62,
    pos=lambda t: you_pos(t),
    jag=lambda tm: track(YOU_E, tm),
    dent=lambda tm: track(YOU_DENT, tm),
    dent_ang=lambda tm: THEM_DENT_ANG * track(YOU_E, tm),     # copying them: their hurt replaces yours
    bright=lambda tm: track(YOU_BRIGHT, tm) * (1 - 0.55 * track(YOU_E, tm)),
    reach=lambda t: track(YOU_REACH, t),
    glow=you_glow, blockable=False, dot_r=5.5, phase0=0.1, wipes=(24.4,))

THEM_POS = np.array([D0, 0.0])
GHOST_POS = np.array([760.0, -330.0])
THEM_DENT_ANG = float(np.arctan2(*(GHOST_POS - THEM_POS)[::-1]))

THEM = Source(
    "them", F_THEM, 0.5,
    pos=lambda t: np.broadcast_to(THEM_POS, np.shape(t) + (2,)),
    jag=lambda tm: np.ones_like(tm),
    dent=lambda tm: np.ones_like(tm),
    dent_ang=THEM_DENT_ANG,
    bright=lambda tm: np.ones_like(tm),
    reach=lambda t: track(THEM_REACH, t),
    glow=them_glow, dot_r=4.5, phase0=0.6)

GHOST_BRIGHT = [(0, 0.0), (6.0, 0.0), (6.9, 0.5), (11.6, 0.5), (12.6, 0.0)]
GHOST = Source(
    "ghost", 1 / 0.8, 0.5,
    pos=lambda t: np.broadcast_to(GHOST_POS, np.shape(t) + (2,)),
    jag=lambda tm: np.full(np.shape(tm), 1.3),
    dent=lambda tm: np.zeros_like(tm),
    dent_ang=0.0,
    bright=lambda tm: track(GHOST_BRIGHT, tm),
    reach=lambda t: 260.0,
    glow=lambda t: 0.0, dot_r=3.5, phase0=0.2)

# the others: a hexagon around you, same rings as them, rotated (scene 4)
def _other(k):
    ang = k * TAU / 6
    ti = 31.2 + 0.5 * (k - 1)
    bk = [(0, 0.0), (ti - 0.1, 0.0), (ti + 0.5, 1.0), (38.2, 1.0), (39.4, 0.0)]
    rk = [(0, D0), (36.0, D0), (36.9, 610.0), (37.5, 610.0), (38.4, D0)] if k == 2 else [(0, D0)]
    u = np.array([np.cos(ang), np.sin(ang)])

    def pos(t):
        return track(rk, t)[..., None] * u
    o = Source(f"other{k}", F_THEM, 0.45, pos=pos,
               jag=lambda tm: np.ones_like(tm), dent=lambda tm: np.ones_like(tm),
               dent_ang=THEM_DENT_ANG + ang, bright=lambda tm: np.ones_like(tm),
               field=lambda t: track(bk, t),
               reach=lambda t: track(THEM_REACH, t), glow=lambda t: 0.0,
               rot=ang, dot_r=4.5, phase0=0.6)
    o.table = THEM.table
    return o


OTHERS = [_other(k) for k in range(1, 6)]
SOURCES = [GHOST, *OTHERS, YOU, THEM]

# strikes: (t0, from, to, speed, intensity, half-angle, roughness, fade radius or None = target)
# The relight pulse at "compassion" is the strike's mirror: smooth, all round, from you.
_GD = float(np.hypot(*(THEM_POS - GHOST_POS)))
T_RELIGHT = 26.45
STRIKES = [(T_STRIKE0, THEM_POS, np.array([0.0, 0.0]), D0 / (T_HIT - T_STRIKE0), 2.0, 0.5, 1.0, None),
           (T_EXPLAIN - _GD / 520.0, GHOST_POS, THEM_POS, 520.0, 0.9, 0.5, 1.0, None),
           (T_RELIGHT, np.array([0.0, 0.0]), np.array([1.0, 0.0]), 230.0, 1.3, np.pi, 0.0, 640.0)]
STRIKE_TABLE = RNG.uniform(0, TAU, (4, NH))


# ---------------------------------------------------------------- camera
CAM = [  # (t, world x, world y, zoom, screen y)
    (0.0, 210.0, 0.0, 1.0, 960.0), (3.3, 210.0, 0.0, 1.0, 960.0), (5.0, 210.0, 0.0, 0.8, 880.0),
    (6.2, 210.0, 0.0, 0.8, 880.0), (7.6, 560.0, -130.0, 0.9, 900.0), (10.0, 560.0, -130.0, 0.9, 900.0),
    (12.3, 210.0, 0.0, 0.8, 880.0), (13.4, 210.0, 0.0, 0.8, 880.0), (14.6, 30.0, 0.0, 1.15, 880.0),
    (16.4, 30.0, 0.0, 1.15, 880.0), (18.2, 210.0, 0.0, 0.8, 880.0), (20.0, 210.0, 0.0, 0.8, 880.0),
    (24.6, 150.0, 0.0, 0.9, 880.0), (27.0, 210.0, 0.0, 0.8, 880.0), (30.0, 210.0, 0.0, 0.8, 880.0),
    (32.6, 0.0, 0.0, 0.44, 860.0), (38.6, 0.0, 0.0, 0.44, 860.0), (40.4, 230.0, 0.0, 0.78, 880.0),
    (47.0, 230.0, 0.0, 0.78, 880.0), (48.6, 50.0, 0.0, 0.78, 880.0), (50.5, 50.0, 0.0, 0.78, 880.0),
    (55.8, 210.0, 0.0, 1.0, 960.0),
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


def to_screen(px, py, cam):
    wx, wy, z, sy = cam
    z = z * SCALE
    return CX + (px - wx) * z, sy + (py - wy) * z


def screen_fade(y):
    return ss((y - 250.0) / 70.0) * (1 - 0.75 * ss((y - 1250.0) / 110.0))


# ---------------------------------------------------------------- boundary
def boundary(t):
    c = you_pos(t)
    return c, float(track(BOUND_R, t)), float(track(BOUND_PROG, t))


def blocked(px, py, bnd):
    c, r, prog = bnd
    if prog <= 1e-3:
        return 0.0
    dx, dy = px - c[0], py - c[1]
    inside = ss((r - 3.0 - np.hypot(dx, dy)) / 6.0)
    rel = np.mod(np.arctan2(dy, dx) - BOUND_A0, TAU)
    cov = ss((prog * TAU - rel) / 0.08)
    return inside * cov


# ---------------------------------------------------------------- drawing
THETA = np.linspace(0, TAU, NTH + 1)


def add_polys(L, X, Y, I, hw):
    """Rows of points -> short capsules of even length (no beading at the joints);
    intensity scaled by capsule length / (2 hw) so overlap stays uniform."""
    step = max(0.8, 0.6 * hw)
    out = []
    for x, y, w in zip(X, Y, I):
        if w.max() <= 0.004:
            continue
        c = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
        if c[-1] < 0.5:
            continue
        n = max(1, int(np.ceil(c[-1] / step)))
        u = np.linspace(0, c[-1], n + 1)
        xs, ys, ws = np.interp(u, c, x), np.interp(u, c, y), np.interp(u, c, w)
        im = 0.5 * (ws[:-1] + ws[1:]) * min(1.0, c[-1] / n / (2 * hw))
        m = im > 0.004
        if m.any():
            out.append(np.stack([xs[:-1][m], ys[:-1][m], xs[1:][m], ys[1:][m], im[m],
                                 np.full(m.sum(), hw)], 1))
    if out:
        L.append(np.concatenate(out))


def draw_source(s, t, cam, bnd, L, D):
    zf = float(np.clip(cam[2] / 0.8, 0.55, 1.15)) ** 0.5
    R = float(s.reach(t))
    live = (s.te <= t) & (s.te > t - R / V)
    te, ids = s.te[live], s.ids[live]
    if len(te):
        tm = per(te)
        rho = V * (t - te)
        cen = s.pos(np.full(len(te), float(t)))      # rings travel with their source
        jag, dent, br = s.jag(tm), s.dent(tm), s.bright(tm)
        th = THETA[None, :]
        J = jag_shape(ids, THETA - s.rot, t, s.table)
        A = jag[:, None] * (0.045 * rho[:, None] + 2.5)
        da = s.dent_ang(tm) if callable(s.dent_ang) else np.full(len(tm), s.dent_ang)
        dd = np.clip(1 - np.abs(wrap(th - da[:, None])) / 0.34, 0, 1) ** 1.6
        r = rho[:, None] + A * J - dent[:, None] * 0.22 * rho[:, None] * dd
        r = np.maximum(r, 0.3 * rho[:, None])
        px = cen[:, 0:1] + r * np.cos(th)
        py = cen[:, 1:2] + r * np.sin(th)
        env = ss(rho / 22.0) * (1 - ss((rho - 0.55 * R) / (0.45 * R)))
        for tw in s.wipes:
            env = env * np.where(te < tw, 1 - ss((t - tw) / 0.4), 1.0)
        I = s.base * zf * float(s.field(t)) * (br * env)[:, None] * np.ones_like(px)
        I = I * (1 + float(s.glow(t)) * 2.4 * dent[:, None] * dd)
        if s.blockable:
            I = I * (1 - 0.92 * blocked(px, py, bnd))
        X, Y = to_screen(px, py, cam)
        I = I * screen_fade(Y)
        add_polys(L, X, Y, I, HW)
    # the source itself
    p = s.pos(np.array(t))
    bnow = float(s.bright(np.array(per(t)))) * float(s.field(t))
    past = s.te[s.te <= t]
    pulse = float(np.exp(-(t - past[-1]) * 5.0)) if len(past) else 0.0
    sx, sy = to_screen(p[0], p[1], cam)
    f = float(screen_fade(sy))
    gl = float(s.glow(t))
    D.append([sx, sy, (0.9 + 0.7 * pulse + 0.8 * gl) * bnow * f, s.dot_r])
    D.append([sx, sy, 0.12 * bnow * f, s.dot_r * 4.0])


def draw_strikes(t, cam, L):
    for i, (t0, a, b, spd, inten, half, rough, end_r) in enumerate(STRIKES):
        rho = spd * (t - t0)
        dist = float(np.hypot(*(b - a))) if end_r is None else end_r
        if rho <= 0 or rho > dist + 160:
            continue
        th = np.linspace(-half, half, 91 if half < 3 else NTH + 1)
        d = float(np.arctan2(*(b - a)[::-1]))
        J = jag_shape(np.array([i]), th + d, t, STRIKE_TABLE)[0]
        r = rho + rough * (0.10 * rho + 6.0) * J
        px, py = a[0] + r * np.cos(th + d), a[1] + r * np.sin(th + d)
        taper = np.cos(th / half * np.pi / 2) ** 1.5 if half < 3 else np.ones_like(th)
        if end_r is None:
            fade = ss(rho / 30.0) * np.exp(-np.maximum(rho - dist, 0) / 14.0)
        else:
            fade = ss(rho / 30.0) * (1 - ss(rho / end_r))
        X, Y = to_screen(px, py, cam)
        I = inten * taper * fade * screen_fade(Y)
        add_polys(L, X[None], Y[None], I[None], 2.4)


def draw_boundary(t, cam, bnd, L, D):
    c, r, prog = bnd
    if prog <= 1e-3:
        return
    n = max(2, int(NTH * prog) + 1)
    th = BOUND_A0 + np.linspace(0, prog * TAU, n)
    X, Y = to_screen(c[0] + r * np.cos(th), c[1] + r * np.sin(th), cam)
    I = 0.95 * np.ones_like(X) * screen_fade(Y)
    add_polys(L, X[None], Y[None], I[None], 1.7)
    if prog < 0.999:
        D.append([X[-1], Y[-1], 1.4 * float(screen_fade(Y[-1])), 3.5])


def frame(t):
    cam = camera(t)
    L, D = [], []
    bnd = boundary(t)
    for s in SOURCES:
        draw_source(s, t, cam, bnd, L, D)
    draw_strikes(t, cam, L)
    draw_boundary(t, cam, bnd, L, D)
    lines = np.concatenate(L) if L else np.zeros((0, 6))
    dots = np.array(D, float) if D else np.zeros((0, 4))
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


BEATS = [(1.68, 0.8), (3.96, 0.6), (7.68, 0.6), (12.28, 0.6), (24.6, 0.7), (26.45, 1.0), (28.2, 0.7),
         (33.45, 0.8), (37.5, 0.6), (41.6, 0.6), (48.1, 0.8)]
CONTACT_T = [0.0, 1.7, 4.0, 7.7, 12.3, 14.3, 22.0, 24.7, 27.0, 29.0, 31.5, 34.5, 38.0, 40.9, 45.5, 49.0,
             53.6, 56.5]
