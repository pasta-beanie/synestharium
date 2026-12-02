"""sim.py: the scene for reel 20 (seven nested rings, one disturbance, unequal decay).

Every ring gets the same brief kick at the same moment. What differs is how long
each ring keeps it: inner rings (sensory) let go fast, outer rings (prefrontal)
linger. Between kicks each ring fluctuates on its own, as an Ornstein-Uhlenbeck
process with that ring's timescale. There is no rotation and no free-running oscillator:
nothing ticks on its own. A kick sets every ring ringing at one
shared frequency; the rings differ only in how long the ringing lasts.

Everything is a pure function of time t (narration clock, seconds) and fixed seeds.
dots(t) returns (array[N,4] of x, y, intensity, radius in full-res px, gain).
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
CX, CY = 540.0, 800.0                       # well above the caption band (1329..1470)


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0, end=False):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["e"] if end else x["s"]
    raise KeyError(word)


T_TEMPO = word_time("not")
T_SEVEN = word_time("seven")
T_ECHO = word_time("echo")
T_SENS = word_time("sensory")
T_FADED = word_time("faded")
T_PREF = word_time("prefrontal")
T_LING = word_time("lingered")
T_ECHOES = word_time("echoes")
T_TRACK = word_time("track")
T_HOLD = word_time("hold")
T_NOW1 = word_time("now")
T_REACH = word_time("reaching")
T_STUDY = word_time("study")
T_NOW2 = word_time("now", after=T_STUDY)
T_END = WORDS[-1]["e"]


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def bump(t, a, b, fade=1.0):
    return smooth((t - a) / fade) * (1 - smooth((t - b) / fade))


# ---- rings: inner = fast (sensory), outer = slow (prefrontal); 7x ratio as in the paper
NR = 7
TAU = np.geomspace(0.42, 2.94, NR)          # seconds of reel time (50..350 ms, x8.4)
RADII = np.linspace(112, 418, NR)
R_ONE = 262.0                                # all seven start on one radius
SPACING = 2.6                                # px between particles along a ring
rng = np.random.default_rng(20)
RING = []
for k in range(NR):
    n = int(2 * np.pi * RADII[k] / SPACING)
    th = np.sort(rng.uniform(0, 2 * np.pi, n))
    RING.append(dict(th=th, n=n,
                     scat=rng.normal(0, 1.0, n),          # static grain off the line
                     kick=rng.normal(0, 1.0, n),          # per-particle share of a kick
                     bri=0.75 + 0.5 * rng.random(n)))

# ---- kicks: the same disturbance for every ring
KICKS = [  # (time, amplitude px, direction of the dent)
    (T_ECHO, 34.0, 3.75, 3),
    (T_ECHOES, 30.0, 5.45, 4),
    (T_NOW1, 30.0, 0.15, 5),
    (T_NOW2, 24.0, 4.6, 3),
]
RING_HZ = 1.1                                # one shared ringing frequency for every ring
RISE = 0.12                                  # identical, brief onset for all rings


def kick_env(t, t0, tau):
    """Response of one ring to a kick at t0: a struck bell. Every ring rings at the same
    frequency; only how fast the ringing dies away differs (the ring's own tau)."""
    dt = t - t0
    rise = smooth(dt / RISE)
    dd = np.maximum(dt - RISE, 0)
    return np.where(dt > 0, rise * np.exp(-dd / tau) * np.cos(2 * np.pi * RING_HZ * dd), 0.0)


def kick_shape(th, d0, m):
    """Same shape for every ring: a standing wave of m lobes plus a lobe toward d0."""
    a = np.angle(np.exp(1j * (th - d0)))
    return 0.7 * np.cos(m * (th - d0)) + 0.6 * np.exp(-(a / 0.9) ** 2)


# ---- spontaneous fluctuation: OU per ring and angular mode, on a fine grid
MODES = np.arange(2, 7)
GDT = 1 / 240
GT = np.arange(-12.0, DUR + 0.5, GDT)
_ou_rng = np.random.default_rng(2014)
OU = np.zeros((NR, len(MODES), 2, len(GT)))
for k in range(NR):
    a = np.exp(-GDT / TAU[k])
    s = np.sqrt(1 - a * a)
    x = _ou_rng.normal(0, 1, (len(MODES), 2))
    noise = _ou_rng.normal(0, 1, (len(GT), len(MODES), 2))
    for i in range(len(GT)):
        x = a * x + s * noise[i]
        OU[k, :, :, i] = x


def ou_at(k, t):
    i = np.clip((np.asarray(t) - GT[0]) / GDT, 0, len(GT) - 2)
    i0 = np.floor(i).astype(int)
    f = i - i0
    return OU[k, :, :, i0] * (1 - f) + OU[k, :, :, i0 + 1] * f   # (modes, 2, ...)


def spont_amp(t):
    return 5.5 + 8.0 * bump(t, T_TRACK - 0.6, T_HOLD + 1.4, 1.2)


def radius(k, t):
    return R_ONE + (RADII[k] - R_ONE) * smooth((t - T_TEMPO + 0.3) / 3.0)


def ring_offset(k, t, th):
    """Radial offset (px) of ring k at time t for particle angles th."""
    c = ou_at(k, t)
    sp = np.zeros_like(th)
    for j, m in enumerate(MODES):
        sp += (c[j, 0] * np.cos(m * th) + c[j, 1] * np.sin(m * th)) / np.sqrt(m)
    sp *= spont_amp(t) / np.sqrt(len(MODES))
    return sp


def kick_offset(k, t, th, kick):
    out = np.zeros_like(th)
    for t0, amp, d0, m in KICKS:
        e = kick_env(t, t0, TAU[k])
        if abs(e) > 1e-4:
            out += amp * e * (kick_shape(th, d0, m) * (1 + 0.15 * kick))
    return out


def ring_brightness(k, t):
    b = 1.0
    # "seven": a ripple outward, one ring at a time
    b += 0.7 * bump(t, T_SEVEN + 0.13 * k, T_SEVEN + 0.13 * k + 0.35, 0.25)
    if k <= 1:
        b += 0.55 * bump(t, T_SENS, T_FADED + 1.6, 0.8)
    if k >= NR - 2:
        b += 0.55 * bump(t, T_PREF, T_LING + 2.2, 0.8)
    return b


NHIST = 14
HIST_SPAN = 1.6                              # trail length in units of the ring's tau


def global_gain(t):
    g = smooth(t / 2.0)
    g *= 1 - 0.25 * smooth((t - (T_END + 0.2)) / 1.8)    # settle into the logo
    return g


def dots(t):
    out = []
    for k in range(NR):
        R = RING[k]
        th, n = R["th"], R["n"]
        tau = TAU[k]
        # history copies: older states, weighted by the ring's own decay
        js = np.arange(NHIST)
        h = min(HIST_SPAN * tau, 0.42) / NHIST    # short trails keep the ringing legible
        w = np.exp(-js * h / tau)
        w[1:] *= 0.55
        w /= w.sum()
        bri = ring_brightness(k, t) * (0.3 + 0.7 * smooth((t - T_TEMPO + 0.3) / 3.0))
        for j in js:
            tj = t - j * h
            r = radius(k, tj) + R["scat"] * 1.1 + ring_offset(k, tj, th) + kick_offset(k, tj, th, R["kick"])
            x = CX + r * np.cos(th)
            y = CY + r * np.sin(th)
            inten = R["bri"] * w[j] * bri
            rad = np.full(n, 1.15 if j == 0 else 0.95)
            out.append(np.column_stack([x, y, inten, rad]))
    return np.concatenate(out), global_gain(t)
