"""sim.py: reel 29, "Can Kindness Be a Form of Control?". See brief.md.

Vocabulary (same look everywhere):
  giver     ring of fine dots, slowly breathing: the one who helps
  receiver  small bright disc with a fading trail of its own path: the one helped
  gift      comet that flies giver -> receiver; receiver flashes on arrival
  thread    fine dotted curve receiver <-> giver; slack = sagging and faint,
            taut = straight and bright, light can run along it

World units are full-res px. Camera = (centre, zoom), world -> screen:
(p - c) * z + (CX, CY). Pure function of t, fixed seeds.
dots(t) -> (array[N,4] x, y, intensity, radius in full-res px), gain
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


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_HELPS = word_time("helps")
T_DISAGREE = word_time("disagree")
T_REMIND = word_time("remind")
T_1925 = word_time("1925")
T_GIFT = word_time("gift")
T_ACCEPT = word_time("accept")
T_REPAY = word_time("repay")
T_CHOSE = word_time("chose")
T_FELT = word_time("felt")
T_BETTER = word_time("better")
T_FEELS = word_time("feels")
T_HOOK = word_time("hook")
T_NO = word_time("no", after=48.0)
T_REFUSE = word_time("refuse", after=50.0)
T_FREE = word_time("free", after=51.0)
T_CANT = word_time("cant", after=53.0)
T_DEBT = word_time("debt")
T_SAYSNO = word_time("no", after=58.0)
T_END = WORDS[-1]["e"]


# ---------------------------------------------------------------- easing

def clamp01(x):
    return np.clip(x, 0.0, 1.0)


def ease(x):
    x = clamp01(x)
    return x * x * x * (x * (6 * x - 15) + 10)


def ramp(t, t0, dur):
    return ease((t - t0) / dur)


def back(x, s=1.4):
    x = clamp01(x) - 1.0
    return 1.0 + x * x * ((s + 1) * x + s)


def win(t, a, b, fade=0.8):
    """1 inside [a, b], eased fades of `fade` s at both ends."""
    return ramp(t, a, fade) * (1.0 - ramp(t, b - fade, fade))


# ---------------------------------------------------------------- primitives

def wander(t, seed, amp):
    """Smooth 2D drift, t may be an array. Returns (..., 2)."""
    r = np.random.default_rng(seed)
    f = r.uniform(0.05, 0.16, (2, 3))
    p = r.uniform(0, 2 * np.pi, (2, 3))
    a = np.array([0.55, 0.3, 0.15])
    t = np.asarray(t, dtype=float)[..., None]
    x = (a * np.sin(2 * np.pi * f[0] * t + p[0])).sum(-1)
    y = (a * np.sin(2 * np.pi * f[1] * t + p[1])).sum(-1)
    return np.stack([x, y], -1) * amp


def ring(c, r, inten, n=64, rad=1.5, phase=0.0):
    a = np.linspace(0, 2 * np.pi, n, endpoint=False) + phase
    out = np.zeros((n, 4))
    out[:, 0] = c[0] + r * np.cos(a)
    out[:, 1] = c[1] + r * np.sin(a)
    out[:, 2] = inten
    out[:, 3] = rad
    return out


def giver(c, t, inten=1.0, seed=0):
    breathe = 1.0 + 0.04 * np.sin(2 * np.pi * 0.23 * t + seed)
    outer = ring(c, 52 * breathe, 0.30 * inten, n=110, rad=1.6, phase=0.05 * t)
    inner = ring(c, 34 * breathe, 0.13 * inten, n=70, rad=1.1, phase=-0.08 * t)
    core = np.array([[c[0], c[1], 0.6 * inten, 4.5]])
    return np.vstack([outer, inner, core])


def receiver(p, inten=1.0):
    return np.array([[p[0], p[1], 1.3 * inten, 10.0],
                     [p[0], p[1], 0.5 * inten, 15.0]])


def ripple(p, t, t0, inten=1.0):
    x = t - t0
    if x < 0 or x > 1.6:
        return np.zeros((0, 4))
    k = x / 1.6
    return ring(p, 16 + 110 * ease(k), 0.5 * inten * (1 - k) ** 2, n=120, rad=1.2)


_DR = np.random.default_rng(7)
DUST_P = _DR.uniform([-300, -200], [1380, 1800], (380, 2))
DUST_S = _DR.uniform(0, 100, 380)
DUST_I = _DR.uniform(0.02, 0.07, 380)


def dust(t, inten=1.0):
    out = np.zeros((len(DUST_P), 4))
    out[:, 0] = DUST_P[:, 0] + 18 * np.sin(0.07 * t + DUST_S)
    out[:, 1] = DUST_P[:, 1] - 6 * t + 14 * np.cos(0.05 * t + DUST_S * 1.3)
    out[:, 2] = DUST_I * inten * (0.6 + 0.4 * np.sin(0.4 * t + DUST_S))
    out[:, 3] = 1.0
    return out


def trail(path, t, length, inten, n=400, t_min=-1e9):
    ts = t - np.linspace(0, length, n)
    keep = ts >= t_min
    ts = ts[keep]
    if len(ts) < 2:
        return np.zeros((0, 4))
    pts = path(ts)
    k = np.linspace(0, 1, n)[keep]
    out = np.zeros((len(ts), 4))
    out[:, :2] = pts
    out[:, 2] = inten * 0.16 * (1 - k) ** 1.6
    out[:, 3] = 1.5
    return out


def bezier(a, b, sag, n):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = b - a
    L = np.hypot(*d) + 1e-9
    perp = np.array([-d[1], d[0]]) / L
    m = (a + b) / 2 + perp * sag
    u = np.linspace(0, 1, n)[:, None]
    return (1 - u) ** 2 * a + 2 * (1 - u) * u * m + u ** 2 * b, u[:, 0]


def thread(a, b, tension, inten, pulse=None, pulse_w=0.08):
    """Dotted curve a -> b. tension 0 = slack sag, 1 = straight.
    pulse: position 0..1 of a light running from a to b (None = none)."""
    L = np.hypot(b[0] - a[0], b[1] - a[1])
    n = max(int(L / 2.2), 8)
    sag = (1 - tension) * min(0.28 * L, 90)
    pts, u = bezier(a, b, sag, n)
    out = np.zeros((n, 4))
    out[:, :2] = pts
    base = 0.10 + 0.22 * tension
    out[:, 2] = inten * base
    if pulse is not None:
        out[:, 2] += inten * 1.2 * np.exp(-((u - pulse) / pulse_w) ** 2)
    out[:, 3] = 0.9 + 0.5 * tension
    return out


def comet(a, b, u, inten=1.0, bend=110.0):
    """Gift in flight at progress u (0..1, already eased)."""
    pts, uu = bezier(a, b, bend, 200)
    idx = int(np.clip(u, 0, 1) * 199)
    k = np.arange(0, 26)
    j = np.clip(idx - k * 2, 0, 199)
    out = np.zeros((len(k), 4))
    out[:, :2] = pts[j]
    out[:, 2] = inten * np.where(k == 0, 1.6, 0.35 * (1 - k / 26) ** 1.5)
    out[:, 3] = np.where(k == 0, 4.0, 1.6)
    return out, pts[: idx + 1]


def flash(t, t0, amp=1.4, tau=0.9):
    x = t - t0
    return np.where(x < 0, 0.0, amp * np.exp(-np.maximum(x, 0) / tau) * clamp01(x / 0.12))


# ---------------------------------------------------------------- scene 1

S1_G = np.array([540.0, 560.0])
S1_H = np.array([540.0, 960.0])
S1_AWAY = np.array([250.0, 120.0])


def s1_recv(t):
    t = np.asarray(t, float)
    base = S1_H + wander(t, 11, 120)
    away = ramp(t, T_DISAGREE, 1.3)[..., None] * S1_AWAY
    pull = back((t - T_REMIND - 0.1) / 1.0)[..., None] * (-S1_AWAY + np.array([0, -70.0]))
    pull = np.where((t < T_REMIND + 0.1)[..., None], 0.0, pull)
    return base + away + pull


def scene1(t):
    out = [giver(S1_G, t)]
    t_land = T_HELPS + 1.4
    r = s1_recv(t)
    out.append(trail(s1_recv, t, 3.5, 1.0))
    out.append(ripple(r, t, t_land))
    if T_HELPS <= t < t_land:
        u = ease((t - T_HELPS) / (t_land - T_HELPS))
        c, path = comet(S1_G, r, u)
        out.append(c)
        # slack thread unspooling behind the gift
        if len(path) > 2:
            th = np.zeros((len(path[::3]), 4))
            th[:, :2] = path[::3]
            th[:, 2] = 0.10
            th[:, 3] = 0.9
            out.append(th)
    if t >= t_land:
        tension = ramp(t, T_REMIND, 0.25)
        inten = ramp(t, t_land - 0.1, 0.3) * (1.0 + 1.2 * flash(t, T_REMIND, 1.0, 1.4))
        pulse = (t - T_REMIND) / 0.7 if T_REMIND <= t < T_REMIND + 0.9 else None
        out.append(thread(S1_G, r, tension, inten, pulse))
    rb = 0.75 + flash(t, t_land, 1.3)
    out.append(receiver(r, rb))
    return np.vstack(out)


# ---------------------------------------------------------------- scene 2

HEX = [np.zeros(2)] + [900 * np.array([np.cos(a), np.sin(a) * 0.92])
                       for a in np.radians([30, 90, 150, 210, 270, 330])]
S2_LAUNCH = [None] + [T_GIFT - 0.6 + 0.42 * i for i in range(6)]
FLY = 1.2


def s2_recv(i):
    if i == 0:
        return s1_recv
    off = HEX[i]

    def f(t):
        return S1_H + off + wander(t, 11 + 7 * i, 120)
    return f


def scene2(t):
    out = []
    tens_all = ramp(t, T_ACCEPT, 0.4)
    for i in range(7):
        G = S1_G + HEX[i]
        rf = s2_recv(i)
        r = rf(t)
        out.append(giver(G, t, seed=i))
        out.append(trail(rf, t, 3.5, 1.0))
        if i == 0:
            out.append(thread(G, r, 1.0, 1.1 + 0.6 * flash(t, T_REPAY, 1.0, 0.8)))
            out.append(receiver(r, 0.75))
            continue
        t0 = S2_LAUNCH[i]
        t_land = t0 + FLY
        if t0 <= t < t_land:
            c, path = comet(G, r, ease((t - t0) / FLY))
            out.append(c)
        if t >= t_land:
            out.append(thread(G, r, tens_all, ramp(t, t_land - 0.1, 0.3)
                              * (1.0 + 0.6 * flash(t, T_REPAY, 1.0, 0.8))))
            out.append(ripple(r, t, t_land))
        out.append(receiver(r, 0.75 + flash(t, t_land, 1.3)))
    # repayment: each outer receiver sends back to the next giver round the ring
    for i in range(1, 7):
        j = i % 6 + 1
        t0 = T_REPAY + 0.08 * (i - 1)
        if t < t0:
            continue
        r = s2_recv(i)(t)
        G = S1_G + HEX[j]
        u = ease((t - t0) / 1.0)
        if u < 1:
            c, path = comet(r, G, u, 0.9, bend=-160)
            out.append(c)
            th = np.zeros((len(path[::4]), 4))
            th[:, :2] = path[::4]
            th[:, 2] = 0.12
            th[:, 3] = 0.9
            out.append(th)
        else:
            out.append(thread(r, G, 0.15, 1.0 + flash(t, t0 + 1.0, 1.0, 0.7)))
    return np.vstack(out)


# ---------------------------------------------------------------- scenes 3-5

L_G, L_H = np.array([300.0, 600.0]), np.array([300.0, 960.0])
R_G, R_H = np.array([780.0, 600.0]), np.array([780.0, 960.0])
T_L_LAND = T_CHOSE + 1.2
T_R_LAND = T_FELT + 1.2
AWAY = np.array([-190.0, 70.0])
T_FORK = T_NO + 1.3


def l_recv(t):
    return L_H + wander(t, 31, 70)


def r_recv(t):
    """Right receiver: wanders, pulls away at "no", roams wide once free."""
    t = np.asarray(t, float)
    amp = 70 + 10 * ramp(t, T_REFUSE, 3.0)
    away = ramp(t, T_NO, 1.3)[..., None] * AWAY
    drift = ramp(t, T_REFUSE, 10.0)[..., None] * np.array([-150.0, -330.0])
    return R_H + wander(t, 37, 1.0) * amp[..., None] + away + drift


# phase of the ghost's orbit: fast, then slowing to near rest
_TG = np.arange(0, DUR + 1, 0.002)
_OM = 1.9 * (1 - 0.8 * ease((_TG - 59.4) / 2.6))
_PH = np.concatenate([[0], np.cumsum(_OM[1:] * 0.002)])


def ghost(t):
    t = np.asarray(t, float)
    P = r_recv(T_FORK)
    d0 = P - R_G
    th0, r0 = np.arctan2(d0[1], d0[0]), np.hypot(*d0)
    t_on = T_CANT
    ph = np.interp(t, _TG, _PH) - np.interp(t_on, _TG, _PH)
    ph = np.maximum(ph, 0)
    k = ramp(t, t_on, T_DEBT + 0.4 - t_on)
    rad = r0 + (155 - r0) * k
    rad = rad + 55 * ramp(t, T_SAYSNO - 0.2, 0.9) - 20 * ramp(t, 60.6, 1.6)
    ang = th0 + ph
    return R_G + np.stack([np.cos(ang), np.sin(ang)], -1) * rad[..., None]


def scene3(t):
    out = []
    aL = 1.0 - ramp(t, 43.2, 1.3)
    # left: chosen help, no thread
    gl = 1.0 + 0.9 * ramp(t, T_BETTER, 1.5) - 0.8 * ramp(t, T_FEELS, 1.0)
    rl = l_recv(t)
    L = [giver(L_G, t, gl, seed=3), trail(l_recv, t, 3.5, 1.0)]
    if T_CHOSE <= t < T_L_LAND:
        L.append(comet(L_G, rl, ease((t - T_CHOSE) / 1.2))[0])
    L.append(ripple(rl, t, T_L_LAND, 1.3))
    bloom = ramp(t, T_BETTER, 1.5) - ramp(t, T_FEELS, 1.0)
    lb = 0.7 + flash(t, T_L_LAND, 1.4) + 0.7 * bloom
    L.append(receiver(rl, lb))
    L.append(ring(rl, 26 + 4 * np.sin(1.3 * t), 0.35 * bloom, n=90, rad=1.2))
    L.append(ring(L_G, 74 + 5 * np.sin(1.1 * t), 0.25 * bloom, n=150, rad=1.2))
    Ld = np.vstack(L)
    Ld[:, 2] *= aL
    out.append(Ld)
    # right: pressured help, a thread
    rr = r_recv(t)
    gr = 1.0 - 0.15 * ramp(t, T_BETTER, 1.5) + 0.1 * ramp(t, T_FEELS, 1.0)
    out.append(giver(R_G, t, gr, seed=5))
    free = ramp(t, T_REFUSE, 1.0)
    out.append(trail(r_recv, t, 3.5 + 5.0 * free, 1.0 + 0.6 * free))
    if T_FELT <= t < T_R_LAND:
        c, path = comet(R_G, rr, ease((t - T_FELT) / 1.2))
        out.append(c)
        th = np.zeros((len(path[::3]), 4))
        th[:, :2] = path[::3]
        th[:, 2] = 0.10
        th[:, 3] = 0.9
        out.append(th)
    if t >= T_R_LAND - 0.1 and t < T_REFUSE + 1.6:
        vis = (ramp(t, T_R_LAND - 0.1, 0.3) * (1 - ramp(t, T_FEELS, 1.0))
               + ramp(t, T_HOOK - 0.1, 0.2) * 1.0)
        vis *= 1 - ramp(t, T_REFUSE, 1.5)
        tens = (0.25 + 0.75 * ramp(t, T_HOOK, 0.3)) * (1 - ramp(t, T_REFUSE, 0.8))
        tens = tens + (1 - tens) * win(t, T_NO, T_REFUSE, 0.3)
        pulse = None
        if T_HOOK <= t < T_HOOK + 1.0:
            pulse = (t - T_HOOK) / 0.85
        elif T_NO <= t < T_NO + 1.0:
            pulse = 1 - (t - T_NO) / 0.85
        boost = 1 + 0.6 * win(t, T_NO, T_REFUSE, 0.3)
        out.append(thread(R_G, rr, tens, vis * boost, pulse))
    out.append(ripple(rr, t, T_R_LAND))
    rb = (0.7 + flash(t, T_R_LAND, 1.0) - 0.08 * ramp(t, T_BETTER, 1.5)
          + 0.1 * ramp(t, T_FEELS, 1.0) + 0.35 * ramp(t, T_FREE, 1.5)
          - 0.4 * ramp(t, 57.2, 2.0))
    out.append(receiver(rr, rb))
    # the ghost: same receiver, kindness it can't refuse
    if t >= T_CANT - 0.4:
        a = ramp(t, T_CANT - 0.4, 0.5)
        g = ghost(t)
        out.append(ripple(r_recv(T_FORK), t, T_CANT - 0.4, 0.8))
        tr = trail(ghost, t, 3.4, 1.3, t_min=T_CANT)
        tr[:, 2] *= a
        out.append(tr)
        pulse = (t - T_SAYSNO) / 0.8 if T_SAYSNO <= t < T_SAYSNO + 1.0 else None
        ti = a * (1.0 + 0.8 * win(t, T_SAYSNO - 0.2, 61.5, 0.6))
        out.append(thread(R_G, g, 1.0, ti, pulse))
        out.append(receiver(g, a * (0.95 + flash(t, T_DEBT, 0.8))))
    return np.vstack(out)


# ---------------------------------------------------------------- frame

def logz(t, keys):
    """Eased keyframes in log-zoom space. keys: [(t, zoom), ...]."""
    z = np.log(keys[0][1])
    for (ta, za), (tb, zb) in zip(keys, keys[1:]):
        z += ramp(t, ta, tb - ta) * (np.log(zb) - np.log(za))
    return float(np.exp(z))


def place(d, c, z, a=1.0):
    d = d.copy()
    d[:, :2] = (d[:, :2] - c) * z + np.array([CX, CY])
    d[:, 3] *= np.sqrt(z)
    d[:, 2] *= a
    return d


S1_C = np.array([540.0, 760.0])


def dots(t):
    parts = [place(dust(t), S1_C, 1.0)]
    if t < 8.4:
        parts.append(place(scene1(t), S1_C, 1.0))
    elif t < 21.5:
        z = logz(t, [(8.4, 1.0), (13.0, 0.40), (21.5, 0.36)])
        parts.append(place(scene2(t), S1_C, z, 1.0 - ramp(t, 19.8, 1.5)))
    if t >= 19.8:
        z = logz(t, [(19.8, 1.12), (24.0, 1.0)])
        cx = 540 + 240 * ramp(t, 43.4, 2.6)
        c = np.array([cx, 760.0 + 20 * ramp(t, 43.4, 2.6)])
        parts.append(place(scene3(t), c, z, ramp(t, 20.0, 1.6)))
    gain = 1.0 - 0.25 * ramp(t, 61.0, 2.0)
    return np.vstack(parts), gain
