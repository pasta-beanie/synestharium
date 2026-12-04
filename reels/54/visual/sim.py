"""sim.py: reel 54, You Are Both the Prisoner and the Architect. See brief.md.

Vocabulary (same look everywhere):
  dot    bright point with a soft halo, drifting inside its cell: a person
  wall   arcs and spokes of a radial city plan; a heavy wall is a hatched double line
  push   short bright stroke from a dot into a wall; the wall dents where it lands
         (light walls yield and stay dented, heavy walls bounce back unless pushed together)
  bond   fine line drawing itself from dot to dot: acting with others

Plan (world units, outer wall radius 1): centre cell (ring 0, 6 heavy arcs), ring of 6
cells (ring 1, light), ring of 12 cells (ring 2, heavy outer wall). Angles in degrees,
math convention (90 = up). The whole plan turns 60 deg over the reel, so the 6-fold centre
cell is identical at both ends of the loop. Pure function of t.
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
CX = W / 2
D2R = np.pi / 180
SCALE = 0.64
U = SCALE * 540.0                 # px per world unit at zoom 1
R_BASE = (0.34, 0.66, 1.0)
Z_CLOSE = 2.55                    # centre-cell close-up (ring 0 at about 300 px)
Y_OPEN, Y_MAIN = 970.0, 830.0     # screen y of the plan centre: opening / main layout
TITLE_UNTIL = TIMING["title_until_s"]


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def wt(word, after=0.0, end=False):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["e"] if end else x["s"]
    raise KeyError(word)


# ---------------------------------------------------------------- helpers
def ss(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def track(keys, t):
    """Eased keyframes [(t, v), ...]: holds outside, smoothstep between keys."""
    v = float(keys[0][1])
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t >= a:
            v = va + (vb - va) * float(ss((t - a) / (b - a))) if b > a else vb
    return v


def bump(t, tc, rise=0.25, fall=0.8):
    """0 -> 1 at tc (smooth), then exponential decay."""
    if t < tc:
        return float(ss((t - (tc - rise)) / rise))
    return float(np.exp(-(t - tc) / fall))


def wrapd(a):
    return (a + 180.0) % 360.0 - 180.0


# ---------------------------------------------------------------- key times
T_YOU = wt("you", after=2.0)                  # 2.06, the ring closes
T_SHAPED = wt("shaped")
T_SOCIAL = wt("social")
T_INFL = wt("influence")
T_OTHERS = wt("others")
T_TOGETHER = wt("together")
T_PERSONAL = wt("personal")
T_IMAGINE = wt("imagine")
T_QUESTION = wt("question")
T_WORKLOAD = wt("workload")
T_PRIVATE = wt("private")
T_STAFF = wt("staff")
T_SHARED = wt("shared")
T_CONDITIONS = wt("conditions")
T_NEVER = wt("never")
T_GUARANTEED = wt("guaranteed", end=True)
T_MURAKAMI = wt("murakamis")
T_INTERNAL = wt("internal")
T_METAPHOR = wt("metaphor")
T_SUFFERING = wt("suffering")
T_ILLNESS = wt("illness")
T_OPPRESSION = wt("oppression")
T_PERHAPS = wt("perhaps")
T_FINDING = wt("finding")
T_WITH = wt("with", after=49.0)
T_WHOM = wt("whom")
T_WHICH = wt("which")
T_WALL2 = wt("wall", after=51.0)
T_MORE = wt("more", after=52.0)

# ---------------------------------------------------------------- plan topology
ARCS = []                                      # (ring, a0, a1, heavy)
for j in range(6):
    ARCS.append((0, 90 + j * 60, 150 + j * 60, True))
for j in range(12):
    ARCS.append((1, 105 + j * 30, 135 + j * 30, False))
for j in range(12):
    ARCS.append((2, 105 + j * 30, 135 + j * 30, True))
SPOKES = [(0, 1, 90 + j * 60) for j in range(6)] + [(1, 2, 105 + j * 30) for j in range(12)]

DOTS = [(0, 0.0)] + [(1, 120.0 + j * 60) for j in range(6)] + [(2, (90.0 + j * 30) % 360) for j in range(12)]


def did(layer, ang):
    for i, (l, a) in enumerate(DOTS):
        if l == layer and abs(wrapd(a - ang)) < 1e-6:
            return i
    raise KeyError((layer, ang))


_rng = np.random.default_rng(54)
DRIFT = _rng.uniform(0, 2 * np.pi, (len(DOTS), 4))
DRIFT_N = _rng.integers(2, 6, (len(DOTS), 2))   # whole cycles per reel: drift loops


# ---------------------------------------------------------------- events
class Dent:
    """Radial bump on ring k at plan angle ang (deg): amp world units (+ = outward)."""

    def __init__(self, k, ang, amp, tl, sig=16.0, mode="bounce", rise=0.22, hold=0.0,
                 fall=0.5, release=None, rel_dur=1.5):
        self.k, self.ang, self.amp, self.tl, self.sig = k, ang, amp, tl, sig
        self.mode, self.rise, self.hold, self.fall = mode, rise, hold, fall
        self.release, self.rel_dur = release, rel_dur

    def env(self, t):
        if t < self.tl - self.rise:
            return 0.0
        if t < self.tl:
            return float(ss((t - (self.tl - self.rise)) / self.rise))
        u = t - self.tl
        if self.mode == "bounce":                 # springs back with a small overshoot
            e = float(np.exp(-u / self.fall) * np.cos(2 * np.pi * 0.9 * u))
        else:                                     # yields: settles to `hold`
            e = self.hold + (1 - self.hold) * float(np.exp(-u / self.fall))
        if self.release is not None:
            e *= 1.0 - float(ss((t - self.release) / self.rel_dur))
        return e


class Push:
    """Stroke from dot i into ring k at plan angle ang, landing at tl. reach < 1: a push
    that starts and pulls back without landing."""

    def __init__(self, i, k, tl, ang=None, reach=1.0, dur=0.35):
        self.i, self.k, self.tl, self.reach, self.dur = i, k, tl, reach, dur
        self.ang = DOTS[i][1] if ang is None else ang

    def ends(self, t):
        t0 = self.tl - self.dur
        if t < t0 or t > self.tl + 0.6:
            return None
        if self.reach < 1.0:
            u = (t - t0) / (self.dur + 0.6)
            return 0.0, self.reach * float(np.sin(np.pi * np.clip(u, 0, 1)))
        head = float(np.clip((t - t0) / self.dur, 0, 1)) ** 2
        tail = float(ss((t - self.tl) / 0.45))
        return tail, head


class Bond:
    """Line from dot a toward dot b: drawn over [t0, t1] up to `frac`, fades over [t2, t3]."""

    def __init__(self, a, b, t0, t1, t2, t3, frac=1.0):
        self.a, self.b, self.t0, self.t1, self.t2, self.t3, self.frac = a, b, t0, t1, t2, t3, frac


DENTS: list[Dent] = []
PUSHES: list[Push] = []
BONDS: list[Bond] = []

# scene 1: shaped (the ring presses in), influence (the centre pushes, a ripple runs out)
T_INFL_LAND = T_INFL + 0.2
PUSHES.append(Push(0, 0, T_INFL_LAND, ang=60.0))
DENTS += [Dent(0, 60.0, 0.065, T_INFL_LAND, sig=18, fall=0.6),
          Dent(1, 60.0, 0.045, T_INFL_LAND + 0.22, sig=22, fall=0.65),
          Dent(2, 60.0, 0.04, T_INFL_LAND + 0.44, sig=26, fall=0.75)]

# scene 2: through others (left), together (right), personal (bottom)
_A, _B = did(2, 150), did(1, 180)
T_PROXY_LAND = T_OTHERS + 0.2
BONDS.append(Bond(_A, _B, T_OTHERS - 0.85, T_OTHERS - 0.3, T_PERSONAL - 0.2, T_PERSONAL + 0.8))
PUSHES.append(Push(_B, 1, T_PROXY_LAND, ang=200.0))
DENTS.append(Dent(1, 200.0, 0.065, T_PROXY_LAND, sig=14, mode="yield", hold=0.6, fall=0.5,
                  release=T_IMAGINE - 0.6, rel_dur=1.5))
T_TOG_LAND = T_TOGETHER + 0.65
_TOG = [did(2, 330), did(2, 0), did(2, 30)]
BONDS += [Bond(_TOG[1], _TOG[0], T_TOGETHER - 0.15, T_TOGETHER + 0.3, T_PERSONAL + 0.3, T_PERSONAL + 1.3),
          Bond(_TOG[1], _TOG[2], T_TOGETHER - 0.05, T_TOGETHER + 0.4, T_PERSONAL + 0.3, T_PERSONAL + 1.3)]
for i in _TOG:
    PUSHES.append(Push(i, 2, T_TOG_LAND))
    DENTS.append(Dent(2, DOTS[i][1], 0.05, T_TOG_LAND, sig=20, mode="yield", hold=0.5, fall=0.6,
                      release=T_IMAGINE - 0.4, rel_dur=1.6))
T_PERS_LAND = T_PERSONAL + 0.35
PUSHES.append(Push(did(2, 270), 2, T_PERS_LAND))
DENTS.append(Dent(2, 270.0, 0.04, T_PERS_LAND, sig=16, fall=0.45))

# scene 3: hesitant pushes, the workload, a private change, the shared demand
PUSHES += [Push(did(2, 120), 2, T_QUESTION - 0.2, reach=0.45, dur=0.5),
           Push(did(1, 300), 1, T_QUESTION + 0.25, reach=0.4, dur=0.5)]
T_SQUEEZE = (T_WORKLOAD - 0.5, T_WORKLOAD + 0.15)
T_DEMAND0 = T_SHARED - 0.3
for j in range(12):                                # outer ring of bonds
    a, b = did(2, (90 + j * 30) % 360), did(2, (120 + j * 30) % 360)
    t0 = T_DEMAND0 + 0.055 * j
    BONDS.append(Bond(a, b, t0, t0 + 0.35, T_NEVER + 0.6, T_GUARANTEED + 1.2))
for j in range(6):                                 # inner hexagon, centre, radial links
    a, b = did(1, 120 + j * 60), did(1, 180 + j * 60)
    t0 = T_DEMAND0 + 0.25 + 0.06 * j
    BONDS.append(Bond(a, b, t0, t0 + 0.35, T_NEVER + 0.6, T_GUARANTEED + 1.2))
    BONDS.append(Bond(0, did(1, 120 + j * 60), T_DEMAND0 + 0.5 + 0.04 * j, T_DEMAND0 + 0.85 + 0.04 * j,
                      T_NEVER + 0.6, T_GUARANTEED + 1.2))
    BONDS.append(Bond(did(1, 120 + j * 60), did(2, (120 + j * 60) % 360), T_DEMAND0 + 0.6 + 0.04 * j,
                      T_DEMAND0 + 0.95 + 0.04 * j, T_NEVER + 0.6, T_GUARANTEED + 1.2))
T_DEMAND_LAND = T_CONDITIONS + 0.1
for j in range(12):
    PUSHES.append(Push(did(2, (90 + j * 30) % 360), 2, T_DEMAND_LAND + 0.012 * ((j * 5) % 12 - 6), dur=0.4))
T_WAVER = T_NEVER - 0.6

# scene 4: the city shrinks into you (lands on "metaphor"); outer pressure, inner flinch
G_IN = 0.26
T_FREEZE = T_GUARANTEED + 0.6                     # the inner plan keeps the city as it was then
T_GHOST0 = T_INTERNAL - 0.2
T_LANDIN = T_METAPHOR + 0.02
T_EXIT = (T_PERHAPS - 1.3, T_PERHAPS + 0.1)
INNER_DENTS: list[Dent] = []
T_PULSES = [T_SUFFERING + 0.1, T_ILLNESS + 0.1, T_OPPRESSION + 0.1]
for tp, a in zip(T_PULSES, (90.0, 210.0, 330.0)):
    DENTS.append(Dent(0, a, -0.06, tp, sig=24, rise=0.18, fall=0.45))
    INNER_DENTS.append(Dent(2, a, -0.11, tp + 0.16, sig=26, rise=0.16, fall=0.5))

# scene 5: four pushes (light walls yield, heavy walls bounce), then with whom, then you
_FIND = [(did(1, 60), 1, T_FINDING + 0.12, "yield"), (did(1, 240), 1, T_FINDING + 0.42, "yield"),
         (did(2, 120), 2, T_FINDING + 0.72, "bounce"), (did(2, 300), 2, T_FINDING + 1.02, "bounce")]
for i, k, tl, mode in _FIND:
    PUSHES.append(Push(i, k, tl))
    if mode == "yield":
        DENTS.append(Dent(k, DOTS[i][1], 0.085, tl, sig=13, mode="yield", hold=0.75, fall=0.45))
    else:
        DENTS.append(Dent(k, DOTS[i][1], 0.035, tl, sig=16, fall=0.45))
T_WHOM_LAND = T_WHOM + 0.12
_GRP = [did(2, 90), did(2, 120), did(2, 150)]
BONDS += [Bond(_GRP[1], _GRP[0], T_WITH - 0.25, T_WITH + 0.2, DUR - 2.8, DUR - 1.6),
          Bond(_GRP[1], _GRP[2], T_WITH - 0.15, T_WITH + 0.3, DUR - 2.8, DUR - 1.6)]
for i in _GRP:
    PUSHES.append(Push(i, 2, T_WHOM_LAND))
    DENTS.append(Dent(2, DOTS[i][1], 0.06, T_WHOM_LAND, sig=20, mode="yield", hold=0.75, fall=0.6))
T_LAST = T_WALL2 + 0.12
PUSHES.append(Push(0, 0, T_LAST, ang=0.0))
DENTS.append(Dent(0, 0.0, 0.05, T_LAST, sig=18, fall=0.45))
for j in range(6):                                 # more hands: they reach toward you, stop short
    t0 = T_MORE - 0.1 + 0.09 * j
    BONDS.append(Bond(did(1, 120 + j * 60), 0, t0, t0 + 0.9, DUR - 2.6, DUR - 1.4, frac=0.27))

S_KEYS = {
    0: [(0, 1.0), (T_SQUEEZE[0], 1.0), (T_SQUEEZE[1], 0.95), (T_DEMAND_LAND - 0.25, 0.95),
        (T_DEMAND_LAND + 0.35, 1.0)],
    1: [(0, 1.0), (T_SQUEEZE[0], 1.0), (T_SQUEEZE[1], 0.92), (T_DEMAND_LAND - 0.25, 0.92),
        (T_DEMAND_LAND + 0.35, 1.03), (T_WAVER, 1.03), (T_GUARANTEED, 1.0)],
    2: [(0, 1.0), (T_SQUEEZE[0], 1.0), (T_SQUEEZE[1], 0.85), (T_DEMAND_LAND - 0.25, 0.85),
        (T_DEMAND_LAND + 0.35, 1.07), (T_WAVER, 1.07), (T_GUARANTEED, 0.975)],
}


def ring_scale(k, t):
    s = track(S_KEYS[k], t)
    if k == 0:                                     # "shaped": walls press in
        s -= 0.07 * bump(t, T_SHAPED + 0.15, rise=0.3, fall=0.9)
    return s


def wobble(k, ang, t):
    """Outer wall after the shared push: it wavers, then keeps a lopsided sag."""
    if k != 2 or t < T_WAVER - 0.3:
        return 0.0
    u = t - T_WAVER
    a = 0.045 * bump(t, T_WAVER + 0.2, rise=0.5, fall=0.9) * np.cos(2 * np.pi * 0.7 * u)
    sag = 0.035 * float(ss((t - T_WAVER) / 1.6))
    th = np.asarray(ang) * D2R
    return a * np.cos(3 * th - 0.6) - sag * (1 + np.cos(2 * th - 1.4)) * 0.5


def ringR(k, ang, t, dents=None):
    """World radius of ring k at plan angles ang (deg array)."""
    r = np.full(np.shape(ang), R_BASE[k] * ring_scale(k, t)) + wobble(k, ang, t)
    return r + dent_sum(DENTS if dents is None else dents, k, ang, t)


def dent_sum(dents, k, ang, t):
    r = np.zeros(np.shape(ang))
    for d in dents:
        if d.k != k:
            continue
        e = d.env(t)
        if abs(e) < 1e-4:
            continue
        r = r + d.amp * e * np.exp(-0.5 * (wrapd(np.asarray(ang) - d.ang) / d.sig) ** 2)
    return r


# ---------------------------------------------------------------- the loop: ring 0 arrival
ARRIVE_A, ARRIVE_ROT = 0.12, 14.0
LAND = [T_YOU - 0.75 + 0.15 * j for j in range(6)]       # arcs lock one after another
LAND[5] = T_YOU
LEAVE = [DUR - 2.4 + 0.1 * ((j + 1) % 6) for j in range(6)]


def arrival(j, t):
    """(radial factor - 1, extra rotation deg) for centre-ring arc j."""
    jj = j
    if t < LAND[j]:
        u = (1 - t / LAND[j]) ** 3
    elif t > LEAVE[j]:
        u = ((t - LEAVE[j]) / (DUR - LEAVE[j])) ** 3
        jj = j + 1            # the plan has turned 60 deg: arc j ends where arc j+1 began
    else:
        u = 0.0
    sgn = 1 if jj % 2 == 0 else -1
    return ARRIVE_A * u, sgn * ARRIVE_ROT * u


# ---------------------------------------------------------------- camera / visibility
CAM_Y = [(0, Y_OPEN), (TITLE_UNTIL, Y_OPEN), (TITLE_UNTIL + 1.6, Y_MAIN), (T_WHICH - 0.8, Y_MAIN),
         (T_WHICH + 0.6, Y_OPEN), (DUR, Y_OPEN)]
CAM_LZ = [(0, np.log(Z_CLOSE)), (T_SOCIAL - 0.3, np.log(Z_CLOSE * 0.94)),
          (T_SOCIAL + 1.1, 0.0), (T_IMAGINE - 0.3, 0.0), (T_IMAGINE + 2.2, np.log(1.07)),
          (T_DEMAND_LAND + 0.2, np.log(1.07)), (T_DEMAND_LAND + 1.8, np.log(1.0)),
          (T_MURAKAMI - 0.6, 0.0), (T_INTERNAL + 0.9, np.log(Z_CLOSE)), (T_EXIT[0], np.log(Z_CLOSE * 1.06)),
          (T_EXIT[1] + 0.2, 0.0), (T_WHICH - 0.8, 0.0), (T_WHICH + 0.6, np.log(Z_CLOSE)),
          (DUR, np.log(Z_CLOSE))]


def camera(t):
    return track(CAM_Y, t), float(np.exp(track(CAM_LZ, t)))


def rot(t):
    return 60.0 * t / DUR


def outer_vis(t):
    """Rings 1-2, their spokes and dots: absent in the opening and the last seconds."""
    return track([(0, 0.0), (TITLE_UNTIL + 0.4, 0.0), (T_SOCIAL - 0.2, 0.55), (T_SOCIAL + 0.8, 1.0),
                  (DUR - 2.6, 1.0), (DUR - 1.2, 0.0)], t)


def screen_fade(x, y, t):
    f = ss((y - 250.0) / 70.0) * (1 - 0.85 * ss((y - 1290.0) / 90.0))
    f = f * ss((x + 10.0) / 40.0) * ss((W + 10.0 - x) / 40.0)
    if t < TITLE_UNTIL + 0.5:                       # keep the title band dark
        m = ss((y - 580.0) / 45.0)
        k = ss((t - TITLE_UNTIL) / 0.5)
        f = f * (m + (1 - m) * k)
    return f


# ---------------------------------------------------------------- drawing
HW_LIGHT, HW_HEAVY, HW_HATCH = 1.3, 1.25, 0.8
I_LIGHT, I_HEAVY, I_HATCH = 0.62, 0.72, 0.42
GAP = 4.6           # half-spacing of a heavy wall's double line, px
HATCH_STEP = 15.0


def gap_px(ez):
    """Half-spacing of a heavy wall's double line: thickens with zoom like real masonry."""
    return GAP * float(np.clip(ez, 0.5, 3.0)) ** 0.85


