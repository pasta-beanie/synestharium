"""sim.py: reel 44, The Violence of Perfect Order. See brief.md for scenes and beats.

Vocabulary (same look everywhere):
  ring   a fine dim circle: the permitted band around each regulator
  hand   a bright stroke from the centre: the regulator's response (it pushes that way)
  dot    the life being regulated: offset = push + response; dims while outside its ring
  link   thin lattice edges: the uniform rule, present while hands are locked together
  wave   a faint sweeping line: a disturbance; as it passes a cell it changes that cell's push

Toy model: push d_i = A_i u(phi_i), response r_i = A_i u(theta_i), residual e_i = d_i + r_i.
A free hand turns toward phi_i + pi (lag TAU); a locked hand turns to the shared THETA.
World units are full-size px around the focal point; drawn at SCALE * zoom.
Pure function of t: states are precomputed once at 240 Hz and interpolated.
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
CX, CY = 540.0, 760.0
SCALE = 0.8

S = 110.0            # lattice spacing (world px)
RB = 32.0            # ring radius (world px)
K = 1.1 * RB         # residual -> dot offset
TAU = 0.35           # hand lag (s)
PI = np.pi

# ---------------------------------------------------------------- lattice
cells = []
for q in range(-3, 4):
    for r in range(-3, 4):
        if abs(q + r) <= 3:
            cells.append((q, r))
Q = np.array([c[0] for c in cells], float)
R = np.array([c[1] for c in cells], float)
PX = S * (Q + R / 2.0)
PY = S * (np.sqrt(3) / 2.0) * R
N = len(cells)
ANG = np.arctan2(PY, PX)
RHO = np.hypot(PX, PY) / S
IA = cells.index((-1, 0))    # sunny room
IB = cells.index((1, 0))     # shaded room
RIGHT = PX > 1.0             # right half for the seam comparison

EDGES = []
for i in range(N):
    for j in range(i + 1, N):
        if abs(np.hypot(PX[i] - PX[j], PY[i] - PY[j]) - S) < 1.0:
            EDGES.append((i, j))
EDGES = np.array(EDGES)


# ---------------------------------------------------------------- helpers
def ss(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, t0, t1):
    return ss((np.asarray(t, float) - t0) / (t1 - t0))


def wrap(a):
    return (a + PI) % (2 * PI) - PI


def alerp(a, b, w):
    return a + wrap(b - a) * w


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and "".join(c for c in x["w"].lower() if c.isalnum()) == word:
            return x["s"]
    raise KeyError(word)


OMEGA = 2 * 2 * PI / DUR     # opening swirl turns twice per reel: periodic for the loop


# ---------------------------------------------------------------- push fields (angles)
def phi0(t):
    return -2.0 * ANG + 0.55 * RHO + OMEGA * t


FIELDS = {
    1: lambda t: ANG + PI / 2,           # tangential: sunny (left) up, shaded (right) down
    2: lambda t: 2.0 * ANG + 0.3,
    3: lambda t: ANG + PI,               # inward: hands form a starburst
    4: lambda t: -2.0 * ANG + 1.2,
    5: lambda t: ANG - PI / 2,           # counter swirl
    0: phi0,
}

# waves: (direction angle of travel, time the front crosses the origin, speed in S/s, field, amp)
WAVES = [
    (0.0, 13.45, 1.333, 1, 1.0),           # scene 2: sunny then shaded
    (PI / 2, 27.5, 2.4, 2, 1.0),           # scene 3: "disturbances"
    (-0.6, 33.7, 2.4, 3, 1.0),             # scene 4: "different responses"
    (0.0, 42.4, 1.9, 4, 1.0),              # scene 4: across both halves
    (-PI / 2, 53.0, 2.0, 5, 1.0),          # scene 5: lives fading
    (PI, 61.0, 2.0, 0, 0.0),               # settle: back to the opening swirl, no push
]


def wave_front(wv, t):
    ang, tc, v, _, _ = wv
    return v * S * (t - tc)


def fields_at(t):
    """phi (N,), A (N,) for a time array t of shape (T,) -> (T,N)."""
    t = np.atleast_1d(np.asarray(t, float))[:, None]
    phi = phi0(t) + 0 * PX
    A = np.zeros_like(phi)
    for wv in WAVES:
        ang, tc, v, f, amp = wv
        proj = PX * np.cos(ang) + PY * np.sin(ang)
        p = v * S * (t - tc)
        w = ss((p - proj) / (0.9 * S) + 0.5)
        phi = alerp(phi, FIELDS[f](t) + 0 * PX, w)
        A = A + (amp - A) * w
    return phi, A


# lock events: (t0, duration, target, mask or None, cascade key, cascade s per unit)
LOCKS = [
    (2.0, 0.7, 1.0, None, "rho", 0.10),
    (20.85, 0.6, 0.0, None, None, 0.0),
    (29.75, 0.6, 1.0, None, "rho", 0.08),          # "single": relock
    (37.15, 0.8, 0.0, RIGHT, "x", 0.12),           # seam: right half frees
    (49.4, 0.6, 1.0, RIGHT, "x", -0.10),           # "rule": relock
    (57.0, 0.9, 0.0, None, "rho", 0.16),           # "differences": release outward
]


def lock_at(t):
    t = np.atleast_1d(np.asarray(t, float))[:, None]
    u = np.zeros((t.shape[0], N))
    for t0, d, tgt, mask, key, per in LOCKS:
        delay = 0.0 if key is None else (RHO if key == "rho" else (PX / S + 3.5 if per > 0 else 3.5 - PX / S)) * abs(per)
        w = ramp(t, t0 + delay, t0 + delay + d)
        m = np.ones(N, bool) if mask is None else mask
        u = np.where(m, u + (tgt - u) * w, u)
    return u


def theta_shared(t):
    t = np.asarray(t, float)
    th = PI / 2 + 0 * t                        # locked hands point down
    th = th - PI * ramp(t, 15.4, 16.4)         # swing to up (via right)
    th = th + (PI / 2) * ramp(t, 17.7, 19.2)   # then to horizontal: both rooms miss
    th = th + (PI / 2) * ramp(t, 22.0, 23.5)   # (unlocked, unseen) back to down for later locks
    return th


# ---------------------------------------------------------------- precompute states
FS = 240.0
TT = np.arange(0.0, DUR + 0.5, 1.0 / FS)
_PHI, _A = fields_at(TT)
_U = lock_at(TT)
_TH = theta_shared(TT)[:, None]
_TGT = alerp(_PHI + PI, _TH + 0 * PX, _U)
_THETA = np.zeros_like(_TGT)
_HEALTH = np.ones_like(_TGT)
_th = _TGT[0].copy()
_h = np.ones(N)
_k = 1.0 - np.exp(-1.0 / (FS * TAU))
for n in range(len(TT)):
    _th = _th + wrap(_TGT[n] - _th) * _k
    _THETA[n] = _th
    e = _A[n][:, None] * np.stack([np.cos(_PHI[n]) + np.cos(_th), np.sin(_PHI[n]) + np.sin(_th)], 1)
    out = np.hypot(e[:, 0], e[:, 1]) * K > RB
    _h = np.where(out, _h + (0.22 - _h) / (6.0 * FS), _h + (1.0 - _h) / (1.0 * FS))
    _HEALTH[n] = _h


def state(t):
    x = t * FS
    i = int(np.clip(np.floor(x), 0, len(TT) - 2))
    f = x - i
    lerp = lambda a: a[i] * (1 - f) + a[i + 1] * f
    return lerp(_PHI_UN), lerp(_A), lerp(_U), lerp(_THETA), lerp(_HEALTH)


_PHI_UN = np.unwrap(_PHI, axis=0)


# ---------------------------------------------------------------- staging
def keys_interp(t, keys, log=False):
    ts = [k[0] for k in keys]
    vs = [np.log(k[1]) if log else k[1] for k in keys]
    if t <= ts[0]:
        v = vs[0]
    elif t >= ts[-1]:
        v = vs[-1]
    else:
        j = np.searchsorted(ts, t) - 1
        v = vs[j] + (vs[j + 1] - vs[j]) * float(ss((t - ts[j]) / (ts[j + 1] - ts[j])))
    return float(np.exp(v)) if log else float(v)


ZOOM = [(0.0, 1.3), (3.8, 1.0), (7.4, 1.0), (9.8, 3.1), (23.8, 3.1), (26.2, 1.0),
        (61.5, 1.0), (DUR, 1.3)]


def jitter_amp(t):
    return float(1.0 - ramp(t, 2.0, 2.9) + ramp(t, 60.8, DUR))


_JPH = np.random.default_rng(44).uniform(0, 2 * PI, (4, N))


def positions(t):
    j = 0.16 * S * jitter_amp(t)
    w = 2 * PI * t / DUR
    jx = j * (0.6 * np.sin(3 * w + _JPH[0]) + 0.4 * np.sin(5 * w + _JPH[1]))
    jy = j * (0.6 * np.cos(4 * w + _JPH[2]) + 0.4 * np.sin(6 * w + _JPH[3]))
    return PX + jx, PY + jy


def visibility(t):
    others = 1.0 - float(ramp(t, 7.6, 9.2)) + float(ramp(t, 23.9, 25.6))
    v = np.full(N, others)
    v[IA] = v[IB] = 1.0
    return v


def to_screen(x, y, z):
    return CX + SCALE * z * x, CY + SCALE * z * y


def ring_lines(cx, cy, rad, inten, hw, segs=32):
    a = np.linspace(0, 2 * PI, segs + 1)
    x0 = cx[:, None] + rad * np.cos(a[:-1])
    y0 = cy[:, None] + rad * np.sin(a[:-1])
    x1 = cx[:, None] + rad * np.cos(a[1:])
    y1 = cy[:, None] + rad * np.sin(a[1:])
    I = np.broadcast_to(inten[:, None], x0.shape)
    return np.stack([x0, y0, x1, y1, I, np.full_like(x0, hw)], -1).reshape(-1, 6)


def frame(t):
    z = keys_interp(t, ZOOM, log=True)
    sz = z ** 0.6
    phi, A, u, th, hl = state(t)
    px, py = positions(t)
    sx, sy = to_screen(px, py, z)
    vis = visibility(t)
    tb = TIMING["title_band_px"]
    under = 1.0 - float(ramp(t, 3.0, 3.8)) + float(ramp(t, 63.0, DUR))
    near = np.exp(-((sy - 0.5 * (tb[0] + tb[1])) / 70.0) ** 2)
    vis = vis * (1.0 - 0.8 * under * near)
    rb = RB * SCALE * z
    L = []
    D = []
    # rings
    L.append(ring_lines(sx, sy, rb, 0.30 * vis, 0.9 * sz))
    # hands
    hx = sx + rb * 0.92 * np.cos(th)
    hy = sy + rb * 0.92 * np.sin(th)
    L.append(np.stack([sx, sy, hx, hy, (0.95 + hand_glint(t, px, py)) * vis, np.full(N, 1.7 * sz)], 1))
    # dots (lives)
    ex = A * (np.cos(phi) + np.cos(th))
    ey = A * (np.sin(phi) + np.sin(th))
    dx = sx + ex * K * SCALE * z
    dy = sy + ey * K * SCALE * z
    off = np.hypot(dx - sx, dy - sy) / rb
    D.append(np.stack([dx, dy, (1.5 + dot_glint(t)) * vis * (0.3 + 0.7 * hl), 6.5 * sz * (0.65 + 0.35 * hl)], 1))
    tr = 0.22 * vis * ss((off - 0.7) / 0.5)
    L.append(np.stack([sx, sy, dx, dy, tr, np.full(N, 0.7 * sz)], 1))
    # links: grow from both rings toward the middle; split at the middle
    i, j = EDGES[:, 0], EDGES[:, 1]
    lk = np.minimum(u[i], u[j]) * np.minimum(vis[i], vis[j])
    vx, vy = sx[j] - sx[i], sy[j] - sy[i]
    dl = np.hypot(vx, vy) + 1e-6
    ux, uy = vx / dl, vy / dl
    half = (dl - 2 * rb * 1.15) / 2
    ax, ay = sx[i] + ux * rb * 1.15, sy[i] + uy * rb * 1.15
    bx, by = sx[j] - ux * rb * 1.15, sy[j] - uy * rb * 1.15
    g = half * lk
    hwl = np.full(len(i), 0.9 * sz)
    L.append(np.stack([ax, ay, ax + ux * g, ay + uy * g, 0.42 * lk, hwl], 1))
    L.append(np.stack([bx, by, bx - ux * g, by - uy * g, 0.42 * lk, hwl], 1))
    # waves
    for ang, tc, v, f, amp in WAVES:
        p = v * S * (t - tc)
        if abs(p) > 4.2 * S:
            continue
        fade = float(ss((4.2 * S - abs(p)) / (0.8 * S)))
        nx, ny = np.cos(ang), np.sin(ang)
        s = np.linspace(-4.0, 4.0, 33) * S
        wx = p * nx - s * ny
        wy = p * ny + s * nx
        qx, qy = to_screen(wx, wy, z)
        prof = 0.16 * fade * np.exp(-(s / (3.2 * S)) ** 4)
        L.append(np.stack([qx[:-1], qy[:-1], qx[1:], qy[1:], prof[:-1], np.full(32, 3.0 * sz)], 1))
    # seam between the locked and free halves
    sa = float(ramp(t, 36.9, 37.6)) * (1 - float(ramp(t, 49.1, 49.8)))
    if sa > 0:
        x0 = SEAM_X
        y0, y1 = -3.4 * S, -3.4 * S + 6.8 * S * float(ramp(t, 36.9, 37.6))
        qx0, qy0 = to_screen(x0, y0, z)
        qx1, qy1 = to_screen(x0, y1, z)
        L.append(np.array([[qx0, qy0, qx1, qy1, 0.5 * sa, 1.0 * sz]]))
    return np.concatenate(D, 0), np.concatenate(L, 0)


SEAM_X = S * 0.25
T_UNI = word_time("uniformity")
T_COMP = word_time("competence")


def pulse(t, tc, w):
    return float(np.exp(-((t - tc) / w) ** 2))


def hand_glint(t, px, py):
    g = 0.9 * pulse(t, T_UNI + 0.25, 0.35) * (~RIGHT)
    # inspection scan: a band moving down the field
    if 50.9 < t < 53.2:
        yl = -3.6 * S + 7.2 * S * float(ss((t - 50.9) / 2.3))
        g = g + 1.1 * np.exp(-((py - yl) / (0.45 * S)) ** 2)
    return g


def dot_glint(t):
    return 1.2 * pulse(t, T_COMP + 0.25, 0.35) * RIGHT


_cache = {}


def _get(t):
    if t not in _cache:
        if len(_cache) > 8:
            _cache.clear()
        _cache[t] = frame(t)
    return _cache[t]


def dots(t):
    lift = 1.0 - float(ramp(t, 1.2, 4.0)) + float(ramp(t, 62.2, DUR))
    return _get(t)[0].astype("f4"), 1.0 + 0.6 * lift


def lines(t):
    return _get(t)[1].astype("f4")


BEATS = [(2.8, 0.9), (14.7, 0.8), (16.2, 0.8), (21.2, 1.0), (27.7, 0.5), (30.2, 0.9),
         (37.2, 0.7), (38.3, 0.8), (46.85, 0.7), (49.9, 0.8), (57.4, 1.0)]
CONTACT_T = [0.0, 3.5, 9.5, 15.0, 16.6, 19.5, 22.5, 25.5, 28.0, 31.5, 35.0, 39.0, 43.0,
             46.0, 51.8, 55.5, 58.5, 62.0, 64.6]
