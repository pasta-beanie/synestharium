"""sim.py: reel 65, stochastic resonance. See brief.md.

Vocabulary (same look everywhere):
  shape    five-lobed outline + fainter nested copies, turning: the weak signal
  ring     thin steady circle: the threshold
  tremble  the outline writhing: noise (size set only by the dial)
  ray      bright stroke leaving the ring, flash at the crossing: a nerve impulse
  dial     fine track + marker under the figure: how much noise
  echo     outer five-lobed outline at the ray tips, payoff only

Pure function of t and fixed seeds. Ray events are found once at import.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REEL = HERE.parent
TIMING = json.loads((REEL / "_build" / "timing.json").read_text())

W, H = TIMING["width"], TIMING["height"]
DUR = TIMING["visual_s"]
CX, CY = 540.0, 945.0

R_RING = 225.0
R_BASE = 169.0
AMP = 34.0
K = 5
OMEGA = 2 * np.pi * 7 / (K * DUR)      # shape returns to its start pose at t = DUR
S_MAX = 76.0                           # noise rms in px at dial = 1
DIAL_POW = 2.0                         # dial 0.5 -> about 19 px rms (the sweet spot)
DIAL_Y = 1318.0
DIAL_X0, DIAL_X1 = 430.0, 650.0

# ---------------------------------------------------------------- dial schedule
_KEYS = [(0.0, 0.0), (2.0, 0.0), (3.2, 0.5), (11.3, 0.5), (12.4, 0.0), (17.2, 0.0),
         (21.2, 0.5), (24.4, 0.5), (25.4, 1.0), (28.5, 1.0), (30.9, 0.5), (38.4, 0.5),
         (39.9, 0.0), (DUR + 1.0, 0.0)]


def _smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * x * (x * (x * 6 - 15) + 10)


def dial(t):
    for (t0, v0), (t1, v1) in zip(_KEYS, _KEYS[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * float(_smooth((t - t0) / (t1 - t0)))
    return 0.0


def sigma(t):
    return S_MAX * dial(t - 0.15) ** DIAL_POW


# ---------------------------------------------------------------- noise field
_rng = np.random.default_rng(65)
NH = 40
_M = _rng.integers(5, 40, NH).astype(float)
_PH = _rng.uniform(0, 2 * np.pi, NH)
_OM = _rng.uniform(4.0, 14.0, NH) * _rng.choice([-1.0, 1.0], NH)
_AM = 1.0 / np.sqrt(_M / 8.0 + 1.0)
_AM /= np.sqrt(np.sum(_AM ** 2) / 2.0)   # unit rms


def noise(theta, t):
    return np.sum(_AM * np.cos(np.outer(theta, _M) + _PH + _OM * t), axis=1)


def radius(theta, t):
    return R_BASE + AMP * np.cos(K * (theta - OMEGA * t)) + sigma(t) * noise(theta, t)


# ---------------------------------------------------------------- ray events
NB = 120                                   # 3 degree sectors
_TB = (np.arange(NB) + 0.5) * 2 * np.pi / NB
REFRACT = 0.28
RAY_LIFE = 0.9


def _find_events():
    dt = 1.0 / 120.0
    last = np.full(NB, -9.0)
    prev = np.zeros(NB, bool)
    ev = []
    for i in range(int(DUR / dt) + 1):
        t = i * dt
        if sigma(t) <= 0.0:
            prev[:] = False
            continue
        above = radius(_TB, t) > R_RING
        for b in np.nonzero(above & ~prev & (t - last > REFRACT))[0]:
            if t - last[b] > REFRACT:
                ev.append((t, _TB[b]))
                for d in (-2, -1, 0, 1, 2):
                    last[(b + d) % NB] = t
        prev = above
    return np.array(ev).reshape(-1, 2)


EVENTS = _find_events()


def _first_event(after):
    e = EVENTS[EVENTS[:, 0] >= after]
    return float(e[0, 0]) if len(e) else after


def _last_event():
    return float(EVENTS[-1, 0]) if len(EVENTS) else 40.0


T_ECHO = 33.7
BEATS = [(_first_event(2.0), 0.7, 2), (4.1, 0.6, 4), (12.3, 0.4, 0),
         (_first_event(17.2), 0.8, 2), (22.5, 0.7, 4), (24.9, 1.0, 1),
         (30.9, 0.9, 3), (T_ECHO + 0.3, 1.0, 5), (_last_event() + 0.3, 0.4, 0)]
CONTACT_T = [0.0, 1.5, 3.0, 5.0, 9.0, 12.0, 14.5, 19.0, 21.0, 23.5, 25.5, 27.5,
             30.0, 32.0, 34.5, 37.0, 39.5, 41.5]


# ---------------------------------------------------------------- drawing
def _poly(r, theta, inten, hw):
    x = CX + r * np.cos(theta)
    y = CY + r * np.sin(theta)
    x1, y1 = np.roll(x, -1), np.roll(y, -1)
    n = len(x)
    return np.column_stack([x, y, x1, y1, np.full(n, inten), np.full(n, -hw)])


_TH = np.linspace(0, 2 * np.pi, 540, endpoint=False)
_TH2 = np.linspace(0, 2 * np.pi, 270, endpoint=False)
_NEST = [(0.88, 0.55), (0.76, 0.48), (0.64, 0.42), (0.52, 0.36), (0.40, 0.30), (0.28, 0.24), (0.16, 0.18)]


def echo_env(t):
    return float(_smooth((t - T_ECHO) / 0.9) * (1 - _smooth((t - 38.5) / 1.2)))


def lines(t):
    out = []
    s = sigma(t)
    n1 = noise(_TH, t)
    wave = np.cos(K * (_TH - OMEGA * t))
    r = R_BASE + AMP * wave + s * n1
    r = np.where(r < 60.0, 60.0 * np.exp((r - 60.0) / 60.0), r)   # never folds through the centre
    out.append(_poly(r, _TH, 0.95, 2.8))
    wave2 = np.cos(K * (_TH2 - OMEGA * t))
    for f, inten in _NEST:
        out.append(_poly(f * (R_BASE + AMP * wave2), _TH2, inten, 1.6))
    out.append(_poly(np.full(360, R_RING), np.linspace(0, 2 * np.pi, 360, endpoint=False), 0.42, 1.5))

    # rays
    age = t - EVENTS[:, 0]
    m = (age >= 0) & (age < RAY_LIFE)
    if m.any():
        a = age[m] / RAY_LIFE
        th = EVENTS[m, 1]
        head = R_RING + 6 + 112 * (1 - (1 - a) ** 3)
        at = np.clip(a * 1.6 - 0.6, 0, 1)
        tail = R_RING + 6 + 112 * (1 - (1 - at) ** 3)
        inten = 1.5 * (1 - a) ** 1.4
        c, sn = np.cos(th), np.sin(th)
        out.append(np.column_stack([CX + tail * c, CY + tail * sn, CX + head * c, CY + head * sn,
                                    inten, np.full(len(a), 2.8)]))

    # echo (payoff): the shape again, outside the ring
    e = echo_env(t)
    if e > 0.002:
        out.append(_poly(R_RING + 92 + 18 * wave2, _TH2, 0.5 * e, 1.6))

    # dial
    tr = [[DIAL_X0, DIAL_Y, DIAL_X1, DIAL_Y, 0.22, 1.2]]
    for x, h, i in ((DIAL_X0, 6, 0.3), ((DIAL_X0 + DIAL_X1) / 2, 10, 0.5), (DIAL_X1, 6, 0.3)):
        tr.append([x, DIAL_Y - h, x, DIAL_Y + h, i, 1.2])
    out.append(np.array(tr))
    return np.vstack(out)


def dots(t):
    d = [[DIAL_X0 + (DIAL_X1 - DIAL_X0) * dial(t), DIAL_Y, 1.0, 6.0]]
    age = t - EVENTS[:, 0]
    m = (age >= 0) & (age < 0.3)
    if m.any():
        a = age[m] / 0.3
        th = EVENTS[m, 1]
        d += np.column_stack([CX + R_RING * np.cos(th), CY + R_RING * np.sin(th),
                              1.6 * (1 - a) ** 2, 4.0 + 3.0 * a]).tolist()
    return np.array(d, dtype=float), 1.0


if __name__ == "__main__":
    print(len(EVENTS), "events")
    for a, b in ((2, 11.5), (17.2, 24.4), (24.4, 28.5), (28.5, 38.4)):
        e = EVENTS[(EVENTS[:, 0] >= a) & (EVENTS[:, 0] < b)]
        ph = np.cos(K * (e[:, 1] - OMEGA * e[:, 0]))
        print(f"{a}-{b}: {len(e)} rays, {len(e)/(b-a):.1f}/s, mean lobe alignment {ph.mean():.2f}")
    print("first", _first_event(2.0), _first_event(17.2), "last", _last_event())
