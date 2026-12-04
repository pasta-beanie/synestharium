"""sim.py: reel 56, Does the Future Organise the Present? See brief.md.

Vocabulary (same look everywhere):
  now       bright dot with a solid fading trail: the system in the present; the trail is
            the only solid record of what actually happened
  event     solid hollow ring on a ballistic arc: what's coming (ball, rain); never reacts
  forecast  evenly spaced dots flowing away from now, ending in a dotted ghost ring (same
            size as an event): an expected future. A ghost that comes true snaps solid;
            one that doesn't scatters into dust
  model     thin circle around now with a miniature dot and ring inside: the predictive
            model, here, now; forecasts leave from its rim

World units are full-size px around the focal point (y down). Camera = (world cx, cy, zoom,
screen anchor y), screen x centred. Pure function of t, no state between frames.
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
TITLE_UNTIL = TIMING["title_until_s"]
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


def ein(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x


def win(t, a, b, fi=0.4, fo=0.6):
    """1 inside [a, b], smooth fade in before a and out after b."""
    v = ss((t - (a - fi)) / fi) * (1 - ss((t - b) / fo))
    return float(v) if np.ndim(v) == 0 else v


def track(keys, t):
    """Eased keyframes [(t, v), ...]: holds outside, smoothstep between keys."""
    v = keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t >= a:
            f = float(ss((t - a) / (b - a))) if b > a else 1.0
            v = tuple(p + (q - p) * f for p, q in zip(va, vb)) if isinstance(va, tuple) \
                else va + (vb - va) * f
    return v


def bump(t, tc, rise=0.2, fall=0.7):
    if t < tc:
        return float(ss((t - (tc - rise)) / rise))
    return float(np.exp(-(t - tc) / fall))


class Spline:
    """Cubic Hermite path through (t, (x, y)[, (vx, vy)]) keys; velocities default to
    Catmull-Rom (zero at the ends). Vectorised over t; holds outside the keys."""

    def __init__(self, keys):
        self.t = np.array([k[0] for k in keys], float)
        self.p = np.array([k[1] for k in keys], float)
        v = []
        for i, k in enumerate(keys):
            if len(k) > 2 and k[2] is not None:
                v.append(k[2])
            elif i == 0 or i == len(keys) - 1:
                v.append((0.0, 0.0))
            else:
                v.append((self.p[i + 1] - self.p[i - 1]) / (self.t[i + 1] - self.t[i - 1]))
        self.v = np.array(v, float)

    def __call__(self, t):
        t = np.atleast_1d(np.asarray(t, float))
        tc = np.clip(t, self.t[0], self.t[-1])
        i = np.clip(np.searchsorted(self.t, tc, side="right") - 1, 0, len(self.t) - 2)
        t0, t1 = self.t[i], self.t[i + 1]
        h = (t1 - t0)[:, None]
        u = ((tc - t0) / (t1 - t0))[:, None]
        h00 = 2 * u ** 3 - 3 * u ** 2 + 1
        h10 = u ** 3 - 2 * u ** 2 + u
        h01 = -2 * u ** 3 + 3 * u ** 2
        h11 = u ** 3 - u ** 2
        return h00 * self.p[i] + h10 * h * self.v[i] + h01 * self.p[i + 1] + h11 * h * self.v[i + 1]


def ballistic(a, ta, b, tb, g=200.0):
    """Thrown path: at a at time ta, at b at time tb, under gravity g (world px/s^2, down)."""
    T = tb - ta
    v0 = np.array([(b[0] - a[0]) / T, (b[1] - a[1] - 0.5 * g * T * T) / T])
    a = np.asarray(a, float)

    def f(t):
        s = np.atleast_1d(np.asarray(t, float))[:, None] - ta
        return a + v0 * s + np.array([0.0, 0.5 * g]) * s * s
    return f


def resample(pts, spacing, phase=0.0, upto=None):
    """Points every `spacing` along a polyline, starting at arc length `phase`, up to
    arc length `upto`. Returns (points, arc length of each, total length)."""
    pts = np.asarray(pts, float)
    seg = np.hypot(*np.diff(pts, axis=0).T)
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    L = cum[-1]
    end = L if upto is None else min(L, upto)
    s = np.arange(phase % spacing, end + 1e-6, spacing)
    return np.column_stack([np.interp(s, cum, pts[:, 0]), np.interp(s, cum, pts[:, 1])]), s, L


def circle(c, r, n=120, a0=0.0, sweep=1.0):
    a = a0 + np.linspace(0, TAU * sweep, max(2, int(n * sweep) + 2))
    return np.column_stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)])


def qbez(p0, p1, p2, n=60):
    u = np.linspace(0, 1, n)[:, None]
    p0, p1, p2 = (np.asarray(p, float) for p in (p0, p1, p2))
    return (1 - u) ** 2 * p0 + 2 * (1 - u) * u * p1 + u ** 2 * p2


def hash01(k):
    return (np.sin(np.asarray(k, float) * 12.9898 + 78.233) * 43758.5453) % 1.0


# ---------------------------------------------------------------- drawing buffers
class Canvas:
    """World-space segments and dots; converted to screen px at the end."""

    def __init__(self):
        self.a, self.b, self.li, self.w = [], [], [], []
        self.d, self.di, self.dr = [], [], []

    def poly(self, pts, inten, hw, closed=False):
        pts = np.asarray(pts, float)
        if closed:
            pts = np.vstack([pts, pts[:1]])
        if len(pts) < 2:
            return
        n = len(pts) - 1
        inten = np.broadcast_to(np.asarray(inten, float), (n,)) if np.ndim(inten) \
            else np.full(n, float(inten))
        self.a.append(pts[:-1]); self.b.append(pts[1:])
        self.li.append(inten); self.w.append(np.full(n, -abs(hw)))

    def dot(self, pts, inten, r):
        pts = np.atleast_2d(np.asarray(pts, float))
        if len(pts) == 0:
            return
        self.d.append(pts)
        self.di.append(np.broadcast_to(np.asarray(inten, float), (len(pts),)).copy())
        self.dr.append(np.broadcast_to(np.asarray(r, float), (len(pts),)).copy())

    @staticmethod
    def _fade(y):
        return 1 - ss((y - (CAP_TOP - 100)) / 80)

    def lines_out(self, cam):
        if not self.a:
            return np.zeros((0, 6), "f4")
        cx, cy, z, ay = cam
        a = np.vstack(self.a); b = np.vstack(self.b)
        sa = np.column_stack([W / 2 + (a[:, 0] - cx) * z, ay + (a[:, 1] - cy) * z])
        sb = np.column_stack([W / 2 + (b[:, 0] - cx) * z, ay + (b[:, 1] - cy) * z])
        w = np.concatenate(self.w) * np.sqrt(z / 0.64)
        inten = np.concatenate(self.li) * self._fade(np.maximum(sa[:, 1], sb[:, 1]))
        keep = inten > 0.004
        return np.column_stack([sa, sb, inten, w])[keep].astype("f4")

    def dots_out(self, cam):
        if not self.d:
            return np.zeros((0, 4), "f4")
        cx, cy, z, ay = cam
        p = np.vstack(self.d)
        sp = np.column_stack([W / 2 + (p[:, 0] - cx) * z, ay + (p[:, 1] - cy) * z])
        r = np.concatenate(self.dr) * np.sqrt(z / 0.64)
        inten = np.concatenate(self.di) * self._fade(sp[:, 1])
        keep = inten > 0.004
        return np.column_stack([sp, inten, r])[keep].astype("f4")


# ---------------------------------------------------------------- look constants
RING_R = 80.0          # event and ghost radius (world px)
RING_HW = 2.8
RING_I = 0.85
NOW_R = 9.0
TRAIL_HW = 2.4
FDOT_R = 3.6           # forecast dot radius (screen px at zoom 0.64)
FDOT_SP = 22.0         # forecast dot spacing (world px)
FDOT_I = 0.5
GHOST_N = 20           # dots in a ghost ring
MODEL_R = 150.0

# ---------------------------------------------------------------- key times
T_MOVE = wt("move")
T_REACH = wt("you", after=2.7)          # catch 1
T_HAPPENED = wt("happened")
T_NOW1 = wt("now", after=7.0)           # catch 2
T_ROSEN = wt("robert")
T_SYSTEMS = wt("systems")
T_MODEL = wt("model")
T_THEMSELVES = wt("themselves")
T_ENV = wt("environment")
T_PRESENT = wt("present")
T_HERE = wt("here")
T_NOW2 = wt("now", after=20.4)
T_NO = wt("no", after=21.0)
T_FUTURE = wt("future", after=24.0)
T_IMAGINE = wt("imagine")
T_FORECAST = wt("forecast")
T_LEAVE = wt("leave")
T_NEVER = wt("never")
T_PREDICTED = wt("predicted")
T_CHANGED = wt("changed")
T_PERHAPS = wt("perhaps")
T_POSS = wt("possibilities")
T_RESPOND = wt("responding")
T_WORLDS = wt("worlds")
T_NEVER2 = wt("never", after=41.0)
T_CAPACITY = wt("capacity")
T_PREPARE = wt("prepare")
T_US = wt("us", after=45.0)
T_MISTAKEN = wt("mistaken")
T_FORECAST2 = wt("forecast", after=47.0)
T_REAL = wt("real")
T_MISTAKE = wt("mistake", after=49.7)
T_WHICH = wt("which")
T_POSSIBLE = wt("possible", after=51.0)
T_SHAPING = wt("shaping")
T_REVISE = wt("revise")

CAM_OPEN = (0.0, 0.0, 1.0, 960.0)       # frame one, and the last frame for the loop
CAM_MAIN = (100.0, -40.0, 0.64, 900.0)

# ---------------------------------------------------------------- scene 1: intercept
N0 = (-150.0, 230.0)                    # now on frame one
M1 = (90.0, 110.0)                      # catch 1
G2 = (300.0, -200.0)                    # ghost / catch 2
RING1_T0 = -1.6
RING1 = ballistic((-400.0, -100.0), 0.0, M1, T_REACH)
RING2_T0 = 5.0
RING2 = ballistic((1050.0, 150.0), RING2_T0, G2, T_NOW1)

# ---------------------------------------------------------------- scene 2: the model
# miniature, in model-local world px (model radius MODEL_R): a little replay of the catch
MINI_A = np.array([-50.0, 64.0])        # mini self at rest
MINI_C = np.array([-62.0, -26.0])       # mini forecast control point
MINI_B = np.array([40.0, -48.0])        # mini ghost / catch spot
MINI_RR = 26.0                          # mini ring radius
MINI_ARC = qbez(MINI_A, MINI_C, MINI_B, 40)
MINI_ARC120 = qbez(MINI_A, MINI_C, MINI_B, 120)
MINI_PERIOD = 2.4
MINI_T0 = T_ENV - 0.25                  # first mini throw
PROJ = 5.0                              # mini forecast -> full-size forecast scale
P2 = np.array([372.0, -300.0])          # now when the forecast is projected
F2 = P2 + (qbez(MINI_A, MINI_C, MINI_B, 120) - MINI_A) * PROJ
_F2L = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(F2, axis=0).T))])
E2 = F2[-1]
CAM2 = (P2 + E2) / 2 + np.array([10.0, 20.0])



def f2_at(s):
    return np.array([np.interp(s, _F2L, F2[:, 0]), np.interp(s, _F2L, F2[:, 1])])


def f2_arc(t):
    """Arc length along F2 that now has reached at time t (after the projection)."""
    u = t - (T_PRESENT + 0.5)
    return 0.0 if u <= 0 else 34.0 * u * ss(u / 1.6)


# ---------------------------------------------------------------- scene 3: the forecast
Q3 = f2_at(f2_arc(26.0))                # now when the day's plan starts
_d = f2_at(f2_arc(26.0) + 5.0) - f2_at(f2_arc(26.0) - 5.0)
D3 = _d / np.hypot(*_d)                 # heading: the plan runs straight on
L3 = np.array([D3[1], -D3[0]])          # left of the heading
PLAN = Q3 + np.linspace(0, 1000.0, 120)[:, None] * D3
X3 = Q3 + 470.0 * D3                    # where the forecast puts the rain
S3_DEPART = 175.0                       # arc length along the plan where now turns off
S3_KEYS = [
    (27.0, tuple(Q3 + 42.0 * D3)),
    (T_LEAVE, tuple(Q3 + S3_DEPART * D3)),
    (T_LEAVE + 1.4, tuple(Q3 + 300.0 * D3 + 175.0 * L3)),
    (T_NEVER + 0.4, tuple(Q3 + 440.0 * D3 + 295.0 * L3)),
    (T_CHANGED, tuple(Q3 + 640.0 * D3 + 315.0 * L3)),
    (T_PERHAPS, tuple(Q3 + 770.0 * D3 + 305.0 * L3)),
]
CAM3 = Q3 + 300.0 * D3
CAM3B = Q3 + 380.0 * D3 + 135.0 * L3


# ---------------------------------------------------------------- scene 4: possibilities
def _u(a):
    return np.array([np.cos(a), np.sin(a)])


def branch(centre, th, reach=360.0, twist=0.3, n=60):
    """A forecast leaving the model's rim at angle th, curving a little (a pinwheel when
    many bloom at once); its ghost sits at the end."""
    c = np.asarray(centre, float)
    return qbez(c + MODEL_R * _u(th), c + 262.0 * _u(th + 0.05), c + reach * _u(th + twist), n)


def arclen(p):
    return np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(p, axis=0).T))])


def along(p, cum, s):
    return np.array([np.interp(s, cum, p[:, 0]), np.interp(s, cum, p[:, 1])])


FC4 = Q3 + 845.0 * D3 + 305.0 * L3     # the bloom's centre: now stops here
TH4 = -np.pi / 2 + np.pi / 10 + TAU * np.arange(10) / 10   # 10 branches
A4 = 2                                  # the prepared branch (up-right)
B4 = 7                                  # the last other survivor (left)
BR4 = [branch(FC4, th) for th in TH4]
BR4_L = [arclen(b) for b in BR4]
GA4 = BR4[A4][-1]                        # where the prepared catch lands
T_CATCH4 = T_PREPARE + 0.2
RING4 = ballistic(GA4 + np.array([720.0, 220.0]), T_CAPACITY - 0.5, GA4, T_CATCH4)
SC4 = {k: T_NEVER2 - 0.1 + 0.17 * j for j, k in enumerate([0, 5, 9, 3, 6, 1, 8, 4])}
SC4[B4] = T_CAPACITY + 0.2


def a4_arc(t):
    """Now's arc length along the prepared branch."""
    u = (t - (T_CAPACITY - 0.15)) / (T_CATCH4 - T_CAPACITY + 0.15)
    return float(BR4_L[A4][-1] * (ss(u) * 0.6 + ein(u) * 0.4)) if u < 1 else BR4_L[A4][-1]