def glow_dot(fr, x, y, inten, rad):
    """Bright core plus a soft stacked halo (no flat disk)."""
    fr.dot(x, y, inten, rad)
    for k in range(1, 8):
        fr.dot(x, y, inten * 0.045 * 0.78 ** k, rad * 1.35 ** k)


class Frame:
    def __init__(self, t):
        self.t = t
        self.sy, self.z = camera(t)
        self.rot = rot(t)
        self.L, self.D = [], []

    def xy(self, r, ang, zmul=1.0, c=(0.0, 0.0)):
        a = (np.asarray(ang) + self.rot) * D2R
        s = U * self.z
        return CX + (c[0] + r * zmul * np.cos(a)) * s, self.sy - (c[1] + r * zmul * np.sin(a)) * s

    def wxy(self, wx, wy, zmul=1.0, c=(0.0, 0.0)):
        a = self.rot * D2R
        ca, sa = np.cos(a), np.sin(a)
        s = U * self.z
        rx, ry = (wx * ca - wy * sa) * zmul + c[0], (wx * sa + wy * ca) * zmul + c[1]
        return CX + rx * s, self.sy - ry * s

    def rotc(self, wx, wy):
        a = self.rot * D2R
        return wx * np.cos(a) - wy * np.sin(a), wx * np.sin(a) + wy * np.cos(a)

    # polyline of flat-ended segments (tile without beads)
    def poly(self, x, y, inten, hw):
        x, y = np.asarray(x, float), np.asarray(y, float)
        f = screen_fade(x, y, self.t) * inten
        fm = 0.5 * (f[:-1] + f[1:])
        m = fm > 0.004
        if m.any():
            self.L.append(np.stack([x[:-1][m], y[:-1][m], x[1:][m], y[1:][m], fm[m],
                                    np.full(m.sum(), -hw)], 1))

    def seg(self, x0, y0, x1, y1, inten, hw):
        f = float(screen_fade(np.array([0.5 * (x0 + x1)]), np.array([0.5 * (y0 + y1)]), self.t)[0]) * inten
        if f > 0.004:
            self.L.append(np.array([[x0, y0, x1, y1, f, hw]]))

    def dot(self, x, y, inten, rad):
        f = float(screen_fade(np.array([x]), np.array([y]), self.t)[0]) * inten
        if f > 0.004:
            self.D.append([x, y, f, rad])

    def wall(self, x, y, inten, heavy, flash=0.0, ez=1.0):
        """Centre-line screen points -> one line (light) or hatched double line (heavy)."""
        if not heavy:
            self.poly(x, y, np.full(len(x), I_LIGHT * inten * (1 + flash)), HW_LIGHT)
            return
        tx, ty = np.gradient(x), np.gradient(y)
        n = np.hypot(tx, ty) + 1e-9
        nx, ny = -ty / n, tx / n
        g = gap_px(ez)
        zw = float(np.clip(ez, 0.5, 3.0)) ** 0.35
        I = np.full(len(x), I_HEAVY * inten * (1 + flash))
        self.poly(x + nx * g, y + ny * g, I, HW_HEAVY * zw)
        self.poly(x - nx * g, y - ny * g, I, HW_HEAVY * zw)
        hk = float(ss((ez - 0.45) / 0.35))
        if hk < 0.02:
            return
        c = np.concatenate([[0.0], np.cumsum(np.hypot(np.diff(x), np.diff(y)))])
        step = HATCH_STEP * float(np.clip(ez, 0.5, 3.0)) ** 0.2
        if c[-1] < step:
            return
        s = np.arange(step * 0.5, c[-1] - 3, step)
        ax, ay = np.interp(s, c, x - nx * g), np.interp(s, c, y - ny * g)
        bx, by = np.interp(s + 1.1 * g, c, x + nx * g), np.interp(s + 1.1 * g, c, y + ny * g)
        f = screen_fade(0.5 * (ax + bx), 0.5 * (ay + by), self.t) * I_HATCH * inten * hk * (1 + flash)
        m = f > 0.004
        if m.any():
            self.L.append(np.stack([ax[m], ay[m], bx[m], by[m], f[m], np.full(m.sum(), HW_HATCH * zw)], 1))


