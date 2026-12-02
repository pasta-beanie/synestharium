"""sim.py: reel 31, "Can You Escape the Loop That Created You?". See brief.md.

Vocabulary (same look everywhere):
  head+trail  bright dot with a fading trail, always running along its loop
  groove      the whole loop as a fine dim line; brighter with each lap
  symbol      the same loop at scale K at the loop's own centre (level L+1), head in phase
  stream      soft dots: inward = copy (head -> symbol), outward = steer (symbol -> ahead of head)
  others      faint drifting dots + one wall: dent the groove, healed by the symbol

World: level L is the loop curve times K**L at the origin. Camera = centre (CX, CY) and
scale S(t) px per unit. Pure function of t. dots(t) -> (array[N,4] x, y, I, r), gain.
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
K = 0.22
PERIOD = 3.6
OMEGA = 2 * np.pi / PERIOD
PHI0 = 2.3
S0 = 290.0


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_QUIET = word_time("quiet")
T_PROOF = word_time("proof")
T_DESC = word_time("description")
T_PROD = word_time("producing")
T_STRANGE = word_time("strange")
T_ITSELF = word_time("itself")
T_SYMB2 = word_time("symbols", after=22.0)
T_SHAPE = word_time("shape")
T_PHIL = word_time("philosophical")
T_ONE = word_time("one", after=31.0)
T_REAL = word_time("real")
T_KEEPS = word_time("keeps")
T_NOTICE = word_time("noticing")
T_LIFT = word_time("lift")
T_EVENT = word_time("one", after=48.0)
T_CHANGE = word_time("change")
T_IN = word_time("in", after=56.0)
T_END = WORDS[-1]["e"]

CONTACT_T = [0.0, 2.8, 5.8, 8.5, 11.5, 15.0, 21.8, 23.6, 27.5, 30.0, 33.5, 37.2, 40.0, 44.8,
             45.8, 46.6, 48.4, 52.0, 56.0, 57.0, 60.5, 65.3]


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, d):
    return smooth((t - a) / d)


def phase(t):
    return OMEGA * t + PHI0


# ---------------------------------------------------------------- shape
def curve(phi, t, level):
    """Loop of level `level` in unit scale (before K**level), at time t."""
    z = np.exp(1j * phi) + 0.40 * np.exp(2j * phi) + 0.06 * np.exp(-2j * phi)
    z = z + 0.13 * lobe_a(t, level) * np.exp(-2j * phi + 1.2j)
    z = z + 0.12 * lobe_b(t, level) * np.exp(-3j * phi)
    return z * np.exp(-1j * 0.4)


def lobe_a(t, level):
    """Scene 3: the symbol (level >= 1) changes first, the loop (level 0) follows."""
    start = T_SYMB2 if level >= 1 else T_SHAPE + 0.35
    return ramp(t, start, 0.9)


def lobe_b(t, level):
    """Scene 6: the outer head (level -1) changes first, the change flows inward."""
    return ramp(t, T_CHANGE - 0.15 + 0.9 * (level + 1), 1.3)


def wander(t):
    """Scene 1: offset that brings the head in from lower left and dies at 'proof'."""
    a = (1 - smooth(t / T_PROOF)) ** 1.4
    t = np.asarray(t, dtype=float)
    return a * (-0.75 + 0.85j + 0.35 * np.exp(1j * (2.6 * t)))


# scene 4: others (phase on the loop, impact time, approach direction)
OTHERS = [(5.2, T_ONE, -0.9 - 0.5j), (3.0, T_ONE + 1.35, 1.0 - 0.7j), (0.9, T_ONE + 2.6, 1.0 + 0.2j)]
Y_WALL = 0.80


def heal(t):
    return 1 - ramp(t, T_KEEPS - 0.2, 2.4)


def dent_amp(t, j):
    return 0.20 * ramp(t, OTHERS[j][1] - 0.15, 0.6) * heal(t)


def wall_amt(t):
    return ramp(t, T_REAL - 0.2, 1.0) * heal(t)


def pos(phi, t, level):
    """World position on level `level` at phase phi, time t."""
    z = curve(phi, t, level)
    if level == 0:
        for j, (pj, _, _) in enumerate(OTHERS):
            a = dent_amp(t, j)
            if np.any(a > 0):
                d = np.angle(np.exp(1j * (phi - pj)))
                z = z * (1 - a * np.exp(-0.5 * (d / 0.32) ** 2))
        w = wall_amt(t)
        if np.any(w > 0):
            over = np.logaddexp(0, (z.imag - Y_WALL) / 0.05) * 0.05
            z = z - 1j * w * over
    z = z * K ** level
    if level == -1:
        m = ramp(t, T_LIFT - 0.3, 2.6)
        ring = 1.5 * np.exp(1j * (phi - 0.4))
        z = ring + (z - ring) * m
    if level == 0:
        z = z + wander(t)
    return z


def head(tau, level):
    return pos(phase(tau), tau, level)


# ---------------------------------------------------------------- camera
def bump(t, a, b, rise=0.45):
    """0 -> 1 -> 0 between a and b, eased, rising over `rise` of the span."""
    d = b - a
    return ramp(t, a, d * rise) * (1 - ramp(t, a + d * rise, d * (1 - rise)))


def cam_S(t):
    dive = 1 + 0.75 * bump(t, T_PHIL - 0.3, T_ONE - 0.4)
    out = np.exp(np.log(K) * smooth((t - T_LIFT + 0.3) / 2.6))
    drift = 1 - 0.08 * smooth((t - 50.5) / 6.0)
    return S0 * dive * out * drift


def to_px(z, t):
    S = cam_S(t)
    return CX + S * z.real, CY + S * z.imag


# ---------------------------------------------------------------- pieces
def pack(x, y, inten, rad):
    n = len(x)
    out = np.empty((n, 4))
    out[:, 0], out[:, 1] = x, y
    out[:, 2] = inten
    out[:, 3] = rad
    return out


def groove_dots(t, level, bright, arc=(0.0, 2 * np.pi)):
    """Full (or partial) loop line, dot spacing ~1 px at full res."""
    if bright <= 1e-3:
        return None
    S = cam_S(t) * K ** level
    n = int(np.clip(2 * np.pi * 1.3 * S / 0.9, 40, 6000) * (arc[1] - arc[0]) / (2 * np.pi)) + 2
    phi = np.linspace(arc[0], arc[1], n)
    x, y = to_px(pos(phi, t, level), t)
    return pack(x, y, bright * 0.11, 1.1)


def trail_dots(t, level, length, bright, t_min=-1e9):
    if bright <= 1e-3:
        return None
    t0 = max(t - length, t_min)
    if t0 >= t:
        return None
    S = cam_S(t) * K ** level
    speed = 2 * np.pi * 1.3 * S / PERIOD * 1.6 + 1.0
    n = int(np.clip((t - t0) * speed / 0.8, 8, 8000))
    tau = np.linspace(t0, t, n)
    z = pos(phase(tau), t, level)          # trail lies on the current shape
    if level == 0:
        z = z - wander(t) + wander(tau)    # except scene 1's approach, which is history
    x, y = to_px(z, t)
    age = (t - tau) / length
    fade = np.clip(1 - age, 0, 1) ** 1.6
    inten = bright * 0.16 * fade
    rad = 0.8 + 1.0 * fade
    return pack(x, y, inten, rad)


def head_dot(t, level, bright):
    if bright <= 1e-3:
        return None
    x, y = to_px(head(np.array([t]), level), t)
    return pack(x, y, np.array([bright * 1.6]), np.array([2.6]))


def stream_dots(t, src, dst, start, bright, outward=False, every=0.14, travel=0.7):
    """Inward: from head of `src` level to its copy point on `dst`. Outward: from `dst`
    point ahead of the head back to `src`, arriving just before the head."""
    if bright <= 1e-3 or t < start:
        return None
    k0 = np.ceil((max(start, t - travel)) / every)
    k1 = np.floor(t / every)
    if k1 < k0:
        return None
    te = np.arange(k0, k1 + 1) * every
    u = np.clip((t - te) / travel, 0, 1)
    e = smooth(u)
    if outward:
        ph = phase(te + travel + 0.25)
        a = pos(ph, t, dst)
        b = pos(ph, t, src)
    else:
        ph = phase(te)
        a = pos(ph, te, src)
        b = pos(ph, t, dst)
    z = a + (b - a) * e
    x, y = to_px(z, t)
    inten = bright * 0.85 * np.sin(np.pi * u) ** 0.7
    return pack(x, y, inten, np.full(len(x), 2.0))


# ---------------------------------------------------------------- frame
def dots(t):
    parts = []
    sync = 1 + 1.3 * bump(t, T_EVENT - 0.25, T_EVENT + 1.4, 0.25)
    # level 0: you
    trail_len = 3.3 - 1.8 * ramp(t, T_PROOF, 2.5)
    parts.append(trail_dots(t, 0, trail_len, 1.0))
    parts.append(head_dot(t, 0, sync))
    g0 = 0.25 * ramp(t, T_PROOF - 0.6, 1.2) + 0.30 * ramp(t, T_PROD, 6.0)
    parts.append(groove_dots(t, 0, g0))

    # level 1: the symbol, drawn by the inward stream from 'description'
    if t > T_DESC:
        lag = 0.7
        ph_s = phase(T_DESC)
        frac = np.clip((t - lag - T_DESC) / PERIOD, 0, 1)
        if frac > 0:
            parts.append(groove_dots(t, 1, 1.0 + 1.0 * ramp(t, T_PROD, 5),
                                     (ph_s, ph_s + 2 * np.pi * frac)))
        b1 = ramp(t, T_DESC + lag, 0.6)
        parts.append(trail_dots(t, 1, 1.2, 1.4 * b1, t_min=T_DESC + lag))
        parts.append(head_dot(t, 1, 0.7 * b1 * sync))
        parts.append(stream_dots(t, 0, 1, T_DESC, 1.0))
        parts.append(stream_dots(t, 0, 1, T_PROD, 1.0 * ramp(t, T_PROD, 1.0), outward=True))

    # nested symbols: 'stand for itself'
    for lv, d0 in ((2, T_ITSELF - 0.2), (3, T_ITSELF + 0.5)):
        if t > d0:
            ph_s = phase(d0)
            frac = float(smooth((t - d0) / 1.1))
            parts.append(groove_dots(t, lv, 2.2, (ph_s, ph_s + 2 * np.pi * frac)))
            parts.append(head_dot(t, lv, 0.35 * ramp(t, d0 + 0.6, 0.5) * sync))
    if t > T_SYMB2:
        flare = bump(t, T_SYMB2, T_SHAPE + 1.6, 0.3)
        parts.append(stream_dots(t, 0, 1, T_SYMB2, 1.2 * flare, outward=True, every=0.05))

    # scene 4: others drift in and dent the groove; a wall flattens one side
    for j, (pj, tj, dirn) in enumerate(OTHERS):
        if tj - 2.6 < t < tj + 0.8:
            hit = pos(np.array([pj]), tj, 0)[0]
            dirn = dirn / abs(dirn)
            taus = t - np.linspace(0, 0.35, 14)
            u = np.clip((taus - (tj - 2.6)) / 2.6, 0, 1)
            z = hit + dirn * 2.2 * (1 - u) ** 1.6
            x, y = to_px(z, t)
            vis = ramp(t, tj - 2.6, 0.6) * (1 - ramp(t, tj, 0.7))
            tail = np.linspace(1, 0.1, len(taus))
            parts.append(pack(x, y, 0.9 * vis * tail, 1.2 + 1.4 * tail))
    w = wall_amt(t)
    if w > 1e-3:
        reach = float(smooth((t - T_REAL + 0.2) / 1.2)) * 1.4
        xs = np.linspace(-reach, reach, max(4, int(2 * reach * cam_S(t) / 0.9)))
        x, y = to_px(xs + 1j * (Y_WALL + 0.015), t)
        parts.append(pack(x, y, 0.05 * w * (1 - (np.abs(xs) / 1.45) ** 4), 0.9))
    if t > T_KEEPS - 0.3:
        flare = bump(t, T_KEEPS - 0.3, T_KEEPS + 2.4, 0.3)
        parts.append(stream_dots(t, 0, 1, T_KEEPS - 0.3, 1.2 * flare, outward=True, every=0.05))

    # scene 5: noticing draws a ring around the loop; the pull-back makes it the bigger loop
    if t > T_NOTICE:
        d0 = T_NOTICE
        ph_s = phase(d0)
        frac = float(np.clip((t - d0) / PERIOD, 0, 1))
        parts.append(groove_dots(t, -1, 0.55 + 0.35 * frac, (ph_s, ph_s + 2 * np.pi * frac)))
        bm = ramp(t, d0, 0.5)
        parts.append(trail_dots(t, -1, 1.5, bm, t_min=d0))
        parts.append(head_dot(t, -1, bm * sync))
        parts.append(stream_dots(t, -1, 0, T_EVENT - 0.6, ramp(t, T_EVENT - 0.6, 1.0)))
        parts.append(stream_dots(t, -1, 0, T_EVENT, ramp(t, T_EVENT, 1.0), outward=True))
    # scene 6: the change flows inward, level by level
    if t > T_IN - 0.4:
        for lv in (-1, 0):
            a = T_IN - 0.4 + 0.9 * (lv + 1)
            flare = bump(t, a, a + 2.2, 0.3)
            parts.append(stream_dots(t, lv, lv + 1, a, 1.3 * flare, every=0.04))

    parts = [p for p in parts if p is not None and len(p)]
    gain = 1.0 - 0.45 * ramp(t, T_END, 2.0)
    return np.concatenate(parts), gain
