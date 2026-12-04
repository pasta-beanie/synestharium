"""sim.py: reel 57, A Perfect World Might Be an Empty One. See brief.md.

Vocabulary (same look everywhere):
  wheel   thin circle, spoke and a dot turning on it: a person. Yours on the left, theirs
          in the slot on top. Solid = filled dot; hollow (an echo) = ring dot, dashed circle
  pen     dashed guides carry your dot's height and their dot's x to a bright pen, whose
          fading trail is the figure: what the two make together
  rod     fine line coupling your dot to the echo's dot: the machine
  wall    thin ring round the whole machine (doubled for the town); the real other waits
          outside it

World units are full-size px, y down. Figure centre F = (0, 0), your wheel (-470, 0),
slot (0, -470). Camera = world centre + zoom, mapped to a screen anchor. Pure function of t.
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
CAP_TOP = TIMING["caption_band_px"][0]
TAU = 2 * np.pi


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


def eout(x):
    x = np.clip(x, 0.0, 1.0)
    return 1 - (1 - x) ** 2


def track(keys, t):
    """Eased keyframes [(t, v), ...]: holds outside, smoothstep between keys (scalar t)."""
    v = keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t >= a:
            f = float(ss((t - a) / (b - a))) if b > a else 1.0
            v = tuple(p + (q - p) * f for p, q in zip(va, vb)) if isinstance(va, tuple) \
                else va + (vb - va) * f
    return v


def track_v(keys, t):
    """Vectorised track() for scalar values."""
    t = np.asarray(t, dtype=float)
    v = np.full(t.shape, float(keys[0][1]))
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        f = ss((t - a) / (b - a)) if b > a else (t >= a).astype(float)
        v = np.where(t >= a, va + (vb - va) * f, v)
    return v


def wrap(x):
    return (x + np.pi) % TAU - np.pi


# ---------------------------------------------------------------- key times
T_TITLE = TIMING["title_until_s"]
T_NEVER = wt("never")
T_CAME = wt("came", end=True)
T_MACHINE = wt("machine")
T_VOICE = wt("voice")
T_HAND = wt("hand")
T_RELIEF = wt("relief")
T_OUTSIDE = wt("outside")
T_HAPPENS = wt("happens")
T_NOZICK = wt("robert")
T_WHETHER = wt("whether")
T_VALUE = wt("value")
T_OBJECTION = wt("his")
T_DOING = wt("doing")
T_THINGS = wt("things", end=True)
T_RELATING = wt("relating")
T_SIM = wt("simulation")
T_MURAKAMI = wt("murakamis")
T_TOWN = wt("town")
T_NEITHER = wt("neither")
T_WORTH = wt("worth")
T_PERHAPS = wt("perhaps")
T_SOMEONE = wt("someone")
T_DIFF = wt("differently")
T_HOPED = wt("hoped")
T_PERFECT = wt("perfect")
T_ENOUGH = wt("enough")
T_LAND = T_SOMEONE
T_HAPPINESS = wt("happiness")

# ---------------------------------------------------------------- layout (world px)
R = 200.0                               # every wheel and the 1:1 figure
SP = 470.0                              # wheel spacing
F = np.array([0.0, 0.0])                # figure centre
YC = np.array([-SP, 0.0])               # your wheel
OC = np.array([0.0, -SP])               # their slot
C = np.array([-235.0, -235.0])          # composition centre
WALL_R = 580.0
TOWN_R = 615.0
RC0 = np.array([0.0, -1250.0])          # real other, outside the wall

CAM_OPEN = (-235.0, -235.0, 0.78, 935.0)     # frame one and the last frame
CAM_MAIN = (-235.0, -235.0, 0.64, 880.0)
CAM_WIDE = (-250.0, -480.0, 0.50, 840.0)      # wall + real other (right of the watermark)
CAM_IN = (-150.0, -110.0, 0.78, 920.0)        # the weave
CAM_MID = (-330.0, -330.0, 0.555, 895.0)      # the machine in its wall + the real other
CAM_WIDE2 = (-250.0, -480.0, 0.50, 840.0)
CAM_TOWN = (-330.0, -330.0, 0.53, 880.0)      # double wall + real other
CAM_PAY = (-120.0, -120.0, 0.84, 900.0)       # the figure, large
CAM_TOWN_IN = (-200.0, -220.0, 0.66, 860.0)   # inside the calm town

# ---------------------------------------------------------------- wheel angles
W0 = np.pi                              # one turn every 2 s
A0 = np.deg2rad(-35.0)
RATIO = 5.0 / 3.0 + 0.004               # the real other's own rate (5:3, slowly precessing)
DT = 1.0 / 2400
TG = np.arange(-8.0, DUR + 0.5, DT)
I0 = int(round(8.0 / DT))               # index of t = 0

FAST = 5.0                              # a life of desired experiences, fast-forwarded
RATE_A = [(-10.0, 1.0), (T_WHETHER - 0.3, 1.0), (T_WHETHER + 1.2, FAST), (T_VALUE - 0.9, FAST),
          (T_VALUE + 0.9, 1.0), (T_MURAKAMI, 1.0), (T_TOWN + 1.2, 0.45), (T_PERHAPS - 0.6, 0.45),
          (T_SOMEONE - 0.3, 1.0), (DUR + 1, 1.0)]
SWEEP = (T_WHETHER + 0.3, T_VALUE)      # the echo's phase sweeps one full turn
RATE_C = [(-10.0, RATIO), (T_ENOUGH, RATIO), (DUR - 1.3, 1.0), (DUR + 1, 1.0)]


def _integrate(rate):
    ph = np.concatenate([[0.0], np.cumsum(0.5 * (rate[1:] + rate[:-1]) * DT)])
    return ph - ph[I0]


def _at(arr, t):
    return np.interp(t, TG, arr)


A_RAW = A0 + _integrate(W0 * track_v(RATE_A, TG))
# land at 180 deg, where the 5:3 figure is the full symmetric lattice (not a near-degenerate one)
_dl = wrap(np.pi - _at(A_RAW, T_LAND))
A_1 = A_RAW + _dl * ss((TG - 37.0) / 6.0)
_da = wrap(A0 - _at(A_1, DUR))
ANG_A = A_1 + _da * ss((TG - 48.5) / 5.5)
C_RAW = A0 + 1.3 + _integrate(W0 * track_v(RATE_C, TG))
_c1 = wrap(_at(ANG_A, T_LAND) - _at(C_RAW, T_LAND))
C_1 = C_RAW + _c1 * ss((TG - 36.0) / 7.0)
_c2 = wrap(_at(ANG_A, DUR) - _at(C_1, DUR))
ANG_C = C_1 + _c2 * ss((TG - 48.5) / 5.5)


def delta(t):
    """Echo's phase offset from you (the machine's 'desired experiences')."""
    t = np.asarray(t, dtype=float)
    return TAU * ss((t - SWEEP[0]) / (SWEEP[1] - SWEEP[0]))


def ang_a(t):
    return _at(ANG_A, t)


def ang_b(t):
    return _at(ANG_A, t) + delta(t)


def ang_c(t):
    return _at(ANG_C, t)


def mix_real(t):
    """0 = the echo drives the pen, 1 = the real other does."""
    return ss((np.asarray(t, dtype=float) - (T_LAND - 0.1)) / 0.35)


def pen(t):
    t = np.asarray(t, dtype=float)
    m = mix_real(t)
    x = F[0] + R * ((1 - m) * np.cos(ang_b(t)) + m * np.cos(ang_c(t)))
    y = F[1] + R * np.sin(ang_a(t))
    return np.stack([x, y], axis=-1)


TRAIL_L = [(-10.0, 1.85), (T_WHETHER, 1.85), (T_WHETHER + 1.6, 3.2), (T_VALUE + 0.15, 3.2),
           (T_VALUE + 2.2, 1.85), (T_MURAKAMI, 1.85), (T_TOWN + 1.2, 4.0), (T_PERHAPS - 0.6, 4.0),
           (T_SOMEONE - 0.3, 1.85), (T_LAND + 0.3, 1.85), (T_ENOUGH + 0.2, 6.0),
           (DUR - 1.0, 1.85), (DUR + 1, 1.85)]
TRAIL_W = [(-10.0, 2.0), (T_WHETHER, 2.0), (T_WHETHER + 1.6, 2.4), (T_VALUE + 1.0, 2.4),
           (T_VALUE + 2.2, 2.0), (T_LAND, 2.0), (T_DIFF + 0.5, 2.5), (T_ENOUGH, 2.5),
           (DUR - 1.4, 2.0), (DUR + 1, 2.0)]
TRAIL_EXP = [(-10.0, 0.9), (T_WHETHER, 0.9), (T_WHETHER + 1.6, 0.35), (T_VALUE + 0.15, 0.35),
             (T_VALUE + 2.2, 0.9), (T_LAND + 0.3, 0.9), (T_HOPED, 0.45), (T_ENOUGH + 0.2, 0.45),
             (DUR - 1.0, 0.9), (DUR + 1, 0.9)]
# ribbon: 1 = the lush glowing opening stroke, 0 = the fine working line
RIBBON = [(-10.0, 1.0), (T_TITLE, 1.0), (T_TITLE + 1.9, 0.0), (DUR - 2.2, 0.0), (DUR - 0.4, 1.0),
          (DUR + 1, 1.0)]


# ---------------------------------------------------------------- state over time
def camera(t):
    """(world cx, cy, zoom, screen anchor y)."""
    return track([
        (0.0, CAM_OPEN),
        (T_TITLE, CAM_OPEN),
        (T_TITLE + 1.7, CAM_MAIN),
        (T_OUTSIDE - 0.15, CAM_MAIN),
        (T_OUTSIDE + 1.8, CAM_WIDE),
        (T_NOZICK + 0.5, CAM_WIDE),
        (T_WHETHER + 0.6, CAM_IN),
        (T_VALUE + 1.2, CAM_IN),
        (T_OBJECTION + 1.6, CAM_MID),
        (T_RELATING - 0.4, CAM_MID),
        (T_SIM + 0.2, CAM_WIDE2),
        (T_MURAKAMI - 0.2, CAM_WIDE2),
        (T_TOWN + 1.0, CAM_TOWN),
        (T_NEITHER + 3.6, CAM_TOWN_IN),
        (T_WORTH - 0.7, (-195.0, -215.0, 0.67, 860.0)),
        (T_PERHAPS - 0.1, (-330.0, -380.0, 0.52, 860.0)),
        (T_LAND + 0.1, (-300.0, -380.0, 0.52, 860.0)),
        (T_DIFF + 1.2, CAM_PAY),
        (T_ENOUGH + 0.1, (-130.0, -130.0, 0.86, 905.0)),
        (DUR - 0.25, CAM_OPEN),
        (DUR, CAM_OPEN),
    ], t)


def hollow(t):
    return float(ss((t - T_NEVER) / (T_CAME + 0.3 - T_NEVER)))


def echo_i(t):
    return 1.0 - float(ss((t - (T_LAND - 0.6)) / 0.6))


DESCENT = (T_PERHAPS + 0.75, T_LAND)


def real_pos(t):
    u = float(ss((t - DESCENT[0]) / (DESCENT[1] - DESCENT[0])))
    return RC0 + (OC - RC0) * u


def town_in(t):
    """Inside the calm town the outside fades from view, and returns on the pull-back."""
    return float(ss((t - (T_NEITHER + 0.6)) / 2.4)) * (1 - float(ss((t - (T_WORTH - 0.6)) / 1.6)))


def real_i(t):
    return float(ss((t - (T_OUTSIDE + 0.7)) / 1.1)) * (1 - 0.92 * town_in(t))


WALL_MEET = np.arctan2(-np.sqrt(WALL_R ** 2 - C[0] ** 2), -C[0])   # wall's top point at x = 0


def wall_sweep(t):
    return float(ss((t - (T_OUTSIDE + 0.1)) / 1.25))


def wall_i(t):
    return 1.0


TOWN_MEET = np.arctan2(-np.sqrt(TOWN_R ** 2 - C[0] ** 2), -C[0])


def town_sweep(t):
    return float(ss((t - (T_TOWN - 0.1)) / 1.0))


def wall_gap(t):
    """Half-angle (deg) of the opening at the top of both walls."""
    g1 = 24.0 * float(eout((t - (T_PERHAPS + 0.25)) / 0.55))
    g2 = 156.0 * float(ss((t - (T_LAND + 0.1)) / 2.0))
    return g1 + g2


def wall_y(x, r=WALL_R):
    """Top of a wall ring at world x."""
    return C[1] - np.sqrt(np.maximum(r ** 2 - (x - C[0]) ** 2, 0.0))


def outer_guide(t):
    """How far the real other's guide reaches down toward the wall (0..1)."""
    return float(ss((t - (T_HAPPENS - 0.75)) / 0.75)) * (1 - float(ss((t - DESCENT[0]) / 0.5)))


