"""sim.py: the scene for reel 19 (one glyph, copied until it comes apart).

Everything is a pure function of time t (narration clock, seconds) and fixed seeds.
strokes(t) returns a list of (points[N,2], intensity[N], width) polylines in full-res pixels.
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
CX, CY, SCALE = 540.0, 790.0, 300.0       # glyph centre well above the caption band


def _norm(w):
    return "".join(c for c in w.lower() if c.isalpha())


def word_time(word, after=0.0, end=False):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["e"] if end else x["s"]
    raise KeyError(word)


T_STRANGE = word_time("strange")
T_HABIT = word_time("habit")
T_STONY = word_time("stony")
T_PUSH = word_time("push")
T_DIES = word_time("dies")
T_LINES = word_time("lines")
T_NARROW = word_time("narrow")
T_TWO = word_time("two", end=True)
T_RUN = word_time("run")
T_END = WORDS[-1]["e"]


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def bump(t, a, b, fade=1.0):
    return smooth((t - a) / fade) * (1 - smooth((t - b) / fade))


# ---- the glyph: a closed Fourier curve with one inner loop, like a cursive letter
BASE = {1: 0.0 + 0.55j, -1: -0.10 + 0.0j, 2: 0.0 + 0.0j, -2: 0.0 + 0.25j, 3: -0.40 + 0.0j,
        -3: 0.0 + 0.0j}
KEYS = sorted(BASE)
NU = 520                                   # samples per pass

# ---- pass schedule: rate in passes/second, integrated on a fine grid
_tg = np.linspace(0, DUR, 20001)


def _rate(t):
    r = 0.42 + 2.1 * smooth((t - 1.5) / 10.0)              # copying speeds up
    r = r + 1.0 * smooth((t - T_HABIT) / 3.0)               # habit: faster, automatic
    r = r + 4.5 * smooth((t - T_PUSH) / (T_DIES - T_PUSH))  # pushed further
    return np.where(t < T_DIES, r, 0.0)


_cum = np.concatenate([[0], np.cumsum(0.5 * (_rate(_tg[1:]) + _rate(_tg[:-1])) * np.diff(_tg))])
NPASS = int(_cum[-1]) + 1
PASS_T = np.interp(np.arange(NPASS + 1), _cum, _tg)          # start time of pass k
PASS_T[-1] = max(PASS_T[-1], T_DIES)


def drift_amount(t):
    d = 0.018
    d += 0.13 * math.exp(-((t - T_STRANGE - 0.6) / 2.6) ** 2)  # jamais vu: it goes wrong
    d += 0.012 * smooth((t - T_HABIT) / 4.0)
    d += 0.20 * float(smooth((t - T_PUSH) / (T_DIES - T_PUSH)))
    return d


# per-pass random walk in coefficient space (continuous, so drift is gradual)
_rng = np.random.default_rng(19)
_walk = np.zeros((NPASS + 1, len(KEYS)), complex)
_v = np.zeros(len(KEYS), complex)
for k in range(NPASS + 1):
    _v = 0.82 * _v + 0.57 * (_rng.normal(size=len(KEYS)) + 1j * _rng.normal(size=len(KEYS)))
    _walk[k] = _v
_rot = _rng.normal(size=NPASS + 1)
_wob = _rng.normal(size=(NPASS + 1, 4))

U = np.linspace(0, 2 * math.pi, NU, endpoint=True)
_E = {n: np.exp(1j * n * U) for n in KEYS}


def pass_curve(k):
    t0 = PASS_T[min(k, NPASS)]
    d = drift_amount(t0)
    z = np.zeros(NU, complex)
    for j, n in enumerate(KEYS):
        z += (BASE[n] + d * 0.45 * _walk[k, j]) * _E[n]
    # a hand's tremor: low harmonics along the stroke
    w = _wob[k]
    z += (0.006 + 0.05 * d) * (w[0] * np.sin(7 * U + w[1]) + 1j * w[2] * np.sin(5 * U + w[3]))
    z *= np.exp(1j * (0.03 + 0.4 * d) * _rot[k] * 0.3)
    return np.stack([CX + SCALE * z.real, CY - SCALE * z.imag], 1)


_CACHE: dict[int, np.ndarray] = {}


def curve(k):
    if k not in _CACHE:
        _CACHE[k] = pass_curve(k)
    return _CACHE[k]


# ---- the break: the last pass is cut into strokes that come apart
K_LAST = int(np.searchsorted(PASS_T, T_DIES, side="right")) - 1
NPIECE = 7
_rb = np.random.default_rng(1917)
_cuts = np.sort(_rb.uniform(0, 1, NPIECE))
_cuts = (np.arange(NPIECE) + 0.5 * _rb.uniform(-0.6, 0.6, NPIECE) + 0.3) / NPIECE
PIECES = []
for i in range(NPIECE):
    a, b = _cuts[i], (_cuts[(i + 1) % NPIECE] + (1 if i == NPIECE - 1 else 0))
    PIECES.append(dict(a=a, b=b,
                       dir=_rb.uniform(0, 2 * math.pi),
                       dist=_rb.uniform(90, 190),
                       spin=_rb.uniform(-0.6, 0.6),
                       wob=_rb.uniform(0, 6.28)))


def apart(t):
    """How far the pieces have come apart, 0..1, with a brief pull back on 'narrow band'."""
    if t < T_DIES:
        return 0.0
    x = 1 - math.exp(-(t - T_DIES) / 3.2)
    x *= 1 - 0.55 * float(bump(t, T_NARROW - 0.6, T_TWO + 0.4, 1.4))
    x += 0.25 * float(smooth((t - T_RUN) / 5.0))
    return x


def pieces(t):
    base = curve(K_LAST - 1)
    c = base.mean(0)
    x = apart(t)
    erode = 0.03 + 0.09 * float(smooth((t - T_RUN) / 6.0))       # "it can run out"
    out = []
    for p in PIECES:
        L = p["b"] - p["a"]
        a, b = p["a"] + L * erode * x, p["b"] - L * erode * x
        uu = np.linspace(a, b, max(12, int(NU * (b - a))))
        idx = (uu % 1.0) * (NU - 1)
        pts = np.stack([np.interp(idx, np.arange(NU), base[:, 0]),
                        np.interp(idx, np.arange(NU), base[:, 1])], 1)
        m = pts.mean(0)
        ang = p["spin"] * x
        rot = np.array([[math.cos(ang), -math.sin(ang)], [math.sin(ang), math.cos(ang)]])
        dirv = np.array([math.cos(p["dir"]), math.sin(p["dir"])]) * 0.5 + (m - c) / (np.linalg.norm(m - c) + 1e-6)
        dirv /= np.linalg.norm(dirv)
        off = dirv * p["dist"] * x
        off[1] = min(off[1], 1180 - (m[1] + 120))            # keep clear of the captions
        # slow breathing, dying out towards the end
        live = 1 - float(smooth((t - (DUR - 3.5)) / 3.5))
        off = off + 6 * live * np.array([math.sin(0.4 * t + p["wob"]), math.cos(0.33 * t + p["wob"])])
        pts = (pts - m) @ rot.T + m + off
        out.append(pts)
    return out


def globals_(t):
    fade_in = float(smooth(t / 1.2))
    settle = 1 - 0.45 * float(smooth((t - (DUR - 2.4)) / 2.4))
    return fade_in * settle


def strokes(t):
    """List of (pts[N,2], inten[N], width) for frame time t."""
    S = []
    g = globals_(t)
    stony = 1.0 + 0.9 * float(bump(t, T_STONY - 0.15, T_STONY + 0.6, 0.35))
    broke = float(smooth((t - T_DIES) / 0.6))
    if t < T_DIES + 6:
        k_now = int(np.searchsorted(PASS_T, t, side="right")) - 1
        k_now = min(k_now, K_LAST)
        for k in range(max(0, k_now - 70), (k_now + 1) if t < T_DIES else K_LAST):
            ts, te = PASS_T[k], PASS_T[k + 1]
            pts = curve(k)
            if k == k_now and t < T_DIES:
                prog = (t - ts) / max(te - ts, 1e-3)
                n = max(2, int(prog * (NU - 1)) + 1)
                inten = np.full(n, 0.55 * stony)
                inten[-30:] *= np.linspace(1, 2.2, min(30, n))
                S.append((pts[:n], inten, 1.15))
                S.append((pts[n - 1:n].repeat(2, 0), np.array([3.0, 3.0]), 2.0))  # pen tip
                continue
            age = t - te
            # fresh copies fade fast; the worn groove keeps a little of each
            b = 0.30 * math.exp(-age / 2.2) + 0.035 * math.exp(-age / 22.0)
            if k == K_LAST - 1 and t >= T_DIES - 0.05:
                b = 0.0                                     # becomes the pieces
            b *= (1 - broke) + broke * math.exp(-max(t - T_DIES, 0) / 0.9)
            b /= (1 + 0.6 * (stony - 1))                    # the stone: one crisp pass, the rest recede
            if b < 0.004:
                continue
            S.append((pts, np.full(len(pts), b), 1.0))
    if t >= T_DIES - 0.05:
        lit = 0.80 * (1 + 0.5 * math.exp(-max(t - T_DIES, 0) / 0.8))
        lit *= 1 - 0.3 * float(smooth((t - T_RUN) / 5.0))
        for pts in pieces(t):
            S.append((pts, np.full(len(pts), lit), 1.25))
    return S, g
