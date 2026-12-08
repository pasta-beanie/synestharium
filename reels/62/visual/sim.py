"""sim.py: reel 62, Your Brain Can Invent a Presence. See brief.md.

Vocabulary (same look everywhere):
  self      bright head + fading trail drawing a figure-eight: your movement
  echo      the same head and trail replaying the self's path at a delay d(t): the touch
  thread    thin line tying a head to the head it owns: "I caused this"
  presence  ring of fine dots: the invented other, forms only for an unowned echo

Pure function of t. Layout in full-size px, drawn at SCALE around the focal point.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

from motion import ramp, window, cubic_in_out, cubic_out, sine_in_out

HERE = Path(__file__).resolve().parent
REEL = HERE.parent
TIMING = json.loads((REEL / "_build" / "timing.json").read_text())
WORDS = json.loads((REEL / "_build" / "words.json").read_text())["words"]

W, H = TIMING["width"], TIMING["height"]
DUR = TIMING["visual_s"]
FX, FY = 540.0, 880.0          # focal point
SCALE = 0.64
P = DUR / 10.0                 # figure-eight period: the loop seam lands on the same point
AX, AY = 260.0, 170.0          # figure-eight amplitude, full-size px
TRAIL_S = 2.0
S_OPEN = 1.08


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_STANDING = word_time("standing")
T_EMPTY = word_time("empty")
T_EXPER = word_time("experiment")
T_BLIND = word_time("blindfolded")
T_REPRO = word_time("reproduced")
T_DELAY = word_time("delay")
T_FELT = word_time("felt", after=19.0)
T_NEARBY = word_time("nearby")
T_TOUCH = word_time("touch")
T_WHO = word_time("who")
T_ALONE = word_time("alone")
T_CONSEQ = word_time("consequences")
T_MOVES = word_time("movements", after=36.0)
T_MERGE = 37.6
LAG = 0.6

BEATS = [
    (T_EMPTY, 0.5), (T_BLIND, 0.6), (T_REPRO + 0.6, 0.8), (T_DELAY, 0.6),
    (T_FELT, 1.0), (T_NEARBY, 0.9), (T_TOUCH, 0.7), (T_WHO + 0.6, 0.8),
    (T_CONSEQ + 0.6, 0.9), (T_MERGE, 1.0),
]
CONTACT_T = [0.3, 2.5, 4.4, 6.0, 8.5, 11.0, 13.6, 16.0, 19.0, 20.5, 21.6, 23.0,
             25.2, 28.8, 31.5, 34.0, 35.9, 37.0, 38.2, 39.9]


# ----------------------------------------------------------------------------- layout

def path(tau):
    """Figure-eight in full-size px, relative to its centre."""
    a = 2 * np.pi * np.asarray(tau) / P
    return AX * np.sin(a), AY * np.sin(2 * a)


def scale(t):
    """S_OPEN in the opening, eased to SCALE as the echo peels off, back for the loop."""
    s_out = ramp(t, T_EXPER, T_BLIND - T_EXPER)
    s_back = ramp(t, T_MOVES - 0.6, T_MERGE - T_MOVES + 0.6)
    k = s_out * (1 - s_back)
    return S_OPEN + (SCALE - S_OPEN) * k


def boldness(t):
    """Opening hook: thick, bright lines until the title is gone, then the normal weight."""
    return 1 + 2.2 * (1 - ramp(t, 3.3, 3.2)) * (1 - ramp(t, T_MOVES, 2.0)) + \
        2.2 * ramp(t, T_MERGE + 0.4, DUR - T_MERGE - 0.4)


def split(t):
    """0 = echo merged into self, 1 = echo at its own place below."""
    return ramp(t, T_EXPER, T_BLIND - T_EXPER + 0.3) * (1 - ramp(t, T_MOVES - 0.6, T_MERGE - T_MOVES + 0.6))


def centres(t):
    """Self and echo centres in full-size layout px (before SCALE)."""
    k = split(t)
    open_y = FY + 50 / S_OPEN      # opening figure sits a little low, clear of the title
    self_c = (FX, open_y + (FY - 300 - open_y) * k)
    echo_c = (FX, open_y + (FY + 300 - open_y) * k)
    return self_c, echo_c


def to_screen(x, y, t):
    s = scale(t)
    return FX + (np.asarray(x) - FX) * s, FY + (np.asarray(y) - FY) * s


def lag(t):
    return LAG * (ramp(t, T_DELAY, 1.2) * (1 - ramp(t, T_ALONE, T_CONSEQ - T_ALONE)))


# ----------------------------------------------------------------------------- pieces

def head_and_trail(t, centre, delay, gain):
    """Head dot + trail polyline of a figure drawing p(tau), tau = t - delay."""
    cx, cy = centre
    n = 48
    taus = t - delay - np.linspace(TRAIL_S, 0.0, n)
    px, py = path(taus)
    sx, sy = to_screen(cx + px, cy + py, t)
    fade = np.linspace(0.0, 1.0, n) ** 1.6
    segs = np.zeros((n - 1, 6))
    segs[:, 0], segs[:, 1] = sx[:-1], sy[:-1]
    segs[:, 2], segs[:, 3] = sx[1:], sy[1:]
    b = boldness(t)
    segs[:, 4] = 0.62 * gain * fade[1:] * (1 + 0.25 * (b - 1))
    segs[:, 5] = -(1.6 + 1.6 * fade[1:]) * b
    head = np.array([[sx[-1], sy[-1], 1.0 * gain, 7.0 * (1 + 0.5 * (b - 1))]])
    # faint full track: the whole curve this head is drawing
    m = 96
    tx, ty = path(np.linspace(0, P, m + 1))
    ux, uy = to_screen(cx + tx, cy + ty, t)
    trk = np.zeros((m, 6))
    trk[:, 0], trk[:, 1], trk[:, 2], trk[:, 3] = ux[:-1], uy[:-1], ux[1:], uy[1:]
    trk[:, 4] = 0.2 * gain * (1 + 0.6 * (b - 1))
    trk[:, 5] = -1.0 * b
    return head, np.concatenate([trk, segs]), (sx[-1], sy[-1])


def thread(a, b, prog, intensity, hw=1.3, n=24):
    """Line from a towards b, drawn to fraction prog (0..1)."""
    if prog <= 1e-3 or intensity <= 1e-3:
        return np.zeros((0, 6))
    u = np.linspace(0, prog, n + 1)
    x = a[0] + (b[0] - a[0]) * u
    y = a[1] + (b[1] - a[1]) * u
    seg = np.zeros((n, 6))
    seg[:, 0], seg[:, 1], seg[:, 2], seg[:, 3] = x[:-1], y[:-1], x[1:], y[1:]
    seg[:, 4] = intensity
    seg[:, 5] = -hw
    return seg


def ring(t, centre, reveal, intensity, start_ang=np.pi, n=64, radius=120.0):
    """Presence: n fine dots on a circle, revealed along an arc from start_ang."""
    if reveal <= 1e-3 or intensity <= 1e-3:
        return np.zeros((0, 4))
    cx, cy = centre
    k = np.arange(n) / n
    breathe = 1 + 0.04 * np.sin(2 * np.pi * t / 3.1)
    ang = start_ang + 2 * np.pi * k
    x, y = to_screen(cx + radius * breathe * np.cos(ang), cy + radius * breathe * np.sin(ang), t)
    vis = np.clip((reveal * 1.08 - k) / 0.08, 0, 1)
    I = intensity * vis * (0.85 + 0.15 * np.sin(2 * np.pi * (k * 3 + t / 4.0)))
    return np.stack([x, y, I, np.full(n, 3.0)], 1)


# ----------------------------------------------------------------------------- state

_cache = {}


def _frame(t):
    if t in _cache:
        return _cache[t]
    dots, segs = [], []
    self_c, echo_c = centres(t)
    d = lag(t)
    k = split(t)

    # echo (drawn first, dimmer); fully hidden under the self while merged
    pulse = 1 + 0.6 * np.exp(-((t - T_TOUCH - 0.15) / 0.35) ** 2)
    eg = (0.8 * pulse) * np.clip(k * 4, 0, 1)
    eh, es, ep = head_and_trail(t, echo_c, d, eg)
    sh, ss, sp = head_and_trail(t, self_c, 0.0, 1.0)
    dots += [sh, eh]
    segs += [ss, es]

    # ghost presence in the opening: rises on "standing", gone on "empty"
    g = window(t, T_STANDING - 0.2, T_EMPTY + 0.4, d=0.9)
    dots.append(ring(t, (FX + 270, FY - 190), 1.0, 0.24 * g, radius=100.0))

    # presence beside the unowned echo: draws after the snap, closes on "nearby",
    # claims the echo on "who", dissolves once the self owns its echo again
    rc = (echo_c[0] + 400, echo_c[1])
    rev = ramp(t, T_FELT + 0.4, T_NEARBY - T_FELT - 0.4, cubic_in_out)
    fade = 1 - ramp(t, T_CONSEQ, 1.6)
    swell = 1 + 0.35 * ramp(t, T_CONSEQ, 1.6, cubic_out)
    if rev > 0 and fade > 0:
        dots.append(ring(t, rc, rev, 0.4 * fade, radius=110.0 * swell))
    if T_WHO <= t < T_CONSEQ + 0.8:
        cx_, cy_ = to_screen(rc[0], rc[1], t)
        v = np.array([ep[0] - cx_, ep[1] - cy_]); v /= max(np.hypot(*v), 1e-6)
        rr = 110.0 * swell * scale(t)
        rx, ry = cx_ + v[0] * rr, cy_ + v[1] * rr
        own = ramp(t, T_WHO, 0.6, cubic_out)
        segs.append(thread((rx, ry), ep, own, 0.45 * (1 - ramp(t, T_ALONE, T_CONSEQ - T_ALONE + 0.3))))

    # thread self <-> echo: drawn on "reproduced", snaps on "felt", re-forms on "consequences"
    tie_draw = ramp(t, T_REPRO, 0.6, cubic_out)
    redraw = ramp(t, T_CONSEQ, 0.6, cubic_out)
    if t < T_FELT:
        segs.append(thread(sp, ep, tie_draw, 0.5 * (1 - 0.45 * ramp(t, T_DELAY, T_FELT - T_DELAY))))
    elif t < T_FELT + 0.45:
        r = 1 - cubic_out((t - T_FELT) / 0.45)            # halves recoil into their heads
        mid = ((sp[0] + ep[0]) / 2, (sp[1] + ep[1]) / 2)
        segs.append(thread(sp, mid, r, 0.9 * r))
        segs.append(thread(ep, mid, r, 0.9 * r))
    elif t >= T_CONSEQ:
        segs.append(thread(sp, ep, redraw, 0.5 * (1 - ramp(t, T_MERGE - 0.5, 0.5))))

    _cache.clear()
    _cache[t] = (dots, segs)
    return _cache[t]


def dots(t):
    d, _ = _frame(t)
    return np.concatenate([x for x in d if len(x)] or [np.zeros((0, 4))], 0), 1.0


def lines(t):
    _, s = _frame(t)
    out = [x for x in s if len(x)]
    return np.concatenate(out, 0) if out else np.zeros((0, 6))
