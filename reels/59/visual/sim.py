"""sim.py: reel 59, When Does Healing Become Self-Rejection? See brief.md (scenes, beat sheet).

Vocabulary (same look everywhere):
  rings     6 nested uneven closed lines: the self, its own shape (like tree rings)
  knot      a run of small loops on the outer ring: the hurt. Heals into a smooth bump.
  template  dashed perfect circles + radial ticks from each ring to its circle: the
            correcting rule. Tick length = distance from the ideal; the rule pulls rings
            along their ticks.
  hold      a soft wide band outside the rings: care. Conditional = dim dashed track that
            fills only as the rings conform; unconditional = drawn round the form as it is.

World unit: outer ring base radius 1. Camera = (cx, cy, px per unit), eased keyframes.
Every form is driven by a few eased scalars keyed on words.json times. Pure function of t.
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
TAU = 2.0 * np.pi
PI = np.pi

SCALE = 0.64                      # Ben's default: full-size layout drawn at 0.64x
FULL = 420.0                      # px per unit at full size
S_MAIN = FULL * SCALE             # 268.8 px per unit
CAM_OPEN = (540.0, 955.0, 310.0)  # between the title (clear below 568) and the captions (1348)
CAM_MAIN = (540.0, 900.0, S_MAIN)
CAM_WIDE = (540.0, 820.0, 120.0)  # pull-back: seven held forms
CAM_SPLIT = (540.0, 900.0, 165.0) # two copies side by side

GLOW = 4.0
BLOOM = 0.35
MOTION_BLUR = 4


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def wt(word, after=0.0, end=False):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["e"] if end else x["s"]
    raise KeyError(word)


T_CHANGE = wt("change")             # 1.26  first ticks at the knot
T_SOON = wt("soon")                 # 3.54  ticks start spreading
T_SOLVE = wt("solve")               # 6.48  fronts meet
T_WANTING = wt("wanting")           # 8.72
T_NOT = wt("not")                   # 10.54
T_SOME = wt("some")                 # 13.14 knot starts unwinding
T_BEARABLE = wt("bearable")         # 14.72 knot settled
T_BUT = wt("but")                   # 16.30 hold track appears
T_IMPROVE = wt("improvement")       # 16.56 rings start conforming
T_DIFFERENT = wt("different")       # 20.22 progress arc closes
T_1957 = wt("1957")                 # 22.46 spring-back
T_UNCOND = wt("unconditional")      # 25.44 hold draws round the form
T_REGARD = wt("regard")             # 26.68 hold closes
T_CHANGE2 = wt("change", after=29.0)  # 29.10 knot loosens inside the hold
T_RELATION = wt("relationship")     # 33.28
T_THIS = wt("this", after=35.0)     # 35.24 pull-back
T_EVERYONE = wt("everyone")         # 38.56
T_PERHAPS = wt("perhaps")           # 40.86 split
T_CHANGING = wt("changing")         # 42.48
T_HURTS = wt("hurts")               # 43.66
T_TREATING = wt("treating")         # 44.56
T_EXISTED = wt("existed")           # 46.98
T_HOW = wt("how", after=49.0)       # 49.18
T_NOW = wt("now")                   # 51.92
T_END = WORDS[-1]["e"]


# ---------------------------------------------------------------- easing

def clamp01(x):
    return np.clip(x, 0.0, 1.0)


def ss(x):
    x = clamp01(x)
    return x * x * (3.0 - 2.0 * x)


def ss5(x):
    x = clamp01(x)
    return x * x * x * (x * (6.0 * x - 15.0) + 10.0)


def ramp(t, a, b):
    return float(ss5((t - a) / (b - a)))


def wrap(a):
    return (a + PI) % TAU - PI


def track(t, keys):
    """Eased piecewise value: keys = [(t, v), ...], ss5 between keys, held outside."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys, keys[1:]):
        if t < t1:
            return v0 + (v1 - v0) * float(ss5((t - t0) / (t1 - t0)))
    return keys[-1][1]


def even_ease(t, a, b, k=0.18):
    """0 → 1 between a and b at constant speed, with short soft starts and stops."""
    x = float(np.clip((t - a) / (b - a), 0.0, 1.0))
    vm = 1.0 / (1.0 - k)
    if x < k:
        return vm * x * x / (2.0 * k)
    if x < 1.0 - k:
        return vm * (x - k / 2.0)
    return 1.0 - vm * (1.0 - x) ** 2 / (2.0 * k)


