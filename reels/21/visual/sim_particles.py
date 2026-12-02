"""sim.py: the scene for reel 21 (one shared function, many private inputs).

A tiny fixed neural network (seeded weights W1, B1, W2) is the only "mind" in the scene.
The central field is that network drawn large. Each satellite draws the *same* network on
the *same* point set, fed only its own input stream c_k(t), so every satellite's shape is
unique but none of them is anything but that one function. Threads run from the centre to
each satellite and never between satellites.

Beats (narration clock):
  "you"            one satellite and one thread light up
  "thousands"      the rest bloom outward
  "One set of weights"  the central field brightens
  "separate run"   pulses travel out along every thread, each at its own phase
  "separated"      the central field splits into two lobes with their own inputs
  "Show an object to the right hemisphere"  an object drifts into the right lobe only
  "could not name it"  the left lobe stays unmoved and dims
  "Perhaps I am the same puzzle"  the lobes rejoin
  "multiplied"     the satellites triple
  last ~2 s        motion slows and settles

Everything is a pure function of t and fixed seeds.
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
CX, CY = 540.0, 790.0                       # caption band is 1329..1470


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0, end=False):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["e"] if end else x["s"]
    raise KeyError(word)


T_YOU = word_time("you")
T_THOUS = word_time("thousands")
T_WEIGHTS = word_time("weights")
T_RUN = word_time("run")
T_NOTHING = word_time("nothing")
T_NEURO = word_time("neuroscience")
T_SEP = word_time("separated")
T_SHOW = word_time("show")
T_NAME = word_time("name")
T_HAND = word_time("hand")
T_BRAIN = word_time("brain")
T_PERHAPS = word_time("perhaps")
T_MULT = word_time("multiplied")
T_END = WORDS[-1]["e"]


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, d):
    return float(smooth((t - a) / d))


# ---- the one set of weights -------------------------------------------------------
_rw = np.random.default_rng(2101)
HID = 20
W1 = _rw.normal(0, 1, (HID, 4)) * np.array([1.7, 1.7, 1.1, 1.1])
B1 = _rw.uniform(-1.2, 1.2, HID)
W2 = _rw.normal(0, 1, (2, HID)) / np.sqrt(HID)


def net(u, c):
    """The shared function. u: (N,2) points, c: (N,2) or (2,) input."""
    c = np.broadcast_to(c, u.shape)
    h = np.tanh(u @ W1[:, :2].T + c @ W1[:, 2:].T + B1)
    return u * 0.5 + 0.85 * (h @ W2.T)


# ---- slowing clock for the settle at the end --------------------------------------
_tg = np.linspace(0, DUR + 1, 8000)
_rate = 1.0 - 0.75 * smooth((_tg - (T_END - 1.0)) / 3.0)
_tau = np.concatenate([[0], np.cumsum(0.5 * (_rate[1:] + _rate[:-1]) * np.diff(_tg))])


def tau(t):
    return float(np.interp(t, _tg, _tau))


# ---- point sets -------------------------------------------------------------------
_r = np.random.default_rng(21)


def _disc(n, rng):
    a = rng.uniform(0, 2 * np.pi, n)
    r = np.sqrt(rng.uniform(0, 1, n))
    return np.stack([r * np.cos(a), r * np.sin(a)], 1)


NC = 9000
UC = _disc(NC, _r)
UC_SH = _r.uniform(0.6, 1.4, NC)            # per-particle shimmer speed
UC_PH = _r.uniform(0, 2 * np.pi, NC)
UC_C = _disc(NC, _r) * 0.55                 # per-particle input spread: a volume, not a sheet

MS = 44                                     # particles per satellite (same set for all)
US = _disc(MS, _r)

NS = 420
N1 = 130                                    # satellites before "multiplied"
# positions: golden-angle spiral on an ellipse annulus, then shuffled for activation order
_k = np.arange(NS)
_ga = _k * np.pi * (3 - np.sqrt(5))
_rr = np.sqrt((_k + 0.5) / NS)
_rad = 0.47 + 0.53 * _rr
SX = CX + 560 * _rad * np.cos(_ga)
SY = CY + 470 * _rad * np.sin(_ga)
_order = _r.permutation(NS)
SX, SY = SX[_order], SY[_order]
# the "you" satellite: index 0, lower right, clearly placed
SX[0], SY[0] = CX + 300, CY + 250
S_W = _r.uniform(0.12, 0.42, (NS, 4))       # private input-stream frequencies
S_P = _r.uniform(0, 2 * np.pi, (NS, 4))
S_TH = _r.uniform(0, 1, NS)                 # thread pulse phase
S_BORN = np.empty(NS)
S_BORN[0] = T_YOU
_dist = np.hypot(SX - CX, SY - CY)
S_BORN[1:N1] = T_THOUS + 0.4 + 3.2 * (_dist[1:N1] - _dist[1:N1].min()) / np.ptp(_dist[1:N1]) \
    + _r.uniform(0, 0.6, N1 - 1)
S_BORN[N1:] = T_MULT - 0.2 + 2.6 * _r.uniform(0, 1, NS - N1) ** 0.8

NT = 26
TF = np.linspace(0, 1, NT)


def sat_input(tt):
    """Private input streams c_k(tt) for every satellite, (NS,2)."""
    a = np.sin(S_W[:, 0] * tt + S_P[:, 0]) + 0.5 * np.sin(S_W[:, 1] * tt * 1.7 + S_P[:, 1])
    b = np.cos(S_W[:, 2] * tt + S_P[:, 2]) + 0.5 * np.sin(S_W[:, 3] * tt * 1.3 + S_P[:, 3])
    return 1.5 * np.stack([a, b], 1)


def dots(t):
    tt = tau(t)
    out = []

    # ---- central field ----
    split = ramp(t, T_SEP - 0.3, 1.8) * (1 - ramp(t, T_PERHAPS + 0.2, 2.2))
    focus = ramp(t, T_NEURO, 3.0) * (1 - ramp(t, T_PERHAPS, 3.0))
    scale = 165 * (1 + 0.18 * focus)
    rot = 0.035 * tt + 0.35 * np.hypot(UC[:, 0], UC[:, 1]) * np.sin(0.05 * tt)
    cr, sr = np.cos(rot), np.sin(rot)
    u = np.stack([UC[:, 0] * cr - UC[:, 1] * sr, UC[:, 0] * sr + UC[:, 1] * cr], 1)
    c0 = np.array([0.9 * np.sin(0.09 * tt), 0.9 * np.cos(0.071 * tt + 1.0)])
    right = UC[:, 0] > 0
    # each lobe's own input once split; the object enters the right lobe only
    obj = ramp(t, T_SHOW + 0.3, 1.6) * (1 - ramp(t, T_BRAIN, 2.5))
    cR = c0 + split * np.array([0.5 * np.sin(0.23 * tt), 0.4 * np.cos(0.19 * tt)]) \
        + obj * np.array([1.6 * np.sin(0.6 * tt), 1.2 * np.cos(0.5 * tt + 0.4)])
    cL = c0 + split * np.array([0.45 * np.cos(0.17 * tt + 2.0), 0.5 * np.sin(0.21 * tt)])
    c = np.where(right[:, None], cR, cL) + UC_C * (1 - 0.5 * split)
    p = net(u, c)
    # keep each lobe centred on its own anchor
    mR = p[right].mean(0)
    mL = p[~right].mean(0)
    mA = p.mean(0)
    p = p - np.where(right[:, None], split * mR + (1 - split) * mA, split * mL + (1 - split) * mA)
    p = p * (1 - 0.3 * split)
    sh = 0.012 * np.stack([np.sin(UC_SH * tt * 1.3 + UC_PH), np.cos(UC_SH * tt + UC_PH)], 1)
    p = p + sh
    gap = split * 150
    x = CX + p[:, 0] * scale + np.where(right, gap, -gap)
    y = CY + p[:, 1] * scale
    lit = 0.10 + 0.08 * ramp(t, 0.0, 2.5) + 0.07 * ramp(t, T_WEIGHTS - 0.4, 1.2) \
        * (1 - 0.6 * ramp(t, T_WEIGHTS + 2.5, 3.0))
    inten = np.full(NC, lit)
    dimL = 0.7 * ramp(t, T_NAME - 0.4, 1.0) * (1 - ramp(t, T_BRAIN - 0.3, 1.5))
    boostR = 0.35 * obj + 0.4 * np.exp(-((t - T_HAND) / 0.7) ** 2) * split
    inten = np.where(right, inten * (1 + boostR), inten * (1 - dimL))
    out.append(np.stack([x, y, inten, np.full(NC, 0.9)], 1))

    # the object: a small bright knot drifting in from the right edge into the right lobe
    oa = ramp(t, T_SHOW - 0.2, 0.6) * (1 - ramp(t, T_SHOW + 1.8, 1.0))
    if oa > 0.001:
        k = ramp(t, T_SHOW - 0.2, 2.0)
        ox = (W + 40) * (1 - k) + (CX + gap + 0.45 * scale) * k
        oy = CY - 60 + 30 * np.sin(1.3 * t)
        q = net(US, np.array([2.0, -1.0])) * 30
        out.append(np.stack([ox + q[:, 0], oy + q[:, 1], np.full(MS, 0.9 * oa), np.full(MS, 1.2)], 1))

    # ---- satellites ----
    alive = smooth((t - S_BORN) / 1.4)
    act = alive > 0.002
    if act.any():
        idx = np.nonzero(act)[0]
        n = len(idx)
        crowd = ramp(t, T_MULT - 0.2, 3.0)
        size = 30 - 13 * crowd
        cs = sat_input(tt)[idx]                               # (n,2) private inputs
        uu = np.broadcast_to(US, (n, MS, 2)).reshape(-1, 2)
        cc = np.repeat(cs, MS, 0)
        q = net(uu, cc).reshape(n, MS, 2)
        q = q - q.mean(1, keepdims=True)
        a = alive[idx]
        wob = 6 * np.stack([np.sin(0.21 * tt + S_P[idx, 0]), np.cos(0.17 * tt + S_P[idx, 1])], 1)
        sx = SX[idx] + wob[:, 0]
        sy = SY[idx] + wob[:, 1]
        sx_b = np.where(idx == 0, sx, CX + (sx - CX) * (0.85 + 0.15 * a))
        sy_b = np.where(idx == 0, sy, CY + (sy - CY) * (0.85 + 0.15 * a))
        dim = 1 - 0.6 * focus
        edge = np.clip(1 - (np.abs(sx - CX) - 470) / 120, 0.25, 1)
        si = (0.55 * a * dim * edge * (1 - 0.55 * crowd))[:, None] * np.ones((1, MS))
        si[idx == 0] *= 1.0 + 0.6 * (1 - ramp(t, T_THOUS + 2.0, 3.0))
        px = sx_b[:, None] + q[..., 0] * size * a[:, None]
        py = sy_b[:, None] + q[..., 1] * size * a[:, None]
        out.append(np.stack([px.ravel(), py.ravel(), si.ravel(), np.full(n * MS, 0.8)], 1))

        # ---- threads: centre -> satellite only ----
        ang = np.arctan2(sy - CY, sx - CX)
        r0 = scale * 0.9
        x0 = CX + r0 * np.cos(ang)
        y0 = CY + r0 * np.sin(ang)
        x1 = sx_b - (size + 4) * np.cos(ang)
        y1 = sy_b - (size + 4) * np.sin(ang)
        tx = x0[:, None] + (x1 - x0)[:, None] * TF[None]
        ty = y0[:, None] + (y1 - y0)[:, None] * TF[None]
        # a thread grows out at birth
        grow = (TF[None] <= a[:, None] * 1.02)
        base = 0.05 + 0.04 * ramp(t, T_RUN - 1.0, 1.5) * (1 - ramp(t, T_NOTHING + 1.0, 2.5))
        pulse_on = ramp(t, T_RUN - 1.5, 1.5) * (1 - ramp(t, T_NEURO, 2.0)) \
            + 0.5 * ramp(t, T_MULT + 2.0, 3.0)
        ph = (S_TH[idx][:, None] + 0.32 * tt) % 1.0
        pulse = np.exp(-(((TF[None] - ph) * 9) ** 2)) * pulse_on
        thin = 1 / np.sqrt(1 + 2.2 * crowd)
        ti = (base + 0.35 * pulse) * thin * dim * grow
        if T_YOU <= t < T_THOUS + 2.5:
            ti[idx == 0] *= 2.0
        out.append(np.stack([tx.ravel(), ty.ravel(), ti.ravel(), np.full(tx.size, 0.7)], 1))

    data = np.concatenate(out, 0)
    return data, 1.0