# the mistake: a half fan from where the catch landed
FC5 = GA4 + np.array([18.0, -14.0])
TH5 = np.radians([-160.0, -97.0, -34.0])
M5 = 0                                  # the forecast now commits to
R5 = 2                                  # where the event actually lands
BR5 = [branch(FC5, th, reach=380.0, twist=0.22) for th in TH5]
BR5_L = [arclen(b) for b in BR5]
T_MISS = T_REAL
RING5 = ballistic(BR5[R5][-1] + np.array([640.0, 120.0]), T_FORECAST2 - 0.2, BR5[R5][-1], T_MISS)


def m5_arc(t):
    u = (t - (T_FORECAST2 + 0.35)) / (T_MISS - T_FORECAST2 - 0.35)
    return float(BR5_L[M5][-1] * ss(u))


# ---------------------------------------------------------------- scene 5: revise, loop
FC6 = BR5[M5][-1] + 30.0 * _u(TH5[M5] + 0.22) + np.array([0.0, -20.0])
TH6 = np.radians(-60.0 + 60.0 * np.arange(6))
S6, S6B = 0, 4                          # shaping branch (up-right), revised (up-left)
T_SETTLE = DUR - 0.95                   # now at rest, as on frame one


def rot6(t):
    """The six futures turn slowly, so the question never sits still."""
    return 0.055 * (t - T_REVISE)