def bump(t, tc, rise, fall):
    """0 → 1 at tc (smooth rise), then exponential fall."""
    if t < tc - rise:
        return 0.0
    if t < tc:
        return float(ss((t - (tc - rise)) / rise))
    return float(np.exp(-(t - tc) / fall))


# ---------------------------------------------------------------- the form

RHO = np.array([1.0, 0.84, 0.69, 0.55, 0.42, 0.30])     # ring base radii (= template circles)
R_INT = np.array([0.62, 0.50, 0.44, 0.38, 0.33, 0.28])  # ring brightness, outer brightest
R_HW = np.array([1.8, 1.5, 1.35, 1.2, 1.1, 1.0])        # ring half-width px (at main scale)
BUMP = np.array([0.075, 0.04, 0.018, 0.0, 0.0, 0.0])    # healed knot bump per ring
LOOP_A = np.array([0.058, 0.020])                        # knot loop radius, rings 0 and 1
KNOT_SIG = 0.22                                          # knot window (rad)
LOOP_W = 52.0                                            # loop phase per rad of ring
CRAWL_N = 44                                             # loop crawl cycles per DUR
NSAMP = [1400, 1000, 560, 480, 400, 320]
KNOT_WIN = 0.62                                          # dense sampling inside |u| < this
KNOT_NS = [2400, 1200]                                   # samples inside it (rings 0, 1)


def ring_u(j):
    """Angles relative to the knot. Rings 0 and 1 are sampled densely through the knot so
    the flat-ended segments stay ~1 px long round the loops (no fanning halo streaks)."""
    if j >= 2:
        return np.linspace(-PI, PI, NSAMP[j], endpoint=False)
    n = NSAMP[j] // 2
    return np.concatenate([np.linspace(-PI, -KNOT_WIN, n, endpoint=False),
                           np.linspace(-KNOT_WIN, KNOT_WIN, KNOT_NS[j], endpoint=False),
                           np.linspace(KNOT_WIN, PI, n, endpoint=False)])


RING_U = [ring_u(j) for j in range(6)]
TICK_M = [64, 54, 46, 38, 30, 22]                        # ticks per ring

DEFAULTS = dict(c=0.0, h=0.0, F=0.0, atpl=1.0, E=-0.3, alpha=1.0, x=0.0, y=0.0,
                hd=0.0,   # hold: dashed track drawn round from the knot (0..1)
                hp=0.0,   # hold: progress arc, one way round from the knot (0..1)
                hl=0.0,   # hold: lit (the bargain paid): track gone, band full, contracted
                hu=0.0,   # hold: unconditional, drawn both ways round the form's own outline
                hf=0.0,   # hold: shape, 0 = perfect circle track, 1 = follows the outer ring
                ha=1.0,   # hold: overall alpha
                hx=0.0,   # hold: extra brightness (flares, breathing)
                rx=0.0,   # rings: extra brightness (breathing in step with the hold)
                tx=0.0)   # template: radial expansion as it breaks
HOLD_OFF = 0.21          # unconditional hold: distance outside the outer ring
TRACK_R = 1.32           # conditional track radius (outside every bump)
LIT_R = 1.21             # where the lit track settles round the blank circles


class Form:
    def __init__(self, seed, knot_theta=-0.62, keys=None, lag=0.12, elag=0.2):
        rng = np.random.default_rng(seed)
        ks = np.arange(2, 7)
        self.ks = ks
        self.a = 0.052 * ks ** -0.55 * rng.uniform(0.55, 1.0, len(ks))
        self.ph = rng.uniform(0, TAU, len(ks))
        self.wn = rng.choice([7, 9, 11, 13], len(ks))      # breathing cycles per DUR (loop-safe)
        self.wp = rng.uniform(0, TAU, len(ks))
        self.twist = rng.uniform(0.08, 0.15) * rng.choice([-1.0, 1.0])
        self.own_k = rng.integers(3, 8, (6, 2))
        self.own_a = 0.010 * rng.uniform(0.5, 1.0, (6, 2))
        self.own_ph = rng.uniform(0, TAU, (6, 2))
        self.tk = knot_theta
        self.keys = keys or {}
        self.lag = lag      # inner rings follow the rule's front this much later (s per ring)
        self.elag = elag    # inner rings are erased this much later (s per ring)

    def v(self, name, t):
        k = self.keys.get(name)
        if k is None:
            return DEFAULTS[name]
        return k(t) if callable(k) else track(t, k)

    def radius(self, j, th, t, c):
        """Own shape of ring j (with the healed bump), pulled toward its circle by c."""
        phs = self.ph + 0.22 * np.sin(TAU * self.wn * t / DUR + self.wp)
        s = np.zeros_like(th)
        damp = 1.0 - 0.10 * j
        for i, k in enumerate(self.ks):
            s += self.a[i] * damp * np.cos(k * (th + self.twist * j) + phs[i])
        for i in range(2):
            s += self.own_a[j, i] * np.cos(self.own_k[j, i] * th + self.own_ph[j, i]
                                           + 0.3 * np.sin(TAU * 9 * t / DUR + i))
        u = wrap(th - self.tk)
        own = RHO[j] * (1.0 + s) + BUMP[j] * np.exp(-(u / 0.24) ** 2)
        return (1.0 - c) * own + c * RHO[j]