BEAD = (wt("actually") - 0.05, T_THINGS + 0.05)


def draw_bead(S, t, pa, q, pb):
    """A bead of light runs the closed circuit: you, pen, echo, rod, back to you."""
    if pb is None:
        return
    u0 = (t - BEAD[0]) / (BEAD[1] - BEAD[0])
    if -0.05 < u0 < 1.0:
        path = np.array([pa, q, pb, pa])
        seg = np.hypot(*(path[1:] - path[:-1]).T)
        cum = np.concatenate([[0], np.cumsum(seg)])
        for k in range(7):
            u = float(ss(u0 - 0.018 * k)) if u0 - 0.018 * k > 0 else None
            if u is None:
                continue
            d = u * cum[-1]
            i = min(int(np.searchsorted(cum, d, side="right")) - 1, 2)
            p = path[i] + (path[i + 1] - path[i]) * (d - cum[i]) / max(seg[i], 1e-6)
            S.dot(p, (1.0 if k == 0 else 0.5 * (1 - k / 7)), 7.0 if k == 0 else 5.0)
    back = t - BEAD[1]
    if 0 <= back < 1.2:
        S.dot(pa, 0.9 * np.exp(-back / 0.35), 18.0)
        S.poly(circle(YC, R + 40 * eout(back / 1.2), n=200),
               0.45 * (1 - back / 1.2) ** 2, 1.3)


