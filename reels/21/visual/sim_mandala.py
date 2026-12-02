"""sim.py: the scene for reel 21, geometric version (one shared figure, many private phases).

The one shared "function" is a fixed epicycle figure: circles with fixed frequencies
(1, -4, 6, 11) and fixed radii. Its only input is a set of three phases. Every curve in
the scene is this figure; nothing differs between them except the phases fed in.

  centre      nested, slowly turning copies of the figure: a mandala
  satellites  small copies on concentric rings (rings turn in alternating directions),
              each driven by its own private phase stream
  threads     straight radial lines, centre -> satellite only, never between satellites

Beats (narration clock):
  "you"          one satellite and its thread
  "thousands"    the first rings fill in, ring by ring
  "weights"      the mandala brightens
  "run"          pulses travel out along every thread at their own phases
  "separated"    the mandala parts into two copies, each with its own input
  "Show ..."     a triangle drifts into the right copy only; its figure changes
  "name"         the left copy dims; it never received the triangle
  "Perhaps"      the copies rejoin
  "multiplied"   the interleaved rings fill in: the satellites quadruple
  last ~2 s      motion slows and settles

The earlier particle version is kept in sim_particles.py.
Pure function of t and fixed seeds. dots(t) -> (array[N,4] x, y, intensity, radius, gain).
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
CX, CY = 540.0, 790.0                       # caption band sits below ~1340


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


# ---- the shared figure ------------------------------------------------------------
FREQ = np.array([1, -4, 6, 11])
AMP = np.array([1.0, 0.50, 0.26, 0.16])
NORM = 1.0 / 1.45


def figure(th, c):
    """th: (M,) angles; c: (n,3) phases -> (n,M,2) points, roughly unit radius."""
    c = np.atleast_2d(c)
    ph = np.concatenate([np.zeros((len(c), 1)), c], 1)              # (n,4)
    a = FREQ[None, None, :] * th[None, :, None] + ph[:, None, :]    # (n,M,4)
    x = (AMP * np.cos(a)).sum(-1) * NORM
    y = (AMP * np.sin(a)).sum(-1) * NORM
    return np.stack([x, y], -1)


# ---- slowing clock for the settle -------------------------------------------------
_tg = np.linspace(0, DUR + 1, 8000)
_rate = 1.0 - 0.75 * smooth((_tg - (T_END - 1.0)) / 3.0)
_tau = np.concatenate([[0], np.cumsum(0.5 * (_rate[1:] + _rate[:-1]) * np.diff(_tg))])


def tau(t):
    return float(np.interp(t, _tg, _tau))


# ---- layout -----------------------------------------------------------------------
_r = np.random.default_rng(2121)
RING_R = np.array([262, 307, 352, 397, 442, 487], float)
RING_N = np.array([24, 28, 32, 36, 40, 44])
RING_RY = 0.95                                  # rings are very slightly flattened
RING_W = np.array([0.020, -0.016, 0.013, -0.011, 0.009, -0.008])   # ring spin, rad/s

ring, slot = [], []
for i, n in enumerate(RING_N):
    ring += [i] * n
    slot += list(range(n))
ring, slot = np.array(ring), np.array(slot)
NS = len(ring)
BASE_A = 2 * np.pi * slot / RING_N[ring] + 0.5 * ring
# first wave: rings 1, 3, 5, every other slot; second wave ("multiplied"): the rest
first = (ring % 2 == 1) & (slot % 2 == 0)
S_BORN = np.where(first, T_THOUS + 0.3 + 0.9 * (ring // 2) + 0.5 * slot / RING_N[ring],
                  T_MULT - 0.3 + 0.7 * (ring / 5) + 1.6 * slot / RING_N[ring])
# "you": a first-wave satellite on ring 3, lower right
_cand = np.nonzero(first & (ring == 3))[0]
_ang = (BASE_A[_cand]) % (2 * np.pi)
YOU = _cand[np.argmin(np.abs(_ang - 0.75))]
S_BORN[YOU] = T_YOU
S_W = _r.uniform(0.10, 0.34, (NS, 3)) * _r.choice([-1, 1], (NS, 3))
S_P = _r.uniform(0, 2 * np.pi, (NS, 3))
S_TH = _r.uniform(0, 1, NS)

MS = 300
TH_S = np.linspace(0, 2 * np.pi, MS, endpoint=False)
MC = 1400
TH_C = np.linspace(0, 2 * np.pi, MC, endpoint=False)
LAYERS = 9
NT = 60
TF = np.linspace(0, 1, NT)

TRI = np.array([[np.cos(a), np.sin(a)] for a in np.linspace(-np.pi / 2, 1.5 * np.pi, 4)])


def polyline(P, n):
    seg = np.diff(P, axis=0)
    L = np.hypot(seg[:, 0], seg[:, 1])
    s = np.linspace(0, L.sum(), n, endpoint=False)
    cum = np.concatenate([[0], np.cumsum(L)])
    k = np.clip(np.searchsorted(cum, s, side="right") - 1, 0, len(seg) - 1)
    f = (s - cum[k]) / L[k]
    return P[k] + seg[k] * f[:, None]


def mandala(cx, cy, scale, c, rot, inten):
    """Nested copies of the figure; returns (L*MC,4)."""
    j = np.arange(LAYERS)
    cs = c[None, :] + j[:, None] * np.array([0.10, -0.16, 0.07])
    pts = figure(TH_C, cs)                                   # (L,MC,2)
    sc = scale * (1 - 0.075 * j)
    ro = rot + 0.06 * j
    cr, sr = np.cos(ro)[:, None], np.sin(ro)[:, None]
    x = pts[..., 0] * cr - pts[..., 1] * sr
    y = pts[..., 0] * sr + pts[..., 1] * cr
    X = cx + x * sc[:, None]
    Y = cy + y * sc[:, None]
    I = inten * (1 - 0.07 * j)[:, None] * np.ones_like(X)
    return np.stack([X.ravel(), Y.ravel(), I.ravel(), np.full(X.size, 0.75)], 1)


def dots(t):
    tt = tau(t)
    out = []

    # ---- centre ----
    split = ramp(t, T_SEP - 0.3, 1.8) * (1 - ramp(t, T_PERHAPS + 0.2, 2.2))
    focus = ramp(t, T_NEURO, 3.0) * (1 - ramp(t, T_PERHAPS, 3.0))
    scale = 175 * (1 + 0.12 * focus) * (1 - 0.42 * split)
    rot = 0.03 * tt
    c0 = np.array([0.126 * tt, -0.17 * tt + 1.0, 0.9 * np.sin(0.13 * tt)])
    obj = ramp(t, T_SHOW + 1.0, 1.4) * (1 - ramp(t, T_BRAIN, 2.5))
    cR = c0 + split * np.array([0.4 * np.sin(0.23 * tt), 0.5 * np.cos(0.19 * tt), 0.3]) \
        + obj * np.array([1.4 * np.sin(0.5 * tt), 2.2, 1.6 * np.cos(0.4 * tt)])
    cL = c0 + split * np.array([0.5 * np.cos(0.17 * tt + 2), 0.4 * np.sin(0.21 * tt), -0.4])
    lit = 0.12 + 0.06 * ramp(t, 0, 2.5) + 0.10 * ramp(t, T_WEIGHTS - 0.4, 1.0) \
        * (1 - 0.7 * ramp(t, T_WEIGHTS + 2.0, 3.0))
    dimL = 0.7 * ramp(t, T_NAME - 0.4, 1.0) * (1 - ramp(t, T_BRAIN - 0.3, 1.5))
    boostR = 0.35 * obj + 0.5 * np.exp(-((t - T_HAND) / 0.7) ** 2) * split
    gap = 190 * split
    # two copies that coincide (at half strength each) until "separated"
    out.append(mandala(CX - gap, CY, scale, cL, rot, 0.5 * lit * (1 - dimL)))
    out.append(mandala(CX + gap, CY, scale, cR, rot, 0.5 * lit * (1 + boostR)))

    # the object: a triangle drifting in from the right into the right copy
    oa = ramp(t, T_SHOW - 0.2, 0.6) * (1 - ramp(t, T_SHOW + 2.0, 1.0))
    if oa > 0.001:
        k = ramp(t, T_SHOW - 0.2, 2.2)
        ox = (W + 60) * (1 - k) + (CX + gap) * k
        oy = CY - 20 * (1 - k)
        sz = 34 * (1 - 0.6 * k)
        a = 0.4 * t
        R = np.array([[np.cos(a), -np.sin(a)], [np.sin(a), np.cos(a)]])
        P = polyline(TRI @ R.T, 240) * sz
        out.append(np.stack([ox + P[:, 0], oy + P[:, 1], np.full(len(P), 0.55 * oa), np.full(len(P), 0.9)], 1))

    # ---- satellites ----
    alive = smooth((t - S_BORN) / 1.3)
    idx = np.nonzero(alive > 0.002)[0]
    if len(idx):
        n = len(idx)
        a = alive[idx]
        crowd = ramp(t, T_MULT - 0.3, 3.0)
        size = 23 - 9 * crowd
        ang = BASE_A[idx] + RING_W[ring[idx]] * tt
        rr = RING_R[ring[idx]] * (0.9 + 0.1 * a)
        sx = CX + rr * np.cos(ang)
        sy = CY + rr * np.sin(ang) * RING_RY
        cs = S_P[idx] + S_W[idx] * tt + 0.8 * np.sin(0.9 * S_W[idx] * tt + S_P[idx][:, ::-1])
        q = figure(TH_S, cs)                                         # (n,MS,2)
        spin = 0.1 * tt * np.sign(RING_W[ring[idx]])
        cr, sr = np.cos(spin)[:, None], np.sin(spin)[:, None]
        qx = q[..., 0] * cr - q[..., 1] * sr
        qy = q[..., 0] * sr + q[..., 1] * cr
        dim = 1 - 0.6 * focus
        si = 0.26 * a * dim * (1 - 0.6 * crowd)
        si = np.where(idx == YOU, si * (1 + 0.8 * (1 - ramp(t, T_THOUS + 1.5, 3.0))), si)
        px = sx[:, None] + qx * size * a[:, None]
        py = sy[:, None] + qy * size * a[:, None]
        out.append(np.stack([px.ravel(), py.ravel(), np.repeat(si, MS), np.full(n * MS, 0.7)], 1))

        # ---- threads ----
        ux, uy = np.cos(ang), np.sin(ang) * RING_RY
        un = np.hypot(ux, uy)
        ux, uy = ux / un, uy / un
        r0 = 175 * 1.08
        x0, y0 = CX + r0 * ux, CY + r0 * uy
        x1, y1 = sx - (size + 6) * ux, sy - (size + 6) * uy
        tx = x0[:, None] + (x1 - x0)[:, None] * TF[None]
        ty = y0[:, None] + (y1 - y0)[:, None] * TF[None]
        grow = TF[None] <= a[:, None] * 1.02
        base = 0.035 + 0.035 * ramp(t, T_RUN - 1.0, 1.5) * (1 - ramp(t, T_NOTHING + 1.0, 2.5))
        pulse_on = ramp(t, T_RUN - 1.5, 1.5) * (1 - ramp(t, T_NEURO, 2.0)) + 0.5 * ramp(t, T_MULT + 2.0, 3.0)
        ph = (S_TH[idx][:, None] + 0.3 * tt) % 1.0
        pulse = np.exp(-(((TF[None] - ph) * 10) ** 2)) * pulse_on
        thin = 1 / np.sqrt(1 + 2.0 * crowd)
        ti = (base + 0.3 * pulse) * thin * dim * grow
        if T_YOU <= t < T_THOUS + 2.5:
            ti[idx == YOU] *= 2.5
        out.append(np.stack([tx.ravel(), ty.ravel(), ti.ravel(), np.full(tx.size, 0.6)], 1))

    return np.concatenate(out, 0), 1.0