N_END = FC6 + 150.0 * _u(TH6[S6B] + rot6(T_SETTLE) + 0.08)
OFF = N_END - np.asarray(N0)            # the opening, translated to where now ends


NOW = Spline([
    (-4.0, N0),
    (T_MOVE - 0.05, N0, (0.0, 0.0)),
    (T_MOVE + 1.25, (-30.0, 190.0)),
    (T_REACH, M1),
    (T_REACH + 1.4, (170.0, 60.0)),
    (T_HAPPENED + 0.3, (190.0, 10.0)),
    (T_NOW1, G2),
    (T_NOW1 + 2.2, (335.0, -262.0)),
    (14.0, (360.0, -288.0)),
    (T_PRESENT + 0.5, tuple(P2), (4.0, -6.0)),
] + [(tt, tuple(f2_at(f2_arc(tt)))) for tt in np.arange(T_PRESENT + 1.5, 25.5, 1.0)]
    + [(26.0, tuple(Q3))] + S3_KEYS + [
    (T_POSS - 0.3, tuple(FC4), (0.0, 0.0)),
    (T_RESPOND + 0.25, tuple(FC4 + 24.0 * _u(TH4[1])), (0.0, 0.0)),
    (T_WORLDS + 0.2, tuple(FC4 + 24.0 * _u(TH4[6])), (0.0, 0.0)),
    (T_CAPACITY - 0.15, tuple(FC4), (0.0, 0.0)),
] + [(tt, tuple(along(BR4[A4], BR4_L[A4], a4_arc(tt))))
     for tt in np.linspace(T_CAPACITY + 0.15, T_CATCH4, 6)] + [
    (T_CATCH4 + 0.8, tuple(GA4 + np.array([16.0, -12.0]))),
    (T_FORECAST2 + 0.35, tuple(FC5), (0.0, 0.0)),
] + [(tt, tuple(along(BR5[M5], BR5_L[M5], m5_arc(tt))))
     for tt in np.linspace(T_FORECAST2 + 0.85, T_MISS, 5)] + [
    (T_MISS + 1.0, tuple(BR5[M5][-1] + 30.0 * _u(TH5[M5] + 0.22))),
    (T_POSSIBLE - 0.2, tuple(FC6), (0.0, 0.0)),
    (T_SHAPING + 0.2, tuple(FC6), (0.0, 0.0)),
    (T_REVISE, tuple(FC6 + 42.0 * _u(TH6[S6] + rot6(T_REVISE) + 0.05))),
    (T_SETTLE, tuple(N_END), (0.0, 0.0)),
    (DUR + 4.0, tuple(N_END), (0.0, 0.0)),
])