SPUR = (T_RELATING - 0.1, T_SIM + 0.05)


def draw_spur(S, t, pb, pr):
    """Inside: a guide rises from the echo to the wall; outside, the real other's presses
    down on it. Two sparks on either side of one thin line."""
    g = float(ss((t - SPUR[0]) / (SPUR[1] - SPUR[0])))
    fade = 1.0 - float(ss((t - (T_SIM + 1.6)) / 1.2))
    if g <= 0 or fade <= 0 or pb is None:
        return
    yw = float(wall_y(pb[0]))
    end = np.array([pb[0], pb[1] + (yw - pb[1]) * g])
    S.dashed(pb, end, 0.22 * fade, 0.8)
    hit = float(np.exp(-max(t - SPUR[1], 0) / 0.6)) if t >= SPUR[1] - 0.02 else 0.0
    if g > 0.99:
        S.dot(end, fade * (0.45 + 0.55 * hit), 5.0 + 10.0 * hit)
    if pr is not None and hit > 0:
        S.dot(np.array([pr[0], float(wall_y(pr[0]))]), 0.6 * hit, 16.0)


def rod_frac(t):
    return float(ss((t - T_MACHINE) / 0.63))


# ---------------------------------------------------------------- geometry
class Scene:
    """Collects world-space segments and dots; converted to screen px at the end."""

    def __init__(self):
        self.a, self.b, self.i, self.w = [], [], [], []
        self.d = []

    def poly(self, pts, inten, hw, closed=False, frac=1.0):
        pts = np.asarray(pts, dtype=float)
        if closed:
            pts = np.vstack([pts, pts[:1]])
        n = len(pts) - 1
        if frac <= 0 or n < 1:
            return
        inten = np.broadcast_to(np.asarray(inten, dtype=float), (n,)) if np.ndim(inten) \
            else np.full(n, float(inten))
        m = frac * n
        k = int(np.floor(m))
        p0, p1, ii = pts[:-1][:k], pts[1:][:k], inten[:k]
        if k < n and m - k > 1e-4:
            q = pts[k] + (pts[k + 1] - pts[k]) * (m - k)
            p0 = np.vstack([p0, pts[k:k + 1]])
            p1 = np.vstack([p1, q[None]])
            ii = np.concatenate([ii, inten[k:k + 1]])
        if len(p0) == 0:
            return
        self.a.append(p0); self.b.append(p1); self.i.append(ii)
        self.w.append(np.full(len(p0), -abs(hw)))

    def dashed(self, p0, p1, inten, hw, dash=13.0, gap=10.0, phase=0.0):
        p0 = np.asarray(p0, float); p1 = np.asarray(p1, float)
        L = float(np.hypot(*(p1 - p0)))
        if L < 1.0 or inten <= 0.002:
            return
        u = (p1 - p0) / L
        s0 = np.arange(-((phase) % (dash + gap)), L, dash + gap)
        s1 = np.clip(s0 + dash, 0, L)
        s0 = np.clip(s0, 0, L)
        ok = s1 - s0 > 0.5
        s0, s1 = s0[ok], s1[ok]
        self.a.append(p0 + s0[:, None] * u); self.b.append(p0 + s1[:, None] * u)
        self.i.append(np.full(len(s0), float(inten)))
        self.w.append(np.full(len(s0), -abs(hw)))

    def dot(self, p, inten, r):
        if inten > 0.002:
            self.d.append([p[0], p[1], inten, r])

    def out_lines(self, cam):
        if not self.a:
            return np.zeros((0, 6), "f4")
        cx, cy, z, ay = cam
        a = np.vstack(self.a); b = np.vstack(self.b)
        sa = np.column_stack([W / 2 + (a[:, 0] - cx) * z, ay + (a[:, 1] - cy) * z])
        sb = np.column_stack([W / 2 + (b[:, 0] - cx) * z, ay + (b[:, 1] - cy) * z])
        w = np.concatenate(self.w) * np.sqrt(z / 0.64)
        inten = np.concatenate(self.i)
        ymid = np.maximum(sa[:, 1], sb[:, 1])
        inten = inten * (1 - ss((ymid - (CAP_TOP - 90)) / 70))
        inten = inten * ss((np.minimum(sa[:, 1], sb[:, 1]) - 170) / 110)
        inten = inten * mark_clear(0.5 * (sa + sb))
        keep = inten > 0.004
        return np.column_stack([sa, sb, inten, w])[keep].astype("f4")

    def out_dots(self, cam):
        if not self.d:
            return np.zeros((0, 4), "f4")
        cx, cy, z, ay = cam
        d = np.asarray(self.d, float)
        x = W / 2 + (d[:, 0] - cx) * z
        y = ay + (d[:, 1] - cy) * z
        inten = d[:, 2] * (1 - ss((y - (CAP_TOP - 90)) / 70)) * ss((y - 170) / 110)
        inten = inten * mark_clear(np.column_stack([x, y]))
        r = d[:, 3] * np.sqrt(z / 0.64)
        return np.column_stack([x, y, inten, r]).astype("f4")


