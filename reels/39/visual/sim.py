"""sim.py: reel 39, Can a Machine Develop a Survival Instinct? See brief.md.

Vocabulary (same look everywhere):
  dot + trace   the essential variable x; polar plot, angle = time (sweep), radius = value
  band          two circles at x = +1 (outer) and x = -1 (inner): the safe range
  regulator     hexagon of 6 nodes + 9 threads (brightness = coupling weight) + spoke to dot
  kick          grain flying in from outside, knocks the dot inward
  empty centre  faint circle at the hexagon's centre; never fills

x(t) is precomputed at import on a fine grid: a damped oscillator whose (omega, zeta) come
from the current coupling epoch; a band crossing starts a new epoch (reshuffle). Scene 2 is
a scripted drain/recharge. dots(t) -> (array[N,4] x, y, intensity, radius px, gain).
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


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_PROTECT = word_time("protect")
T_DEATH = word_time("death")
T_PICTURE = word_time("picture")
T_BATTERY = word_time("battery")
T_INSIDE1 = word_time("inside")
T_LIMIT = word_time("limit")
T_IN1952 = word_time("in", after=19.0)
T_DESIGN = word_time("design")
T_ASHBY = word_time("ashby")
T_RANGE = word_time("range")
T_RANDOM = word_time("random")
T_SAFE2 = word_time("safe", after=36.0)
T_THAT = word_time("that", after=38.0)
T_INSIDE2 = word_time("inside", after=40.0)
T_PERHAPS = word_time("perhaps")
T_STRUGGLE = word_time("struggle")
T_EVIDENCE = word_time("evidence")
T_WHAT = word_time("what", after=56.0)
T_SEPARATE = word_time("separate")
T_MACHINE3 = word_time("machine", after=59.5)
T_END = WORDS[-1]["e"]

CONTACT_T = [0.0, 1.2, 2.5, 5.0, 7.5, 8.8, 12.0, 15.5, 17.6, 20.5, 23.0, 25.5, 28.5,
             30.9, 31.4, 33.0, 34.7, 37.0, 40.0, 44.5, 48.0, 51.5, 53.0, 55.0, 58.5,
             61.0, 64.2]

# ---------------------------------------------------------------- geometry (full size)
R0 = 300.0        # band centre radius
B = 52.0          # band half-width (x = +-1)
RH = 120.0        # hexagon radius
RC = 28.0         # empty centre radius
SWEEP = 6.3       # seconds per turn


def ease(u):
    u = np.clip(u, 0.0, 1.0)
    return u * u * (3 - 2 * u)


def ramp(t, a, b):
    return float(ease((t - a) / (b - a)))


# ---------------------------------------------------------------- simulation
DT = 1.0 / 240.0
T0 = -8.0
NT = int((DUR + 1.0 - T0) / DT) + 1
TG = T0 + DT * np.arange(NT)

# kicks: (time, impulse on velocity; negative pushes inward)
KICKS = [(-5.6, -2.6), (-2.4, 2.2), (T_PROTECT, -5.2),
         (34.25, -6.3),                                            # breaks epoch 2
         (39.7, -4.3), (41.6, 3.6), (45.6, -4.4), (47.9, -4.0),   # absorbed
         (T_STRUGGLE - 0.05, -8.5), (52.6, -4.0),                 # the struggle
         (59.75, -8.5)]                                            # the duet's shared kick

# epochs: (omega, zeta). Epoch 0 before the regulator exists; each band crossing after
# REG_ON switches to the next epoch once the pulse reaches the regulator (PULSE_S later).
EP0 = (2 * math.pi / 1.55, 0.22)
EPOCHS = [None, None,                        # 0: pre-regulator, 1: scene 3 start (solved)
          (2 * math.pi / 0.95, 0.03),        # 2: different rhythm, barely damped
          (2 * math.pi / 1.8, 0.33),         # 3: holds
          (2 * math.pi / 0.72, -0.03),       # 4: struggle, unstable
          (2 * math.pi / 1.15, 0.0),       # 5: struggle, still bad
          (2 * math.pi / 1.7, 0.55),         # 6: holds
          (2 * math.pi / 1.6, 0.45)]         # 7: duet, holds
OM1 = 2 * math.pi / 1.4
PULSE_S = 0.35
REFRACT = 1.3
REG_ON = T_ASHBY + 0.3
DRAIN = (5.2, [T_BATTERY, T_LIMIT - 0.15], T_IN1952 - 0.2)


def simulate(z1):
    x = np.zeros(NT)
    xi, vi = 0.35, 0.0
    om, ze = EP0
    kick_idx = {int(round((tk - T0) / DT)): dv for tk, dv in KICKS}
    t_a, rech, drain_end = DRAIN
    x0d = None
    cross = []          # (t_cross, sign, epoch it switches to)
    pending = None
    ep = 0
    for i in range(NT):
        t = TG[i]
        if i in kick_idx:
            vi += kick_idx[i]
        if t_a <= t < drain_end:
            if x0d is None:
                x0d = xi
            k = sum(1 for r in rech if t >= r)
            ts = ([t_a] + rech)[k]
            nxt = rech[k] if k < len(rech) else ts + (rech[1] - rech[0])
            x_floor, x_top = -0.86, 0.70
            if k == 0:
                xd = x0d - (x0d - x_floor) * (t - ts) / (nxt - ts)
            else:
                u = (t - ts) / 0.45
                rate = (x_top - x_floor) / (nxt - ts - 0.45)
                xd = x_floor + (x_top - x_floor) * float(ease(u)) if u < 1 else \
                    x_top - rate * (t - ts - 0.45)
            xd += 0.03 * math.sin(2 * math.pi * t / 0.9)
            vi = (xd - xi) / DT
            xi = xd
            continue_osc = False
        else:
            continue_osc = True
        if continue_osc:
            if ep == 0 and t >= drain_end:
                ep = 1
                om, ze = OM1, z1
            if (t >= REG_ON and abs(xi) > 1.0 and pending is None
                    and (not cross or t - cross[-1][0] > REFRACT) and ep + 1 < len(EPOCHS)):
                cross.append((t, 1 if xi > 0 else -1, ep + 1))
                pending = (t + PULSE_S, ep + 1)
            if pending and t >= pending[0]:
                ep = pending[1]
                vi *= EPOCHS[ep][0] / om      # keep amplitude across the change of rhythm
                om, ze = EPOCHS[ep]
                pending = None
            a = -om * om * xi - 2 * ze * om * vi
            vi += a * DT
            xi += vi * DT
        x[i] = xi
    return x, cross


def _solve_z1():
    """Pick epoch 1's (negative) damping so its first crossing lands on 'range'."""
    lo, hi = -0.06, 0.0
    for _ in range(22):
        mid = 0.5 * (lo + hi)
        _, cr = simulate(mid)
        tc = cr[0][0] if cr else 1e9
        if tc > T_RANGE + 0.05:
            hi = mid
        else:
            lo = mid
    return 0.5 * (lo + hi)


