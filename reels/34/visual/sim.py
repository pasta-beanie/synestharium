"""sim.py: reel 34, Are You Adapting or Disappearing? See brief.md.

Vocabulary (same look everywhere):
  ring    a closed line whose lobe count is its shape. Self = brightest, 3 lobes.
  path    faint dotted line between rings: the relationship / circuit.
  pulse   bright head + trail + a tiny ghost of the sender's shape.
  rule    when a pulse lands, the receiver's lobes ease toward the sender's shape.

Pure function of t. dots(t) -> (array[N,4] x, y, intensity, radius px, gain).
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
F = np.array([540.0, 790.0])
SCALE = 0.8
NK = 8          # lobe counts 0..7
AMP = 0.13      # lobe amplitude as a fraction of radius

CONTACT_T = [0.0, 1.0, 2.2, 4.5, 6.0, 7.5, 9.0, 11.0, 15.6, 18.8, 21.5, 26.0,
             28.4, 29.4, 30.5, 33.0, 36.6, 38.8, 41.5, 45.0, 47.5, 50.0,
             51.5, 53.5, 57.8, 60.2, 62.6, 65.5]


# ---------------------------------------------------------------- helpers
def sm(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * x * (x * (x * 6 - 15) + 10)


def ramp(t, a, b):
    return float(sm((t - a) / (b - a)))


def lerp(a, b, u):
    return a + (b - a) * u


def keys(t, kf):
    """Eased piecewise interpolation over [(time, value), ...]."""
    if t <= kf[0][0]:
        return np.asarray(kf[0][1], float)
    for (t0, v0), (t1, v1) in zip(kf, kf[1:]):
        if t <= t1:
            return lerp(np.asarray(v0, float), np.asarray(v1, float), ramp(t, t0, t1))
    return np.asarray(kf[-1][1], float)


def onehot(k, a=1.0):
    v = np.zeros(NK)
    v[k] = a
    return v


def polar(deg, r, c=(0.0, 0.0)):
    a = math.radians(deg)
    return (c[0] + r * math.cos(a), c[1] + r * math.sin(a))


# ---------------------------------------------------------------- nodes
# offsets from F (unscaled). Each node: base lobe k, radius keys, pos keys, alpha keys.
S1R = 330.0
STICK = (-260.0, 280.0)
LC = (0.0, -130.0)     # loop centre (scenes 3-5)
RL = 330.0
ANG = {"self": 90.0, "a": 150.0, "b": 210.0, "d": 270.0, "e": 330.0, "c": 30.0}


def loop_pos(n):
    return polar(ANG[n], RL, LC)
PATHN = (260.0, 280.0)
NODES = {
    "self": dict(k=3, R=[(0, 110.0), (44.5, 110.0), (50.3, 46.0), (52.3, 46.0), (54.4, 110.0)], I=1.0, spin=0.10,
                 pos=[(0, (0, 0)), (31.5, (0, 0)), (33.6, loop_pos("self"))], alpha=[(0, 1.0)],
                 Ik=[(44.5, 1.0), (50.3, 0.22), (52.3, 0.22), (54.2, 1.0)]),
    "a": dict(k=2, R=[(0, 55.0)], I=0.55, spin=-0.13,
              pos=[(0, polar(210, S1R)), (8.6, polar(210, S1R)), (10.8, polar(210, 520)),
                   (10.81, STICK), (31.5, STICK), (33.6, loop_pos("a"))],
              alpha=[(0, 1.0), (8.6, 1.0), (10.8, 0.0), (19.6, 0.0), (20.5, 1.0)]),
    "b": dict(k=4, R=[(0, 55.0)], I=0.55, spin=0.09,
              pos=[(0, polar(270, S1R)), (8.6, polar(270, S1R)), (10.8, polar(270, 520)),
                   (10.81, loop_pos("b"))],
              alpha=[(0, 0.0), (1.4, 0.0), (2.4, 1.0), (8.6, 1.0), (10.8, 0.0), (32.4, 0.0), (33.4, 1.0)]),
    "c": dict(k=5, R=[(0, 55.0)], I=0.55, spin=-0.07,
              pos=[(0, polar(330, S1R)), (8.6, polar(330, S1R)), (10.8, polar(330, 520)),
                   (10.81, PATHN), (31.5, PATHN), (33.6, loop_pos("c"))],
              alpha=[(0, 0.0), (2.6, 0.0), (3.6, 1.0), (8.6, 1.0), (10.8, 0.0),
                     (27.3, 0.0), (28.2, 1.0)]),
    "d": dict(k=6, R=[(0, 55.0)], I=0.55, spin=0.06,
              pos=[(0, polar(30, S1R)), (8.6, polar(30, S1R)), (10.8, polar(30, 520)),
                   (10.81, loop_pos("d"))],
              alpha=[(0, 0.0), (4.0, 0.0), (5.0, 1.0), (8.6, 1.0), (10.8, 0.0), (32.8, 0.0), (33.8, 1.0)]),
    "e": dict(k=7, R=[(0, 55.0)], I=0.55, spin=-0.11,
              pos=[(0, polar(150, S1R)), (8.6, polar(150, S1R)), (10.8, polar(150, 520)),
                   (10.81, loop_pos("e"))],
              alpha=[(0, 0.0), (4.0, 0.0), (5.0, 1.0), (8.6, 1.0), (10.8, 0.0), (33.1, 0.0), (34.1, 1.0)]),
}


def node_pos(n, t):
    return keys(t, NODES[n]["pos"])


def node_alpha(n, t):
    return float(keys(t, NODES[n]["alpha"]))


# ---------------------------------------------------------------- pulses + shape events
# pulse: (src, dst, t0, t1, w, dur, kind, extra)   kind 'line' | 'arc'
PULSES = [
    ("a", "self", -0.6, 1.7, 0.85, 0.7, "line", None),
    ("b", "self", 2.4, 3.9, 0.85, 0.6, "line", None),
    ("c", "self", 3.8, 5.1, 0.85, 0.6, "line", None),
    ("d", "self", 5.6, 6.8, 0.6, 0.6, "line", None),
    ("e", "self", 5.6, 6.8, 0.6, 0.6, "line", None),
    ("self", "a", 28.94, 29.36, 0.15, 0.5, "line", None),
    ("a", "c", 29.36, 29.70, 0.15, 0.5, "line", None),
    ("c", "self", 29.70, 30.30, 0.12, 0.6, "line", None),
    ("self", "a", 30.30, 31.20, 0.15, 0.6, "line", None),
    ("self", "a", 22.4, 23.7, 0.12, 0.6, "line", None),
    ("a", "self", 24.6, 25.9, 0.12, 0.6, "line", None),
    # scene 3: the loop, both directions; skill / care / survived
    ("self", "c", 32.8, 34.0, 0.2, 0.6, "arc", -1),
    ("d", "b", 33.6, 34.8, 0.2, 0.6, "arc", -1),
    ("e", "d", 34.8, 36.2, 0.2, 0.6, "arc", -1),
    ("a", "self", 35.2, 36.3, 0.55, 0.5, "arc", -1),
    ("c", "self", 36.0, 37.06, 0.55, 0.5, "arc", 1),
    ("b", "self", 36.9, 38.5, 0.6, 0.5, "arc", -1),
    ("b", "d", 37.9, 39.3, 0.2, 0.6, "arc", 1),
    ("self", "a", 38.9, 40.1, 0.25, 0.6, "arc", 1),
    # scene 4: both directions, then only inbound
    ("self", "c", 40.5, 41.8, 0.25, 0.6, "arc", -1),
    ("self", "a", 40.5, 41.8, 0.25, 0.6, "arc", 1),
    ("d", "self", 40.9, 42.7, 0.5, 0.5, "arc", 1),
    ("e", "b", 41.6, 43.0, 0.2, 0.6, "arc", 1),
]
_IN = [("a", 44.6, .65), ("c", 45.2, .65), ("b", 45.8, .65), ("e", 46.3, .65), ("d", 46.8, .65),
       ("a", 47.3, .6), ("c", 47.8, .5), ("e", 48.3, .4), ("b", 48.8, .25), ("d", 49.3, .15),
       ("a", 50.5, 0.0), ("c", 51.1, 0.0)]
for _src, _t1, _w in _IN:
    _d = ANG[_src] - 90.0
    _dir = -1 if (_d % 360) < 180 else 1
    _dist = min(_d % 360, (-_d) % 360)
    PULSES.append((_src, "self", _t1 - (0.7 + 0.5 * _dist / 180), _t1, _w, 0.35, "arc", _dir))
PULSES += [
    # scene 5: self answers; the loop runs both ways
    ("d", "b", 53.4, 55.0, 0.2, 0.7, "arc", -1),
    ("e", "c", 55.4, 57.0, 0.2, 0.7, "arc", 1),
    ("self", "a", 56.6, 57.8, 0.3, 0.6, "arc", 1),
    ("a", "self", 58.8, 59.95, 0.35, 0.6, "arc", -1),
    ("b", "d", 59.0, 60.6, 0.2, 0.7, "arc", 1),
    ("self", "a", 60.9, 62.1, 0.55, 0.8, "arc", 1),
    ("c", "e", 61.0, 62.6, 0.2, 0.7, "arc", -1),
]
# non-pulse events on a ring: (ring, T, target vector, w, dur)
EXTRA = [
    ("self", 7.7, onehot(3), 0.35, 0.8),
    ("self", 10.6, onehot(3), 0.55, 3.5),
    ("self", 48.4, np.zeros(NK), 1.0, 1.9),
    ("self", 52.3, onehot(3), 1.0, 1.6),
]
# ripple-only flashes: (ring, T, strength)
RIPPLES = [("self", 28.94, 0.6)]


def _build_events():
    ev = {n: [] for n in NODES}
    for n, T, tgt, w, d in EXTRA:
        ev[n].append((T, tgt, w, d))
    order = sorted(range(len(PULSES)), key=lambda i: PULSES[i][3])
    targets = [None] * len(PULSES)
    for i in order:
        src, dst, t0, t1, w, d, _, _ = PULSES[i]
        for n in ev:
            ev[n].sort(key=lambda e: e[0])
        targets[i] = shape(src, t0, ev)
        ev[dst].append((t1, targets[i], w, d))
    for n in ev:
        ev[n].sort(key=lambda e: e[0])
    return ev, targets


def shape(n, t, ev=None):
    ev = EVENTS if ev is None else ev
    c = onehot(NODES[n]["k"])
    for T, tgt, w, d in ev[n]:
        if T > t:
            break
        c = lerp(c, tgt, w * ramp(t, T, T + d))
    return c


EVENTS = None
EVENTS, PTARGET = _build_events()


def landed(n, t):
    """Ripple strength on ring n from pulses that just landed."""
    s = 0.0
    for (src, dst, t0, t1, w, d, _, _) in PULSES:
        if dst == n and t1 <= t < t1 + 2.0:
            s += max(w, 0.35) * math.exp(-(t - t1) / 0.35)
    for m, T, k in RIPPLES:
        if m == n and T <= t < T + 2.0:
            s += k * math.exp(-(t - T) / 0.35)
    return s


# ---------------------------------------------------------------- drawing
def ring_dots(center, R, c, rot, I, wob_t, ghost=False):
    circ = 2 * math.pi * R
    n = max(24, int(circ / (2.2 if ghost else 1.3)))
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    k = np.arange(NK)[:, None]
    lob = (c[:, None] * np.cos(k * (th[None, :] - rot))).sum(0)
    r = R * (1 + AMP * lob + 0.012 * np.sin(3 * th + wob_t * 1.7) * (not ghost))
    x = center[0] + r * np.cos(th)
    y = center[1] + r * np.sin(th)
    rad = 0.9 if ghost else 1.25
    return np.stack([x, y, np.full(n, I), np.full(n, rad)], 1)


def line_dots(p0, p1, I, spacing=9.0, u0=0.0, u1=1.0):
    L = float(np.hypot(*(p1 - p0)))
    n = max(2, int(L * (u1 - u0) / spacing))
    u = np.linspace(u0, u1, n)
    x = p0[0] + (p1[0] - p0[0]) * u
    y = p0[1] + (p1[1] - p0[1]) * u
    return np.stack([x, y, np.full(n, I), np.full(n, 0.9)], 1)


def edge_ends(n0, n1, t):
    p0, p1 = node_pos(n0, t), node_pos(n1, t)
    dvec = p1 - p0
    nrm = dvec / max(float(np.hypot(*dvec)), 1e-6)
    R0 = float(keys(t, NODES[n0]["R"])) * 1.18
    R1 = float(keys(t, NODES[n1]["R"])) * 1.18
    return p0 + nrm * R0, p1 - nrm * R1


# edges drawn as paths: (n0, n1, sweep_t0, sweep_t1, fade_t0, fade_t1)
EDGES = [
    ("self", "a", 27.9, 28.5, 31.5, 32.6),
    ("a", "c", 28.3, 28.9, 31.5, 32.6),
    ("c", "self", 28.7, 29.3, 31.5, 32.6),
]


def boundary_dots(t):
    """Scene 2: where does the self begin? A dotted circle that steps outward, then breaks."""
    if not (15.0 <= t <= 29.2):
        return None
    R = float(keys(t, [(15.0, 150.0), (18.1, 150.0), (18.9, 235.0), (20.2, 235.0), (21.3, 382.0)]))
    sweep = ramp(t, 15.0, 16.4)
    brk = ramp(t, 27.8, 29.1)
    n = int(2 * math.pi * R / 9.0)
    th = -math.pi / 2 + np.linspace(0, 2 * math.pi * sweep, n)
    R *= 1 + 0.025 * math.sin(t * 1.3)
    th = th + 0.05 * t
    rr = R + 70.0 * brk * (0.6 + 0.4 * np.sin(th * 5 + 1.3))
    c = node_pos("self", t)
    I = 0.26 * (1 - brk)
    return np.stack([c[0] + rr * np.cos(th), c[1] + rr * np.sin(th),
                     np.full(n, I), np.full(n, 1.0)], 1)


def pulse_point(i, u, t):
    src, dst, t0, t1, w, d, kind, ex = PULSES[i]
    p0, p1 = node_pos(src, t), node_pos(dst, t)
    if kind == "line":
        a, b = edge_ends(src, dst, t)
        return a + (b - a) * u
    sgn = ex
    o0 = math.degrees(float(keys(t, NODES[src]["R"])) * 1.18 / RL)
    o1 = math.degrees(float(keys(t, NODES[dst]["R"])) * 1.18 / RL)
    delta = ((ANG[dst] - ANG[src]) * sgn) % 360
    th = ANG[src] + sgn * (o0 + (delta - o0 - o1) * u)
    return np.array(polar(th, RL, LC))


def gap(t):
    return float(keys(t, [(49.6, 0.0), (50.9, 1.0), (52.6, 1.0), (55.0, 0.0)]))


def loop_vis(th_deg, t):
    """Visibility of the loop at angle th: the gap near self opens in scene 4."""
    g = gap(t)
    dd = np.abs(((np.asarray(th_deg) - 90.0 + 180) % 360) - 180)
    return 1.0 - g * (1 - sm((dd - 30.0) / 22.0))


def loop_dots(t):
    sw = ramp(t, 32.0, 34.3)
    if sw <= 0:
        return None
    n = int(2 * math.pi * RL / 9.0)
    th = np.linspace(-180, 180, n, endpoint=False) * sw + 90.0
    keep = np.ones(n, bool)
    for m in ANG:
        if node_alpha(m, t) > 0.05:
            o = math.degrees(float(keys(t, NODES[m]["R"])) * 1.25 / RL)
            dd = np.abs(((th - ANG[m] + 180) % 360) - 180)
            keep &= dd > o
    th = th[keep]
    x, y = np.array(polar(0, 0, LC))[:, None] + RL * np.stack([np.cos(np.radians(th)), np.sin(np.radians(th))])
    I = 0.3 * loop_vis(th, t)
    return np.stack([x, y, I, np.full(len(th), 0.95)], 1)


def pulse_dots(i, t):
    src, dst, t0, t1, w, d, kind, ex = PULSES[i]
    if not (t0 <= t <= t1 + 0.25):
        return None
    u = float(sm((t - t0) / (t1 - t0)))
    fade = 1.0 - ramp(t, t1, t1 + 0.25)
    fade *= ramp(t, t0, t0 + 0.2) if t0 > 0 else 1.0
    out = []
    for j in range(16):
        uj = u - j * 0.012
        if uj < 0:
            break
        p = pulse_point(i, uj, t)
        out.append([p[0], p[1], 1.6 * fade * (1 - j / 16) ** 1.5, 2.6 - j * 0.1])
    if kind == "arc":
        hp = pulse_point(i, u, t)
        ang = math.degrees(math.atan2(hp[1] - LC[1], hp[0] - LC[0]))
        fade *= float(loop_vis(ang, t)) ** 2
        for o in out:
            o[2] *= float(loop_vis(ang, t)) ** 2
    head = pulse_point(i, u, t)
    g = ring_dots(head, 15.0, PTARGET[i], t * 0.6, 0.45 * fade, t, ghost=True)
    return np.concatenate([np.array(out).reshape(-1, 4), g], 0)


def dots(t):
    parts = []
    # paths (scene 1: spokes to self)
    for n in ("a", "b", "c", "d", "e"):
        al = node_alpha(n, t)
        if al > 0.01 and t < 11.0:
            p0, p1 = edge_ends(n, "self", t)
            parts.append(line_dots(p0, p1, 0.2 * al))
    for n0, n1, s0, s1, f0, f1 in EDGES:
        sw = ramp(t, s0, s1)
        fa = 1 - ramp(t, f0, f1)
        if sw > 0.01 and fa > 0.01:
            p0, p1 = edge_ends(n0, n1, t)
            parts.append(line_dots(p0, p1, 0.22 * fa, u1=sw))
    ld = loop_dots(t)
    if ld is not None:
        parts.append(ld)
    bd = boundary_dots(t)
    if bd is not None:
        parts.append(bd)
    # rings
    for n, nd in NODES.items():
        al = node_alpha(n, t)
        if al < 0.01:
            continue
        rip = landed(n, t)
        R = float(keys(t, nd["R"])) * (1 + 0.05 * rip)
        I = nd["I"] * al * (1 + 0.8 * rip) * 0.32 * float(keys(t, nd.get("Ik", [(0, 1.0)])))
        parts.append(ring_dots(node_pos(n, t), R, shape(n, t), nd["spin"] * t, I, t))
    # pulses
    for i in range(len(PULSES)):
        pd = pulse_dots(i, t)
        if pd is not None:
            parts.append(pd)
    d = np.concatenate(parts, 0)
    d[:, :2] = F + SCALE * d[:, :2]
    return d, 1.0