MARK = (W / 2, 300.0, 72.0)        # watermark centre (x, y) and keep-clear radius, screen px


def mark_clear(p):
    d = np.hypot(p[:, 0] - MARK[0], p[:, 1] - MARK[1]) / MARK[2]
    return ss((d - 1.0) / 0.5)


def circle(c, r, n=200, a0=-90.0, sweep=1.0):
    a = np.deg2rad(a0) + np.linspace(0, TAU * sweep, max(2, int(n * abs(sweep)) + 2))
    return np.column_stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)])


def dash_mask(n, on=3, off=2):
    return ((np.arange(n) % (on + off)) < on).astype(float)


def draw_wheel(S, c, ang, inten, hol):
    """A person: circle, spoke, dot. hol 0 = solid, 1 = hollow echo."""
    if inten <= 0.003:
        return
    pts = circle(c, R, n=200)
    mask = 1.0 - hol * (1.0 - dash_mask(len(pts) - 1, 4, 3))
    S.poly(pts, inten * 0.40 * (1 - 0.35 * hol) * mask, 1.3)
    p = c + R * np.array([np.cos(ang), np.sin(ang)])
    S.poly([c, p], inten * 0.38 * (1 - 0.4 * hol), 1.1)
    S.dot(c, inten * 0.35, 3.0)
    S.dot(p, inten * (1 - hol), 8.0)
    S.dot(p, inten * 0.18 * (1 - hol), 20.0)
    if hol > 0.01:
        S.poly(circle(p, 13.0, n=40), inten * 0.95 * hol, 1.5, closed=False)
    return p