Z1 = _solve_z1()
X, CROSS = simulate(Z1)

# sweep: steady, slowing to 40 % over the last 2 s
_speed = 1 - 0.6 * ease((TG - T_END) / (DUR - T_END))
G = np.cumsum(_speed) * DT
G += TG[0] - G[0]


def xs(t):
    return np.interp(t, TG, X)


def sweep_angle(t):
    return -math.pi / 2 + 2 * math.pi * np.interp(t, TG, G) / SWEEP


def epoch_at(t):
    """Epoch index active at t for the threads (switches when the pulse lands)."""
    e = 1 if t >= DRAIN[2] else 0
    for tc, _, ne in CROSS:
        if t >= tc + PULSE_S:
            e = ne
    return e


# ---------------------------------------------------------------- drawing helpers
def to_screen(p, c, s):
    """Layout (full-size, around regulator centre c with scale s) -> screen px, with SCALE."""
    px = c[0] + s * p[..., 0]
    py = c[1] + s * p[..., 1]
    return np.stack([CX + SCALE * (px - CX), CY + SCALE * (py - CY)], -1)


def circle(R, inten, rad, a0=0.0, a1=2 * math.pi, step=1.6, dash=None, sc=1.0):
    n = max(int(abs(a1 - a0) * R * SCALE * sc / step), 8)
    a = np.linspace(a0, a1, n, endpoint=False)
    xy = np.stack([R * np.cos(a), R * np.sin(a)], -1)
    ii = np.full(n, float(inten))
    if dash:
        ph = (a * R * SCALE * sc / dash) % 2.0
        ii *= np.clip(1.4 - np.abs(ph - 0.5) * 2.2, 0, 1)
    return xy, ii, rad


def seg(p0, p1, inten, rad, step=1.6, sc=1.0):
    p0, p1 = np.asarray(p0, float), np.asarray(p1, float)
    L = float(np.hypot(*(p1 - p0))) * SCALE * sc
    n = max(int(L / step), 2)
    u = np.linspace(0, 1, n)[:, None]
    return p0[None] * (1 - u) + p1[None] * u, np.full(n, float(inten)), rad


