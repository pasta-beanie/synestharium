"""sim.py: reel 67, Why Do We Miss What Made Us Miserable? See brief.md.

Vocabulary (same look everywhere):
  core dot    one moment of the memory: small crisp dot on one of 6 concentric rings. Never fades.
  track       faint guide circle under each ring: the memory's structure. Never fades.
  cross       unpleasant feeling on a moment: thin flickering X. Loses 40% per time ring.
  orb         pleasant feeling on a moment: soft round glow. Loses 5% per time ring.
  time ring   time passing: a thin circle expanding from the centre. Marks dim as it crosses.

Fixed framing, centre (CX, CY). Rings counter-rotate by exactly two symmetry periods over
DUR, so the last frame's geometry equals frame one. Pure function of t.
dots(t) -> (array[N,4] x, y, intensity, radius px; gain). lines(t) -> array[M,6].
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
CX, CY = 540.0, 930.0
STEP = 50.0          # ring spacing in px (a 78 px layout at SCALE 0.64)
NR = 6


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_LONELY = word_time("lonely")
T_EVENING = word_time("evening")
T_PSY = word_time("psychologist") + 0.5
T_FEELINGS = word_time("feelings")
T_OVER = word_time("over")
T_AVG = word_time("average")
T_FADING = word_time("fading")
T_LONELINESS = word_time("loneliness")
T_WARMTH = word_time("warmth")
T_FEEL = word_time("feel", after=35.0)
T_REMEMBER = word_time("remember", after=35.0)

# time rings: the first alone, then a clock-like run ending on "fading"
PULSES = [T_OVER, T_AVG] + list(np.linspace(T_AVG + 0.96, T_FADING, 6))
RING_V = 260.0       # px/s
RING_MAX = 370.0

# ---- nodes -------------------------------------------------------------------------
_k, _i, _good = [0], [0], [True]
for k in range(1, NR + 1):
    for i in range(6 * k):
        g = {1: False, 2: i % 2 == 0, 3: i % 3 == 0, 4: i % 4 == 2,
             5: i % 5 in (1, 4), 6: i % 6 == 3}[k]
        _k.append(k); _i.append(i); _good.append(g)
K = np.array(_k, float)
I = np.array(_i, float)
GOOD = np.array(_good)
BAD = ~GOOD
RAD = K * STEP
N = len(K)
_rng = np.random.default_rng(67)
FL_F = _rng.uniform(1.1, 2.3, N)
FL_P = _rng.uniform(0, 2 * np.pi, N)
BR_P = _rng.uniform(0, 2 * np.pi, N)
T_CROSS = [p + RAD / RING_V for p in PULSES]   # when each ring reaches each node


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def bump(t, c, w):
    return np.exp(-((t - c) / w) ** 2)


def positions(t):
    d = np.where(K % 2 == 0, 1.0, -1.0)
    rot = d * (2 * np.pi / 6) * 2 * (t / DUR)
    a = 2 * np.pi * I / np.maximum(6 * K, 1) + rot - np.pi / 2
    return CX + RAD * np.cos(a), CY + RAD * np.sin(a), a


def level(t, loss):
    lv = np.ones(N)
    for tc in T_CROSS:
        lv *= 1 - loss * smooth((t - tc) / 0.3)
    return lv


def crossing_flash(t):
    f = np.zeros(N)
    for tc in T_CROSS:
        f += bump(t, tc + 0.05, 0.13)
    return f


def dots(t):
    x, y, _ = positions(t)
    fl = crossing_flash(t)
    # core dots: the memory. Cold ripple on "loneliness", tick on "remember".
    cold = BAD * (bump(t, T_LONELINESS + 0.15 + RAD / 420, 0.28)
                  + 0.8 * bump(t, T_REMEMBER + 0.1 + RAD / 900, 0.22))
    rip = 0.5 * bump(t, T_PSY + RAD / 420, 0.3)
    ci = 0.5 + 0.25 * fl + 0.45 * cold + 0.3 * rip
    cr = 2.4 + 0.9 * cold + 0.4 * rip
    core = np.stack([x, y, ci, cr], 1)

    # orbs: pleasant feeling
    lv = level(t, 0.05)[GOOD] ** 0.5
    r = RAD[GOOD]
    swell = (0.45 * bump(t, T_EVENING + 0.1 + r / 700, 0.5)
             + 0.6 * bump(t, T_FEELINGS + 0.1 + r / 500, 0.32)
             + 0.35 * bump(t, T_FEEL + 0.1, 0.45))
    warm = smooth((t - (T_WARMTH + r / 400)) / 1.1)
    breath = 1 + 0.06 * np.sin(2 * np.pi * 0.22 * t + BR_P[GOOD])
    oi = (0.64 * lv * breath + 0.12 * fl[GOOD]) * (1 + 0.5 * swell) + 0.5 * warm
    orad = 8.5 * (1 + 0.35 * swell) + 5.0 * warm
    orb = np.stack([x[GOOD], y[GOOD], oi, orad], 1)
    return np.concatenate([core, orb]), 1.0


def _circle(r, inten, hw, n):
    a = np.linspace(0, 2 * np.pi, n + 1)
    px, py = CX + r * np.cos(a), CY + r * np.sin(a)
    return np.stack([px[:-1], py[:-1], px[1:], py[1:],
                     np.full(n, inten), np.full(n, hw)], 1)


def lines(t):
    out = []
    # tracks
    for k in range(1, NR + 1):
        out.append(_circle(k * STEP, 0.13, -0.9, 48 + 16 * k))
    # time rings
    for p in PULSES:
        r = (t - p) * RING_V
        if 2.0 < r < RING_MAX:
            fade = float(smooth(r / 30) * (1 - smooth((r - 310) / 60)))
            out.append(_circle(r, 0.85 * fade, -1.5, 180))
    # crosses: unpleasant feeling
    x, y, a = positions(t)
    x, y, a, r = x[BAD], y[BAD], a[BAD], RAD[BAD]
    lv = level(t, 0.40)[BAD] ** 0.7
    flick = 0.68 + 0.32 * np.sin(2 * np.pi * FL_F[BAD] * t + FL_P[BAD])
    flash = bump(t, T_LONELY + 0.05 + r / 600, 0.26)
    swell = 0.6 * bump(t, T_FEELINGS + 0.1 + r / 500, 0.32)
    inten = 0.8 * lv * flick * (1 + 0.7 * flash) + 0.1 * crossing_flash(t)[BAD] * lv
    arm = 8.5 * (0.45 + 0.55 * np.sqrt(lv)) * (1 + 0.35 * flash + swell)
    keep = inten > 0.012
    for da in (np.pi / 4, -np.pi / 4):
        ux, uy = np.cos(a + da) * arm, np.sin(a + da) * arm
        seg = np.stack([x - ux, y - uy, x + ux, y + uy, inten, np.full(len(x), 1.25)], 1)
        out.append(seg[keep])
    return np.concatenate(out)


BEATS = [
    (T_LONELY, 0.8, 0), (T_EVENING, 0.6, 2), (T_FEELINGS, 0.6, 1),
    (PULSES[0], 0.9, 3), (PULSES[1], 0.8, 3), (PULSES[3], 0.7, 2),
    (PULSES[5], 0.6, 1), (PULSES[7], 0.6, 0),
    (T_LONELINESS + 0.15, 0.5, 0), (T_WARMTH + 0.3, 1.0, 4),
    (T_FEEL, 0.7, 4), (T_REMEMBER, 0.5, 0),
]

CONTACT_T = [0.0, 1.5, 6.3, 13.6, 16.4, 19.0, 21.5, 24.8, 26.5, 28.6, 31.8, 37.6, 39.4, 41.2]
