"""sim.py: reel 36, "Intelligence Is Not the Same as Wisdom". See brief.md.

Vocabulary (same look everywhere):
  core   phyllotaxis disc at a mind's centre: the belief
  dot    single bright point with a trail: evidence that fits, passes the shell, feeds the core
  ring   tiny hollow circle of points: evidence that challenges, struck and thrown back
  shell  circle of fine arcs + zigzag crown; crown detail = intelligence; crown flips inward
         in the turn

World units: our mind at the origin, shell radius R. Grid minds at multiples of G.
Camera only zooms about the origin. Pure function of t and fixed seeds.
dots(t) -> (array[N,4] x, y, intensity, radius in full-res px, gain).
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
FX, FY = 540.0, 740.0
SCALE = 0.8
R = 300.0
RC0 = 54.0
G = 780.0
TAU = 2 * math.pi
GOLD = math.pi * (3 - math.sqrt(5))


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_WIN = word_time("win")
T_FLAW = word_time("flaw")
T_EVERY = word_time("every")
T_OBJ = word_time("objection")
T_BELIEF = word_time("belief")
T_IN2013 = word_time("in", after=12.0)
T_EVID = word_time("evidence")
T_FAVOR = word_time("favor")
T_BELIEVE = word_time("believe")
T_ACROSS = word_time("across")
T_TRACKED = word_time("tracked")
T_MUCH = word_time("much")
T_INTEL2 = word_time("intelligence", after=35.0)
T_WISDOM = word_time("wisdom")
T_LAWYER = word_time("lawyer")
T_NEVER = word_time("never")
T_PERHAPS = word_time("perhaps")
T_TURN = word_time("turn")
T_YOURSELF = word_time("yourself")
T_DEFEND = word_time("defend")
T_LOOK = word_time("look")
T_WRONG = word_time("wrong")
T_WHAT = word_time("what", after=58.0)
T_CHANGE = word_time("change", after=60.0)
T_END = WORDS[-1]["e"]


# ---------------------------------------------------------------- helpers
def sstep(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * x * (x * (6 * x - 15) + 10)


def ramp(t, a, b):
    return sstep((t - a) / (b - a))


def fstep(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * x * (x * (6 * x - 15) + 10)


def framp(t, a, b):
    return fstep((t - a) / (b - a))


# ---------------------------------------------------------------- camera
ZKEYS = [(-1.0, 1.0), (T_BELIEF, 1.0), (T_BELIEF + 2.6, 1.32), (23.2, 1.32), (T_ACROSS, 1.0),
         (T_ACROSS + 2.6, 0.46), (T_WISDOM, 0.46), (T_WISDOM + 2.4, 1.0), (T_PERHAPS, 1.0),
         (T_YOURSELF + 1.0, 1.18), (DUR + 1, 1.12)]


def zoom(t):
    for (a, za), (b, zb) in zip(ZKEYS, ZKEYS[1:]):
        if a <= t <= b:
            u = fstep((t - a) / (b - a))
            return math.exp(math.log(za) * (1 - u) + math.log(zb) * u)
    return ZKEYS[-1][1]


# ---------------------------------------------------------------- minds
# mind 0 is ours (most intricate); grid minds 1..8 around it, complexity rising toward centre
GRID = [(-1, -1), (0, -1), (1, -1), (1, 0), (1, 1), (0, 1), (-1, 1), (-1, 0)]
GRID_K = [0.0, 0.14, 0.28, 0.42, 0.56, 0.70, 0.84, 0.92]
MINDS = [((0.0, 0.0), 1.0)] + [((gx * G, gy * G), k) for (gx, gy), k in zip(GRID, GRID_K)]


# ---------------------------------------------------------------- evidence events
# kind 0 dot, 1 ring. mode 0 bounce, 1 shatter, 2 orbit, 3 pass (ring let in), 4 rest at gap
EV = []


def ev(mind, th, kind, theta, b=0.0, v=380.0, mode=0, lin=700.0, life=1.6, slot=0):
    EV.append(dict(m=mind, th=th, k=kind, a=theta, b=b, v=v, mode=mode, lin=lin, life=life,
                   slot=slot))


def _scene1():
    rng = np.random.default_rng(36)
    ev(0, -0.25, 1, 2.2, b=110, v=420)
    ev(0, T_WIN, 1, -0.6, b=-90, v=420)
    ev(0, 0.15, 0, 4.0, v=420)
    ev(0, 1.4, 0, 0.9, v=420)
    fixed = {T_FLAW: (1, 3.6, 60), T_EVERY: (1, 0.2, -70), T_OBJ: (1, 5.0, 40)}
    for th, (_, a, b) in fixed.items():
        ev(0, th, 1, a, b=b, v=420, mode=1)
    t = 1.0
    while t < 10.8:
        t += rng.uniform(0.32, 0.62) * (1.0 if t < T_BELIEF else 1.8)
        if any(abs(t - x) < 0.25 for x in [T_WIN, T_FLAW, T_EVERY, T_OBJ]):
            continue
        kind = int(rng.random() < 0.6)
        b = rng.uniform(-0.75, 0.75) * R if kind else 0.0
        ev(0, t, kind, rng.uniform(0, TAU), b=b, v=420)


_scene1()


def _scene2():
    ev(0, 13.6, 0, 3.4, v=260)
    ev(0, 15.9, 1, 0.5, b=-80, v=260, life=2.2)
    ev(0, 18.3, 1, 3.9, b=95, v=260, life=2.2)
    ev(0, T_EVID, 0, 2.4, v=(R - RC0) / (T_FAVOR - T_EVID))
    ev(0, T_BELIEVE, 1, -0.9, b=70, v=260, life=2.4)


_scene2()


def _scene3():
    rng = np.random.default_rng(363)
    for m in range(len(MINDS)):
        ev(m, T_MUCH, 1, rng.uniform(0, TAU), b=rng.uniform(-0.5, 0.5) * R, v=300, lin=280, life=1.1)
        t = 25.4 + rng.uniform(0, 1.0)
        while t < 39.0:
            if abs(t - T_MUCH) > 0.9:
                kind = int(rng.random() < 0.5)
                b = rng.uniform(-0.7, 0.7) * R if kind else 0.0
                ev(m, t, kind, rng.uniform(0, TAU), b=b, v=300, lin=280, life=1.0)
            t += rng.uniform(1.0, 1.9)


_scene3()

RO = 1.55 * R
N_SLOT = 10
OMEGA = 0.10


def _scene4_6():
    rng = np.random.default_rng(3646)
    for j in range(N_SLOT):
        phi = j * TAU / N_SLOT
        ev(0, 41.0 + j * 0.34, 1, phi + 0.25, b=-35, v=330, mode=2, life=99, slot=j)
    for th, a in [(42.2, 1.1), (43.6, 4.2), (45.6, 2.9), (47.2, 5.6)]:
        ev(0, th, 0, a, v=330)
    for th in [46.3, 47.0, 48.0, 48.9]:
        ev(0, th, 1, rng.uniform(0, TAU), b=rng.uniform(-0.6, 0.6) * R, v=330, life=1.4)
    ev(0, T_DEFEND - 0.35, 0, 0.6, v=300, lin=500)
    ev(0, T_LOOK, 1, 2.5, v=(R - RC0) / (T_WRONG - T_LOOK), mode=3, lin=520)
    ev(0, T_CHANGE, 1, -math.pi / 2, mode=4, lin=520, life=99)


_scene4_6()


def _finalize():
    global E
    keys = ["m", "th", "k", "a", "b", "v", "mode", "lin", "life", "slot"]
    E = {k: np.array([e[k] for e in EV], dtype=float) for k in keys}
    E["m"] = E["m"].astype(int)
    E["k"] = E["k"].astype(int)
    E["mode"] = E["mode"].astype(int)
    a = E["a"]
    E["ex"], E["ey"] = np.cos(a), np.sin(a)
    E["nx"], E["ny"] = -np.sin(a), np.cos(a)
    E["sh"] = np.sqrt(np.maximum(R * R - E["b"] ** 2, 0))
    hx = E["b"] * E["nx"] + E["sh"] * E["ex"]
    hy = E["b"] * E["ny"] + E["sh"] * E["ey"]
    E["hx"], E["hy"] = hx, hy
    vin_x, vin_y = -E["v"] * E["ex"], -E["v"] * E["ey"]
    nx, ny = hx / R, hy / R
    d = vin_x * nx + vin_y * ny
    E["ox"], E["oy"] = vin_x - 2 * d * nx, vin_y - 2 * d * ny
    E["hang"] = np.arctan2(hy, hx)


_finalize()


def core_radius(m, t):
    return RC0 * (1.0 if m == 0 else 0.7)


def ev_pos(idx, t):
    """positions (local to mind) of events idx at times t (arrays), plus alpha."""
    th, v = E["th"][idx], E["v"][idx]
    dt = t - th
    s_in = E["sh"][idx] - v * dt          # distance along approach line
    px = E["b"][idx] * E["nx"][idx] + s_in * E["ex"][idx]
    py = E["b"][idx] * E["ny"][idx] + s_in * E["ey"][idx]
    alpha = sstep((E["lin"][idx] - (s_in - E["sh"][idx])) / 220.0)
    mode = E["mode"][idx]
    kind = E["k"][idx]
    after = dt > 0
    bounce = after & (kind == 1) & ((mode == 0) | (mode == 1))
    qx = E["hx"][idx] + E["ox"][idx] * dt
    qy = E["hy"][idx] + E["oy"][idx] * dt
    px = np.where(bounce, qx, px)
    py = np.where(bounce, qy, py)
    alpha = np.where(bounce, 1.0 - sstep(dt / E["life"][idx]), alpha)
    # orbit: captured into a slot of the outer ring
    orb = after & (mode == 2)
    if np.any(orb):
        tau = 0.45
        d = 1 - np.exp(-np.maximum(dt, 0) / tau)
        qx = E["hx"][idx] + E["ox"][idx] * tau * d
        qy = E["hy"][idx] + E["oy"][idx] * tau * d
        phi = E["slot"][idx] * TAU / N_SLOT + OMEGA * t
        w = sstep((dt - 0.1) / 1.7)
        px = np.where(orb, qx * (1 - w) + RO * np.cos(phi) * w, px)
        py = np.where(orb, qy * (1 - w) + RO * np.sin(phi) * w, py)
        alpha = np.where(orb, 1.0, alpha)
    # rest at the gap
    rest = mode == 4
    if np.any(rest):
        Ta = 2.8
        sr = np.where(dt < 0, R * 1.13 + 420 * (1 - sstep((dt + Ta) / Ta)),
                      R * 1.13 + 5 * np.sin(1.6 * np.maximum(dt, 0)))
        px = np.where(rest, sr * E["ex"][idx], px)
        py = np.where(rest, sr * E["ey"][idx], py)
        alpha = np.where(rest, sstep((dt + Ta) / 0.9), alpha)
    # dots (and a ring let through): absorbed at the core
    rc = RC0
    dot_in = ((kind == 0) | (mode == 3)) & (s_in < rc + 4)
    alpha = np.where(dot_in, alpha * (1 - sstep((rc + 4 - s_in) / 30.0)), alpha)
    return px, py, alpha


# ---------------------------------------------------------------- drawing
class Acc:
    def __init__(self):
        self.parts = []

    def add(self, x, y, i, r):
        x = np.atleast_1d(np.asarray(x, float))
        n = len(x)
        y = np.atleast_1d(np.asarray(y, float))
        i = np.broadcast_to(np.asarray(i, float), (n,))
        r = np.broadcast_to(np.asarray(r, float), (n,))
        self.parts.append(np.stack([x, y, i, r], 1))

    def out(self):
        if not self.parts:
            return np.zeros((1, 4))
        d = np.concatenate(self.parts)
        m = (d[:, 0] > -30) & (d[:, 0] < W + 30) & (d[:, 1] > -30) & (d[:, 1] < H + 30) & (d[:, 2] > 1e-4)
        d = d[m]
        return d if len(d) else np.zeros((1, 4))


def polyline(xs, ys, spacing):
    """resample a polyline (world) at roughly `spacing` world units."""
    dx, dy = np.diff(xs), np.diff(ys)
    seg = np.hypot(dx, dy)
    cum = np.concatenate([[0], np.cumsum(seg)])
    n = max(int(cum[-1] / spacing), 2)
    s = np.linspace(0, cum[-1], n)
    return np.interp(s, cum, xs), np.interp(s, cum, ys), s / max(cum[-1], 1e-9)


def draw_shell(acc, m, t, ctx):
    (ox, oy), k = MINDS[m]
    z, sp = ctx["z"], ctx["sp"]
    alpha = ctx["alpha"][m]
    if alpha <= 0:
        return
    # hits for spark-brightening
    sel = (E["m"] == m) & (E["k"] == 1) & (t - E["th"] > -0.05) & (t - E["th"] < 1.4) & (E["mode"] < 3)
    hang, hdt = E["hang"][sel], t - E["th"][sel]
    rot = 0.03 * t * (1 if m % 2 == 0 else -1)

    def lit(ang):
        if len(hang) == 0:
            return 0.0
        d = np.angle(np.exp(1j * (ang[:, None] - hang[None, :])))
        return (np.exp(-d * d / 0.012) * np.exp(-np.maximum(hdt, 0)[None, :] / 0.35)).sum(1)

    # base circle as arcs with small gaps
    n_arc = 12
    ang = np.linspace(0, TAU, int(TAU * R / sp), endpoint=False)
    frac = ((ang - rot) % (TAU / n_arc)) / (TAU / n_arc)
    keep = (frac > 0.025) & (frac < 0.975)
    a = ang[keep]
    gap = ctx.get("gap", 0.0) if m == 0 else 0.0
    if gap > 0:
        dd = np.abs(np.angle(np.exp(1j * (a + math.pi / 2))))
        a = a[dd > gap]
    br = 0.20 + 1.4 * lit(a)
    acc_world(acc, ox + R * np.cos(a), oy + R * np.sin(a), alpha * br * sp * z * SCALE / 1.3, 1.0, ctx)
    # crown: zigzag layers, outward tips (flip -> inward)
    cp = ctx["crown"][m]
    if cp <= 0 or k <= 0:
        return
    n = 10 + int(k * 30)
    L = 1 + int(round(k * 3))
    amp0 = 0.20 * R * (0.25 + 0.75 * k) * cp
    for j in range(L):
        npts = 2 * n
        ph = rot + j * (TAU / n) / L
        u = np.arange(npts + 1)
        ang_v = ph + u * (TAU / npts)
        f = ctx["flip"](ang_v) if m == 0 else 0.0
        amp = amp0 * (1 - 0.2 * j)
        tip = R + amp * (1 - f) - 1.5 * amp * f
        rr = np.where(u % 2 == 1, tip, R)
        xs, ys = rr * np.cos(ang_v), rr * np.sin(ang_v)
        px, py, s = polyline(xs, ys, sp)
        pa = np.arctan2(py, px)
        vis = 1.0 if ctx["crown_sweep"][m] >= 1 else (s <= ctx["crown_sweep"][m]).astype(float)
        if gap > 0:
            vis = vis * (np.abs(np.angle(np.exp(1j * (pa + math.pi / 2)))) > gap)
        br = (0.10 - 0.015 * j) * (1 + ctx["glim"](pa)) + 0.7 * lit(pa)
        acc_world(acc, ox + px, oy + py, alpha * vis * br * sp * z * SCALE / 1.3, 0.8, ctx)


def draw_rays(acc, t, ctx):
    ex = ctx["exam"]
    if ex <= 0:
        return
    sp = ctx["sp"]
    n = 40
    a = np.arange(n) * TAU / n + 0.03 * t + 0.5 * TAU / n
    gap = ctx.get("gap", 0.0)
    if gap > 0:
        a = a[np.abs(np.angle(np.exp(1j * (a + math.pi / 2)))) > gap]
    r0, r1 = R - 0.2 * R * 1.5 * ctx["fl_all"], RC0 * 1.25
    if r0 <= r1:
        return
    u = np.linspace(0, 1, int((r0 - r1) / (sp * 2)))
    A, U = np.meshgrid(a, u)
    rr = r0 + (r1 - r0) * U
    sw = ctx["sweep"](A)
    inten = ex * (0.05 + 0.22 * sw) * (0.4 + 0.6 * U) * sp * 2 * ctx["z"] * SCALE / 1.3
    acc_world(acc, (rr * np.cos(A)).ravel(), (rr * np.sin(A)).ravel(), inten.ravel(), 0.7, ctx)


def acc_world(acc, x, y, i, r, ctx):
    z = ctx["z"]
    acc.add(FX + SCALE * z * x, FY + SCALE * z * y, i, r)


def draw_core(acc, m, t, ctx):
    (ox, oy), k = MINDS[m]
    alpha = ctx["alpha"][m]
    if alpha <= 0:
        return
    rc = core_radius(m, t)
    N = 900 if m == 0 else 260
    i = np.arange(1, N + 1)
    div = GOLD + ctx.get("div", 0.0) if m == 0 else GOLD
    rot = 0.05 * t
    r = rc * np.sqrt(i / N)
    th = i * div + rot
    # pulse from absorbed dots
    sel = (E["m"] == m) & (E["k"] == 0)
    ta = E["th"][sel] + (R - rc) / E["v"][sel]
    dt = t - ta
    pulse = np.exp(-np.maximum(dt[dt > 0], 0) / 0.5).sum() if np.any(dt > 0) else 0.0
    breathe = 1 + 0.03 * math.sin(t * 1.3 + m)
    r = r * breathe * (1 + 0.06 * pulse)
    inten = (0.5 + 0.55 * pulse) * (1.15 - 0.4 * (i / N))
    rad = 1.4
    if m == 0 and ctx["exam"] > 0:
        ex = ctx["exam"]
        inten = inten * ((1 - ex) + ex * (0.35 + 1.1 * ctx["sweep"](th) * (0.5 + 0.5 * i / N)))
        rad = 1.4 - 0.4 * ex
    acc_world(acc, ox + r * np.cos(th), oy + r * np.sin(th), alpha * inten, rad, ctx)


RING_N = 9


def draw_evidence(acc, m, t, ctx):
    (ox, oy), _ = MINDS[m]
    alpha_m = ctx["alpha"][m]
    if alpha_m <= 0:
        return
    z = ctx["z"]
    sel = np.where((E["m"] == m) & (t > E["th"] - E["lin"] / E["v"] - 0.1)
                   & (t < E["th"] + E["life"] + 0.6))[0]
    if len(sel) == 0:
        return
    rr = 11.0 / (SCALE * z)  # ring radius, world
    for lag, w in [(0.0, 1.0), (0.018, 0.55), (0.036, 0.35), (0.054, 0.22), (0.072, 0.13), (0.09, 0.07)]:
        px, py, al = ev_pos(sel, t - lag)
        al = al * w * alpha_m
        kind = E["k"][sel]
        mode = E["mode"][sel]
        dt = t - E["th"][sel]
        # dots
        d = kind == 0
        if np.any(d):
            acc_world(acc, ox + px[d], oy + py[d], al[d] * 2.2, 2.8 if lag == 0 else 1.8, ctx)
        rg = (kind == 1)
        if not np.any(rg) or lag > 0.0:
            continue
        ca = np.linspace(0, TAU, RING_N, endpoint=False)
        for e_i in np.where(rg)[0]:
            spread = 1.0
            ax, ay = px[e_i], py[e_i]
            if mode[e_i] == 1 and dt[e_i] > 0:
                spread = 1 + 9 * dt[e_i]
            if mode[e_i] == 2:
                al = al.copy()
                al[e_i] *= 1 - 0.55 * framp(t, T_PERHAPS, T_TURN + 1.0)
            if mode[e_i] == 4:
                al = al.copy()
                al[e_i] *= 1.7
            if mode[e_i] == 3 and dt[e_i] > 0:
                spread = max(0.2, 1 - 0.8 * dt[e_i] / (T_WRONG - T_LOOK))
            xs = ax + rr * spread * np.cos(ca + 0.4 * t)
            ys = ay + rr * spread * np.sin(ca + 0.4 * t)
            acc_world(acc, ox + xs, oy + ys, al[e_i] * 1.15, 1.4, ctx)
    # sparks at hits
    hs = sel[(E["k"][sel] == 1) & (E["mode"][sel] < 3) & (t >= E["th"][sel]) & (t - E["th"][sel] < 0.6)]
    for e_i in hs:
        dt = t - E["th"][e_i]
        hx, hy = E["hx"][e_i], E["hy"][e_i]
        acc_world(acc, ox + hx, oy + hy, alpha_m * 3.0 * math.exp(-dt / 0.1), 3.0, ctx)
        nx, ny = hx / R, hy / R
        s = np.linspace(0, 1, 7)
        L = 70 * (1 - math.exp(-dt / 0.12))
        acc_world(acc, ox + hx + nx * L * s, oy + hy + ny * L * s,
                  alpha_m * 0.9 * math.exp(-dt / 0.18) * (1 - s), 1.2, ctx)


def dots(t):
    z = zoom(t)
    ctx = {"z": z, "sp": 1.3 / (SCALE * z)}
    ag = framp(t, T_ACROSS, T_ACROSS + 1.6) * (1 - framp(t, T_WISDOM, T_WISDOM + 1.6))
    ctx["alpha"] = [1.0] + [ag] * 8
    cps = [framp(t, T_TRACKED + 0.32 * r, T_TRACKED + 0.32 * r + 1.1) for r in range(8)]
    ctx["crown"] = [1.0] + cps
    ctx["crown_sweep"] = [1.0] + cps
    def flip(a):
        d = ((np.asarray(a) + math.pi / 2) % TAU) / TAU
        d = np.minimum(d, 1 - d) * 2          # 0 at top, 1 at bottom: wave runs down both sides
        return sstep((t - T_TURN + 0.15 - 0.9 * d) / 0.8)
    ctx["flip"] = flip
    ctx["fl_all"] = framp(t, T_TURN - 0.15, T_TURN + 1.6)
    ctx["exam"] = framp(t, T_YOURSELF - 0.6, T_YOURSELF + 1.0)
    swa = 1.1 * (t - T_YOURSELF)

    def sweep(a):
        d = np.angle(np.exp(1j * (a - swa)))
        return np.exp(-d * d / 0.5)
    ctx["sweep"] = sweep
    ctx["gap"] = 0.30 * framp(t, T_WHAT - 0.6, T_WHAT + 1.4)
    gw = framp(t, T_INTEL2 - 0.2, T_INTEL2 + 0.4) * (1 - framp(t, T_INTEL2 + 1.8, T_INTEL2 + 2.8))
    gang = (t - T_INTEL2) * 3.2

    def glim(a):
        if gw <= 0:
            return 0.0
        d = np.angle(np.exp(1j * (a - gang)))
        return 2.2 * gw * np.exp(-d * d / 0.35)
    ctx["glim"] = glim
    ctx["div"] = 0.016 * framp(t, T_WRONG - 0.15, T_WRONG + 2.0)
    acc = Acc()
    for m in range(len(MINDS)):
        draw_shell(acc, m, t, ctx)
        draw_core(acc, m, t, ctx)
        draw_evidence(acc, m, t, ctx)
    draw_rays(acc, t, ctx)
    gain = 1.0 * framp(t, -1, 0) * (1 - 0.0 * framp(t, DUR - 2, DUR))
    return acc.out(), gain