def draw_trail(S, t, inten=1.0):
    L = track(TRAIL_L, t)
    ex = track(TRAIL_EXP, t)
    n = int(np.clip(L * 600, 60, 3000))
    s = t - L * np.linspace(1.0, 0.0, n + 1)          # oldest .. newest
    pts = pen(s)
    f = np.linspace(1.0, 0.0, n)                       # age fraction per segment
    k = (1 - f) ** ex
    rb = track(RIBBON, t)
    S.poly(pts, inten * 0.95 * k, track(TRAIL_W, t) + 0.6 * rb)
    if rb > 0.01:
        S.poly(pts, inten * 0.40 * rb * k, 6.0)
        S.poly(pts, inten * 0.20 * rb * k, 13.0)


def draw_ripples(S, t):
    for k, tc in enumerate((T_VOICE, T_HAND, T_RELIEF)):
        age = t - tc
        if 0 <= age < 1.7:
            u = age / 1.7
            r = R + (55 + 22 * k) * eout(u)
            S.poly(circle(F, r, n=220), 0.6 * (1 - u) ** 2 * ss(age / 0.1), 1.4, closed=False)


def draw_rod(S, t, pa, pb):
    fr = rod_frac(t)
    e = echo_i(t)
    if fr <= 0 or e <= 0.003 or pb is None:
        return
    u = float(ss((t - (T_LAND - 0.25)) / 0.6))      # rod breaks at the middle and retracts
    if u <= 0:
        S.poly([pa, pb], 0.55, 1.3, frac=fr)
    elif u < 1:
        mid = 0.5 * (pa + pb)
        S.poly([pa, mid], 0.55 * (1 - u), 1.3, frac=1 - u)
        S.poly([pb, mid], 0.55 * (1 - u), 1.3, frac=1 - u)
    if fr < 1:
        S.dot(pa + (pb - pa) * fr, 0.9, 6.0)
    flash = float(np.exp(-max(t - (T_MACHINE + 0.63), 0) / 0.35)) * (t > T_MACHINE + 0.5)
    if flash > 0.01:
        S.dot(pb, 0.9 * flash, 16.0)