def open_k(t):
    """1 in the opening (until the title goes) and in the last 2 s (the loop), else 0."""
    return max(1.0 - ramp(t, 3.3, 4.8), ramp(t, DUR - 2.0, DUR))


def flick(t):
    return 0.5 + 0.5 * (0.6 * np.sin(TAU * 1.7 * t) + 0.4 * np.sin(TAU * 2.9 * t + 1.0))


def tight_local(u, h):
    """Knot tightness along the window: unwinds from one end to the other as h goes 0 → 1."""
    x = clamp01((u / KNOT_SIG + 2.0) / 4.0)
    healed = clamp01((h * 1.5 - x) / 0.5)
    return 1.0 - ss(healed)


# ---------------------------------------------------------------- output

class Out:
    def __init__(self, cam):
        self.cx, self.cy, self.S = cam
        self.k = float(np.sqrt(self.S / S_MAIN))
        self.seg = []
        self.dot = []

    def px(self, p):
        p = np.asarray(p, float).reshape(-1, 2)
        return np.column_stack([self.cx + p[:, 0] * self.S, self.cy + p[:, 1] * self.S])

    def segs(self, a, b, inten, hw, round_=False):
        inten = np.broadcast_to(np.asarray(inten, float), (len(a),))
        keep = inten > 0.004
        if not keep.any():
            return
        pa, pb = self.px(a[keep]), self.px(b[keep])
        w = abs(hw) * self.k
        self.seg.append(np.column_stack([pa, pb, inten[keep],
                                         np.full(keep.sum(), w if round_ else -w)]))

    def poly(self, pts, inten, hw, closed=True, even=False):
        """Polyline; inten is per point. even=True resamples it at 0.8 px screen spacing and
        draws round caps, each scaled by its overlap with its neighbours: flat ends fan
        their halo into streaks round the knot's loops and spike at its cusps."""
        pts = np.asarray(pts, float)
        inten = np.broadcast_to(np.asarray(inten, float), (len(pts),))
        if closed:
            pts = np.vstack([pts, pts[:1]])
            inten = np.concatenate([inten, inten[:1]])
        if even:
            d = np.hypot(*np.diff(pts, axis=0).T) * self.S
            s = np.concatenate([[0.0], np.cumsum(d)])
            m = max(int(s[-1] / 0.8), 8)
            si = np.linspace(0.0, s[-1], m + 1)
            pts = np.column_stack([np.interp(si, s, pts[:, 0]), np.interp(si, s, pts[:, 1])])
            inten = np.interp(si, s, inten)
            L = s[-1] / m
            w = abs(hw) * self.k
            pm = 0.5 * (inten[:-1] + inten[1:]) * L / (2.0 * w + L)
            self.segs(pts[:-1], pts[1:], pm, hw, round_=True)
            return
        pm = 0.5 * (inten[:-1] + inten[1:])
        self.segs(pts[:-1], pts[1:], pm, hw)

    def dots(self, pts, inten, rad):
        pts = np.asarray(pts, float).reshape(-1, 2)
        inten = np.broadcast_to(np.asarray(inten, float), (len(pts),))
        keep = inten > 0.004
        if not keep.any():
            return
        rad = np.broadcast_to(np.asarray(rad, float), (len(pts),))[keep] * self.k
        self.dot.append(np.column_stack([self.px(pts[keep]), inten[keep], rad]))