def arc_pts(fr, k, a0, a1, rfun, zmul=1.0, c=(0.0, 0.0), extra=(0.0, 0.0)):
    """Screen points along ring k between plan angles a0..a1 (deg)."""
    rad_px = R_BASE[k] * U * fr.z * zmul
    n = int(np.clip(abs(a1 - a0) * D2R * rad_px / 5.0, 6, 400))
    ang = np.linspace(a0, a1, n + 1)
    r = rfun(k, ang) * (1 + extra[0])
    return fr.xy(r, ang + extra[1], zmul, c)


def dot_world(i, t, rfun):
    """Plan position of dot i (world units, unrotated)."""
    layer, ang = DOTS[i]
    if layer == 0:
        r = 0.0
    else:
        r = 0.5 * (rfun(layer - 1, np.array([ang]))[0] + rfun(layer, np.array([ang]))[0])
    ph, nn = DRIFT[i], DRIFT_N[i]
    w = 2 * np.pi * t / DUR
    dx = 0.022 * np.sin(nn[0] * w + ph[0]) + 0.01 * np.sin((nn[1] + 3) * w + ph[1])
    dy = 0.022 * np.sin(nn[1] * w + ph[2]) + 0.01 * np.cos((nn[0] + 4) * w + ph[3])
    return r * np.cos(ang * D2R) + dx, r * np.sin(ang * D2R) + dy