def now_pos(t):
    return NOW(t)[0]


def camera(t):
    return track([
        (0.0, CAM_OPEN),
        (TITLE_UNTIL, CAM_OPEN),
        (TITLE_UNTIL + 1.7, CAM_MAIN),
        (9.2, CAM_MAIN),
        (12.8, (352.0, -282.0, 1.45, 860.0)),
        (T_PRESENT - 0.4, (372.0, -300.0, 1.45, 860.0)),
        (T_PRESENT + 1.5, (CAM2[0], CAM2[1], 0.86, 850.0)),
        (25.0, (CAM2[0] + 30.0, CAM2[1] - 40.0, 0.86, 850.0)),
        (27.0, (CAM3[0], CAM3[1], 0.66, 880.0)),
        (T_NEVER, (CAM3[0] + 60 * L3[0], CAM3[1] + 60 * L3[1], 0.66, 880.0)),
        (T_CHANGED - 0.2, (CAM3B[0], CAM3B[1], 0.5, 860.0)),
        (T_PERHAPS - 0.6, (CAM3B[0], CAM3B[1], 0.5, 860.0)),
        (T_POSS - 0.2, (FC4[0], FC4[1], 0.64, 880.0)),
        (T_CAPACITY - 0.3, (FC4[0], FC4[1], 0.64, 880.0)),
        (T_CATCH4 + 0.6, (FC4[0] + 120.0, FC4[1] - 110.0, 0.64, 900.0)),
        (T_FORECAST2, (FC5[0], FC5[1] - 150.0, 0.62, 900.0)),
        (T_MISS + 1.2, (FC5[0] - 40.0, FC5[1] - 170.0, 0.62, 900.0)),
        (T_POSSIBLE, (FC6[0], FC6[1] - 30.0, 0.64, 880.0)),
        (T_REVISE + 0.3, (FC6[0], FC6[1] - 30.0, 0.64, 880.0)),
        (T_SETTLE, (CAM_OPEN[0] + OFF[0], CAM_OPEN[1] + OFF[1], CAM_OPEN[2], CAM_OPEN[3])),
    ], t)


def trail_len(t):
    # the trail lengthens through scene 3 so the pull-back shows the whole bent day
    return track([(0.0, 3.2), (26.0, 3.2), (T_CHANGED - 0.5, T_CHANGED - 0.5 - 25.6),
                  (T_PERHAPS, T_PERHAPS - 25.6), (T_PERHAPS + 2.5, 3.2),
                  (T_REVISE + 0.4, 3.2), (T_SETTLE, 0.9)], t)


def draw_now(C, t, inten=1.0):
    L = trail_len(t)
    ts = np.linspace(t - L, t, max(48, int(L * 24)))
    p = NOW(ts)
    age = (t - ts[:-1]) / L
    ti = 0.62 * inten * (1 - age) ** (1.4 if L < 4 else 0.7)
    # "changed": the part of the trail that left the plan brightens
    tm = 0.5 * (ts[:-1] + ts[1:])
    ti = ti + 0.5 * bump(t, T_CHANGED, 0.25, 1.2) * win(tm, T_LEAVE, T_NEVER + 0.4, 0.5, 0.8)
    # "very real mistake": the stretch that followed the wrong forecast flares
    ti = ti + 0.6 * bump(t, T_MISS + 0.05, 0.15, 1.3) * win(tm, T_FORECAST2 + 0.5, T_MISS, 0.3, 0.2)
    C.poly(p, ti, TRAIL_HW)
    C.dot(p[-1], inten, NOW_R)
    C.dot(p[-1], 0.12 * inten, NOW_R * 2.6)


