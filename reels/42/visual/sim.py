"""sim.py: reel 42, Can the Universe Compute Without a Computer? See brief.md.

Vocabulary (same look everywhere):
  field    ~1,700 silver dots on a hex lattice in a disc; brightness = wave amplitude
  bead     a white bead running into the disc: A = one bead (upper port), B = two (lower)
  probe    a small ring of dots at 16 fixed points; its centre glows with local energy
  readout  lines from every probe to a node under the disc; a needle on a half-arc with
           two marks: one dot (A came last, left) and two dots (B came last, right)

The physics and the trained readout are in field.py (precomputed, cached). The needle is
tanh of the trained readout on the live probe features, gated by the energy left and
smoothed by a spring: it is computed, never animated toward an answer.
dots(t) -> (array[N,4] x, y, intensity, radius in full-res px, gain); lines(t) -> [M,6].
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REEL = HERE.parent
sys.path.insert(0, str(HERE))
import field as F  # noqa: E402

TIMING = json.loads((REEL / "_build" / "timing.json").read_text())
W, H = TIMING["width"], TIMING["height"]
DUR = TIMING["visual_s"]
FPS_DATA = F.FPS
CX, CY = 540.0, 815.0                   # disc centre on screen
GAIN = 1.5                              # brighter overall (Ben, preview 1)
NODE = np.array([0.0, 375.0])           # readout node, scene units (screen y 1190)
ARC_R = 92.0
MARK_DEG = 55.0


def ss(a, b, t):
    """smoothstep from a to b"""
    x = np.clip((t - a) / (b - a), 0.0, 1.0)
    return x * x * (3 - 2 * x)


def window(t, a_in, b_in, a_out=None, b_out=None):
    v = ss(a_in, b_in, t)
    if a_out is not None:
        v *= 1 - ss(a_out, b_out, t)
    return v


# ----------------------------------------------------------------------------- lattice

def hex_lattice(spacing, radius):
    pts = []
    rows = int(radius / (spacing * 0.866)) + 1
    for r in range(-rows, rows + 1):
        y = r * spacing * 0.866
        off = (r % 2) * spacing / 2
        n = int(radius / spacing) + 2
        for c in range(-n, n + 1):
            x = c * spacing + off
            if x * x + y * y <= radius * radius:
                pts.append((x, y))
    return np.array(pts)


LAT = hex_lattice(11.5, 246.0)
_sp = hex_lattice(23.0, 246.0)                    # every other lattice point, for the wide view
SPARSE = np.unique(np.argmin(np.hypot(*(LAT[:, None, :] - _sp[None, :, :]).transpose(2, 0, 1)), axis=0))
Z = F.precompute(DUR, LAT)
FIELD, RAIN, PE = Z["field"], Z["rain"].astype(np.float32), Z["pe"]
A0 = float(np.percentile(np.abs(FIELD[:int(6 * FPS_DATA)]), 97.0))       # brightness scale
PE0 = float(np.percentile(PE[int(10 * FPS_DATA):int(45 * FPS_DATA)], 98.0))

# recurrent links: a fixed sparse set of neighbouring pairs
_rng = np.random.default_rng(3)
_d = np.hypot(*(LAT[:, None, :] - LAT[None, :, :]).transpose(2, 0, 1))
_pairs = np.argwhere((_d > 1) & (_d < 12.5))
_pairs = _pairs[_pairs[:, 0] < _pairs[:, 1]]
LINKS = _pairs[_rng.choice(len(_pairs), 650, replace=False)]

# ----------------------------------------------------------------------------- timeline

INPUTS = F.timeline_inputs()             # (kind, injection time)
BEAD_TRAVEL = 0.6
RIG_OFF = (47.9, 48.9)                    # "establish": the rig fades
RIG_BACK = (54.2, 54.7)                   # scene 5: the rig returns for one answer
RIG_GONE = (57.4, 58.4)
NEEDLE_RUNS = [(29.64, RIG_OFF[0]), (54.75, RIG_GONE[1])]

# needle: spring-smoothed, gated readout; restarts at 0 each time it's revealed
_target = Z["raw"] * Z["gate"]
NEEDLE = np.zeros_like(_target)
for a, b in NEEDLE_RUNS:
    k0, k1 = int(a * FPS_DATA), min(len(_target), int(b * FPS_DATA) + 1)
    run = F.spring(_target, k0, omega=3.0)
    NEEDLE[k0:k1] = run[k0:k1]


def camera(t):
    """zoom out for scene 5 and back"""
    z = ss(48.3, 50.6, t) * (1 - ss(57.6, 60.6, t))
    return 1.0 - 0.58 * z, z


def to_screen(p, s):
    p = np.asarray(p, float)
    return np.c_[CX + s * p[..., 0], CY + s * p[..., 1]] if p.ndim > 1 else np.array([CX + s * p[0], CY + s * p[1]])


def sample(arr, t):
    """linear interpolation of a per-frame array at time t"""
    x = np.clip(t * FPS_DATA, 0, len(arr) - 1.001)
    k = int(x); f = x - k
    return arr[k] * (1 - f) + arr[k + 1] * f


def field_intensity(u):
    a = np.clip(np.abs(u) / A0, 0, 1.6)
    return 0.035 + 1.2 * a ** 0.9         # darker floor, steeper ramp: more contrast


# ----------------------------------------------------------------------------- beats

def _landings():
    """When the needle settles on each answer (for the sound): from each reveal and each input
    while the needle shows, the first moment it reaches 0.6 on the side it holds 2.5 s later."""
    starts = [a for a, b in NEEDLE_RUNS] + [ti + 0.3 for k, ti in INPUTS
                                            if any(a < ti < b - 2 for a, b in NEEDLE_RUNS)]
    out = []
    for a in sorted(starts):
        k0 = int(a * FPS_DATA)
        seg = NEEDLE[k0:k0 + int(4 * FPS_DATA)]
        ref = NEEDLE[min(len(NEEDLE) - 1, k0 + int(2.5 * FPS_DATA))]
        if abs(ref) < 0.5 or len(seg) == 0:
            continue
        hits = np.nonzero(seg * np.sign(ref) >= 0.6)[0]
        if len(hits):
            out.append((round(a + hits[0] / FPS_DATA, 2), 1.0, 5 if ref > 0 else 4))
    return out


BEATS = ([(12.0, 0.8, 0), (14.02, 0.7, 4)]
         + [(t, 0.85, 0 if k == "A" else 2) for k, t in INPUTS if t > 20]
         + [(48.76, 0.7, 1)] + _landings())
BEATS = sorted({round(float(t), 2): (round(float(t), 2), float(a), p) for t, a, p in BEATS}.values())

CONTACT_T = [0.0, 1.5, 4.0, 7.0, 9.5, 11.6, 12.4, 13.8, 14.6, 18.0, 22.3, 24.0, 26.5, 29.0,
             30.5, 32.0, 34.2, 35.5, 37.5, 41.0, 45.5, 48.0, 50.5, 53.0, 55.3, 56.5, 59.0,
             61.5, 63.5, DUR - 0.05]


# ----------------------------------------------------------------------------- drawing

def port_geom(kind):
    edge = F.PORT[kind]
    out = edge / np.hypot(*edge)
    start = edge + out * 120.0
    return start, edge


def rig_alpha(t):
    """ports, probes, readout lines, arc"""
    return window(t, 0, 0.001, *RIG_OFF) + window(t, *RIG_BACK, *RIG_GONE)


def dots(t):
    s, z = camera(t)
    parts = []

    # field (the wide view crossfades to every other dot so seven discs stay legible)
    u = sample(FIELD, t)
    inten = field_intensity(u)
    pos = to_screen(LAT, s)
    parts.append(np.c_[pos, inten * (1 - z), np.full(len(LAT), 2.3)])
    if z > 0.001:
        parts.append(np.c_[pos[SPARSE], inten[SPARSE] * z, np.full(len(SPARSE), 2.3)])
        # other discs: rain fields at different times, no rig
        for k in range(6):
            ang = np.deg2rad(30 + 60 * k)
            c = np.array([560 * np.cos(ang), 560 * np.sin(ang)])
            ur = sample(RAIN, (t - 3.1 * (k + 1)) % (DUR - 0.1))[SPARSE]
            ii = field_intensity(ur) * z * 0.8
            parts.append(np.c_[to_screen(LAT[SPARSE] + c, s), ii, np.full(len(SPARSE), 2.3)])

    ra = rig_alpha(t)
    # beads
    for kind, ti in INPUTS:
        times = [ti] if kind == "A" else [ti - 0.12, ti]
        start, edge = port_geom(kind)
        for tb in times:
            x = (t - (tb - BEAD_TRAVEL)) / BEAD_TRAVEL
            if 0 <= x <= 1.0:
                e = x * x * (3 - 2 * x)
                p = start + (edge - start) * e
                parts.append(np.array([[*to_screen(p, s), 1.6, 6.0]]))

    # probes: rings grow at "answer", centres glow with local energy
    grow = ss(13.3, 13.9, t)
    pa = ra * grow
    if pa > 0.001:
        pe = np.clip(sample(PE, t) / PE0, 0, 1.5)
        ring_a = np.linspace(0, 2 * np.pi, 10, endpoint=False)
        for i, (px, py) in enumerate(F.PROBES):
            c = to_screen((px, py), s)
            rr = 7.0 * grow * s
            ring = np.c_[c[0] + rr * np.cos(ring_a), c[1] + rr * np.sin(ring_a)]
            parts.append(np.c_[ring, np.full(10, 0.8 * pa), np.full(10, 1.3)])
            parts.append(np.array([[*c, pa * (0.25 + 1.1 * pe[i] ** 0.7), 2.8]]))

    # readout node and answer marks
    ma = ra * ss(13.9, 14.3, t)
    if ma > 0.001:
        node = to_screen(NODE, s)
        parts.append(np.array([[*node, 1.1 * ma, 4.5]]))
        for sign, n in ((-1, 1), (1, 2)):
            ang = np.deg2rad(sign * MARK_DEG)
            d = np.array([np.sin(ang), -np.cos(ang)])
            perp = np.array([d[1], -d[0]])
            base = node + (ARC_R + 20) * d * s
            offs = [0.0] if n == 1 else [-7.0, 7.0]
            for o in offs:
                q = base + perp * o * s
                parts.append(np.array([[*q, 1.2 * ma, 4.2]]))
    return np.concatenate(parts).astype("f4"), 1.0


def lines(t):
    s, z = camera(t)
    out = []
    ra = rig_alpha(t)

    # ports draw in at "enters" (11.28); in scene 5 only A returns
    pd = ss(11.28, 11.8, t)
    for kind in ("A", "B"):
        a = ra * pd if not (t > RIG_OFF[1] and kind == "B") else 0.0
        if a > 0.001:
            start, edge = port_geom(kind)
            end = start + (edge - start) * pd
            p0, p1 = to_screen(start, s), to_screen(end, s)
            out.append([*p0, *p1, 0.8 * a, 1.1])

    # recurrent links at "recurrent" (23.08)
    la = window(t, 23.08, 24.6, *RIG_OFF)
    if la > 0.001:
        u = np.abs(sample(FIELD, t)) / A0
        lp = to_screen(LAT, s)
        i, j = LINKS[:, 0], LINKS[:, 1]
        inten = la * (0.04 + 0.55 * np.clip((u[i] + u[j]) / 2, 0, 1))
        out.extend(np.c_[lp[i], lp[j], inten, np.full(len(i), 0.45)].tolist())

    # readout lines draw from each probe into the node at "read" (13.54-14.02)
    rd = ss(13.54, 14.02, t)
    if ra * rd > 0.001:
        node = to_screen(NODE, s)
        lit = ss(29.64, 30.3, t)
        pe = np.clip(sample(PE, t) / PE0, 0, 1)
        for i, p in enumerate(F.PROBES):
            p0 = to_screen(p, s)
            p1 = p0 + (node - p0) * rd
            inten = ra * (0.08 + lit * 0.7 * pe[i] ** 0.7)
            out.append([*p0, *p1, inten, 0.5])
        # arc
        aa = ra * ss(13.9, 14.3, t)
        angs = np.deg2rad(np.linspace(-70, 70, 29))
        pts = np.c_[node[0] + ARC_R * s * np.sin(angs), node[1] - ARC_R * s * np.cos(angs)]
        for a0, a1 in zip(pts[:-1], pts[1:]):
            out.append([*a0, *a1, 0.55 * aa, 0.9])

    # needle: shown only while a trained readout is running
    na = sum(window(t, a, a + 0.35, b - 1.0, b) for a, b in NEEDLE_RUNS)
    if na > 0.001:
        node = to_screen(NODE, s)
        v = float(sample(NEEDLE, t))
        ang = np.deg2rad(np.clip(v, -1.1, 1.1) * MARK_DEG)
        tip = node + (ARC_R - 8) * s * np.array([np.sin(ang), -np.cos(ang)])
        out.append([*node, *tip, 1.25 * na, 2.0])

    return np.array(out, "f4").reshape(-1, 6) if out else np.zeros((0, 6), "f4")