B_KEYS = [(0, 1.0), (T_QUESTION - 0.9, 1.0), (T_QUESTION, 0.85), (T_SQUEEZE[0], 0.85),
          (T_SQUEEZE[1] + 0.2, 0.55), (T_DEMAND_LAND - 0.3, 0.55), (T_DEMAND_LAND + 0.3, 1.2),
          (T_WAVER, 1.2), (T_GUARANTEED, 0.95), (T_GUARANTEED + 1.5, 1.0)]


def dot_bright(i, t):
    b = track(B_KEYS, t)
    if i == 0:
        b -= 0.45 * bump(t, T_SHAPED + 0.2, rise=0.3, fall=1.0)
        b += 0.9 * bump(t, T_PRIVATE + 0.7, rise=0.7, fall=1.0)
    return b


def draw_attitude(fr, P):
    """A private change: a small ring draws itself round the centre dot and fades."""
    t = fr.t
    t0, t1 = T_PRIVATE - 0.1, T_PRIVATE + 0.9
    if t < t0 or t > T_STAFF + 0.6:
        return
    sweep = float(ss((t - t0) / (t1 - t0))) * 360.0
    v = 1.0 - float(ss((t - (T_STAFF - 0.6)) / 1.2))
    x, y = fr.wxy(*P[0])
    rad = 22.0 * float(np.clip(fr.z, 0.6, 3.0)) ** 0.5
    a = np.linspace(90, 90 - sweep, max(4, int(sweep / 4))) * D2R
    fr.poly(x + rad * np.cos(a), y - rad * np.sin(a), np.full(len(a), 0.55 * v), 1.0)


