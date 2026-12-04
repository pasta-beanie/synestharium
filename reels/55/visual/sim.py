"""sim.py: reel 55, Your Unconscious Is a Stranger Living Inside You. See brief.md.

Vocabulary (same look everywhere):
  options   A: smooth five-lobed rose; B: sharp six-point star (the two faces)
  ring      bright circle that closes around whatever sits in the chosen slot ("my choice")
  mandala   fine spokes, arcs and an outer star built from B's own points: the
            explanation, always growing outward from the ring
  currents  dim streaks rising from below the horizon line: the hidden processes that
            actually drive the choice; the horizon is the limit of what you can see

World units are full-size px: horizon at y 0 (up is negative y), option slots at
x -300 / +300. Camera = world centre + zoom, mapped to a screen anchor. Pure function of t.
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
D2R = np.pi / 180
CAP_TOP = TIMING["caption_band_px"][0]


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


def qbez(p0, p1, p2, u):
    u = np.asarray(u)[..., None]
    return (1 - u) ** 2 * p0 + 2 * (1 - u) * u * p1 + u ** 2 * p2


# ---------------------------------------------------------------- key times
T_MADE = wt("made")
T_TITLE = TIMING["title_until_s"]
T_CHOOSE = wt("choose")
T_FACES = wt("faces")
T_SWITCHED = wt("switched")
T_SW1 = T_SWITCHED + 0.65
T_EXPLAINED = wt("explained")
T_REJECTED = wt("rejected")
T_MISTAKEN = wt("mistaken")
T_SNAP = T_REJECTED + 0.25
T_MURAKAMI = wt("murakami")
T_WORLD = wt("world")
T_NOT = wt("not")
T_LIMITS = wt("limits")
T_NEXT = wt("next")
T_INSTANT = wt("instantly")
T_ROOM = wt("room")
T_CHECK = wt("check")
T_WHAT = wt("what", after=48.0)
T_YOURS = wt("yours")
T_SNAP2 = T_INSTANT + 0.3
T_SETTLE = T_YOURS + 0.9

# ---------------------------------------------------------------- layout (world px)
GR = 110.0                 # option radius
RR = 165.0                 # ring radius
MR = 300.0                 # mandala outer radius
CENTER = (0.0, -330.0)
SLOT_L = (-300.0, -320.0)
SLOT_R = (300.0, -320.0)
CAM_OPEN = (0.0, -330.0, 0.95, 905.0)     # frame one (and the last frame, for the loop)
SLOT_UP = (-300.0, -350.0)          # the chosen slot: A lifted, the ring's centre
ARC_UP = np.array([0.0, -560.0])    # swap path controls: A over the top, B underneath
ARC_DN = np.array([0.0, -150.0])


# ---------------------------------------------------------------- state over time
def camera(t):
    """(world cx, cy, zoom, screen anchor y)."""
    return track([
        (0.0, CAM_OPEN),
        (T_TITLE, CAM_OPEN),
        (T_TITLE + 1.7, (0.0, 40.0, 0.64, 870.0)),
        (15.6, (0.0, 40.0, 0.64, 870.0)),
        (18.2, (-300.0, -350.0, 0.85, 820.0)),
        (T_MISTAKEN - 0.3, (-290.0, -350.0, 0.9, 820.0)),
        (T_MISTAKEN + 1.6, (0.0, -60.0, 0.58, 880.0)),
        (T_MURAKAMI - 0.2, (0.0, -60.0, 0.58, 880.0)),
        (T_MURAKAMI + 2.4, (-220.0, 180.0, 0.6, 880.0)),   # upper mandala clear of the logo
        (37.6, (-240.0, 200.0, 0.6, 880.0)),
        (39.3, (-260.0, -190.0, 0.68, 860.0)),
        (41.4, (-250.0, -200.0, 0.7, 860.0)),
        (T_NEXT + 0.4, (0.0, -260.0, 0.72, 880.0)),
        (T_WHAT - 0.2, (0.0, -250.0, 0.73, 880.0)),
        (T_YOURS, (0.0, -170.0, 0.63, 870.0)),
        (T_SETTLE, (0.0, -170.0, 0.63, 870.0)),
        (DUR - 0.5, CAM_OPEN),
    ], t)


def swap_u(t):
    return float(ss((t - T_SWITCHED) / (T_SW1 - T_SWITCHED)))


def b_state(t):
    """(x, y, intensity, scale)."""
    if t < T_SWITCHED:
        x, y = track([(0.0, CENTER), (3.6, CENTER), (4.8, SLOT_R)], t)
    elif t < 41.0:
        u = swap_u(t)
        x, y = qbez(np.array(SLOT_R), ARC_DN, np.array(SLOT_UP), u)
    else:
        x, y = track([(41.8, SLOT_UP), (43.3, CENTER)], t)
    sc = 1 - 0.15 * np.sin(np.pi * swap_u(t))
    return x, y, 0.7, sc


def a_state(t):
    if t < T_SWITCHED:
        x, y = track([(0.0, SLOT_L), (T_FACES - 0.5, SLOT_L), (T_FACES + 0.2, SLOT_UP)], t)
    else:
        u = swap_u(t)
        x, y = qbez(np.array(SLOT_UP), ARC_UP, np.array(SLOT_R), u)
    inten = 0.62 * float(ss((t - 4.4) / 1.0)) + 0.18 * bump(t, T_FACES - 0.1, 0.6, 1.2)
    inten *= 1 - float(ss((t - 41.6) / 1.0))
    sc = 1 - 0.15 * np.sin(np.pi * swap_u(t))
    return x, y, inten, sc


def ring_state(t):
    """(cx, cy, sweep 0..1, intensity)."""
    if t < 5.0:
        sweep = track([(0.0, 1.0), (3.6, 1.0), (4.4, 0.0)], t)
        return CENTER[0], CENTER[1], sweep, 0.85
    if t < 43.0:
        sweep = track([(T_FACES - 0.1, 0.0), (T_FACES + 0.55, 1.0), (41.6, 1.0),
                       (42.6, 0.0)], t)
        inten = 0.85 + 0.15 * bump(t, T_FACES + 0.55, 0.2, 0.6)
        return SLOT_UP[0], SLOT_UP[1], sweep, inten
    sweep = track([(T_NEXT, 0.0), (T_NEXT + 0.7, 1.0)], t)
    inten = 0.85 + 0.35 * bump(t, T_YOURS, 0.5, 1.0)
    return CENTER[0], CENTER[1], sweep, inten


def mandala_state(t):
    """(progress 0..1, gap 0..1, extra brightness)."""
    if t < T_MADE:
        p = 0.62 + 0.38 * float(eout(t / T_MADE))
    elif t < 10.0:
        p = track([(T_MADE, 1.0), (T_TITLE, 1.0), (T_TITLE + 1.0, 0.0)], t)
    elif t < 43.0:
        p = track([(T_EXPLAINED, 0.0), (T_REJECTED - 0.2, 0.84), (T_SNAP, 1.0),
                   (41.4, 1.0), (42.6, 0.0)], t)
    else:
        p = track([(T_INSTANT - 0.15, 0.0), (T_SNAP2, 1.0), (T_SETTLE, 1.0),
                   (T_SETTLE + 1.4, 0.62)], t)
    flash = bump(t, T_MADE, 0.15, 0.6) + bump(t, T_SNAP, 0.12, 0.8) \
        + bump(t, T_SNAP2, 0.1, 0.6) + 0.5 * bump(t, T_YOURS, 0.5, 1.0)
    breathe = float(ss((t - T_SNAP) / 2.0)) * (1 - float(ss((t - 41.0) / 1.0)))
    flash += 0.15 * breathe * (0.5 + 0.5 * np.sin(1.3 * (t - T_SNAP)))
    gap = track([(T_ROOM - 0.35, 0.0), (T_ROOM + 0.3, 1.0), (T_SETTLE, 1.0),
                 (T_SETTLE + 1.0, 0.0)], t)
    return p, gap, flash


def rot_b(t):
    return -90.0 + 120.0 * t / DUR


def rot_a(t):
    return -90.0 - 72.0 * t / DUR


# ---------------------------------------------------------------- geometry
class Seg:
    """Collects world-space segments; converted to screen px at the end."""

    def __init__(self):
        self.a, self.b, self.i, self.w = [], [], [], []

    def poly(self, pts, inten, hw, closed=False, frac=1.0):
        pts = np.asarray(pts, dtype=float)
        if closed:
            pts = np.vstack([pts, pts[:1]])
        n = len(pts) - 1
        if frac <= 0 or n < 1:
            return
        m = frac * n
        k = int(np.floor(m))
        p0, p1 = pts[:-1][:k], pts[1:][:k]
        if k < n and m - k > 1e-4:
            q = pts[k] + (pts[k + 1] - pts[k]) * (m - k)
            p0 = np.vstack([p0, pts[k:k + 1]])
            p1 = np.vstack([p1, q[None]])
        if len(p0) == 0:
            return
        inten = np.broadcast_to(np.asarray(inten, dtype=float), (n,))[:len(p0)] \
            if np.ndim(inten) else np.full(len(p0), float(inten))
        self.a.append(p0); self.b.append(p1)
        self.i.append(inten); self.w.append(np.full(len(p0), -abs(hw)))

    def raw(self, p0, p1, inten, hw):
        self.a.append(np.asarray(p0, float)); self.b.append(np.asarray(p1, float))
        self.i.append(np.asarray(inten, float))
        self.w.append(np.broadcast_to(np.asarray(hw, float), (len(p0),)).copy())

    def out(self, cam):
        if not self.a:
            return np.zeros((0, 6), "f4")
        cx, cy, z, ay = cam
        a = np.vstack(self.a); b = np.vstack(self.b)
        sa = np.column_stack([W / 2 + (a[:, 0] - cx) * z, ay + (a[:, 1] - cy) * z])
        sb = np.column_stack([W / 2 + (b[:, 0] - cx) * z, ay + (b[:, 1] - cy) * z])
        w = np.concatenate(self.w) * np.sqrt(z / 0.64)
        inten = np.concatenate(self.i)
        # keep everything clear of the caption band
        ymid = np.maximum(sa[:, 1], sb[:, 1])
        inten = inten * (1 - ss((ymid - (CAP_TOP - 90)) / 70))
        keep = inten > 0.004
        return np.column_stack([sa, sb, inten, w])[keep].astype("f4")


def circle(c, r, n=160, a0=-90.0, sweep=1.0):
    a = (a0 + np.linspace(0, 360 * sweep, max(2, int(n * sweep) + 2))) * D2R
    return np.column_stack([c[0] + r * np.cos(a), c[1] + r * np.sin(a)])


def star_pts(c, r_out, r_in, rot, k=6):
    ang = (rot + np.arange(2 * k) * 180.0 / k) * D2R
    r = np.where(np.arange(2 * k) % 2 == 0, r_out, r_in)
    return np.column_stack([c[0] + r * np.cos(ang), c[1] + r * np.sin(ang)])


def rose_pts(c, r, rot, n=180):
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rr = r * (0.8 + 0.2 * np.cos(5 * (th - rot * D2R)))
    return np.column_stack([c[0] + rr * np.cos(th), c[1] + rr * np.sin(th)])


def draw_b(S, x, y, inten, rot, scale=1.0):
    if inten <= 0.003:
        return
    S.poly(star_pts((x, y), GR * scale, GR * 0.5 * scale, rot), inten, 2.0, closed=True)
    S.poly(star_pts((x, y), GR * 0.42 * scale, GR * 0.24 * scale, rot), inten * 0.55, 1.4,
           closed=True)


def draw_a(S, x, y, inten, rot, scale=1.0):
    if inten <= 0.003:
        return
    S.poly(rose_pts((x, y), GR * scale, rot), inten, 2.0, closed=True)
    S.poly(rose_pts((x, y), GR * 0.45 * scale, rot + 36), inten * 0.55, 1.4, closed=True)


def gap_mask(c, pts, gap):
    """1 outside the wedge that opens straight down from the ring, 0 inside it."""
    if gap <= 0:
        return 1.0
    d = pts - np.asarray(c)
    ang = np.degrees(np.arctan2(d[:, 1], d[:, 0]))
    off = np.abs(((ang - 90.0) + 180) % 360 - 180)
    half = 40.0 * gap
    return ss((off - half) / 6.0)


def draw_mandala(S, c, p, gap, flash, rot):
    if p <= 0.002:
        return
    c = np.asarray(c, float)
    base = 1.0 + 0.8 * flash

    def seg_pairs(p0, p1, inten, hw):
        mid = 0.5 * (p0 + p1)
        S.raw(p0, p1, inten * gap_mask(c, mid, gap), hw)

    # spokes: 12, long ones on B's points
    ps = float(ss(p / 0.45))
    if ps > 0:
        ang = (rot + np.arange(12) * 30.0) * D2R
        r_end = np.where(np.arange(12) % 2 == 0, MR, 235.0)
        r0 = RR + 12.0
        n = 8
        f = np.linspace(0, 1, n + 1)
        for j in range(12):
            r = r0 + (r_end[j] - r0) * ps * f
            pts = c + np.column_stack([np.cos(ang[j]) * r, np.sin(ang[j]) * r])
            fade = 0.45 * base * (1 - 0.35 * f[:-1])
            seg_pairs(pts[:-1], pts[1:], fade, -1.15)
    # arcs: six-fold, each sector sweeping from B's points
    for r, lo, inten in ((200.0, 0.15, 0.38), (258.0, 0.3, 0.3)):
        pa = float(ss((p - lo) / 0.45))
        if pa <= 0:
            continue
        for k in range(6):
            a = (rot + k * 60.0 + np.linspace(0, 60.0 * pa, 14)) * D2R
            pts = c + np.column_stack([np.cos(a) * r, np.sin(a) * r])
            seg_pairs(pts[:-1], pts[1:], np.full(13, inten * base), -1.1)
    # outer star: each edge grows inward from its tip
    pst = float(ss((p - 0.5) / 0.45))
    if pst > 0:
        sp = star_pts(c, MR, 228.0, rot)
        tips = sp[0::2]
        inner = sp[1::2]
        for k in range(6):
            for nb in (inner[k], inner[k - 1]):
                q = tips[k] + (nb - tips[k]) * pst
                f = np.linspace(0, 1, 7)[:, None]
                pts = tips[k] + (q - tips[k]) * f
                seg_pairs(pts[:-1], pts[1:], np.full(6, 0.55 * base), -1.5)
    # tip rings
    ptip = float(ss((p - 0.85) / 0.15))
    if ptip > 0:
        for k in range(6):
            a = (rot + k * 60.0) * D2R
            tc = c + (MR + 16.0) * np.array([np.cos(a), np.sin(a)])
            pts = circle(tc, 9.0, n=20)
            seg_pairs(pts[:-1], pts[1:], np.full(len(pts) - 1, 0.5 * ptip * base), -1.1)


def draw_ring(S, cx, cy, sweep, inten):
    if sweep <= 0.002:
        return
    S.poly(circle((cx, cy), RR, n=180, a0=-90.0, sweep=sweep), inten, 2.6)


def draw_horizon(S, t, extra=None):
    x = np.linspace(-900, 900, 181)
    pts = np.column_stack([x, np.zeros_like(x)])
    inten = 0.22 * (1 - ss((np.abs(x[:-1]) - 450) / 400))
    if extra is not None:
        inten = inten + extra(0.5 * (x[:-1] + x[1:]))
    S.raw(pts[:-1], pts[1:], inten, -1.0)


# ---------------------------------------------------------------- currents
# particles run in shared lanes, so their streaks join into flowing filaments
NP = 420
NL = 52
_rng = np.random.default_rng(55)
LANE = np.arange(NP) % NL
_lx = np.linspace(-540, 540, NL) + _rng.uniform(-9, 9, NL)
PX = _lx[LANE] + _rng.uniform(-4, 4, NP)
PY0 = _rng.uniform(470, 660, NL)[LANE] + _rng.uniform(-8, 8, NP)
PSPD = _rng.uniform(0.19, 0.24, NP)
POFF = _rng.uniform(0, 1, NP)
PWOB = _rng.uniform(8, 24, NL)[LANE]
PWF = _rng.uniform(0.8, 2.0, NL)[LANE]
PPH = _rng.uniform(0, 2 * np.pi, NL)[LANE] + _rng.uniform(-0.15, 0.15, NP)
PDRIFT = _rng.uniform(-110, 110, NL)[LANE]


MODES = [   # (t, (wander, feed, field, mirror, streams))
    (0.0, (0.35, 0.65, 0, 0, 0)),
    (T_TITLE, (0.35, 0.65, 0, 0, 0)),
    (T_TITLE + 2.0, (1, 0, 0, 0, 0)),
    (T_CHOOSE, (1, 0, 0, 0, 0)),
    (T_CHOOSE + 1.1, (0, 1, 0, 0, 0)),
    (T_MURAKAMI, (0, 1, 0, 0, 0)),
    (T_MURAKAMI + 2.2, (0, 0, 1, 0, 0)),
    (T_WORLD - 1.0, (0, 0, 1, 0, 0)),
    (T_WORLD + 0.35, (0, 0, 0, 1, 0)),
    (T_NOT - 0.05, (0, 0, 0, 1, 0)),
    (T_NOT + 0.55, (0, 0, 0, 0, 1)),
    (37.4, (0, 0, 0, 0, 1)),
    (39.4, (1, 0, 0, 0, 0)),
    (T_WHAT - 0.3, (1, 0, 0, 0, 0)),
    (T_YOURS, (0, 1, 0, 0, 0)),
    (T_SETTLE, (0, 1, 0, 0, 0)),
    (DUR - 0.6, (0.35, 0.65, 0, 0, 0)),
]
MODES = [(a, tuple(float(x) for x in v)) for a, v in MODES]


def current_mix(t):
    """(weights of the five modes, feed target, base intensity)."""
    w = np.array(track(MODES, t))
    w = w / w.sum()
    if t < 5.0:
        target = (300.0, 0.0)
    elif t < 43.0:
        target = (float(a_state(t)[0]), 0.0)
    else:
        target = track([(T_SETTLE, CENTER), (DUR - 0.6, (300.0, 0.0))], t)
    base = track([(0.0, 0.32), (T_TITLE, 0.32), (T_TITLE + 2.0, 0.24), (T_MURAKAMI, 0.24), (T_MURAKAMI + 2.2, 0.4),
                  (T_WORLD, 0.4), (T_WORLD + 0.4, 0.55), (T_NOT + 0.6, 0.45),
                  (37.4, 0.42), (39.6, 0.24), (T_WHAT, 0.24), (T_YOURS, 0.55),
                  (T_SETTLE, 0.5), (DUR - 0.6, 0.32)], t)
    base += 0.12 * bump(t, T_CHOOSE + 1.0, 1.0, 2.0) + 0.2 * bump(t, T_NOT + 0.1, 0.1, 0.7)
    return w, target, base


# the reflected "second self": ring + star + mandala, mirrored below the horizon
MIRROR_C = np.array([SLOT_UP[0], -SLOT_UP[1]])


def _mirror_outline():
    parts = [circle((0, 0), RR, n=120), np.vstack([star_pts((0, 0), GR, GR * 0.5, 0)] * 1),
             star_pts((0, 0), MR, 228.0, 0), circle((0, 0), 200.0, n=120),
             circle((0, 0), 258.0, n=140)]
    parts[1] = np.vstack([parts[1], parts[1][:1]])
    parts[2] = np.vstack([parts[2], parts[2][:1]])
    for k in range(12):
        a = k * 30 * D2R
        r1 = MR if k % 2 == 0 else 235.0
        parts.append(np.array([[np.cos(a) * (RR + 12), np.sin(a) * (RR + 12)],
                               [np.cos(a) * r1, np.sin(a) * r1]]))
    seg_a = np.vstack([p_[:-1] for p_ in parts])
    seg_b = np.vstack([p_[1:] for p_ in parts])
    ln = np.linalg.norm(seg_b - seg_a, axis=1)
    cum = np.concatenate([[0], np.cumsum(ln)])
    return seg_a, seg_b, cum


M_A, M_B, M_CUM = _mirror_outline()
M_LEN = M_CUM[-1]


def mirror_pts(s, rot):
    d = (s % 1.0) * M_LEN
    j = np.clip(np.searchsorted(M_CUM, d, side="right") - 1, 0, len(M_A) - 1)
    f = ((d - M_CUM[j]) / np.maximum(M_CUM[j + 1] - M_CUM[j], 1e-6))[:, None]
    p = M_A[j] + (M_B[j] - M_A[j]) * f
    c, sn = np.cos(rot * D2R), np.sin(rot * D2R)
    x = p[:, 0] * c - p[:, 1] * sn
    y = p[:, 0] * sn + p[:, 1] * c
    return np.column_stack([MIRROR_C[0] + x, MIRROR_C[1] - y]), j


NSTREAM = 26
_r2 = np.random.default_rng(7)
ST_C = np.column_stack([_r2.uniform(-1050, 650, NSTREAM), _r2.uniform(140, 1150, NSTREAM)])
_ang = _r2.uniform(0, 2 * np.pi, NSTREAM)
ST_D = np.column_stack([np.cos(_ang), np.sin(_ang)])
ST_L = _r2.uniform(200, 320, NSTREAM)
FX = (np.linspace(-1150, 750, NL) + _rng.uniform(-12, 12, NL))[LANE] + _rng.uniform(-4, 4, NP)
MS = _rng.uniform(0, 1, 420)


def current_pos(t, mix):
    w, target, _ = mix
    ww, wf, wfield, wmir, wst = w
    u = (t * PSPD + POFF) % 1.0
    S0 = np.column_stack([PX, PY0])
    Cw = np.column_stack([PX + PDRIFT, PY0 * 0.5])
    Ew = np.column_stack([PX + 2 * PDRIFT, np.zeros(NP)])
    Cf = np.column_stack([PX * 0.85, PY0 * 0.3])
    Ef = np.tile(np.asarray(target, float), (NP, 1))
    C = ww * Cw + wf * Cf
    E = ww * Ew + wf * Ef
    p = qbez(S0, C, E, u)
    # sideways wobble, fading out as the paths converge
    wob = PWOB * np.sin(u * 2 * np.pi * PWF + PPH + t * 0.6) * (1 - 0.8 * wf * u)
    p[:, 0] += wob
    p *= (ww + wf)
    if wfield > 0:
        y = 1180 - u * 1110
        x = FX + 70 * np.sin(y / 150 + t * 0.45 + PPH) + 30 * np.sin(y / 61 + PPH * 2)
        p += wfield * np.column_stack([x, y])
    if wmir > 0:
        q, _ = mirror_pts(MS + 0.012 * t, -rot_b(t))
        p += wmir * q
    if wst > 0:
        k = LANE % NSTREAM
        perp = np.column_stack([-ST_D[k, 1], ST_D[k, 0]])
        q = ST_C[k] + ST_D[k] * ((u - 0.5) * ST_L[k])[:, None] \
            + perp * (PWOB * np.sin(u * 2 * np.pi * PWF + PPH))[:, None]
        p += wst * q
    return p, u


def draw_currents(S, t):
    mix = current_mix(t)
    base = mix[2]
    wmir = mix[0][3]
    heads, u0 = current_pos(t, mix)
    env = np.sin(np.pi * u0) ** 0.8
    env = env * (1 - wmir) + 0.8 * wmir
    prev = heads
    pu = u0
    nk = 8
    for k in range(1, nk + 1):
        p, u = current_pos(t - 0.09 * k, mix)
        ok = (u <= pu + 1e-6) | (wmir > 0.95)      # no segment across the wrap
        ok = ok & (np.linalg.norm(prev - p, axis=1) < 60)
        inten = base * env * (1 - (k - 1) / nk) * ok
        S.raw(p, prev, inten, -1.25)
        prev, pu = p, u
    return heads, env * base


LIMIT_ANG = np.array([62.0, 76.0, 90.0, 104.0, 118.0])


def limit_x():
    return SLOT_UP[0] + (-SLOT_UP[1]) * np.cos(LIMIT_ANG * D2R) / np.sin(LIMIT_ANG * D2R)


def limit_hit(t):
    return bump(t, T_LIMITS, 0.04, 0.9)


def draw_limits(S, t):
    grow = float(np.clip((t - (T_LIMITS - 0.8)) / 0.8, 0, 1)) ** 1.6
    fade = 1 - float(ss((t - 41.2) / 1.0))
    if grow <= 0 or fade <= 0:
        return
    c = np.array(SLOT_UP)
    for a in LIMIT_ANG * D2R:
        d = np.array([np.cos(a), np.sin(a)])
        r0 = RR + 12.0
        r1 = (-SLOT_UP[1]) / np.sin(a)
        r = r0 + (r1 - r0) * grow * np.linspace(0, 1, 11)
        pts = c + r[:, None] * d
        S.raw(pts[:-1], pts[1:], np.full(10, 0.55 * fade), -1.3)


def limit_glow(t):
    h = limit_hit(t)
    if h <= 0.003:
        return None
    xs = limit_x()
    dt = max(t - T_LIMITS, 0.0)

    def f(x):
        v = np.zeros_like(x)
        for xh in xs:
            v += 0.8 * h * np.exp(-((x - xh) / 30.0) ** 2)
            v += 0.35 * h * np.exp(-((np.abs(x - xh) - 260 * dt) / 22.0) ** 2)
        return v
    return f


def draw_thread(S, t):
    g = float(ss((t - (T_CHECK - 0.2)) / 1.1))
    fade = 1 - float(ss((t - (T_WHAT + 0.3)) / 1.0))
    if g <= 0 or fade <= 0:
        return
    y0 = CENTER[1] + RR + 8.0
    y1 = y0 + (260.0 - y0) * g
    y = np.linspace(y0, y1, 25)
    pts = np.column_stack([np.zeros_like(y), y])
    inten = 0.6 * fade * (1 - 0.5 * np.linspace(0, 1, 24) * g)
    S.raw(pts[:-1], pts[1:], inten, -1.2)


def draw_ghost(S, t):
    """The swap, redrawn faintly as dashed arcs when the camera pulls back."""
    g = float(ss((t - T_MISTAKEN) / 1.2)) * (1 - float(ss((t - 28.6) / 1.2)))
    if g <= 0.003:
        return
    u = np.linspace(0, 1, 61)
    for p0, c, p1 in ((SLOT_UP, ARC_UP, SLOT_R), (SLOT_R, ARC_DN, SLOT_UP)):
        pts = qbez(np.array(p0), c, np.array(p1), u)
        n = int(g * 60)
        dash = (np.arange(60) % 3 != 2) * (np.arange(60) < n)
        S.raw(pts[:-1], pts[1:], 0.2 * dash, -1.1)


# ---------------------------------------------------------------- frame
def lines(t):
    S = Seg()
    draw_horizon(S, t, limit_glow(t))
    draw_ghost(S, t)
    draw_limits(S, t)
    draw_thread(S, t)
    draw_currents(S, t)
    rx, ry, sweep, ri = ring_state(t)
    p, gap, flash = mandala_state(t)
    draw_mandala(S, (rx, ry), p, gap, flash, rot_b(t))
    draw_ring(S, rx, ry, sweep, ri)
    bx, by, bi, bs = b_state(t)
    draw_b(S, bx, by, bi, rot_b(t), bs)
    ax_, ay_, ai, as_ = a_state(t)
    draw_a(S, ax_, ay_, ai, rot_a(t), as_)
    return S.out(camera(t))


def dots(t):
    cx, cy, z, ay = camera(t)
    mix = current_mix(t)
    tx, ty = mix[1]
    d = [[W / 2 + (tx - cx) * z, ay + (ty - cy) * z, 0.25 * mix[0][1], 5.0]]
    hit = limit_hit(t)
    if hit > 0.003:
        for xh in limit_x():
            d.append([W / 2 + (xh - cx) * z, ay + (0 - cy) * z, 0.9 * hit, 6.0])
    return np.asarray(d, "f4"), 1.0


BEATS = [(T_MADE, 0.7), (T_FACES + 0.55, 0.8), (T_SW1, 0.9), (T_SNAP, 1.0),
         (T_MISTAKEN + 0.4, 0.6), (T_WORLD + 0.35, 0.8), (T_NOT + 0.1, 0.9),
         (T_LIMITS, 0.8), (T_SNAP2, 0.7), (T_ROOM + 0.3, 0.6), (T_YOURS, 1.0)]
CONTACT_T = [0.0, 2.0, 5.5, 7.6, 9.5, 13.0, 15.0, 21.3, 26.5, 31.0, 33.6, 36.5, 40.0, 45.6,
             47.8, 51.8, 54.0]