def draw_ring(S, r, meet, sw, gap, inten, t_close):
    """A wall ring drawn from its bottom both ways, closing at the top (meet); gap opens
    it again from the top."""
    if sw <= 0 or inten <= 0.003:
        return
    start = np.degrees(meet) + 180.0
    ext = 180.0 * sw - (gap if sw > 0.999 else 0.0)
    if ext <= 0.2:
        return
    for sgn in (1, -1):
        S.poly(circle(C, r, n=420, a0=start, sweep=sgn * ext / 360.0), inten, 1.0)
        if sw < 1 or gap > 0:
            a = np.deg2rad(start + sgn * ext)
            S.dot(C + r * np.array([np.cos(a), np.sin(a)]),
                  0.8 * inten / 0.3 * float(np.clip(ext / 40.0, 0, 1)), 5.0)
    close = float(np.exp(-max(t_close[1] - t_close[0], 0) / 0.5)) * (sw > 0.995) * (gap <= 0)
    if close > 0.01:
        S.dot(C + r * np.array([np.cos(meet), np.sin(meet)]), 0.9 * close, 18.0)


def draw_wall(S, t):
    gap = wall_gap(t)
    breathe = 1.0 + 0.5 * float(np.exp(-abs(t - (T_NEITHER + 0.2)) / 0.5))
    draw_ring(S, WALL_R, WALL_MEET, wall_sweep(t), gap, 0.30 * breathe,
              (T_OUTSIDE + 1.35, t))
    draw_ring(S, TOWN_R, TOWN_MEET, town_sweep(t), gap, 0.22 * breathe,
              (T_TOWN + 0.9, t))