def draw_trace(C, path, t, t0, t1, fade=3.5, inten=0.16):
    """Faint persistent trace of an event's actual flight, from t0 to min(t, t1)."""
    f = 1 - ss((t - t1) / fade) if t > t1 else 1.0
    if t <= t0 or f <= 0:
        return
    ts = np.linspace(t0, min(t, t1), 60)
    p = path(ts)
    c = p[-1]
    p = p[np.hypot(p[:, 0] - c[0], p[:, 1] - c[1]) > RING_R + 5]
    C.poly(p, inten * f, 1.0)


def draw_ring(C, c, inten, r=RING_R, hw=RING_HW):
    if inten > 0.003:
        C.poly(circle(c, r, n=110), inten, hw, closed=True)


def draw_thrown(C, path, t, t_end, inten=1.0, tail=0.6, hw=RING_HW):
    """An event ring flying along `path`, with a short comet tail from its back edge."""
    c = path(t)[0]
    draw_ring(C, c, RING_I * inten, hw=hw)
    ts = np.linspace(t - tail, t, 24)
    p = path(ts)
    d = np.hypot(p[:, 0] - c[0], p[:, 1] - c[1])
    keep = d > RING_R + 4
    if keep.sum() >= 2:
        q = p[keep]
        age = (t - ts[keep][:-1]) / tail
        C.poly(q, 0.45 * inten * (1 - age), 1.8 + 0.4 * (hw - RING_HW))


def ghost_pts(c, a0=0.0):
    a = a0 + TAU * np.arange(GHOST_N) / GHOST_N
    return np.column_stack([c[0] + RING_R * np.cos(a), c[1] + RING_R * np.sin(a)])


def draw_ghost(C, c, t, t_in, dur_in=0.7, inten=1.0, a0=-np.pi / 2, t_snap=None,
               t_scatter=None, linger=0.0):
    """Dotted ghost ring: dots fade in one by one from a0; snaps solid at t_snap, or
    scatters into dust at t_scatter."""
    pts = ghost_pts(c, a0)
    k = np.arange(GHOST_N)
    a_in = ss((t - t_in - dur_in * k / GHOST_N) / 0.25)
    i = FDOT_I * 1.2 * inten * a_in
    if t_snap is not None:
        i = i * (1 - ss((t - t_snap) / 0.25))
        solid = ss((t - t_snap + 0.05) / 0.12)
        flash = bump(t, t_snap, 0.05, 0.5)
        draw_ring(C, c, (RING_I + 0.7 * flash) * solid * inten)
    if t_scatter is not None:
        u = np.clip((t - t_scatter) / 1.4, 0, 1)
        dirs = pts - np.asarray(c)
        dirs /= np.linalg.norm(dirs, axis=1, keepdims=True)
        jit = (hash01(k) - 0.5)[:, None] * np.column_stack([-dirs[:, 1], dirs[:, 0]])
        pts = pts + (dirs * (14 + 40 * hash01(k + 7))[:, None] + jit * 50) * eout(u)
        i = i * ((1 - ss(u * 1.1)) * (1 - linger) + linger * 0.3)
    C.dot(pts, i, FDOT_R)


def draw_ripple(C, c, t, t0, dur=1.4, r1=260.0, inten=0.55):
    u = (t - t0) / dur
    if 0 < u < 1:
        draw_ring(C, c, inten * (1 - u) ** 1.5, r=RING_R + (r1 - RING_R) * eout(u), hw=1.4)


def opening_boost(t):
    """Ring 1 is a little bolder until the catch: the hook (also on the loop's last frames)."""
    return 1 - float(ss((t - 1.6) / 1.3))


def scene1(C, t):
    # catch 1: ring 1 flies in, rides with now after the catch and fades
    draw_trace(C, RING1, t, RING1_T0, T_REACH)
    draw_trace(C, RING2, t, RING2_T0, T_NOW1)
    if t < T_REACH:
        ob = opening_boost(t)
        draw_thrown(C, RING1, t, T_REACH, inten=1 + 0.25 * ob, hw=RING_HW + 1.2 * ob)
    elif t < T_HAPPENED + 0.8:
        f = 1 - ss((t - T_HAPPENED + 0.3) / 1.1)
        draw_ring(C, now_pos(t), (RING_I + 0.7 * bump(t, T_REACH, 0.05, 0.4)) * f)
        draw_ripple(C, M1, t, T_REACH)
    # throw 2: the ghost comes first, the ring lands in it on "now"
    if T_HAPPENED - 0.1 < t < T_NOW1:
        draw_ghost(C, G2, t, T_HAPPENED - 0.1, dur_in=0.8, t_snap=T_NOW1)
    if 5.0 < t < T_NOW1:
        draw_thrown(C, RING2, t, T_NOW1)
    if T_NOW1 <= t < T_SYSTEMS + 0.8:
        # the caught ring rides with now, then widens into the model (on "systems")
        g = float(ss((t - T_ROSEN) / (T_SYSTEMS + 0.75 - T_ROSEN)))
        flash = 0.7 * bump(t, T_NOW1, 0.05, 0.4)
        C.poly(circle(now_pos(t), RING_R + (MODEL_R - RING_R) * g, n=140),
               (RING_I + flash) * (1 - g) + 0.32 * g, RING_HW + (1.3 - RING_HW) * g,
               closed=True)
        draw_ripple(C, G2, t, T_NOW1)