def draw_plan(fr):
    t = fr.t
    rfun = lambda k, ang: ringR(k, ang, t)
    ov = outer_vis(t)
    flash = {}
    for d in DENTS:                                  # a wall brightens as it is hit
        e = d.env(t)
        if abs(e) > 0.01:
            flash[d.k] = flash.get(d.k, []) + [(d.ang, 0.9 * abs(e) * min(1.0, abs(d.amp) / 0.05))]
    for j, (k, a0, a1, heavy) in enumerate(ARCS):
        vis = 1.0 if k == 0 else ov
        if vis < 0.004:
            continue
        extra = arrival(j, t) if k == 0 else (0.0, 0.0)
        x, y = arc_pts(fr, k, a0, a1, rfun, extra=extra)
        mid = 0.5 * (a0 + a1)
        fl = sum(v * np.exp(-0.5 * (wrapd(mid - a) / 20.0) ** 2) for a, v in flash.get(k, []))
        fr.wall(x, y, vis, heavy, flash=float(fl), ez=fr.z)
    if ov > 0.004:
        for (ka, kb, ang) in SPOKES:
            ra = rfun(ka, np.array([ang]))[0]
            rb = rfun(kb, np.array([ang]))[0]
            if ka == 0:                              # spokes stop at the heavy walls' lines
                ra += gap_px(fr.z) / (U * fr.z)
            if kb == 2:
                rb -= gap_px(fr.z) / (U * fr.z)
            n = 12
            r = np.linspace(ra, rb, n)
            x, y = fr.xy(r, np.full(n, float(ang)))
            fr.wall(x, y, ov, False)
    # dots
    P = []
    for i in range(len(DOTS)):
        wx, wy = dot_world(i, t, rfun)
        P.append((wx, wy))
        vis = 1.0 if i == 0 else ov
        if vis < 0.004:
            continue
        x, y = fr.wxy(wx, wy)
        b = dot_bright(i, t) * vis
        zr = float(np.clip(fr.z, 0.6, 3.0)) ** 0.5
        glow_dot(fr, x, y, 1.55 * b, (4.6 if i else 5.6) * zr)
    return P, rfun