def draw_form(O, f, t):
    alpha = f.v("alpha", t)
    if alpha < 0.003:
        return
    off = np.array([f.v("x", t), f.v("y", t)])
    c, h = f.v("c", t), f.v("h", t)
    atpl = f.v("atpl", t)
    crawl = -TAU * CRAWL_N * t / DUR
    fl = flick(t)
    ok = open_k(t)
    wk, ik = 1.0 + 0.9 * ok, 1.0 + 0.25 * ok      # bolder, brighter opening (the hook)
    for j in range(6):
        tj = t - f.lag * j
        F = f.v("F", tj)
        E = f.v("E", t - f.elag * j)
        u = RING_U[j]
        n = len(u)
        th = f.tk + u
        r = f.radius(j, th, t, c)
        rad = np.column_stack([np.cos(th), np.sin(th)])
        tan = np.column_stack([-np.sin(th), np.cos(th)])
        pts = rad * r[:, None]
        glow_k = np.zeros(n)
        loop_ext = np.zeros(n)
        if j < 2:
            g = np.exp(-(u / KNOT_SIG) ** 2)
            phi = LOOP_W * u + crawl
            A = LOOP_A[j] * g * tight_local(u, h) * (1.0 - c) * (1.0 + 0.3 * np.sin(0.37 * phi + 1.3))
            pts = pts + A[:, None] * (np.sin(phi)[:, None] * tan + (1.0 - np.cos(phi))[:, None] * rad)
            loop_ext = 2.0 * A
            if j == 0:
                glow_k = (0.35 + 0.30 * fl) * g * tight_local(u, h) * (1.0 - c)
        vis = ss((np.abs(u) - E) / 0.06)
        inten = (R_INT[j] * ik * (1.0 + f.v("rx", t)) + glow_k) * vis * alpha
        O.poly(off + pts, inten, R_HW[j] * wk, even=True)

        # template: dashed circle + ticks, shown where the rule's front has reached
        if atpl > 0.003 and F > 0.0:
            rho_t = RHO[j] * (1.0 + f.v("tx", t))       # template circle (expands as it breaks)
            nd = int(round(150 * RHO[j]))
            d0 = f.tk + TAU * (np.arange(nd) + 0.5) / nd - PI
            ud = wrap(d0 - f.tk)
            cov_d = ss((F - np.abs(ud)) / 0.18) * atpl * alpha
            half = 0.42 * PI / nd
            a = rho_t * np.column_stack([np.cos(d0 - half), np.sin(d0 - half)])
            b = rho_t * np.column_stack([np.cos(d0 + half), np.sin(d0 + half)])
            O.segs(off + a, off + b, 0.28 * cov_d * (1.0 - 0.85 * float(np.clip(c, 0, 1)) ** 2), 0.9)

            m = TICK_M[j]
            tt = f.tk + TAU * np.arange(m) / m
            ut = wrap(tt - f.tk)
            rt = f.radius(j, tt, t, c)
            if j < 2:
                g = np.exp(-(ut / KNOT_SIG) ** 2)
                rt = rt + 2.0 * LOOP_A[j] * g * tight_local(ut, h) * (1.0 - c)
            dist = np.abs(rt - RHO[j])
            cov = ss((F - np.abs(ut)) / 0.18) * atpl * alpha * ss((np.abs(ut) - E) / 0.06)
            ti = cov * ss(dist / 0.014)
            dirs = np.column_stack([np.cos(tt), np.sin(tt)])
            O.segs(off + dirs * rt[:, None], off + dirs * rho_t, 0.42 * ti * (1.0 - 0.07 * j), 0.85)
            O.dots(off + dirs * rho_t, 0.55 * ti, 1.7)
    draw_hold(O, f, t, off, c, wk)
    # centre core
    Ec = f.v("E", t - f.elag * 5)
    O.dots(off[None, :], 0.55 * alpha * float(ss((PI - Ec) / 0.1)), 3.2)