def model_state(t):
    """(sweep 0..1, intensity) of the model circle around now (it takes over from the
    widening caught ring at T_SYSTEMS + 0.75)."""
    sweep = 1.0 if T_SYSTEMS + 0.75 <= t < T_SETTLE - 0.1 else 0.0
    inten = 0.32 * sweep * (1 - float(ss((t - T_SETTLE + 1.4) / 1.3))) \
        + 0.5 * bump(t, T_SYSTEMS + 0.75, 0.1, 0.6) \
        + 0.45 * bump(t, T_HERE + 0.08, 0.12, 0.35) + 0.45 * bump(t, T_NOW2 + 0.08, 0.12, 0.45)
    return sweep, inten


def draw_model(C, t):
    sweep, inten = model_state(t)
    if sweep <= 0.002:
        return
    c = now_pos(t)
    pulse = 1 + 0.035 * (bump(t, T_HERE + 0.08, 0.12, 0.35) + bump(t, T_NOW2 + 0.08, 0.12, 0.45))
    pulse *= 1 - 0.85 * float(ss((t - T_SETTLE + 1.4) / 1.3))     # shrinks back into now
    C.poly(circle(c, MODEL_R * pulse, n=160, a0=-np.pi / 2, sweep=sweep), inten, 1.3)
    draw_mini(C, t, c)


def draw_mini(C, t, c):
    """The model's contents: a miniature self, a miniature ring and the forecast linking
    them, replaying the catch in small."""
    c = np.asarray(c)
    dim = (1 - 0.5 * float(ss((t - 25.0) / 2.0))) * (1 - float(ss((t - T_SETTLE + 1.6) / 0.8)))
    i_self = 0.75 * float(ss((t - T_THEMSELVES) / 0.4)) * dim
    i_env = float(ss((t - T_ENV + 0.3) / 0.4)) * dim
    if i_self <= 0.003:
        return
    u = ((t - MINI_T0) % MINI_PERIOD) / MINI_PERIOD if t > MINI_T0 else 0.0
    if t > MINI_T0:
        # mini self rides the mini forecast to the catch spot, then glides home
        if u < 0.15:
            k = 0.0
        elif u < 0.7:
            k = float(ss((u - 0.15) / 0.55))
        elif u < 0.85:
            k = 1.0
        else:
            k = 1 - float(ss((u - 0.85) / 0.15))
        sp = MINI_ARC[min(int(k * (len(MINI_ARC) - 1)), len(MINI_ARC) - 1)]
    else:
        sp = MINI_A
    C.dot(c + sp, i_self, 5.0)
    if i_env <= 0.003 or t < MINI_T0:
        return
    # mini forecast (dotted) from the mini self to the mini ghost
    if 0.04 < u < 0.72:
        f = float(ss((u - 0.04) / 0.1) * (1 - ss((u - 0.66) / 0.06)))
        pts, _, _ = resample(MINI_ARC[int(k * (len(MINI_ARC) - 1)):], 9.0,
                             phase=-(t * 18.0)) if k < 0.98 else (np.zeros((0, 2)), 0, 0)
        C.dot(c + pts if len(pts) else pts, 0.5 * f * i_env, 1.7)
        g = MINI_B + MINI_RR * np.column_stack([np.cos(TAU * np.arange(10) / 10),
                                                 np.sin(TAU * np.arange(10) / 10)])
        C.dot(c + g, 0.5 * f * i_env, 1.7)
    # mini ring thrown in on a small arc, landing at u = 0.7
    if u < 0.95:
        uu = min(u, 0.7) / 0.7
        rp = qbez((-120.0, -10.0), (-60.0, -150.0), MINI_B, 2)  # endpoints only
        q = (1 - uu) ** 2 * np.array([-125.0, -20.0]) + 2 * (1 - uu) * uu * np.array([-50.0, -150.0]) \
            + uu ** 2 * MINI_B
        f = float(ss(u / 0.06) * (1 - ss((u - 0.78) / 0.17)))
        flash = 0.6 * bump(u * MINI_PERIOD, 0.7 * MINI_PERIOD, 0.04, 0.25)
        C.poly(circle(c + q, MINI_RR, n=40), (0.6 + flash) * f * i_env, 1.4, closed=True)


def forecast_dots(C, path, t, s0, s1, inten, flow=30.0, r=FDOT_R, rim=None, sp=FDOT_SP,
                  tail=None):
    """Dotted forecast along `path` between arc lengths s0 and s1, dots flowing outward.
    Dots inside the model's rim (distance < rim from rim-centre) are dropped. `tail`:
    fade out over this arc length before the path's end."""
    pts, s, L = resample(path, sp, phase=t * flow, upto=s1)
    keep = s >= s0
    pts, s = pts[keep], s[keep]
    i = inten * np.ones(len(pts))
    i *= ss((s - s0) / 40.0)                    # soft near end
    i *= ss((s1 - s) / 30.0) * 0.6 + 0.4        # growing tip slightly dimmer
    if tail is not None:
        i *= ss((L - s) / tail)
    if rim is not None:
        d = np.hypot(pts[:, 0] - rim[0][0], pts[:, 1] - rim[0][1])
        i *= ss((d - rim[1] - 4) / 14.0)
    C.dot(pts, i, r)