def radius(x):
    return R0 + B * 1.9 * np.tanh(np.asarray(x) / 1.9)


def polar(x, ang):
    r = radius(x)
    return np.stack([r * np.cos(ang), r * np.sin(ang)], -1)


# regulator topology: hexagon perimeter + 3 long diagonals
EDGES = [(i, (i + 1) % 6) for i in range(6)] + [(0, 3), (1, 4), (2, 5)]
DIST = [0, 1, 2, 1, 2, 1]                 # graph distance from node 0
_rng = np.random.default_rng(39)
WEIGHTS = _rng.uniform(0.0, 1.0, (len(EPOCHS) + 1, len(EDGES))) ** 1.5
WEIGHTS[:, :] = 0.08 + 0.92 * WEIGHTS
HOP = 0.2                                  # pulse travel time per thread


def thread_weight(t, k):
    """Weight of thread k at t: switches when the reshuffle pulse passes along it."""
    a, b = EDGES[k]
    lag = HOP * min(DIST[a], DIST[b])
    w = WEIGHTS[1, k]
    for tc, _, ne in CROSS:
        t_sw = tc + PULSE_S + lag
        u = ease((t - t_sw) / (HOP + 0.25))
        w = w * (1 - u) + WEIGHTS[ne, k] * u
    return float(w)


def node_pos(t, th):
    ang = th + np.arange(6) * math.pi / 3
    lagx = np.array([xs(t - 0.07 * i) for i in range(6)])
    r = RH * (1 + 0.16 * np.tanh(lagx) * np.where(np.arange(6) % 2, -1, 1))
    return np.stack([r * np.cos(ang), r * np.sin(ang)], -1)


