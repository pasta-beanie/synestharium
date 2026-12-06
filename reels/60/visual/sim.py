"""sim.py: reel 60, You Cannot Optimise Your Way Into Meaning. See brief.md.

Vocabulary (same look everywhere):
  thread  one fine 7-fold looped curve drawn by a bright head: what matters
  ticks   120 radial marks on a ring: the score; one lights per input, clockwise from top
  link    a fine line from the thread head to the tick it lights: the measure tracking the goal
  pulses  small dots hopping in from the ring and back: quick exchanges, each lights a tick

One continuous shot, centre (540, 950). Pure function of t and fixed seeds.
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
CX, CY = 540.0, 950.0


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_IMPROVE = word_time("improve")
T_BREAK = word_time("break")
T_TRACKED = word_time("tracked")
T_SATISFY = word_time("satisfy")
T_EXCH = word_time("exchanges")
T_STOP = word_time("stop")
T_RISES = word_time("rises")
T_THINS = word_time("thins")
T_US = word_time("us", after=37.0)
T_HELP = word_time("help")
T_CANNOT = word_time("cannot", after=40.0)
T_MATTER = word_time("matter", after=44.0)
T_SCORE = word_time("score")


def ss(a, b, x):
    x = np.clip((np.asarray(x, dtype=float) - a) / (b - a), 0.0, 1.0)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- thread
A_R, B_R = 200.0, 55.0          # z(u) = A e^{iu} + B e^{-6iu}: 7 loops, closes at 2pi
ROT = -np.pi / 2                # u = 0 at the top


def thread_xy(u):
    z = (A_R * np.exp(1j * u) + B_R * np.exp(-6j * u)) * np.exp(1j * ROT)
    return CX + z.real, CY + z.imag


S0 = 0.07                       # a short stroke already drawn on frame one
_DT = 1.0 / 600.0
_TG = np.arange(0.0, DUR + _DT, _DT)


def _speed(t):
    v = 1.0 - 0.2 * ss(T_BREAK, T_BREAK + 2.0, t)               # a little slower once the score has its own inputs
    v = v * (1.0 - ss(19.5, T_STOP, t))                         # starved of time, stops on "stop"
    v = v + 2.6 * ss(T_HELP, T_HELP + 1.2, t)                   # resumes, freely, when measures serve it
    v = v * (1.0 - 0.75 * ss(T_SCORE - 2.0, T_SCORE, t))        # eases into the closure
    return np.where(t <= T_SCORE, v, 0.0)


_cum = np.concatenate([[0.0], np.cumsum(_speed(_TG[:-1]) * _DT)])
_cum = _cum / np.interp(T_SCORE, _TG, _cum)
_S = np.minimum(S0 + (1.0 - S0) * _cum, 1.0)


def s_of(t):
    return float(np.interp(t, _TG, _S))


def t_of_s(s):
    return float(np.interp(s, _S, _TG))     # _S is non-decreasing


def thread_fade(t):
    """Thread brightness: thins while neglected, returns when served."""
    return 1.0 - 0.72 * ss(T_STOP, T_THINS, t) + 0.72 * ss(T_HELP, T_HELP + 2.0, t)


# ---------------------------------------------------------------- tick events
NT = 120
R_RING = 330.0
DS_TICK = 0.0115                 # thread progress per tick while the link holds
HOP_S = 0.5


def _thread_events(t0, t1, k_from):
    s_start = s_of(t0)
    out = []
    s = (np.floor(s_start / DS_TICK) + 1) * DS_TICK
    while s < s_of(t1):
        out.append((t_of_s(s), "thread"))
        s += DS_TICK
    return out


def _pulse_events():
    # rate grows exponentially from "tracked", tuned so the lap completes on "rises",
    # then decays to nothing by "us"
    tg = np.arange(T_TRACKED, T_US, 1.0 / 600.0)
    b = 0.2
    rate = np.exp(b * (tg - T_TRACKED)) * (1.0 - ss(T_RISES + 0.4, T_US - 0.3, tg))
    cum = np.concatenate([[0.0], np.cumsum(rate[:-1]) / 600.0])
    return tg, cum


_ev1 = [(T_IMPROVE * 0.0, "thread")]  # placeholder replaced below
_ev1 = _thread_events(0.0, T_BREAK, 0)
N1 = len(_ev1)
_tg, _cum_p = _pulse_events()
_need = NT - N1 - 1                       # pulse index that completes the first lap
_scale = _need / np.interp(T_RISES, _tg, _cum_p)
_cum_p = _cum_p * _scale
_np = int(np.floor(_cum_p[-1])) + 1
_ev2 = [(float(np.interp(k, _cum_p, _tg)), "pulse") for k in range(_np)]
DS_TICK = 0.02
_ev3 = _thread_events(T_HELP + 0.4, T_SCORE, 0)

EVENTS = _ev1 + _ev2 + _ev3
EV_T = np.array([e[0] for e in EVENTS])
EV_SRC = np.array([0 if e[1] == "thread" else 1 for e in EVENTS])
EV_TICK = np.arange(len(EVENTS)) % NT
# once measures serve the thread, each tick lit is the one nearest the thread head
for _k in range(len(_ev1) + len(_ev2), len(EVENTS)):
    _x, _y = thread_xy(2 * np.pi * s_of(EV_T[_k]))
    EV_TICK[_k] = int(round((np.arctan2(_y - CY, _x - CX) + np.pi / 2) / (2 * np.pi) * NT)) % NT
EV_LAP = np.arange(len(EVENTS)) // NT
TICK_PHI = -np.pi / 2 + 2 * np.pi * np.arange(NT) / NT


def ring_mult(t):
    return 1.0 - 0.6 * ss(T_CANNOT, T_MATTER, t) - 0.15 * ss(T_SCORE - 1, T_SCORE + 1, t)


def head_xy(t):
    return thread_xy(2 * np.pi * s_of(t))


# ---------------------------------------------------------------- draw
def lines(t):
    out = []
    F = thread_fade(t)
    s = s_of(t)
    close = ss(T_SCORE - 0.05, T_SCORE + 0.25, t) * np.exp(-max(t - T_SCORE, 0.0) / 1.2)

    # thread polyline
    n = max(int(1600 * s), 2)
    u = np.linspace(0.0, 2 * np.pi * s, n + 1)
    x, y = thread_xy(u)
    inten = np.full(n, 0.82 * F + 0.6 * close)
    out.append(np.stack([x[:-1], y[:-1], x[1:], y[1:], inten, np.full(n, -1.5)], 1))

    # ticks
    hx, hy = head_xy(t)
    lit = EV_T <= t
    level = np.full(NT, 0.19)
    length = np.full(NT, 16.0)
    age = np.full(NT, 99.0)
    for k in np.nonzero(lit)[0]:
        i = EV_TICK[k]
        lap = EV_LAP[k]
        base = 0.58 if EV_SRC[k] == 0 else 0.46
        level[i] = base if lap == 0 else min(max(level[i], base) + 0.22, 1.0)
        length[i] = 24.0 if lap == 0 else 32.0
        age[i] = t - EV_T[k]
    on = ss(0.0, 0.15, age)
    lvl = 0.19 + (level - 0.19) * on
    lvl = lvl + 0.55 * np.exp(-age / 0.12) * (age >= 0)                 # click flash
    lvl = lvl + 0.45 * np.exp(-max(t - T_RISES, 0.0) / 0.6) * (t >= T_RISES) * (level > 0.19)
    lvl = lvl * ring_mult(t)
    ln = 16.0 + (length - 16.0) * on
    px = CX + R_RING * np.cos(TICK_PHI)
    py = CY + R_RING * np.sin(TICK_PHI)
    rx, ry = np.cos(TICK_PHI), np.sin(TICK_PHI)
    # point toward the thread head once measures serve it
    dx, dy = hx - px, hy - py
    dn = np.hypot(dx, dy) + 1e-6
    dx, dy = -dx / dn, -dy / dn          # outward-facing direction opposite the head
    hphi = np.arctan2(hy - CY, hx - CX)
    delay = np.abs(np.angle(np.exp(1j * (TICK_PHI - hphi)))) / np.pi * 0.7
    wpt = ss(T_HELP + delay, T_HELP + delay + 0.6, t)
    ox, oy = rx * (1 - wpt) + dx * wpt, ry * (1 - wpt) + dy * wpt
    on_ = np.hypot(ox, oy) + 1e-6
    ox, oy = ox / on_, oy / on_
    out.append(np.stack([px - ox * ln / 2, py - oy * ln / 2, px + ox * ln / 2, py + oy * ln / 2,
                         lvl, np.full(NT, 1.4)], 1))

    # link: flashes from the head to each tick it lights
    for k in np.nonzero((EV_SRC == 0) & (EV_T <= t) & (EV_T > t - 0.35))[0]:
        a = 1.0 - (t - EV_T[k]) / 0.35
        ex, ey = thread_xy(2 * np.pi * s_of(EV_T[k]))
        i = EV_TICK[k]
        out.append(np.array([[ex, ey, px[i], py[i], 0.5 * a * a * ring_mult(t), 1.0]]))
    # persistent link to the next tick while the thread drives the count
    nxt = np.nonzero(EV_T > t)[0]
    if len(nxt):
        i = EV_TICK[nxt[0]]
        tx, ty = px[i], py[i]
        held = (1 - ss(T_BREAK, T_BREAK + 0.02, t)) + ss(T_HELP, T_HELP + 0.5, t) * (1 - ss(T_CANNOT, T_MATTER, t))
        if t < T_BREAK or t > T_HELP:
            out.append(np.array([[hx, hy, tx, ty, 0.26 * held, 1.0]]))
    # the snap: the last link splits from the middle and retracts to both ends
    if T_BREAK <= t < T_BREAK + 0.6:
        g = ss(T_BREAK, T_BREAK + 0.55, t)
        bx, by = head_xy(T_BREAK)
        k0 = np.nonzero(EV_T > T_BREAK)[0][0]
        i = EV_TICK[k0]
        mx, my = (bx + px[i]) / 2, (by + py[i]) / 2
        a = 0.9 * (1 - g)
        out.append(np.array([[bx, by, bx + (mx - bx) * (1 - g), by + (my - by) * (1 - g), a, 1.1],
                             [px[i], py[i], px[i] + (mx - px[i]) * (1 - g), py[i] + (my - py[i]) * (1 - g), a, 1.1]]))
    return np.concatenate(out, 0)


HOP_D = 62.0


def dots(t):
    pts = []
    F = thread_fade(t)
    hx, hy = head_xy(t)
    moving = 1.0 - ss(T_STOP - 1.5, T_STOP, t) + ss(T_HELP, T_HELP + 0.6, t)
    head_i = (0.8 + 0.8 * moving) * F * (1 - ss(T_SCORE, T_SCORE + 0.6, t))
    pts.append([hx, hy, head_i, 5.0])
    # pulses: hop in from the ring and back, landing as their tick lights
    for k in np.nonzero((EV_SRC == 1) & (EV_T > t) & (EV_T - HOP_S <= t))[0]:
        p = 1.0 - (EV_T[k] - t) / HOP_S
        d = HOP_D * np.sin(np.pi * p)
        phi = TICK_PHI[EV_TICK[k]]
        r = R_RING - 4 - d
        pts.append([CX + r * np.cos(phi), CY + r * np.sin(phi), 0.95 * np.sin(np.pi * p) ** 0.5, 4.2])
    return np.array(pts, dtype=float), 1.0


BEATS = [
    (T_IMPROVE, 0.4),
    (T_BREAK, 0.8),
    (float(_ev2[0][0]), 0.6),
    (T_EXCH, 0.5),
    (T_STOP, 0.6),
    (T_RISES, 1.0),
    (T_HELP, 0.8),
    (T_MATTER, 0.4),
    (T_SCORE, 1.0),
]

CONTACT_T = [0.0, 2.0, 5.0, 9.8, 10.3, 14.5, 18.0, 22.0, 26.0, 30.7, 34.0, 38.5, 40.5, 43.0, 46.0, 49.5, 52.0]
LOOK_PARAMS = {"trail_s": 0.18}