def scene2(C, t):
    if t < T_PRESENT - 0.2 or t > 27.5:
        return
    c = now_pos(t)
    rim = (c, MODEL_R)
    # projection: the mini forecast grows out of the model to full size
    k = float(eout((t - T_PRESENT + 0.05) / 1.2))
    fade = 1 - ss((t - 25.2) / 1.4)
    path = (P2 + MINI_A * (1 - k)) + (MINI_ARC120 - MINI_A) * (1 + (PROJ - 1) * k)
    forecast_dots(C, path, t, f2_arc(t) * k, 1e9,
                  FDOT_I * fade * float(ss((t - T_PRESENT + 0.2) / 0.3)),
                  rim=rim if k > 0.3 else None)
    # no signal backward: dots stream outward along the forecast and build the ghost
    t_rel0, t_rel1 = T_NO - 0.1, T_FUTURE - 0.75
    v = 380.0
    for j in range(GHOST_N):
        tr = t_rel0 + (t_rel1 - t_rel0) * j / (GHOST_N - 1)
        if t < tr:
            continue
        s0 = f2_arc(tr) + MODEL_R
        L = _F2L[-1]
        ta = tr + (L - s0) / v
        a_slot = -np.pi * 0.75 + TAU * j / GHOST_N
        slot = E2 + RING_R * np.array([np.cos(a_slot), np.sin(a_slot)])
        if t < ta:
            p = f2_at(s0 + v * (t - tr))
            C.dot(p, 0.85 * fade, FDOT_R * 1.1)
        else:
            u = float(eout((t - ta) / 0.3))
            p = E2 * (1 - u) + slot * u
            C.dot(p, (FDOT_I * 1.2 + 0.5 * (1 - u)) * fade, FDOT_R)


_PLAN_L = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(PLAN, axis=0).T))])


def plan_at(s):
    return np.array([np.interp(s, _PLAN_L, PLAN[:, 0]), np.interp(s, _PLAN_L, PLAN[:, 1])])


def stream_build(C, t, path_at, s_from, s_to, centre, t0, t1, v=380.0, inten=1.0, a0=0.0):
    """Forecast dots stream outward along a path and assemble a ghost ring at `centre`,
    one dot per slot, released between t0 and t1. s_from(tr): where dot j leaves."""
    centre = np.asarray(centre, float)
    for j in range(GHOST_N):
        tr = t0 + (t1 - t0) * j / (GHOST_N - 1)
        if t < tr:
            continue
        s0 = s_from(tr)
        ta = tr + max(0.0, s_to - s0) / v
        a_slot = a0 + TAU * j / GHOST_N
        slot = centre + RING_R * np.array([np.cos(a_slot), np.sin(a_slot)])
        if t < ta:
            C.dot(path_at(s0 + v * (t - tr)), 0.85 * inten, FDOT_R * 1.1)
        else:
            u = float(eout((t - ta) / 0.3))
            C.dot(centre * (1 - u) + slot * u, (FDOT_I * 1.2 + 0.5 * (1 - u)) * inten, FDOT_R)
    return None


def plan_arc(t):
    """How far along the plan now is (until it turns off)."""
    p = now_pos(min(t, T_LEAVE)) - Q3
    return float(max(0.0, p @ D3))


def scene3(C, t):
    if t < 25.4 or t > T_PERHAPS + 2.0:
        return
    out = 1 - ss((t - T_PERHAPS - 0.2) / 1.6)
    c = now_pos(t)
    rim = (c, MODEL_R)
    # the plan: straight on, dotted; after now turns off it stays as the road not taken
    s_from = plan_arc(t)
    grow = float(eout((t - 25.4) / 1.4))
    keep = 1.0 if t < T_LEAVE else 0.55 + 0.45 * (1 - ss((t - T_LEAVE) / 2.0))
    forecast_dots(C, PLAN, t, s_from, 1000.0 * grow, FDOT_I * 0.85 * keep * out,
                  flow=40.0, rim=rim if t < T_LEAVE + 1.5 else None, sp=34.0, tail=260.0)
    # the forecast: dots stream out along the plan and build the rain ghost on it
    s_x = 470.0
    stream_build(C, t, plan_at, lambda tr: plan_arc(tr) + MODEL_R, s_x - RING_R, X3,
                 T_FORECAST - 0.35, T_FORECAST + 0.55, v=520.0, a0=np.pi / 2 + np.arctan2(D3[1], D3[0]),
                 inten=(1 - ss((t - T_NEVER) / 0.3)) * out)
    # "never arrives": the ghost scatters into dust
    if t > T_NEVER - 0.05:
        draw_ghost(C, X3, t, T_NEVER - 1.0, dur_in=0.01, a0=np.pi / 2 + np.arctan2(D3[1], D3[0]),
                   t_scatter=T_NEVER, inten=out, linger=1.0)


def draw_branch(C, t, path, cum, t_grow, inten=1.0, s0=0.0, t_snap=None, t_scatter=None,
                a_in=None, hi=0.0):
    """One forecast of a fan: dots grow out from the rim, its ghost assembles at the end."""
    if t < t_grow:
        return
    L = cum[-1]
    grow = float(eout((t - t_grow) / 0.8))
    gone = 1.0
    if t_scatter is not None:
        gone = 1 - float(ss((t - t_scatter) / 0.45))
    if t_snap is not None:
        gone = 1 - float(ss((t - t_snap) / 0.3))
    forecast_dots(C, path, t, s0, (L - RING_R - 10.0) * grow,
                  FDOT_I * (inten + hi) * gone, sp=26.0, flow=36.0)
    end = path[-1]
    a0 = a_in if a_in is not None else float(np.arctan2(*(path[-2] - end)[::-1]))
    draw_ghost(C, end, t, t_grow + 0.45, dur_in=0.5, inten=inten + hi, a0=a0,
               t_snap=t_snap, t_scatter=t_scatter)