def inner_state(t):
    """(scale g, visibility) of the inner plan, or None."""
    if t < T_GHOST0 or t > T_EXIT[1]:
        return None
    if t < T_LANDIN:
        u = float(ss((t - T_GHOST0) / (T_LANDIN - T_GHOST0)))
        g = float(np.exp(np.log(G_IN) * u))
    elif t < T_EXIT[0]:
        g = G_IN
    else:
        u = float(ss((t - T_EXIT[0]) / (T_EXIT[1] - T_EXIT[0])))
        g = float(np.exp(np.log(G_IN) * (1 - u) + np.log(0.02) * u))
    v = track([(T_GHOST0, 0.0), (T_GHOST0 + 0.6, 0.22), (T_LANDIN, 0.6), (T_EXIT[0], 0.6),
               (T_EXIT[1], 0.0)], t)
    return g, v


def draw_inner(fr, P):
    st = inner_state(fr.t)
    if st is None:
        return
    g, v = st
    t = fr.t
    rin = lambda k, ang: ringR(k, ang, T_FREEZE) + dent_sum(INNER_DENTS, k, ang, t)
    k0 = (1 - g) / (1 - G_IN) if g > G_IN else 1.0
    c = fr.rotc(P[0][0] * k0, P[0][1] * k0)
    ez = fr.z * g
    for (k, a0, a1, heavy) in ARCS:
        x, y = arc_pts(fr, k, a0, a1, rin, zmul=g, c=c)
        fr.wall(x, y, v, heavy, ez=ez)
    for (ka, kb, ang) in SPOKES:
        ra, rb = rin(ka, np.array([ang]))[0], rin(kb, np.array([ang]))[0]
        if ka == 0:
            ra += gap_px(ez) / (U * ez)
        if kb == 2:
            rb -= gap_px(ez) / (U * ez)
        x, y = fr.xy(np.linspace(ra, rb, 8), np.full(8, float(ang)), g, c)
        fr.wall(x, y, v, False)
    for i in range(1, len(DOTS)):
        wx, wy = dot_world(i, t, rin)
        x, y = fr.wxy(wx, wy, g, c)
        glow_dot(fr, x, y, 1.3 * v, 2.6)