def draw_real(S, t):
    ri = real_i(t)
    if ri <= 0.003:
        return None
    rc = real_pos(t)
    pr = draw_wheel(S, rc, float(ang_c(t)), ri, 0.0)
    g = outer_guide(t)
    if g > 0:
        yw = float(wall_y(pr[0]))
        end = np.array([pr[0], pr[1] + (yw - pr[1]) * g])
        S.dashed(pr, end, 0.20 * ri, 0.8)
        hit = float(np.exp(-max(t - T_HAPPENS, 0) / 0.6)) if t >= T_HAPPENS - 0.02 else 0.0
        if g > 0.99:
            S.dot(end, ri * (0.45 + 0.55 * hit), 5.0 + 10.0 * hit)
    return pr


def draw_ghost(S, t):
    """What you hoped: the perfect circle, faint, under the real figure."""
    g = float(ss((t - (T_HOPED - 0.9)) / 0.9)) * (1 - float(ss((t - (DUR - 2.4)) / 1.4)))
    g *= 1.0 + 1.2 * float(np.exp(-abs(t - (T_PERFECT + 0.1)) / 0.4))
    if g > 0.003:
        S.poly(circle(F, R, n=260), 0.12 * g, 1.2, closed=False)


# ---------------------------------------------------------------- frame
def build(t):
    S = Scene()
    a = float(ang_a(t)); b = float(ang_b(t))
    hol = hollow(t)
    pa = draw_wheel(S, YC, a, 1.0, 0.0)
    pb = draw_wheel(S, OC, b, echo_i(t), hol)
    q = pen(t)
    S.dashed(pa, q, 0.17, 0.8)
    m = float(mix_real(t))
    if pb is not None:
        S.dashed(pb, q, 0.17 * echo_i(t) * (1 - m), 0.8)
    draw_rod(S, t, pa, pb)
    draw_ripples(S, t)
    draw_wall(S, t)
    pr = draw_real(S, t)
    draw_bead(S, t, pa, q, pb)
    draw_spur(S, t, pb, pr)
    if pr is not None and m > 0:
        S.dashed(pr, q, 0.17 * m, 0.8)
    land = t - T_LAND
    if 0 <= land < 1.2:
        S.poly(circle(OC, R + 45 * eout(land / 1.2), n=200), 0.5 * (1 - land / 1.2) ** 2, 1.3)
        S.dot(OC, 0.8 * np.exp(-land / 0.3), 16.0)
    draw_ghost(S, t)
    flash = (1.0 + 0.6 * float(np.exp(-abs(t - T_VALUE) / 0.35))
             + 0.5 * float(np.exp(-abs(t - (T_DIFF + 0.2)) / 0.6))
             + 0.25 * float(np.exp(-abs(t - (T_HAPPINESS + 0.3)) / 0.7)))
    draw_trail(S, t, flash)
    S.dot(q, 1.0, 7.0)
    S.dot(q, 0.2, 18.0)
    return S


_cache = {}


def _get(t):
    if t not in _cache:
        _cache.clear()
        S = build(t)
        cam = camera(t)
        _cache[t] = (S.out_lines(cam), S.out_dots(cam))
    return _cache[t]


def lines(t):
    return _get(t)[0]


def dots(t):
    return _get(t)[1], 1.0


BEATS = [(T_CAME - 0.35, 0.4), (T_MACHINE + 0.63, 0.8), (T_VOICE, 0.6), (T_HAND, 0.7),
         (T_RELIEF, 0.8), (T_OUTSIDE + 1.35, 0.7), (T_VALUE, 1.0),
         (BEAD[1], 0.7), (SPUR[1], 0.8), (T_TOWN + 0.9, 0.7), (T_LAND, 0.9), (T_DIFF + 0.2, 1.0)]
CONTACT_T = [0.0, 1.6, 3.2, 5.4, 6.6, 9.8, 12.2, 13.6, 16.5, 19.6, 21.9, 24.5, 27.2, 30.1,
             33.9, 36.5, 39.5, 42.5, 44.9, 45.7, 46.5, 47.6, 49.5, 51.0, 52.4, 53.6, 54.6, 55.6]