def scene4(C, t):
    if t < T_POSS - 0.6 or t > T_WHICH:
        return
    # the bloom: ten possible futures; most never become actual
    if t < T_CATCH4 + 1.6:
        for k in range(10):
            hi = 0.5 * bump(t, T_RESPOND + 0.25, 0.3, 0.6) * (k == 1) \
                + 0.5 * bump(t, T_WORLDS + 0.2, 0.3, 0.6) * (k == 6)
            tg = T_POSS - 0.55 + 0.03 * k
            if k == A4:
                hi = 0.35 * float(ss((t - T_CAPACITY + 0.4) / 0.4))
                s0 = a4_arc(t) if t > T_CAPACITY - 0.15 else 0.0
                draw_branch(C, t, BR4[k], BR4_L[k], tg, s0=s0, t_snap=T_CATCH4, hi=hi)
            else:
                rot = -0.16 * (1 - float(ss((t - T_POSS + 0.4) / 4.4)))
                br = branch(FC4, TH4[k] + rot)
                draw_branch(C, t, br, arclen(br), tg, t_scatter=SC4[k], hi=hi)
        if t < T_CATCH4:
            draw_thrown(C, RING4, t, T_CATCH4)
        draw_trace(C, RING4, t, T_CAPACITY - 0.5, T_CATCH4, fade=2.0)
        if T_CATCH4 <= t:
            f = 1 - ss((t - T_CATCH4 - 0.5) / 1.0)
            draw_ring(C, now_pos(t), (RING_I + 0.7 * bump(t, T_CATCH4, 0.05, 0.4)) * f)
            draw_ripple(C, GA4, t, T_CATCH4)
    # the mistake: now commits to one forecast; the event lands in another
    if t > T_MISTAKEN - 0.3:
        out = 1 - ss((t - T_MISTAKE - 0.6) / 1.0)
        for k in range(3):
            tg = T_MISTAKEN - 0.25 + 0.08 * k
            if k == M5:
                hi = 0.45 * float(ss((t - T_FORECAST2) / 0.35))
                draw_branch(C, t, BR5[k], BR5_L[k], tg, s0=m5_arc(t), hi=hi,
                            t_scatter=T_MISS + 0.35, inten=out)
            elif k == R5:
                draw_branch(C, t, BR5[k], BR5_L[k], tg, t_snap=T_MISS, inten=out)
            else:
                draw_branch(C, t, BR5[k], BR5_L[k], tg, t_scatter=T_FORECAST2 + 0.5,
                            inten=out)
        if t < T_MISS:
            draw_thrown(C, RING5, t, T_MISS)
        draw_trace(C, RING5, t, T_FORECAST2 - 0.2, T_MISS, fade=2.0)


def scene5(C, t):
    if t < T_POSSIBLE - 0.7:
        return
    out = 1 - float(ss((t - T_SETTLE + 0.9) / 1.2))
    if out > 0.003:
        for k in range(6):
            br = branch(FC6, TH6[k] + rot6(t), reach=340.0)
            hi = 0.55 * float(ss((t - T_SHAPING + 0.1) / 0.35)) * (k == S6) \
                * (1 - float(ss((t - T_REVISE) / 0.35)))
            hi += 0.55 * float(ss((t - T_REVISE) / 0.35)) * (k == S6B)
            draw_branch(C, t, br, arclen(br), T_POSSIBLE - 0.55 + 0.04 * k,
                        inten=out * (0.75 if k not in (S6, S6B) else 1.0), hi=hi * out)
    # the loop: the opening's first throw comes in again, translated to where now rests
    if t > DUR - 1.7:
        tt = t - DUR
        ring1 = lambda x: RING1(x) + OFF
        f = float(ss((t - DUR + 1.7) / 0.6))
        draw_trace(C, ring1, tt, RING1_T0, T_REACH, inten=0.16 * f)
        ob = opening_boost(tt)
        draw_thrown(C, ring1, tt, T_REACH, inten=f * (1 + 0.25 * ob), hw=RING_HW + 1.2 * ob)


def build(t):
    C = Canvas()
    scene1(C, t)
    scene2(C, t)
    scene3(C, t)
    scene4(C, t)
    scene5(C, t)
    draw_model(C, t)
    draw_now(C, t)
    return C


def lines(t):
    return build(t).lines_out(camera(t))


def dots(t):
    return build(t).dots_out(camera(t)), 1.0


BEATS = [(T_REACH, 1.0), (T_NOW1, 1.0), (T_SYSTEMS + 0.75, 0.7), (T_PRESENT, 0.7),
         (T_HERE + 0.08, 0.6), (T_FUTURE, 0.9), (T_LEAVE, 0.6), (T_CHANGED, 0.8),
         (T_POSS, 0.9), (T_CATCH4, 1.0), (T_MISS, 0.8), (T_REVISE + 0.1, 0.9)]
CONTACT_T = [0.0, 1.6, 2.95, 5.8, 7.8, 11.0, 14.5, 16.6, 18.4, 20.4, 23.6, 24.8, 27.6, 29.2,
             31.6, 34.4, 38.7, 40.2, 42.6, 44.2, 45.2, 48.6, 49.8, 53.6, 56.4, 58.2, 59.5]