def draw_pushes(fr, P, rfun):
    t = fr.t
    for p in PUSHES:
        e = p.ends(t)
        if e is None:
            continue
        tail, head = e
        if head - tail < 0.005:
            continue
        x0, y0 = fr.wxy(*P[p.i])
        rw = rfun(p.k, np.array([p.ang]))[0] - (gap_px(fr.z) / (U * fr.z) if p.k in (0, 2) else 0.0)
        x1, y1 = fr.xy(rw, p.ang)
        n = 10
        u = np.linspace(tail, head, n)
        xs, ys = x0 + (x1 - x0) * u, y0 + (y1 - y0) * u
        inten = 0.25 + 0.95 * np.linspace(0, 1, n)
        fr.poly(xs, ys, inten, 2.0)
        fr.dot(xs[-1], ys[-1], 0.9, 3.0)


def draw_bonds(fr, P):
    t = fr.t
    for b in BONDS:
        if t < b.t0 or t > b.t3:
            continue
        f = float(ss((t - b.t0) / (b.t1 - b.t0))) * b.frac
        v = 1.0 - float(ss((t - b.t2) / (b.t3 - b.t2)))
        if f < 0.01 or v < 0.01:
            continue
        xa, ya = fr.wxy(*P[b.a])
        xb, yb = fr.wxy(*P[b.b])
        L = float(np.hypot(xb - xa, yb - ya)) * f
        n = int(L / 7.0)
        if n >= 1:
            u = (np.arange(1, n + 1) * 7.0) / max(L, 1e-6) * f
            for uu in u:
                fr.dot(xa + (xb - xa) * uu, ya + (yb - ya) * uu, 0.75 * v, 1.35)
        if f < b.frac - 0.01 or b.frac < 1.0:
            fr.dot(xa + (xb - xa) * f, ya + (yb - ya) * f, 0.9 * v, 2.4)