def draw_hold(O, f, t, off, c, wk):
    ha = f.v("ha", t) * f.v("alpha", t)
    hd, hp, hl, hu, hf = (f.v(k, t) for k in ("hd", "hp", "hl", "hu", "hf"))
    if ha < 0.003 or max(hd, hp, hl, hu) < 0.002:
        return
    n = 540
    u = np.linspace(-PI, PI, n, endpoint=False)
    th = f.tk + u
    v1 = np.mod(u, TAU)                                   # one way round from the knot
    r_circ = TRACK_R + (LIT_R - TRACK_R) * hl
    r = (1.0 - hf) * r_circ + hf * (f.radius(0, th, t, c) + HOLD_OFF)
    dirs = np.column_stack([np.cos(th), np.sin(th)])
    pts = off + dirs * r[:, None]
    # the dashed track (conditional care, not yet given)
    if hd > 0.002 and hl < 0.999:
        nd = 170
        dd = f.tk + TAU * (np.arange(nd) + 0.5) / nd - PI
        ud = wrap(dd - f.tk)
        m = ss((hd * (PI + 0.1) - np.abs(ud)) / 0.1) * (1.0 - hl) * ha
        half = 0.38 * PI / nd
        a = np.column_stack([np.cos(dd - half), np.sin(dd - half)]) * r_circ
        b = np.column_stack([np.cos(dd + half), np.sin(dd + half)]) * r_circ
        O.segs(off + a, off + b, 0.16 * m, 0.9)
    # the band: filled by progress (one way), by being lit, or unconditionally (both ways)
    mask = np.maximum.reduce([ss((hp * TAU - v1) / 0.08) * (hp > 0.002),
                              np.full(n, hl),
                              ss((hu * (PI + 0.12) - np.abs(u)) / 0.1)])
    k = ha * (1.0 + f.v("hx", t)) * mask
    for hw, it in ((30.0, 0.075), (17.0, 0.10), (8.0, 0.12), (3.5, 0.10)):
        O.poly(pts, it * k, hw * (1.0 + 0.3 * (wk - 1.0)), even=True)
    # the progress arc's bright head: it is visibly filling, like a bar
    if 0.002 < hp < 0.998 and hl < 0.99:
        thh = f.tk + hp * TAU
        rh = (1.0 - hf) * r_circ + hf * (float(f.radius(0, np.array([thh]), t, c)[0]) + HOLD_OFF)
        hpt = off + rh * np.array([np.cos(thh), np.sin(thh)])
        O.dots(hpt, 0.9 * ha * (1.0 - hl) * float(ss(hp / 0.03)), 3.2)


# ---------------------------------------------------------------- story

def cam_at(t):
    keys = [(0.0, CAM_OPEN), (3.3, CAM_OPEN), (4.8, CAM_MAIN),
            (T_THIS - 0.05, CAM_MAIN), (T_THIS + 1.5, CAM_WIDE),
            (T_PERHAPS, CAM_WIDE), (T_PERHAPS + 1.3, CAM_SPLIT),
            (T_HOW, CAM_SPLIT), (T_HOW + 1.5, CAM_MAIN),
            (DUR - 2.0, CAM_MAIN), (DUR, CAM_OPEN)]
    if t <= keys[0][0]:
        return keys[0][1]
    for (t0, c0), (t1, c1) in zip(keys, keys[1:]):
        if t < t1:
            u = float(ss5((t - t0) / (t1 - t0)))
            return (c0[0] + (c1[0] - c0[0]) * u, c0[1] + (c1[1] - c0[1]) * u,
                    float(np.exp(np.log(c0[2]) + (np.log(c1[2]) - np.log(c0[2])) * u)))
    return keys[-1][1]


T_SPRING = T_1957 - 0.06


def spring(tau):
    """Elastic release from c = 1: overshoots past the form's own shape, then settles."""
    return float(np.exp(-3.0 * tau) * np.cos(TAU * 1.05 * tau))


def breathe(t):
    """Form and hold breathing in step, from "Acceptance" until the pull-back."""
    env = ramp(t, T_RELATION - 2.2, T_RELATION - 1.2) * (1.0 - ramp(t, T_THIS, T_THIS + 1.0))
    return 0.22 * env * (0.5 - 0.5 * np.cos(TAU * (t - (T_RELATION - 2.2)) / 1.6))


LOCAL = 0.34          # the rule's front when it is aimed at the knot only
ALL = PI + 0.25       # the rule's front when it covers the whole form

