"""sim.py: reel 64, Should the Dead Be Allowed to Keep Talking? See brief.md.

Vocabulary (same look everywhere):
  speaker    bright solid dot at the voice ring's centre: the person (only while alive)
  voice      fine closed ring rippled by a travelling wave: their voice. Solid when real,
             dotted (the same wave, sampled) when it is the copy
  fragments  12 arcs the ring breaks into at death: messages and recordings
  pulses     thin arcs falling from the voice to the listener: each thing said
  listener   small ring below, plus a ring left by every recent arrival: you

One continuous shot. Pure function of t.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import motion as M

HERE = Path(__file__).resolve().parent
REEL = HERE.parent
TIMING = json.loads((REEL / "_build" / "timing.json").read_text())
WORDS = json.loads((REEL / "_build" / "words.json").read_text())["words"]

W, H = TIMING["width"], TIMING["height"]
DUR = TIMING["visual_s"]
CX = 540.0
R = 170.0                 # voice ring radius
RL = 40.0                 # listener ring radius
RF = 250.0                # fragment orbit radius
NARC = 12
NDOT = 72                 # copy dots, 6 per arc


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_NAME = word_time("name")
T_FUNERAL = word_time("funeral")
T_THEN = word_time("then")
T_WENT = word_time("went")
T_AI = word_time("ai")
T_MESSAGES = word_time("messages")
T_RECORD = word_time("recordings")
T_IMITATE = word_time("imitate")
T_CAMBRIDGE = word_time("cambridge")
T_CONSENT = word_time("consent")
T_IMITATED = word_time("imitated")
T_RECEIVING = word_time("receiving")
T_DIFFERENT = word_time("different")
T_AGREED = word_time("agreed")
T_PAINFUL = word_time("painful")
T_WHENEVER = word_time("whenever")
T_DECIDE = word_time("decide")
T_GOODBYE = word_time("goodbye")

# ---------------------------------------------------------------- positions
Y_VOICE = M.Track([(0, 800.0), (T_DIFFERENT - 0.2, 800.0), (T_DIFFERENT + 1.1, 690.0),
                   (T_AGREED - 0.25, 690.0), (T_AGREED + 0.35, 800.0), (DUR, 800.0)], mode="ease")
Y_LIST = M.Track([(0, 1200.0), (T_DIFFERENT - 0.2, 1200.0), (T_DIFFERENT + 1.1, 1250.0),
                  (T_AGREED - 0.25, 1250.0), (T_AGREED + 0.35, 1200.0), (DUR, 1200.0)], mode="ease")

OMEGA = 2 * np.pi / 6.5


def wave(th, t, amp=1.0):
    """Radius factor of the voice at angles th."""
    return 1.0 + amp * (0.045 * np.sin(3 * th - OMEGA * t)
                        + 0.022 * np.sin(5 * th + 0.7 * OMEGA * t + 1.0)
                        + 0.008 * np.sin(9 * th - 1.4 * OMEGA * t + 2.0))


# ---------------------------------------------------------------- pulses
# (emit time, kind) kind: "v" voice->listener, "c" listener->copy (a call)
TRAVEL = 1.25
_ARR = [0.75, T_NAME, 3.55,
        T_WENT, 9.4, 11.0, 12.9, 15.0,
        18.6, 21.6, 24.2, 26.0,
        T_AGREED + 0.9, 31.95, 32.55, 33.05, T_PAINFUL, 33.85, 34.4,
        T_WHENEVER + 1.0 + 0.55]
PULSES = [(a - TRAVEL, "v") for a in _ARR]
PULSES.append((T_WHENEVER, "c"))
ARRIVALS = sorted(a for a in _ARR)
RING_HALF = 2.2           # each arrival's ring fades with this half-life (s)


def source_alive(t):
    return 1.0 - M.ramp(t, T_FUNERAL, 0.35, M.cubic_out)


def copy_on(t):
    return M.ramp(t, T_THEN, 0.6)


# arc k returns at RETURN[k]: half at "Then", the rest one by one through "imitate"
_FIRST = [0, 2, 4, 6, 8, 10]
_LATE = [1, 7, 3, 9, 5, 11]
_LATE_T = [T_AI + 0.4, 10.6, 11.4, T_MESSAGES, T_RECORD, T_RECORD + 0.6]
RETURN = {}
for i, k in enumerate(_FIRST):
    RETURN[k] = T_THEN + 0.12 * i
for k, tt in zip(_LATE, _LATE_T):
    RETURN[k] = tt
RET_D = 0.8


T_CALL_IN = T_WHENEVER + TRAVEL            # the call reaches the copy


def copy_glow(t):
    return (1.0 + 0.7 * M.window(t, T_IMITATED - 0.1, T_IMITATED + 1.3, 0.35)
            + 0.8 * M.window(t, T_CALL_IN - 0.05, T_CALL_IN + 0.7, 0.2))


def list_glow(t):
    return 1.0 + 0.7 * M.window(t, T_RECEIVING - 0.1, T_RECEIVING + 1.3, 0.35)


def relax(t):
    return M.ramp(t, T_GOODBYE + 0.3, 1.8, M.cubic_in_out)


# ---------------------------------------------------------------- helpers
def _ring_lines(cx, cy, r, inten, hw, n=240):
    th = np.linspace(0, 2 * np.pi, n + 1)
    x, y = cx + r * np.cos(th), cy + r * np.sin(th)
    out = np.zeros((n, 6))
    out[:, 0], out[:, 1], out[:, 2], out[:, 3] = x[:-1], y[:-1], x[1:], y[1:]
    out[:, 4] = inten
    out[:, 5] = -hw
    return out


def _poly(x, y, inten, hw):
    n = len(x) - 1
    out = np.zeros((n, 6))
    out[:, 0], out[:, 1], out[:, 2], out[:, 3] = x[:-1], y[:-1], x[1:], y[1:]
    out[:, 4] = inten
    out[:, 5] = -hw
    return out


def _arc_angles(k, n=24):
    gap = 0.07
    a0 = 2 * np.pi * k / NARC + gap / 2
    a1 = 2 * np.pi * (k + 1) / NARC - gap / 2
    return np.linspace(a0, a1, n)


def _frag_state(k, t):
    """(radius, rotation, intensity, shape time) of fragment k; intensity 0 when not drawn."""
    tb = T_FUNERAL
    if t < tb:
        return None
    out = M.ramp(t, tb, 1.3, M.expo_out)
    back = M.ramp(t, RETURN[k], RET_D, M.cubic_in_out)
    r = R + (RF - R) * out * (1 - back)
    rot = 0.10 * out * (1 - back) * (1 if k % 2 else -1) + 0.02 * np.sin(0.4 * t + k) * (1 - back)
    inten = 0.85 - 0.35 * out
    inten *= 1.0 - M.ramp(t, RETURN[k] + RET_D * 0.55, RET_D * 0.5)
    return r, rot, inten


# ---------------------------------------------------------------- dots
def dots(t):
    rows = []
    yv = float(Y_VOICE(t))
    yl = float(Y_LIST(t))
    alive = source_alive(t)
    if alive > 0:
        br = 1.0 + 0.08 * np.sin(2 * np.pi * t / 2.2)
        rows.append([CX, yv, 1.6 * alive * br, 7.0 * (0.6 + 0.4 * alive)])
        rows.append([CX, yv, 0.35 * alive, 20.0])
    # copy: 72 dots on the same wave; arc k's dots appear when it has returned
    if t >= T_THEN:
        th = np.linspace(0, 2 * np.pi, NDOT, endpoint=False) + 2 * np.pi / NDOT / 2
        arc = (th / (2 * np.pi) * NARC).astype(int) % NARC
        lock = M.ramp(t, T_IMITATE - 0.05, 0.45, M.back_out)
        rng = np.random.default_rng(64)
        jit = rng.normal(0, 1, NDOT)
        rf = wave(th, t) * R + 9.0 * jit * (1 - lock) * np.sin(1.3 * t + 3 * jit)
        vis = np.array([M.ramp(t, RETURN[k] + RET_D * 0.45, RET_D * 0.55) for k in arc])
        inten = 0.75 * vis * copy_glow(t)
        x = CX + rf * np.cos(th)
        y = yv + rf * np.sin(th)
        rad = np.full(NDOT, 2.6)
        if t > T_GOODBYE:
            # release sweeps round the ring from the bottom, clockwise
            order = ((th - np.pi / 2) % (2 * np.pi)) / (2 * np.pi)
            u = np.clip((t - T_GOODBYE - order * 1.1) / 1.3, 0, 1)
            ue = M.cubic_out(u)
            x = x + (x - CX) * 0.18 * ue
            y = y - 70.0 * ue + (y - yv) * 0.18 * ue
            inten = inten * (1 - M.smoothstep(u)) * (1 + 0.8 * np.exp(-u / 0.12) * (u > 0))
            rad = rad * (1 - 0.5 * ue)
        for i in range(NDOT):
            if inten[i] > 1e-3:
                rows.append([x[i], y[i], inten[i], rad[i]])
    if not rows:
        return np.zeros((0, 4)), 1.0
    return np.array(rows, float), 1.0


# ---------------------------------------------------------------- lines
def lines(t):
    segs = []
    yv = float(Y_VOICE(t))
    yl = float(Y_LIST(t))
    # living voice: solid rippling ring
    if t < T_FUNERAL:
        th = np.linspace(0, 2 * np.pi, 361)
        r = wave(th, t) * R
        segs.append(_poly(CX + r * np.cos(th), yv + r * np.sin(th), 0.85, 1.6))
    # fragments: the ring's shape frozen at death, carried out to the orbit and back
    for k in range(NARC):
        st = _frag_state(k, t)
        if st is None:
            continue
        rr, rot, inten = st
        if inten <= 1e-3:
            continue
        th = _arc_angles(k)
        shape = wave(th, T_FUNERAL)
        r = shape * rr
        segs.append(_poly(CX + r * np.cos(th + rot), yv + r * np.sin(th + rot), inten, 1.5))
    # original outline the copy locks onto
    ol = M.window(t, T_AI, T_IMITATE + 0.9, 0.8) * 0.22
    if ol > 1e-3:
        th = np.linspace(0, 2 * np.pi, 361)
        r = wave(th, t) * R
        segs.append(_poly(CX + r * np.cos(th), yv + r * np.sin(th), ol, 1.0))
    # the line between copy and listener: drawn up to "consent", thins while apart
    dl = M.ramp(t, T_CAMBRIDGE, T_CONSENT - T_CAMBRIDGE, M.cubic_in_out)
    if dl > 0:
        y0, y1 = yv + R * 1.08, yl - RL - 6
        apart = (yl - yv - 400.0) / 150.0
        li = 0.32 * (1 - 0.6 * apart) * (1 - M.ramp(t, T_GOODBYE, 0.9))
        li += 0.25 * np.exp(-max(t - T_CONSENT, 0) / 0.3) * (t > T_CONSENT)
        if li > 1e-3:
            segs.append(np.array([[CX, y0, CX, y0 + (y1 - y0) * dl, li, -(0.9 - 0.4 * apart)]]))
    # listener
    rl = RL + 1.5 * np.sin(2 * np.pi * t / 3.2) * relax(t)
    segs.append(_ring_lines(CX, yl, rl, 0.7 * list_glow(t) * (1 + 0.15 * relax(t)), 1.3, n=120))
    for a in ARRIVALS:
        age = t - a
        if age < 0:
            continue
        fade = 0.5 ** (age / RING_HALF)
        if fade < 0.04:
            continue
        flash = np.exp(-age / 0.25)
        newer = sum(1 for b in ARRIVALS if a < b <= t)
        rx = relax(t)
        rr = RL + 9.0 * (1 + min(newer, 6)) * M.ramp(age, 0, 0.4, M.cubic_out) * (1 - rx)
        segs.append(_ring_lines(CX, yl, rr, (0.48 * fade + 0.6 * flash) * list_glow(t) * (1 - rx),
                                1.0, n=120))
    # pulses
    for te, kind in PULSES:
        u = (t - te) / TRAVEL
        if not (0 <= u <= 1):
            continue
        ue = M.cubic_in_out(u)
        if kind == "v":
            c_y, r0, r1, down = yv, R * 1.02, (yl - RL) - yv, 1
        else:
            c_y, r0, r1, down = yl, RL, yl - (yv + R), -1
        rr = r0 + (r1 - r0) * ue
        span = 0.55 * (1 - 0.6 * ue) * (R / rr) ** 0.5
        th = np.linspace(-span, span, 40) + down * np.pi / 2
        taper = np.cos(np.linspace(-np.pi / 2, np.pi / 2, 40)) ** 2
        inten = 0.65 * np.sin(np.pi * u) ** 0.4
        x, y = CX + rr * np.cos(th), c_y + rr * np.sin(th)
        p = _poly(x, y, 1.0, 1.4)
        p[:, 4] = inten * 0.5 * (taper[:-1] + taper[1:])
        segs.append(p)
    if not segs:
        return np.zeros((0, 6))
    return np.concatenate(segs)


CONTACT_T = [0.0, 2.4, 4.5, 6.6, 10.0, 14.5, 19.5, 23.4, 25.0, 28.2, 30.9, 33.4, 38.0, 40.9, 41.6, 43.8]
BEATS = [(T_NAME, 0.5), (T_FUNERAL, 1.0, 0), (T_WENT, 0.6), (T_IMITATE, 1.0),
         (T_CONSENT, 0.5), (T_DIFFERENT, 0.7), (T_AGREED, 0.7), (T_PAINFUL, 0.8, 0),
         (T_GOODBYE, 1.0)]
