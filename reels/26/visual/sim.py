"""sim.py: reel 26, one fixed field. See brief.md for scenes and beat sheet.

Vocabulary (same look everywhere):
  point   a dim silver dot; position fixed forever (the world)
  glow    the same point brighter/larger, with thin halo rings when very salient (importance)
  thread  a line of fine dots drawn from one glowing point to another (a proposed connection)
  ring    a circle of points around the centre, brighter at first (the self boundary)

World units are scene px (1080x1920 frame). Camera only zooms about C.
dots(t) -> (array[N,4] x, y, intensity, radius in scene px, gain). Pure function of t.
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
C = np.array([540.0, 760.0])


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_MEANING = word_time("meaning")
T_SPEAK = word_time("speak")
T_THIN = word_time("thin")
T_MYST = word_time("mystics")
T_PSY = word_time("psychosis")
T_EXP = word_time("experience")
T_ABER = word_time("aberrant")
T_PROP = word_time("proportion")
T_COINC = word_time("coincidence", after=30.0)
T_ONE = word_time("one", after=39.0)
T_RES = word_time("researchers")
T_SURR = word_time("surrounds")
T_DIST = word_time("distress", after=46.0)
T_FUNC = word_time("functioning")
T_CULT = word_time("culture")
T_QUES = word_time("question", after=50.0)
T_SINGLE = word_time("single")
T_SLEEP = word_time("sleep")
T_CARE = word_time("care", after=67.0)
T_CAN = word_time("can", after=70.0)
T_END = WORDS[-1]["e"]


# ---------------------------------------------------------------- helpers
def ss(a, b, t):
    x = np.clip((t - a) / (b - a), 0.0, 1.0)
    return x * x * (3 - 2 * x)


def env(t, on, off, rise=1.0, fall=1.0):
    return ss(on, on + rise, t) * (1.0 - ss(off, off + fall, t))


# ---------------------------------------------------------------- the field
RING_R = 120.0
RING_N = 28
FIELD_R = 3300.0
SPACING = 30.0

_rng = np.random.default_rng(26)
gx, gy = np.meshgrid(np.arange(-FIELD_R, FIELD_R + 1, SPACING),
                     np.arange(-FIELD_R, FIELD_R + 1, SPACING * 0.866))
gx = gx + (np.arange(gx.shape[0])[:, None] % 2) * SPACING * 0.5
P = np.stack([gx.ravel(), gy.ravel()], 1)
P += _rng.uniform(-11, 11, P.shape)
P = P[np.hypot(P[:, 0], P[:, 1]) < FIELD_R]
_ang = np.linspace(0, 2 * np.pi, RING_N, endpoint=False) + 0.07
RING = np.stack([np.cos(_ang), np.sin(_ang)], 1) * RING_R
_d = np.hypot(*(P[:, None, :] - RING[None, :, :]).transpose(2, 0, 1)).min(1)
P = P[_d > 16]
N_FIELD = len(P)
P = np.concatenate([P, RING]) + C           # world coords, fixed forever
N = len(P)
IS_RING = np.zeros(N, bool)
IS_RING[N_FIELD:] = True
REL = P - C
RAD = np.hypot(REL[:, 0], REL[:, 1])
BASE_JIT = _rng.uniform(0.8, 1.15, N)       # fixed per-point brightness variation


def nearest(xy, k=1, exclude=()):
    d = np.hypot(*(P - np.asarray(xy)).T)
    d[list(exclude)] = 1e9
    d[IS_RING] = 1e9
    return np.argsort(d)[:k]


# fixed point picks (by ID, chosen once)
CLUSTER1 = nearest((420, 600), 9)
S1_A = nearest((420, 600))[0]
S1_B = nearest((700, 930), exclude=CLUSTER1)[0]
S1_C = nearest((655, 470), exclude=CLUSTER1)[0]

_inner = np.where((RAD > 60) & (RAD < 360) & ~IS_RING)[0]
_pick = np.random.default_rng(261).choice(_inner, 18, replace=False)
PAT_A, PAT_B = _pick[:9], _pick[9:]
TRI = [nearest(xy, exclude=_pick)[0] for xy in ((415, 575), (705, 660), (545, 905))]
REGIONS = C + np.array([(-700, -950), (820, -300), (-450, 1050)])
_gr = np.random.default_rng(262)
GROUP_T = np.arange(T_SINGLE - 0.4, T_SLEEP - 0.5, 1.25)
GROUPS = []
for _ in GROUP_T:
    a, r = _gr.uniform(0, 2 * np.pi), _gr.uniform(250, 1150)
    GROUPS.append(nearest(C + r * np.array([np.cos(a), 1.3 * np.sin(a)]), 14))
_q = np.random.default_rng(263).choice(_inner, 10, replace=False)
CANDS = [(_q[2 * k], _q[2 * k + 1]) for k in range(5)]
VIGNETTE = 0.45 + 0.55 * np.exp(-(RAD / 650.0) ** 2)


# ---------------------------------------------------------------- threads
def thread(a, b, t, t_draw, t_undo, dur=1.2, fmax=1.0, amp=1.0):
    """Dots along a->b, drawn tip-first from a, retracted back to a."""
    f = fmax * min(ss(t_draw, t_draw + dur, t), 1 - ss(t_undo, t_undo + dur * 0.8, t))
    if f <= 0.002:
        return None
    pa, pb = P[a], P[b]
    L = np.hypot(*(pb - pa)) * f
    n = max(int(L / 3.0), 1)
    s = np.linspace(0, 1, n)[:, None]
    xy = pa + (pb - pa) * f * s
    inten = np.full(n, 0.42 * amp)
    inten[-3:] += 0.4 * amp                 # bright tip
    return np.column_stack([xy, inten, np.full(n, 0.75)])


def halo(i, amt, t):
    """Thin rings of dots around point i, radius growing with amt (salience)."""
    out = []
    for k in range(3):
        r = (18 + 42 * k) * amt + 6 * np.sin(t * 1.3 + k)
        if r < 6:
            continue
        n = int(2 * np.pi * r / 3.2)
        a = np.linspace(0, 2 * np.pi, n, endpoint=False)
        xy = P[i] + np.stack([np.cos(a), np.sin(a)], 1) * r
        out.append(np.column_stack([xy, np.full(n, 0.3 * amt * (1 - 0.25 * k)),
                                    np.full(n, 0.6)]))
    return out


# ---------------------------------------------------------------- scenes
def glow_field(t):
    """Per-point glow g in [0,1] and extra dots, before camera."""
    g = np.zeros(N)
    extra = []
    # underlying slow ripple, always present
    wave = (t * 70.0) % 900.0
    g += 0.22 * (1 - 0.7 * ss(T_END, DUR - 0.5, t)) * ss(0.55, 0.9, zoom(t)) * np.exp(-((RAD - wave) / 60.0) ** 2)
    # scene 1 ----------------------------------------------------------
    ring_amt = 1.0 - ss(T_THIN, T_THIN + 1.8, t)
    g[IS_RING] += 0.75 * ring_amt
    e1 = env(t, T_MEANING - 0.4, 10.6, 1.0, 1.4)
    g[CLUSTER1] += 0.85 * e1 * (0.8 + 0.2 * np.sin(t * 2 + np.arange(len(CLUSTER1))))
    eb = env(t, T_SPEAK - 0.9, 10.6, 0.7, 1.4)
    g[[S1_B, S1_C]] += 0.9 * eb
    for b, d in ((S1_B, 0.0), (S1_C, 0.5)):
        th = thread(S1_A, b, t, T_SPEAK + d, 10.2 + d * 0.5)
        if th is not None:
            extra.append(th)
    # scene 2: two emphases, same field, matched brightness ------------
    for pat, on, off in ((PAT_A, T_MYST - 0.3, T_PSY - 1.2), (PAT_B, T_PSY - 0.6, T_EXP - 0.6)):
        e = env(t, on, off, 1.1, 1.3)
        g[pat] += 0.85 * e
        th1 = thread(pat[0], pat[1], t, on + 0.9, off - 0.4, 1.0)
        th2 = thread(pat[2], pat[3], t, on + 1.3, off - 0.2, 1.0)
        for th in (th1, th2):
            if th is not None:
                extra.append(th)
    # sweep: every point lit once, top to bottom -> nothing moved
    sy = 250 + (ss(T_EXP, T_EXP + 2.2, t)) * 1050
    g += 0.55 * env(t, T_EXP - 0.2, T_EXP + 2.0, 0.3, 0.4) * np.exp(-((P[:, 1] - sy) / 55.0) ** 2)
    # scene 3: salience swell, triangle "message", unravel ---------------
    sal = salience(t)
    g[TRI] += sal
    for i in TRI:
        extra += halo(i, halo_amt(t), t)
    for k in range(3):
        th = thread(TRI[k], TRI[(k + 1) % 3], t, T_COINC + 0.55 * k, T_ONE + 0.25 * (2 - k), 0.9)
        if th is not None:
            extra.append(th)
    # scene 4: context --------------------------------------------------
    for k, (ctr, t0) in enumerate(zip(REGIONS, (T_DIST, T_FUNC, T_CULT))):
        rr = 380 * ss(t0 - 0.3, t0 + 2.6, t)
        dd = np.hypot(*(P - ctr).T)
        g += 0.6 * env(t, t0 - 0.3, t0 + 1.4, 0.4, 1.4) * np.exp(-((dd - rr) / 55.0) ** 2)
    for k in range(3):
        th = thread(TRI[k], TRI[(k + 1) % 3], t, T_QUES + 0.3 * k, T_QUES + 1.7 + 0.2 * k, 0.8, amp=0.7)
        if th is not None:
            extra.append(th)
    for gt, grp in zip(GROUP_T, GROUPS):
        g[grp] += 1.0 * env(t, gt, gt + 1.0, 0.6, 1.0)
    # scene 5: candidate threads, none completes --------------------------
    for k, (a, b) in enumerate(CANDS):
        t0 = T_CAN + 0.6 * k
        e = env(t, t0 - 0.4, T_END + 0.2, 0.6, 1.4)
        g[[a, b]] += 0.6 * e
        th = thread(a, b, t, t0, T_END - 0.2 + 0.2 * k, 1.6, fmax=0.45 + 0.08 * k, amp=0.8)
        if th is not None:
            extra.append(th)
    return g, extra


def salience(t):
    return (0.9 * ss(T_ABER, T_PROP, t) - 0.2 * ss(T_PROP + 1.0, T_PROP + 3.0, t)
            - 0.25 * ss(T_CARE - 0.5, T_CARE + 2.0, t) - 0.45 * ss(T_END - 0.5, DUR - 0.3, t))


def halo_amt(t):
    return (1.0 * ss(T_ABER + 0.4, T_PROP + 0.2, t) - 0.45 * ss(T_PROP + 1.0, T_PROP + 3.5, t)
            - 0.3 * ss(T_CARE - 0.5, T_CARE + 2.0, t) - 0.25 * ss(T_END - 0.5, DUR - 0.3, t))


def zoom(t):
    lz = (np.log(0.38) * ss(T_RES, T_SURR + 0.6, t)
          + (np.log(0.75) - np.log(0.38)) * ss(T_SLEEP, T_SLEEP + 4.5, t))
    return float(np.exp(lz))


def dots(t):
    g, extra = glow_field(t)
    g = np.clip(g, 0, 1.2)
    inten = 0.26 * BASE_JIT * VIGNETTE + 1.1 * g
    rad = 1.5 + 3.0 * g
    d = np.column_stack([P, inten, rad])
    if extra:
        d = np.concatenate([d] + extra)
    z = zoom(t)
    d[:, :2] = C + (d[:, :2] - C) * z
    d[:, 3] *= max(z, 0.55) ** 0.5
    m = (d[:, 0] > -20) & (d[:, 0] < W + 20) & (d[:, 1] > -20) & (d[:, 1] < H + 20)
    return d[m], 1.5


CONTACT_T = [0.0, 5.6, 9.5, 12.5, 16.0, 19.0, 24.0, 27.5, 30.8, 34.0, 37.5, 38.6, 39.8, 42.5, 45.5, 47.8, 49.2, 50.4, 52.0, 56.0, 59.5, 62.0, 65.0, 69.5, 72.5, 74.5, 76.5, 78.0]