YOU = Form(59, keys=dict(
    # scene 1: the rule is aimed at the knot, then spreads round everything
    # scene 2: it pulls back to the knot, the knot unwinds, the rule fades
    F=[(0.0, 0.0), (T_CHANGE - 0.15, 0.0), (T_CHANGE + 0.45, LOCAL), (T_SOON, LOCAL),
       (T_SOLVE + 0.05, ALL), (T_WANTING, ALL), (T_NOT + 0.2, LOCAL),
       (T_BUT - 0.1, LOCAL), (T_BUT + 0.8, ALL)],
    atpl=[(0.0, 1.0), (T_BEARABLE + 0.1, 1.0), (T_BEARABLE + 1.0, 0.0),
          (T_BUT - 0.1, 0.0), (T_BUT + 0.5, 1.0), (T_1957 - 0.2, 1.0), (T_1957 + 0.4, 0.0)],
    h=[(0.0, 0.0), (T_SOME - 0.1, 0.0), (T_BEARABLE, 1.0)],
    # scene 3: the bargain. Rings conform; the hold fills in exact step; lights on "different"
    c=lambda t: even_ease(t, T_IMPROVE, T_DIFFERENT),
    hd=[(0.0, 0.0), (T_BUT - 0.1, 0.0), (T_BUT + 0.7, 1.0)],
    hp=lambda t: even_ease(t, T_IMPROVE, T_DIFFERENT),
    hl=[(0.0, 0.0), (T_DIFFERENT - 0.1, 0.0), (T_DIFFERENT + 0.7, 1.0)],
    hx=lambda t: (1.2 * bump(t, T_DIFFERENT + 0.05, 0.15, 0.7)
                  + 0.9 * bump(t, T_REGARD + 0.05, 0.12, 0.8)
                  + 0.6 * bump(t, T_RELATION + 0.05, 0.15, 0.9) + breathe(t)),
    rx=lambda t: 0.6 * breathe(t) + 0.3 * bump(t, T_RELATION + 0.05, 0.15, 0.9),
    ha=[(0.0, 1.0), (T_1957 - 0.25, 1.0), (T_1957 + 0.5, 0.0),
        (T_UNCOND - 0.3, 0.0), (T_UNCOND - 0.25, 1.0), (T_PERHAPS, 1.0), (T_PERHAPS + 0.6, 0.0)],
))
# scene 4: on "1957" the circles break and the rings spring back to their own shape, knot
# and all; the hold is drawn round the form as it is; the knot loosens inside it. Pull-back.
YOU.keys.update(
    c=lambda t: (even_ease(t, T_IMPROVE, T_DIFFERENT) if t < T_SPRING
                 else spring(t - T_SPRING)),
    h=[(0.0, 0.0), (T_SOME - 0.1, 0.0), (T_BEARABLE, 1.0), (T_1957, 1.0), (T_1957 + 0.9, 0.0),
       (T_CHANGE2 - 0.1, 0.0), (T_RELATION, 1.0), (T_EVERYONE - 0.3, 1.0), (T_EVERYONE + 0.8, 0.0)],
    tx=[(0.0, 0.0), (T_1957 - 0.1, 0.0), (T_1957 + 0.6, 0.14)],
    hd=[(0.0, 0.0), (T_BUT - 0.1, 0.0), (T_BUT + 0.7, 1.0), (T_1957 + 0.55, 1.0), (T_1957 + 0.6, 0.0)],
    hp=lambda t: even_ease(t, T_IMPROVE, T_DIFFERENT) if t < T_1957 + 0.6 else 0.0,
    hl=[(0.0, 0.0), (T_DIFFERENT - 0.1, 0.0), (T_DIFFERENT + 0.7, 1.0),
        (T_1957 + 0.55, 1.0), (T_1957 + 0.6, 0.0)],
    hf=[(0.0, 0.0), (T_1957 + 0.55, 0.0), (T_1957 + 0.6, 1.0)],
    hu=[(0.0, 0.0), (T_UNCOND - 0.1, 0.0), (T_REGARD, 1.0)],
)

OTHERS = []
for i in range(6):
    ang = TAU * i / 6 + PI / 6
    stubborn = i in (1, 4)
    t_in = T_THIS + 0.15 + 0.12 * i
    heal = 36.7 + 0.35 * [0, 0, 1, 2, 0, 3][i]
    OTHERS.append(Form(101 + i, knot_theta=float(np.random.default_rng(200 + i).uniform(-PI, PI)), keys=dict(
        x=[(0.0, 2.7 * np.cos(ang))], y=[(0.0, 2.7 * np.sin(ang))],
        alpha=[(0.0, 0.0), (t_in, 0.0), (t_in + 0.9, 1.0), (T_PERHAPS, 1.0), (T_PERHAPS + 0.8, 0.0)],
        hf=[(0.0, 1.0)],
        hu=[(0.0, 0.0), (t_in + 0.3, 0.0), (t_in + 1.4, 1.0)],
        h=[(0.0, 0.0)] if stubborn else [(0.0, 0.0), (heal, 0.0), (heal + 1.5, 1.0)],
    )))