# ---------------------------------------------------------------- the machine
def machine(t, c=(CX, CY), s=1.0, alpha=1.0, reveal=1.0):
    """All elements of one regulator in layout coords -> list of dot arrays."""
    out = []
    th = float(sweep_angle(t))
    x_now = float(xs(t))
    # band: dashed circles; brighten locally near the dot as it approaches
    outer_i = 0.26 * (1 - 0.65 * ramp(t, T_PICTURE, T_PICTURE + 1.5)
                      * (1 - ramp(t, T_IN1952, T_IN1952 + 1.5)))
    inner_i = 0.26 + 0.22 * ramp(t, T_LIMIT - 0.6, T_LIMIT + 0.3) \
        * (1 - ramp(t, T_IN1952 + 0.5, T_IN1952 + 2.5))
    a_end = 2 * math.pi * reveal
    for R, base, side in ((R0 + B, outer_i, 1), (R0 - B, inner_i, -1)):
        xy, ii, rr = circle(R, base, 0.8, th, th + a_end, dash=7.0, sc=s)
        ang = np.arctan2(xy[:, 1], xy[:, 0])
        near = np.exp(-(((ang - th + math.pi) % (2 * math.pi) - math.pi) / 0.22) ** 2)
        prox = max(0.0, side * x_now - 0.45) / 0.55
        ii = ii + 0.9 * near * prox ** 2 * base / 0.26
        out.append((xy, ii, rr))
    # flares where the band was crossed
    for tc, sg, _ in CROSS:
        u = (t - tc) / 1.2
        if 0 <= u <= 1:
            R = R0 + sg * B
            ac = float(sweep_angle(tc))
            xy, ii, rr = circle(R, 1.0, 1.1, ac - 0.25, ac + 0.25, sc=s)
            prof = np.cos(np.linspace(-1, 1, len(xy)) * math.pi / 2) ** 2
            out.append((xy, 1.3 * (1 - u) ** 2 * prof, 1.2))
    # trace
    tau = np.arange(0.0, SWEEP * 0.97 * reveal, DT * 0.75)
    tt = t - tau
    fade = (1 - tau / (SWEEP * 0.97)) ** 1.3
    dim = 1 - 0.55 * ramp(t, T_INSIDE1, T_INSIDE1 + 0.8) * (1 - ramp(t, T_LIMIT + 1.0, T_IN1952 + 1.5))
    out.append((polar(xs(tt), sweep_angle(tt)), 0.42 * fade * dim, 0.95))
    # dot
    dp = polar(np.array([x_now]), np.array([th]))
    out.append((dp, np.array([2.6]), 4.2))
    # ---- regulator
    g_nodes = ramp(t, T_DESIGN - 0.3, T_DESIGN + 1.2)
    if g_nodes > 0:
        npos = node_pos(t, th)
        for i in range(6):
            gi = ramp(t, T_DESIGN - 0.3 + 0.2 * i, T_DESIGN + 0.3 + 0.2 * i)
            fl = 0.0
            for tc, _, _ in CROSS:
                ta = tc + PULSE_S + HOP * DIST[i]
                if 0 <= t - ta < 0.6:
                    fl = max(fl, 1 - (t - ta) / 0.6)
            out.append((npos[i][None], np.array([gi * (0.9 + 1.6 * fl)]), 2.6 + 2.0 * fl))
        for k, (a, b) in enumerate(EDGES):
            gk = ramp(t, T_DESIGN + 1.0 + 0.32 * k, T_DESIGN + 1.6 + 0.32 * k)
            if gk <= 0:
                continue
            w = thread_weight(t, k)
            pb = npos[a] + (npos[b] - npos[a]) * gk
            out.append(seg(npos[a], pb, 0.05 + 0.40 * w, 0.75 + 0.5 * w, sc=s))
            # pulses along threads, from the node nearer node 0
            for tc, _, _ in CROSS:
                lag = HOP * min(DIST[a], DIST[b])
                u = (t - (tc + PULSE_S + lag)) / HOP
                if 0 <= u <= 1:
                    src, dst = (a, b) if DIST[a] <= DIST[b] else (b, a)
                    if DIST[a] == DIST[b]:
                        continue
                    q = npos[src] + (npos[dst] - npos[src]) * u
                    out.append((q[None], np.array([2.0]), 2.4))
        # spoke: node 0 -> dot
        gs = ramp(t, T_ASHBY - 0.5, T_ASHBY + 0.25)
        if gs > 0:
            p0 = npos[0]
            p1 = p0 + (dp[0] - p0) * gs
            out.append(seg(p0, p1, 0.16, 0.8, sc=s))
            for tc, _, _ in CROSS:
                u = (t - tc) / PULSE_S
                if 0 <= u <= 1:
                    q = dp[0] + (p0 - dp[0]) * float(ease(u))
                    out.append((q[None], np.array([2.4]), 2.8))
    # empty centre
    gc = ramp(t, T_INSIDE2 - 0.15, T_INSIDE2 + 1.0)
    if gc > 0:
        out.append(circle(RC, 0.30, 0.8, -math.pi / 2, -math.pi / 2 + 2 * math.pi * gc, sc=s))
    # kicks (each machine sees the same kicks)
    for tk, dv in KICKS:
        u = (t - (tk - 1.0)) / 1.0
        if 0 <= u <= 1.0:
            target = polar(np.array([xs(tk)]), np.array([sweep_angle(tk)]))[0]
            d = target / np.linalg.norm(target)
            sgn = 1 if dv < 0 else -1          # inward push comes from outside
            dist = 430 * (1 - u) ** 2 if sgn > 0 else 0
            if sgn < 0:                          # outward push: grain comes up from the hub
                dist = -(target_r := np.linalg.norm(target) - RH - 20) * (1 - u) ** 2
            head = target + d * dist
            tail = head + d * sgn * (70 * (1 - u) + 10)
            xy, _, _ = seg(tail, head, 0.0, 0.9, sc=s)
            out.append((xy, np.linspace(0.0, 0.6, len(xy)), 1.0))
            out.append((head[None], np.array([1.7]), 2.6))
        u2 = (t - tk) / 0.5
        if 0 <= u2 <= 1:
            out.append((dp, np.array([1.3 * (1 - u2)]), 6.0 + 7 * u2))
    res = []
    for xy, ii, rr in out:
        xy = np.asarray(xy, float).reshape(-1, 2)
        n = len(xy)
        arr = np.empty((n, 4))
        arr[:, :2] = to_screen(xy, c, s)
        arr[:, 2] = np.broadcast_to(np.asarray(ii, float), (n,)) * alpha
        arr[:, 3] = np.broadcast_to(np.asarray(rr, float), (n,)) * (0.6 + 0.4 * s)
        res.append(arr)
    return res


def dots(t):
    p = ramp(t, T_WHAT - 0.2, T_SEPARATE + 0.9)
    settle = 1 - 0.25 * ramp(t, T_END, DUR)
    parts = machine(t, (CX, CY - 262 * p), 1 - 0.36 * p, settle)
    tw = ramp(t, T_SEPARATE, T_SEPARATE + 1.4)
    if tw > 0:
        parts += machine(t, (CX, CY + 262), 0.64, tw * settle, reveal=tw)
    return np.concatenate(parts, 0), 1.0
