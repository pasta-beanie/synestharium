"""sim.py: reel 40, When the Cure Becomes the Disease. See brief.md.

Vocabulary (same look everywhere):
  core     soft breathing disc of dim dots: the protected system
  stream   particles orbiting the core: available support
  shield   bright arc built FROM stream particles: the protective response
  shock    bright head + trail from above: an external demand
  dust     faint specks below the core: shield particles held too long, burnt out
  emitter  small ring far above (revealed in scene 4): where the shocks come from

Pure function of t and fixed seeds. dots(t) -> (array[N,4] x, y, intensity, radius px, gain).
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
SCALE = 0.8
FOCUS = np.array([540.0, 760.0])
CORE = np.array([540.0, 800.0])          # world
CORE_SCREEN = FOCUS + SCALE * (CORE - FOCUS)


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_PROTECTION = word_time("protection")
T_APPEARS = word_time("appears")
T_HEART = word_time("heart")
T_FUEL = word_time("fuel")
T_SAVES = word_time("saves")
T_NEVER = word_time("never")
T_ALLO = word_time("allostatic")
T_WEAR = word_time("wear")
T_STOPS = word_time("stops")
T_THIS = word_time("this", after=38.0)
T_UNPAID = word_time("unpaid")
T_UNSAFE = word_time("unsafe")
T_HOME = word_time("home")
T_RECOVERY = word_time("recovery")
T_WORLD = word_time("world")
T_ALARM2 = word_time("alarm", after=50.0)
T_QUIET = word_time("quiet")
T_PERHAPS = word_time("perhaps")
T_CURE = word_time("cure")
T_DISEASE = word_time("disease")
T_STAND = word_time("stand")
T_END = WORDS[-1]["e"]

CONTACT_T = [0.0, 1.5, 3.2, 3.9, 6.0, 8.5, 10.8, 12.7, 14.5, 16.5,
             20.0, 24.0, 27.5, 31.0, 35.0, 37.5, 40.0, 42.5, 45.0, 48.0,
             50.5, 52.5, 55.4, 58.5, 62.0, 65.5]


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, d):
    return float(smooth((t - a) / d))


# ---------------------------------------------------------------- emitters / shocks
EMIT = np.array([[540.0 - 330.0, -150.0], [540.0, -170.0], [540.0 + 330.0, -150.0]])
R_SHIELD = 370.0
R_RING = 225.0


def _shock_schedule():
    """List of (t_hit, travel_s, emitter, size)."""
    s = [(T_PROTECTION, 1.4, 1, 0.8), (T_FUEL, T_FUEL - T_APPEARS, 1, 1.5)]
    # scene 3+4: accelerating barrage, then quieting with the emitters
    t, k = T_NEVER + 0.9, 0
    while t < T_QUIET:
        s.append((t, 1.3, [1, 0, 2][k % 3], 1.0))
        if t < T_STOPS:
            iv = 3.0 - 2.35 * ((t - T_NEVER) / (T_STOPS - T_NEVER)) ** 0.8
        elif t < T_RECOVERY:
            iv = 0.65
        else:
            iv = 0.65 + 1.6 * (t - T_RECOVERY) / (T_QUIET - T_RECOVERY)
        t += iv
        k += 1
    # in recovery, emitters go dark in order: drop shocks from a dark emitter
    dark = {0: T_RECOVERY, 1: T_WORLD, 2: T_ALARM2}
    return [x for x in s if x[0] - x[1] < dark.get(x[2], 1e9) or x[0] < T_RECOVERY]


SHOCKS = _shock_schedule()


# ---------------------------------------------------------------- activation A(t)
DT = 1.0 / 240.0
GRID = np.arange(0.0, DUR + 1.0, DT)


def _activation():
    drive = np.zeros_like(GRID)
    for th, tr, _, sz in SHOCKS:
        rise = min(1.6, tr * 0.6) if sz < 1.4 else T_FUEL - T_HEART
        prog = np.clip((th - T_NEVER) / (T_STOPS - T_NEVER), 0, 1) if th > T_NEVER else 0.0
        lvl = (0.45 if sz < 1.2 else 0.62) if th < T_NEVER else 0.62 + 0.38 * prog
        drive = np.maximum(drive, lvl * smooth((GRID - (th - rise)) / rise) * (GRID < th + 0.35))
    A = np.zeros_like(GRID)
    a = 0.0
    for i, t in enumerate(GRID):
        if t < T_NEVER:
            tau = 0.9
        elif t < T_STOPS:
            tau = 0.9 + 7.0 * ((t - T_NEVER) / (T_STOPS - T_NEVER)) ** 2
        elif t < T_QUIET:
            tau = 1e9
        else:
            tau = 3.3
        if drive[i] > a:
            a += (drive[i] - a) * min(1.0, 5.0 * DT)
        else:
            a *= np.exp(-DT / tau)
        A[i] = a
    return A


A_GRID = _activation()
# load: integral of activation above a threshold (only long holds count)
def _load(th=0.25, hd=3.0):
    # only a response held up for a long stretch wears anything out
    hold, L, out = 0.0, 0.0, np.zeros_like(GRID)
    for i, a in enumerate(A_GRID):
        hold = hold + DT if a > th else 0.0
        if hold > hd:
            L += max(a - th, 0.0) * DT * min(1.0, (hold - hd) / 2.0)
        out[i] = L
    return out


LOAD_GRID = _load()


def at(arr, t):
    return float(np.interp(t, GRID, arr))


# ---------------------------------------------------------------- particles
N = 340
SHIELD_MAX = 0.93
BURN_K = 6.5            # burnt particles per unit load
rng = np.random.default_rng(40)
PHASE = rng.uniform(0, 2 * np.pi, N)
RJIT = rng.normal(0, 10.0, N)
RANK = rng.permutation(N).astype(float)
OMEGA = 2 * np.pi / 9.0
_px = rng.normal(0, 62, N)
PILE = np.stack([_px, -46 * np.exp(-(_px / 70) ** 2) * rng.uniform(0, 1, N) ** 0.7], 1)
CORE_DOTS = rng.normal(0, 1, (170, 2)) * 40
CORE_PH = rng.uniform(0, 2 * np.pi, 170)
SPARK_DIR = rng.uniform(-1, 1, (len(SHOCKS), 16))
SPARK_SPD = rng.uniform(90, 240, (len(SHOCKS), 16))


def slot_angle(j):
    """Shield slot j -> angle; fills from the top centre outward, alternating sides."""
    side = np.where(j.astype(int) % 2 == 0, 1.0, -1.0)
    return -np.pi / 2 + side * (j / 2.0) * 0.0105


def camera_zoom(t):
    z = 1.0 - 0.38 * ramp(t, T_THIS, 2.8)
    return z + 0.13 * ramp(t, T_PERHAPS, 4.0)


def to_screen(p, z):
    return CORE_SCREEN + SCALE * z * (p - CORE)


def dots(t):
    z = camera_zoom(t)
    A = at(A_GRID, t)
    burnt = BURN_K * at(LOAD_GRID, t)
    out = []

    # ---- core
    alive = N - burnt
    S = A * SHIELD_MAX * alive
    fill = (alive - S) / N
    br = 0.6 + 0.4 * np.sin(2 * np.pi * t / 4.2)
    rad = 1.0 + 0.07 * fill * br
    ang = CORE_PH + 0.25 * t
    c = np.stack([np.cos(ang), np.sin(ang)], 1) * 4.5
    cp = to_screen(CORE + (CORE_DOTS + c) * rad, z)
    ci = (0.06 + 0.5 * fill ** 1.6) * (0.85 + 0.15 * br) * min(1.0, 0.5 + t)
    out.append(np.column_stack([cp, np.full(len(cp), ci), np.full(len(cp), 1.5)]))

    # ---- stream / shield / dust
    in_t = np.clip(t / 2.6, 0, 1)
    r_orbit = R_RING + RJIT + 320.0 * (1 - smooth(in_t)) * (1 + RANK / N)
    th = PHASE + OMEGA * t - 1.2 * (1 - smooth(in_t))
    orbit = CORE + np.stack([np.cos(th), np.sin(th)], 1) * r_orbit[:, None]

    eff = RANK - burnt                         # rank among living particles
    w = smooth((S - eff) / 8.0)                # 1 = in shield
    j = np.maximum(eff, 0.0)
    sa = slot_angle(j) + 0.006 * np.sin(3 * t + PHASE)
    rr = R_SHIELD + 3.0 * np.sin(5 * t + PHASE * 3) + (j.astype(int) % 3) * 5.0
    slot = CORE + np.stack([np.cos(sa), np.sin(sa)], 1) * rr[:, None]
    # flight path bulges outward
    mid = 0.5 * (orbit + slot)
    bul = (mid - CORE) / np.linalg.norm(mid - CORE, axis=1)[:, None] * 80.0
    ww = w[:, None]
    pos = (1 - ww) ** 2 * orbit + 2 * ww * (1 - ww) * (mid + bul) + ww ** 2 * slot
    inten = 0.5 + 0.5 * w
    radius = 1.6 + 0.5 * w

    # dust: particle with RANK < burnt has burnt out; its burn time from load
    bt = np.full(N, 1e9)
    burn_load = (RANK + 1) / BURN_K
    hit = burn_load <= LOAD_GRID[-1]
    bt[hit] = np.interp(burn_load[hit], LOAD_GRID, GRID)
    fall = np.clip((t - bt) / 2.6, 0, 1)
    f = smooth(fall)[:, None]
    pile = CORE + np.array([0.0, 340.0]) + PILE
    side = np.sign(np.cos(sa))[:, None]
    swing = CORE + np.stack([side[:, 0] * 450.0, np.full(N, 90.0)], 1)
    dpos = (1 - f) ** 2 * slot + 2 * f * (1 - f) * swing + f ** 2 * pile
    isd = fall > 0
    pos = np.where(isd[:, None], dpos, pos)
    inten = np.where(isd, 1.0 - 0.75 * smooth(fall), inten)
    radius = np.where(isd, 2.0 - 0.8 * smooth(fall), radius)
    # echo glints: shield at "cure", dust at "disease"
    g1 = np.exp(-((t - T_CURE - 0.15) / 0.35) ** 2)
    g2 = np.exp(-((t - T_DISEASE - 0.15) / 0.35) ** 2)
    inten = inten * (1 + 0.8 * g1 * w * (~isd)) + 0.6 * g2 * isd * smooth(fall)
    inten = inten * min(1.0, 0.35 + t / 1.2)
    out.append(np.column_stack([to_screen(pos, z), inten, radius]))

    # ---- shocks + sparks
    for k, (th_, tr, e, sz) in enumerate(SHOCKS):
        t0 = th_ - tr
        if t < t0 or t > th_ + 1.2:
            continue
        src = EMIT[e]
        d = CORE - src
        d /= np.linalg.norm(d)
        hitp = CORE - d * R_SHIELD
        if t <= th_:
            u = (t - t0) / tr
            u = u ** 1.4
            trail = np.linspace(0, 0.10 * (1.5 / sz), 30)
            us = np.clip(u - trail, 0, 1)
            p = src[None] + (hitp - src)[None] * us[:, None]
            ii = (0.9 * sz ** 0.5) * np.exp(-np.arange(30) / 8.0) * min(1.0, (t - t0) / 0.3)
            out.append(np.column_stack([to_screen(p, z), ii, np.full(30, 2.2)]))
        else:
            a = t - th_
            perp = np.array([-d[1], d[0]])
            dirs = -d[None] * 0.6 + perp[None] * SPARK_DIR[k][:, None] * 1.4
            dirs /= np.linalg.norm(dirs, axis=1)[:, None]
            p = hitp[None] + dirs * (SPARK_SPD[k][:, None] * sz * (1 - np.exp(-a * 2.5)) / 2.5)
            ii = 1.1 * sz ** 0.5 * np.exp(-a * 3.2)
            out.append(np.column_stack([to_screen(p, z), np.full(16, ii), np.full(16, 1.6)]))

    # ---- emitters (revealed in scene 4)
    on = [ramp(t, T_UNPAID - 0.3, 0.6), ramp(t, T_UNSAFE - 0.3, 0.6), ramp(t, T_HOME - 0.3, 0.6)]
    off = [ramp(t, T_RECOVERY, 0.8), ramp(t, T_WORLD, 0.8), ramp(t, T_ALARM2, 0.8)]
    ea = np.linspace(0, 2 * np.pi, 20, endpoint=False)
    for e in range(3):
        lvl = on[e] * (1 - 0.82 * off[e])
        if lvl <= 0.001:
            continue
        rr = 34 + 3 * np.sin(2 * np.pi * t / 1.3 + e)
        p = EMIT[e][None] + np.stack([np.cos(ea + 0.3 * t), np.sin(ea + 0.3 * t)], 1) * rr
        out.append(np.column_stack([to_screen(p, z), np.full(20, 0.8 * lvl), np.full(20, 1.8)]))
        out.append(np.array([[*to_screen(EMIT[e], z), 1.2 * lvl, 3.0]]))

    data = np.concatenate(out, 0).astype(np.float32)
    return data, 1.0