# scene 5: our form splits. Left: the rule aimed at the knot only; the knot unwinds, the
# rings keep their shape. Right: the rule everywhere, then the rings are unwritten from the
# knot round, outer first, the last one gone on "existed". The left one comes back, is held.
T_SWITCH = T_PERHAPS + 0.15
X_SPLIT = 1.42
YOU.keys["alpha"] = [(0.0, 1.0), (T_SWITCH, 1.0), (T_SWITCH + 0.01, 0.0)]
LEFT = Form(59, keys=dict(
    alpha=[(0.0, 0.0), (T_SWITCH, 0.0), (T_SWITCH + 0.01, 1.0)],
    x=[(0.0, 0.0), (T_SWITCH, 0.0), (T_SWITCH + 1.3, -X_SPLIT), (T_HOW, -X_SPLIT), (T_HOW + 1.5, 0.0)],
    F=[(0.0, 0.0), (T_CHANGING - 0.3, 0.0), (T_CHANGING + 0.2, LOCAL)],
    atpl=[(0.0, 1.0), (T_HURTS + 0.3, 1.0), (T_HURTS + 1.1, 0.0)],
    h=[(0.0, 0.0), (T_CHANGING, 0.0), (T_HURTS, 1.0)],
    hf=[(0.0, 1.0)],
    hu=[(0.0, 0.0), (T_HOW + 1.0, 0.0), (T_NOW, 1.0)],
    hx=lambda t: 1.0 * bump(t, T_NOW + 0.05, 0.12, 0.9),
    ha=[(0.0, 1.0), (DUR - 2.0, 1.0), (DUR - 0.3, 0.0)],
))
E_END = T_EXISTED - 0.05
RIGHT = Form(59, elag=(T_EXISTED - 0.05 - 46.0) / 5.0, keys=dict(
    alpha=[(0.0, 0.0), (T_SWITCH, 0.0), (T_SWITCH + 0.6, 1.0)],
    x=[(0.0, 0.0), (T_SWITCH, 0.0), (T_SWITCH + 1.3, X_SPLIT)],
    F=[(0.0, 0.0), (T_TREATING - 0.25, 0.0), (T_TREATING + 0.55, ALL)],
    E=[(0.0, -0.3), (45.1, -0.3), (46.0, PI + 0.2)],
    atpl=[(0.0, 1.0), (T_EXISTED + 0.4, 1.0), (T_EXISTED + 1.6, 0.0)],
    ha=[(0.0, 0.0)],
))

FORMS = [YOU] + OTHERS + [LEFT, RIGHT]

BEATS = [
    (T_CHANGE, 0.5),
    (T_SOLVE, 0.9),
    (T_BEARABLE, 0.8),
    (T_DIFFERENT, 1.0),
    (T_1957, 0.9),
    (T_REGARD, 0.9),
    (T_RELATION, 0.6),
    (T_THIS, 0.7),
    (T_EVERYONE, 0.5),
    (T_HURTS, 0.8),
    (T_EXISTED, 0.9),
    (T_NOW, 1.0),
]

CONTACT_T = [0.0, 2.0, 5.0, 6.6, 9.5, 14.8, 17.6, 20.5, 22.6, 26.8, 31.0, 36.8, 39.6,
             42.4, 43.9, 45.7, 47.3, 50.4, 52.5, 55.0]

_cache = {}


def build(t):
    if _cache.get("t") == t:
        return _cache["v"]
    O = Out(cam_at(t))
    for f in FORMS:
        draw_form(O, f, t)
    ln = np.vstack(O.seg).astype("f4") if O.seg else np.zeros((0, 6), "f4")
    dt = np.vstack(O.dot).astype("f4") if O.dot else np.zeros((0, 4), "f4")
    _cache.clear()
    _cache.update(t=t, v=(dt, ln))
    return dt, ln


def dots(t):
    return build(t)[0], 1.0


def lines(t):
    return build(t)[1]