def frame(t):
    fr = Frame(t)
    P, rfun = draw_plan(fr)
    draw_inner(fr, P)
    draw_bonds(fr, P)
    draw_attitude(fr, P)
    draw_pushes(fr, P, rfun)
    lines = np.concatenate(fr.L) if fr.L else np.zeros((0, 6))
    dots = np.array(fr.D, float) if fr.D else np.zeros((0, 4))
    return dots, lines


_cache = {}


def _get(t):
    if t not in _cache:
        _cache.clear()
        _cache[t] = frame(t)
    return _cache[t]


def dots(t):
    return _get(t)[0].astype("f4"), 1.0


def lines(t):
    return _get(t)[1].astype("f4")


BEATS = [(T_YOU, 1.0), (T_INFL_LAND, 0.8), (T_PROXY_LAND, 0.6), (T_TOG_LAND, 0.9), (T_SQUEEZE[1], 0.8),
         (T_DEMAND_LAND, 1.0), (T_LANDIN, 0.9), (T_PULSES[0], 0.5), (T_PULSES[1], 0.5), (T_PULSES[2], 0.6),
         (T_WHOM_LAND, 0.9), (T_LAST, 0.6)]
CONTACT_T = [0.0, 1.2, 2.1, 5.0, 8.4, 10.0, 13.7, 14.9, 16.5, 21.0, 22.8, 25.1, 29.2, 30.1, 32.2,
             36.8, 38.2, 42.45, 44.1, 46.6, 48.3, 50.2, 52.1, 53.9, 55.6, 56.8]
