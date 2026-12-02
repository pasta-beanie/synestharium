"""sim.py: reel 35, "Does Understanding Destroy the Mystery?". See brief.md.

Vocabulary (same look everywhere):
  seeds       soft dots in golden-angle phyllotaxis: the flower itself
  threads     fine lines through the seeds along the 13 and 21 spiral arms: the explanation
  ring        thin circle with a gap: the open question
  travellers  bright points with trails, drawn in to orbit the flower: insects

World units: flower radius 1, centred at the origin. Camera = (centre, zoom).
Pure function of t. dots(t) -> (array[N,4] x, y, intensity, radius px, gain).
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
SCALE = 0.8
R_PX = 330.0 * SCALE          # flower radius 1 in screen px at zoom 1


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_WORKS = word_time("works")
T_MAGIC = word_time("magic")
T_DID = word_time("did")
T_UNWEAVE = word_time("unweave")
T_APART = word_time("apart")
T_SAW = word_time("saw")
T_MORE = word_time("more")
T_CELLS = word_time("cells")
T_COLOURS = word_time("colours")
T_ATTRACT = word_time("attract")
T_SEE = word_time("see")
T_ONLY = word_time("only")
T_NOT = word_time("not", after=40.0)
T_CLOSES = word_time("closes")
T_UNCOVERS = word_time("uncovers")
T_EXPL = word_time("explanation")
T_LOOK2 = word_time("look", after=55.0)
T_END = WORDS[-1]["e"]


# ---------------------------------------------------------------- helpers
def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ease2(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * x * (x * (6 * x - 15) + 10)


def ramp(t, a, b, f=ease):
    return f((t - a) / (b - a))


def ease_out(x):
    x = np.clip(x, 0.0, 1.0)
    return 1 - (1 - x) ** 3


GA = math.pi * (3 - math.sqrt(5))
N0 = 700


class Cam:
    def __init__(self, cx, cy, z):
        self.cx, self.cy, self.z = cx, cy, z

    def to_screen(self, x, y):
        s = R_PX * self.z
        return CX + (x - self.cx) * s, CY + (y - self.cy) * s


def visible(sx, sy, m=20):
    return (sx > -m) & (sx < W + m) & (sy > -m) & (sy < H + m)


def catmull(P, sub=8):
    """Refine a polyline (M,2) with Catmull-Rom; returns (K,2)."""
    if len(P) < 2:
        return P
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    u = np.linspace(0, 1, sub, endpoint=False)[:, None, None]
    p0, p1, p2, p3 = Q[:-3], Q[1:-2], Q[2:-1], Q[3:]
    out = 0.5 * ((2 * p1) + (-p0 + p2) * u + (2 * p0 - 5 * p1 + 4 * p2 - p3) * u ** 2
                 + (-p0 + 3 * p1 - 3 * p2 + p3) * u ** 3)
    out = out.transpose(1, 0, 2).reshape(-1, 2)
    return np.vstack([out, P[-1:]])


def line_dots(P, inten, spacing=0.55, rad=0.6):
    """Dense dots along polyline P (K,2 screen px). inten scalar or (K,)."""
    if len(P) < 2:
        return np.zeros((0, 4))
    inten = np.broadcast_to(np.asarray(inten, float), (len(P),))
    d = np.linalg.norm(np.diff(P, axis=0), axis=1)
    n = np.maximum(1, np.ceil(d / spacing).astype(int))
    a, b = P[:-1], P[1:]
    m = 30
    onscr = ~((np.maximum(a[:, 0], b[:, 0]) < -m) | (np.minimum(a[:, 0], b[:, 0]) > W + m)
              | (np.maximum(a[:, 1], b[:, 1]) < -m) | (np.minimum(a[:, 1], b[:, 1]) > H + m))
    n = np.where(onscr, n, 0)
    if n.sum() == 0:
        return np.zeros((0, 4))
    seg = np.repeat(np.arange(len(d)), n)
    off = np.arange(n.sum()) - np.repeat(np.cumsum(n) - n, n)
    f = (off / n[seg])[:, None]
    pts = P[seg] * (1 - f) + P[seg + 1] * f
    it = inten[seg] * (1 - f[:, 0]) + inten[seg + 1] * f[:, 0]
    # dot intensity scaled so line brightness is independent of spacing
    it = it * (spacing / 0.55) * 0.07
    keep = visible(pts[:, 0], pts[:, 1]) & (it > 1e-3)
    out = np.empty((keep.sum(), 4))
    out[:, 0:2] = pts[keep]
    out[:, 2] = it[keep]
    out[:, 3] = rad
    return out


# ---------------------------------------------------------------- flower state
def n_born(t):
    return 90 + (N0 - 90) * ease_out(t / 2.9)


def rot(t):
    return 2 * math.pi * t / 90.0


IDX = np.arange(N0)
ANG0 = -IDX * GA
RAD0 = np.sqrt((N0 - IDX - 0.5) / N0)           # final radius of seed i


def flower_polar(t):
    """Seed polar coords (r, theta) and alpha in flower space (before camera)."""
    nb = n_born(t)
    age = nb - IDX
    r = np.sqrt(np.clip(age - 0.5, 0, None) / N0)
    a = np.clip(age / 6.0, 0, 1)
    th = ANG0 + rot(t)
    return r, th, a


SHIM_PH = np.random.default_rng(3).uniform(0, 2 * math.pi, (N0, 3))


def shimmer(t):
    return 1.0 - 0.85 * ramp(t, T_MAGIC - 0.3, T_MAGIC + 0.9) + 0.85 * ramp(t, T_LOOK2 - 0.5, T_LOOK2 + 2.5)


ARM_M = IDX % 21
ARM_J = np.zeros(N0)
ARM_LEN = np.zeros(N0)
for _arm in [IDX[IDX % 21 == m][::-1] for m in range(21)]:
    ARM_J[_arm] = np.arange(len(_arm))
    ARM_LEN[_arm] = len(_arm) - 1
ARM_MID = np.zeros(21)
for _m in range(21):
    _arm = IDX[IDX % 21 == _m][::-1]
    _mid = _arm[len(_arm) * 2 // 3]
    ARM_MID[_m] = ANG0[_mid]


def unravel_u(t):
    """0 = woven flower, 1 = fan of strands. Outer seeds go first, come back last."""
    d_out = (1 - RAD0) * 1.4
    d_in = RAD0 * 0.9
    out = ramp(t, T_UNWEAVE - 0.3 + d_out, T_UNWEAVE + 1.6 + d_out, ease2)
    back = ramp(t, T_SAW - 0.2 + d_in, T_SAW + 1.2 + d_in, ease2)
    return out * (1 - back)


def dull(t):
    return ramp(t, T_APART - 0.2, T_APART + 1.6) * (1 - ramp(t, T_SAW, T_SAW + 1.4))


def wrap(a):
    return (a + math.pi) % (2 * math.pi) - math.pi


def flower(t):
    """Seed positions (x, y world), intensity, world radius."""
    r, th, a = flower_polar(t)
    u = unravel_u(t)
    if u.max() > 0:
        f = ARM_J / np.maximum(ARM_LEN, 1)
        spread = 1.0 + 0.16 * dull(t)
        rr = (0.22 + 1.32 * f) * spread
        sway = 0.12 * np.sin(0.45 * t + ARM_M * 0.9) * f
        tt = ARM_MID[ARM_M] + rot(t) + 0.55 * f + sway
        r = r + (rr - r) * u
        th = th + wrap(tt - th) * u
    sh = shimmer(t)
    jx = 0.006 * sh * np.sin(t * 1.3 + SHIM_PH[:, 0])
    jy = 0.006 * sh * np.sin(t * 1.1 + SHIM_PH[:, 1])
    x = r * np.cos(th) + jx
    y = r * np.sin(th) + jy
    inten = a * (0.50 + 0.30 * np.minimum(r, 1)) * (1 + 0.35 * sh * np.sin(t * 2.1 + SHIM_PH[:, 2]))
    inten = inten * (1 - 0.6 * dull(t))
    size = 0.010 + 0.007 * np.minimum(r, 1)
    return x, y, inten, size


def arms(n):
    return [IDX[IDX % n == m][::-1] for m in range(n)]   # each arm ordered centre -> rim


ARMS = {13: arms(13), 21: arms(21)}


def threads(cam, x, y, alpha, t, fam, prog, inten=0.9):
    """Draw arms of family fam through current seed positions; drawn centre->rim up to prog."""
    out = []
    r = np.hypot(x, y)
    for arm in ARMS[fam]:
        P = np.stack(cam.to_screen(x[arm], y[arm]), axis=1)
        al = alpha[arm] * ramp(r[arm], 0.10, 0.30)
        live = al > 0.01
        if live.sum() < 3:
            continue
        P, al = P[live], al[live]
        Pc = catmull(P)
        Ac = np.interp(np.linspace(0, len(P) - 1, len(Pc)), np.arange(len(P)), al)
        s = np.linspace(0, 1, len(Pc))
        Ac = Ac * np.clip((prog - s) * 12, 0, 1)
        out.append(line_dots(Pc, Ac * inten))
    return out


def ring(cam, t, cxw, cyw, R, prog, gap, inten=0.55, gap_at=-0.75):
    """Circle of radius R (world) with gap (fraction of turn); drawn on with prog."""
    circ = 2 * math.pi * R * R_PX * cam.z
    span = (1 - gap) * prog
    if span <= 1e-4:
        return np.zeros((0, 4))
    n = max(8, int(circ * span / 3))
    a = gap_at + math.pi * 2 * gap / 2 + np.linspace(0, 2 * math.pi * span, n)
    P = np.stack(cam.to_screen(cxw + R * np.cos(a), cyw + R * np.sin(a)), axis=1)
    return line_dots(P, inten, spacing=0.5, rad=0.55)


# ---------------------------------------------------------------- mini flowers
MINI_N = 160
MI = np.arange(MINI_N)
MINI_R = np.sqrt((MINI_N - MI - 0.5) / MINI_N)
MINI_A = -MI * GA
MINI_RW = 0.033            # inner flower radius as a fraction of the flower radius
MAXR = 10.0                # render quad limit (px)


def minis(cam, cxw, cyw, Rw, inten, t, wv):
    """Inner flowers at centres (cxw, cyw) [M], radius Rw (world), weight wv [M]."""
    if len(cxw) == 0:
        return np.zeros((0, 4))
    th = MINI_A[None, :] + rot(t) * 1.7
    x = cxw[:, None] + Rw * MINI_R[None, :] * np.cos(th)
    y = cyw[:, None] + Rw * MINI_R[None, :] * np.sin(th)
    sx, sy = cam.to_screen(x, y)
    rpx = Rw * R_PX * cam.z
    norm = min(1.0, max((rpx / 150.0) ** 2, 0.006))    # keep total light close to a disc
    it = (inten * wv * norm)[:, None] * (0.55 + 0.35 * MINI_R[None, :]) * np.ones_like(sx)
    rad = np.minimum(MAXR, Rw * (0.014 + 0.016 * MINI_R[None, :]) * R_PX * cam.z) * np.ones_like(sx)
    k = visible(sx, sy) & (it > 1e-3)
    return np.stack([sx[k], sy[k], it[k], rad[k]], axis=1)


def seeds_with_minis(cam, x, y, inten, size, t, Rw=MINI_RW, extra=0.0, dive=True):
    """Draw seeds as discs that resolve into inner flowers as they grow on screen."""
    sx, sy = cam.to_screen(x, y)
    rpx = Rw * R_PX * cam.z
    wv = float(np.clip(max(ramp(rpx, 10.0, 22.0), extra), 0, 1))
    rad = np.minimum(size * R_PX * cam.z, MAXR)
    disc = inten * (1 - wv)
    k = visible(sx, sy, 40) & (inten > 1e-3)
    kd = k & (disc > 1e-3)
    out = [np.stack([sx[kd], sy[kd], disc[kd], rad[kd]], axis=1)]
    if wv > 0.01:
        mi = inten * 0.55
        if dive:
            dw = dive_w(t)
            mi = mi * (1 - 0.6 * dw)
            mi[DIVE] = inten[DIVE] * 0.55 * (1 + 0.6 * dw)
        out.append(minis(cam, x[k], y[k], Rw, mi[k], t, np.full(k.sum(), wv)))
    return out


def mini_threads(cam, cxw, cyw, Rw, t, inten):
    """Spiral threads of one inner flower (families 8 and 13)."""
    out = []
    if inten < 0.01:
        return out
    th = MINI_A + rot(t) * 1.7
    x = cxw + Rw * MINI_R * np.cos(th)
    y = cyw + Rw * MINI_R * np.sin(th)
    sx, sy = cam.to_screen(x, y)
    for fam in (8, 13):
        for m in range(fam):
            arm = MI[MI % fam == m][::-1]
            arm = arm[MINI_R[arm] > 0.2]
            if len(arm) < 3:
                continue
            P = catmull(np.stack([sx[arm], sy[arm]], axis=1))
            out.append(line_dots(P, inten))
    return out


# ---------------------------------------------------------------- travellers
NTR = 6
_rng = np.random.default_rng(11)
TR_ORB = _rng.uniform(1.30, 1.62, NTR)
TR_W = _rng.uniform(0.32, 0.5, NTR) * np.where(_rng.random(NTR) < 0.5, 1, -1)
TR_PH = np.linspace(0, 2 * math.pi, NTR, endpoint=False) + _rng.uniform(-0.4, 0.4, NTR)
TR_TILT = _rng.uniform(0, math.pi, NTR)
TR_DEL = np.linspace(0, 1.6, NTR)


def trav_pos(tt, k):
    e = ease_out((tt - T_ATTRACT - TR_DEL[k]) / 3.0)
    r = TR_ORB[k] + 2.8 * (1 - e)
    a = TR_PH[k] + TR_W[k] * (tt - T_ATTRACT)
    x0, y0 = r * np.cos(a), 0.78 * r * np.sin(a)
    c, s_ = math.cos(TR_TILT[k]), math.sin(TR_TILT[k])
    return x0 * c - y0 * s_, x0 * s_ + y0 * c, e


def travellers(cam, t, gain=1.0):
    if t < T_ATTRACT:
        return []
    out = []
    lag = np.linspace(0, 0.9, 50)
    for k in range(NTR):
        tt = t - lag
        x, y, e = trav_pos(tt, k)
        live = tt >= T_ATTRACT + TR_DEL[k] - 0.2
        sx, sy = cam.to_screen(x, y)
        P = np.stack([sx, sy], axis=1)[live]
        if len(P) < 2:
            continue
        fade = (1 - lag[live] / 0.9) ** 2
        out.append(line_dots(P, 1.3 * fade * gain, spacing=0.6, rad=0.7))
        hx, hy = sx[0], sy[0]
        out.append(np.array([[hx, hy, 1.1 * gain, 2.2]]))
    return out


# ---------------------------------------------------------------- camera
DIVE = 614                 # the seed the camera dives into (and the slot the flower fills later)
Z_DIVE = 250.0 / (MINI_RW * R_PX)


def seed_xy(t, i):
    x, y, _, _ = flower(t)
    return x[i], y[i]


def zoom_to(P, z_from, z_to, w):
    """Zoom from (0,0) at z_from toward point P at z_to; P reaches centre at w=1."""
    z = math.exp(math.log(z_from) + (math.log(z_to) - math.log(z_from)) * w)
    g = (1 - z_from / z) / (1 - z_from / z_to) if z_to != z_from else w
    return P[0] * g, P[1] * g, z


def dive_w(t):
    return ramp(t, T_CELLS - 0.9, T_CELLS + 0.7, ease2) * (1 - ramp(t, T_COLOURS - 0.2, T_COLOURS + 1.6, ease2))


# the larger flower: same rule, scaled so that its seed DIVE is exactly our flower
R1 = 1.0 / MINI_RW
Z_FAR = 330.0 / (1.18 * R1 * R_PX)
Z_SETTLE = 0.045


def rot1(t):
    return 0.6 * rot(t)


def big_centre(t):
    a = ANG0[DIVE] + rot1(t)
    return -R1 * RAD0[DIVE] * math.cos(a), -R1 * RAD0[DIVE] * math.sin(a)


def big_flower(t):
    c = big_centre(t)
    th = ANG0 + rot1(t)
    x = c[0] + R1 * RAD0 * np.cos(th)
    y = c[1] + R1 * RAD0 * np.sin(th)
    inten = (0.50 + 0.30 * RAD0) * (1 + 0.35 * max(shimmer(t), 0.45) * np.sin(t * 2.1 + SHIM_PH[:, 2]))
    size = R1 * (0.010 + 0.007 * RAD0)
    return x, y, inten, size, c


def zlog(t):
    """log zoom over the reel (outside the dive)."""
    z = 0.0
    z += math.log(1.45) * ramp(t, T_ONLY - 0.6, T_ONLY + 1.6, ease2)
    z -= math.log(1.45) * ramp(t, T_NOT - 0.5, T_NOT + 2.5, ease2)
    z += math.log(Z_FAR) * ramp(t, T_UNCOVERS - 0.3, T_UNCOVERS + 3.0, ease2)
    z += (math.log(Z_SETTLE) - math.log(Z_FAR)) * ramp(t, T_LOOK2 - 0.8, T_END + 0.6, ease2)
    return z


def camera(t):
    w = dive_w(t)
    if w > 0:
        P = seed_xy(t, DIVE)
        cx, cy, z = zoom_to(P, 1.0, Z_DIVE, w)
        return Cam(cx, cy, z)
    z = math.exp(zlog(t))
    if z >= 1.0:
        return Cam(0.0, 0.0, z)
    c = big_centre(t)
    g = (1 - 1 / z) / (1 - 1 / Z_FAR)
    return Cam(c[0] * g, c[1] * g, z)


# ---------------------------------------------------------------- frame
def dots(t):
    cam = camera(t)
    parts = []
    near = ramp(cam.z, 0.10, 0.35)          # 1 when our flower is shown in full detail
    dens = min(1.0, (cam.z / 0.45) ** 2)
    x, y, inten, size = flower(t)
    r = np.hypot(x, y)
    inten = inten * (1 + 0.35 * ramp(t, T_COLOURS, T_COLOURS + 1.5) * ramp(r, 0.6, 1.0))
    # the dive seed glows slightly before the dive
    inten[DIVE] *= 1 + 1.0 * ramp(t, T_CELLS - 1.6, T_CELLS - 0.8) * (1 - ramp(t, T_COLOURS, T_COLOURS + 1))
    adds = ramp(t, T_ONLY - 0.4, T_ONLY + 1.2) * (1 - ramp(t, T_NOT, T_NOT + 2.0))
    if near > 0.01:
        parts += seeds_with_minis(cam, x, y, inten * near * dens, size, t, extra=0.8 * adds)
    if near < 0.99:
        # far away our flower is drawn the way the larger flower draws its seeds
        parts.append(minis(cam, np.array([0.0]), np.array([0.0]), 1.0,
                           np.array([0.75]), t, np.array([1 - near])))

    dens = min(1.0, (cam.z / 0.45) ** 2)        # far away, many seeds in few pixels
    alpha = np.clip((n_born(t) - IDX) / 6.0, 0, 1) * (1 - 0.9 * ramp(dive_w(t), 0.0, 0.35)) * near * dens
    p13 = ramp(t, T_WORKS, T_WORKS + 2.6, ease2)
    p21 = ramp(t, T_WORKS + 0.5, T_WORKS + 3.2, ease2)
    um = float(unravel_u(t).mean())
    f13 = (1 - ramp(um, 0.0, 0.25)) * (1 - ramp(t, T_UNWEAVE, T_UNWEAVE + 1)) \
        + ramp(t, T_SAW + 1.0, T_MORE + 1.0)
    let_go = 1 - ramp(t, T_EXPL, T_EXPL + 2.5)
    soft = 1 - 0.4 * ramp(t, T_NOT, T_NOT + 1.5)
    if alpha.max() > 0.01 and let_go > 0.01:
        if f13 > 0.01:
            parts += threads(cam, x, y, alpha, t, 13, p13 * 1.02, 0.9 * min(f13, 1) * soft * let_go)
        parts += threads(cam, x, y, alpha, t, 21, p21 * 1.02,
                         0.9 * (1 - 0.6 * dull(t)) * soft * let_go)

    dw = dive_w(t)
    if dw > 0.3:
        parts += mini_threads(cam, x[DIVE], y[DIVE], MINI_RW, t, 0.7 * ramp(dw, 0.6, 1.0))

    # question ring: open, closes at "closes"
    gap = 0.10 * (1 - ramp(t, T_CLOSES - 0.1, T_CLOSES + 0.8, ease2))
    parts.append(ring(cam, t, 0, 0, 1.18, ramp(t, T_DID, T_DID + 1.6, ease2), gap,
                      inten=0.55 + 0.35 * ramp(t, T_CLOSES, T_CLOSES + 0.8)))

    # the larger flower and its open ring
    if t > T_UNCOVERS - 0.5:
        bx, by, bi, bs, c = big_flower(t)
        fade = ramp(t, T_UNCOVERS - 0.3, T_UNCOVERS + 1.8)
        bi = bi * fade
        bi[DIVE] = 0.0
        parts += seeds_with_minis(cam, bx, by, bi, bs, t, Rw=1.0, dive=False)
        parts.append(ring(cam, t, c[0], c[1], 1.18 * R1,
                          ramp(t, T_UNCOVERS + 0.8, T_UNCOVERS + 3.2, ease2), 0.10))

    parts += travellers(cam, t, gain=ramp(cam.z, 0.05, 0.3))

    data = np.concatenate([p for p in parts if len(p)], axis=0)
    return data, 1.0
