"""sim.py: reel 58, You Do Not Need to Justify Your Existence. See brief.md.

Vocabulary (same look everywhere):
  person          small unique rosette with a bright centre dot; never dims (dignity)
  line of giving  faint straight line giver -> receiver with particles travelling along it;
                  draws itself from the giver, withdraws when the giving stops
  price ring      thin circle around a person, radius set by what they give out, ticking
                  outward with each particle that leaves them (price)
  the circle      people evenly spaced on one big circle; re-spaces to make room

World units: circle radius 1, centre (0, 0), y down; you (id 0) at the bottom (0, 1).
Camera = (S px per unit, screen x of the centre, screen y of the centre).
Pure function of t and fixed seeds.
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
T_TITLE = TIMING["title_until_s"]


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


def ss5(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * x * (x * (6 * x - 15) + 10)


def eout(x):
    x = np.clip(x, 0.0, 1.0)
    return 1 - (1 - x) ** 3


def track(keys, t):
    """Eased keyframes [(t, v), ...]: holds outside, smootherstep between keys."""
    v = keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t >= a:
            f = float(ss5((t - a) / (b - a))) if b > a else 1.0
            v = tuple(p + (q - p) * f for p, q in zip(va, vb)) if isinstance(va, tuple) \
                else va + (vb - va) * f
    return v


def bump(t, tc, rise=0.2, fall=0.7):
    if t < tc - rise:
        return 0.0
    if t < tc:
        return float(ss((t - (tc - rise)) / rise))
    return float(np.exp(-(t - tc) / fall))


# ---------------------------------------------------------------- key times
T_NOTHING = wt("nothing")                 # 1.18
T_FOOD = 5.52                             # Whisper dropped "Food?"; caption time
T_SHELTER = wt("shelter")                 # 7.20
T_SOMEONE = wt("someone")                 # 9.14
T_BESIDE = wt("beside")                   # 10.22
T_DIGNITY = wt("dignity")                 # 14.50
T_PRICE = wt("price")                     # 15.28
T_VALUED = wt("valued")                   # 25.16
T_THEM = wt("them", after=26.0)           # 27.06
T_OWE = wt("owe")                         # 29.24
T_APOLOGY = wt("apology")                 # 29.96
T_WORLD = wt("world")                     # 31.70
T_EXIST = wt("exist")                     # 33.34
T_REACHES = wt("reaches")                 # 35.90
T_STRANGER = wt("stranger")               # 37.74
T_NEEDS = wt("needs")                     # 38.32
T_WE = wt("we")                           # 41.72
T_ASK = wt("ask", after=46.0)             # 47.20
T_ROOM = wt("room")                       # 48.42
T_FOR = wt("for", after=48.0)             # 48.64
T_MATTER = wt("matter")                   # 51.16
T_OFFER = wt("offer")                     # 52.88

# ---------------------------------------------------------------- people
N12 = 12
YOU, COMP, STRANGER = 0, 2, 12
FOOD_FROM, SHELTER_FROM = 4, 8          # new directions: not part of the star
APOLOGY_TO = 11
REACH = (5, 10, 3)            # the stranger's neighbours-to-be on the 13-point star
STEPS = (3, 5)
R_ROSE = 0.085

rng = np.random.default_rng(58)
NPEOPLE = 13
WEIGHT = rng.uniform(0.6, 1.4, NPEOPLE)            # how generously each person gives
PETALS = np.array([7, 5, 9, 6, 8, 5, 7, 9, 6, 8, 5, 7, 6])
INNER = np.array([3, 4, 3, 5, 4, 6, 4, 5, 3, 6, 4, 3, 5])
PHASE = rng.uniform(0, 2 * np.pi, NPEOPLE)
SPIN = rng.uniform(0.10, 0.20, NPEOPLE) * rng.choice([-1, 1], NPEOPLE)
DEPTH = rng.uniform(0.30, 0.45, NPEOPLE)


def ang12(i):
    return 90.0 + 30.0 * i


def sit_u(t):
    return float(ss5((t - (T_SOMEONE - 0.1)) / (T_BESIDE - T_SOMEONE + 0.1)))


def slot(i):
    """Old id -> place on the 13-person circle (the stranger takes place 8; the companion
    keeps its seat beside you, so it and the neighbour who moved aside swap places)."""
    if i == STRANGER:
        return 8
    if i == COMP:
        return 1
    if i == 1:
        return 2
    return i if i <= 7 else i + 1


T_SPREAD0, T_SPREAD1 = T_ASK, T_ROOM - 0.1          # the circle spreads apart
T_IN0, T_IN1 = T_ASK + 0.55, T_FOR - 0.15             # the stranger moves in
S_FAR = np.array([1.55, -1.95])
A8 = (90.0 + 8 * 360.0 / 13) * D2R
S_NEAR = 1.42 * np.array([np.cos(A8), np.sin(A8)])


def stranger_pos(t):
    if t < T_WE:
        return S_FAR.copy()
    if t < T_IN0:
        u = float(ss5((t - T_WE) / (T_IN0 - 0.3 - T_WE)))
        return S_FAR + (S_NEAR - S_FAR) * u
    u = float(ss5((t - T_IN0) / (T_IN1 - T_IN0)))
    return S_NEAR + (S_NEAR / 1.42 - S_NEAR) * u


def positions(t):
    """(13, 2) world positions and (13,) alpha."""
    ang = np.array([ang12(i) for i in range(N12)] + [0.0])
    rad = np.ones(NPEOPLE)
    u = sit_u(t)
    ang[COMP] = 150.0 + (108.0 - 150.0) * u               # someone comes to sit beside you
    rad[COMP] = 1.0 - 0.26 * np.sin(np.pi * u)            # passing inside the circle
    ang[1] = 120.0 + (132.0 - 120.0) * float(ss5((t - (T_SOMEONE - 0.4)) / 1.1))  # moves aside
    rho = float(ss5((t - T_SPREAD0) / (T_SPREAD1 - T_SPREAD0)))
    if rho > 0:
        new = np.array([90.0 + slot(i) * 360.0 / 13 for i in range(N12)])
        ang[:N12] = ang[:N12] + (new - ang[:N12]) * rho
        rad[:N12] = 1.0
    p = np.column_stack([rad * np.cos(ang * D2R), rad * np.sin(ang * D2R)])
    p[STRANGER] = stranger_pos(t)
    alpha = np.ones(NPEOPLE)
    alpha[STRANGER] = float(ss((t - (T_STRANGER - 0.45)) / 0.75))
    return p, alpha


# ---------------------------------------------------------------- lines of giving
INF = 1e9
SPEED = 0.34          # particle speed, units / s
SPACING = 0.30        # base particle spacing (divided by the giver's weight)


class Edge:
    __slots__ = ("g", "r", "on", "don", "off", "doff", "toward", "inten", "phase", "lead",
                 "spc")

    def __init__(self, g, r, on=-INF, don=0.8, off=INF, doff=0.6, toward="r",
                 inten=0.075, lead=False, spc=None):
        self.g, self.r = g, r
        self.on, self.don, self.off, self.doff = on, don, off, doff
        self.toward = toward      # withdraw toward the receiver ("r") or the giver ("g")
        self.inten = inten
        self.phase = float(rng.uniform(0, 1))
        self.lead = lead          # a lead particle rides the drawing front
        self.spc = spc if spc is not None else SPACING / WEIGHT[g]


def build_edges():
    E = []
    for i in range(N12):
        for k in STEPS:
            j = (i + k) % N12
            for g, r in ((i, j), (j, i)):
                if YOU in (g, r):
                    # you stop giving: the exchange withdraws, the part near you first
                    E.append(Edge(g, r, off=T_NOTHING, doff=0.65,
                                  toward="r" if g == YOU else "g"))
                else:
                    E.append(Edge(g, r))
    # gifts to you, one way
    E.append(Edge(FOOD_FROM, YOU, on=T_FOOD - 0.85, don=0.85, inten=0.30, lead=True, spc=0.16))
    E.append(Edge(SHELTER_FROM, YOU, on=T_SHELTER - 0.85, don=0.85, inten=0.30, lead=True,
                  spc=0.16))
    # an apology: one line, one particle, then done
    E.append(Edge(YOU, APOLOGY_TO, on=T_APOLOGY - 0.8, don=0.8, off=T_APOLOGY + 0.45,
                  doff=0.8, toward="r", inten=0.2, lead=True, spc=100.0))
    # this reaches beyond you: lines to the stranger, all one way
    for k, g in enumerate(REACH):
        E.append(Edge(g, STRANGER, on=T_NEEDS - 0.25 + 0.5 * k, don=1.3, inten=0.26,
                      lead=True, spc=0.18))
    # making room: chords that no longer fit withdraw, the 13-point star draws itself
    def fits(g, r):
        d = (slot(r) - slot(g)) % 13
        return g not in (YOU, STRANGER) and d in (3, 5, 8, 10)
    have = set()
    for e in E:
        alive = e.off >= INF / 2 and (e.on <= -INF / 2 or e.on < T_ASK)
        if not alive:
            continue
        if fits(e.g, e.r):
            have.add((slot(e.g), slot(e.r)))
        else:
            e.off, e.doff, e.toward = T_ASK + 0.05, 0.6, "g"
    ids = {slot(i): i for i in range(NPEOPLE)}
    for a in range(13):
        for d in (3, 5, 8, 10):
            b = (a + d) % 13
            g, r = ids[a], ids[b]
            if fits(g, r) and (a, b) not in have:
                on = T_ROOM - 0.45 + 0.18 * rng.uniform()
                E.append(Edge(g, r, on=on, don=T_FOR - on, toward="g"))
    return E


EDGES = build_edges()


def edge_span(e, t):
    """Drawn interval [a, b] along the edge (0 = giver, 1 = receiver)."""
    if t < e.on:
        return None
    b = 1.0 if e.on <= -INF / 2 else float(ss((t - e.on) / e.don))
    a = 0.0
    if t >= e.off:
        w = float(ss((t - e.off) / e.doff))
        if w >= 1.0:
            return None
        if e.toward == "r":
            a = w
        else:
            b = min(b, 1.0 - w)
    if b - a < 1e-4:
        return None
    return a, b


# ---------------------------------------------------------------- camera
CAM_OPEN = (430.0, 540.0, 770.0)
CAM_MAIN = (270.0, 540.0, 800.0)


def camera(t):
    return track([
        (0.0, CAM_OPEN),
        (3.0, (424.0, 540.0, 772.0)),
        (5.0, (405.0, 540.0, 765.0)),
        (11.6, (395.0, 540.0, 765.0)),
        (13.6, CAM_MAIN),
        (15.6, CAM_MAIN),
        (22.0, (300.0, 540.0, 790.0)),
        (26.0, (285.0, 540.0, 795.0)),
        (27.7, (285.0, 540.0, 795.0)),
        (29.0, (640.0, 540.0, 425.0)),
        (33.8, (660.0, 540.0, 410.0)),
        (37.4, (212.0, 540.0, 860.0)),
        (T_WE, (214.0, 540.0, 858.0)),
        (46.6, (238.0, 540.0, 818.0)),
        (48.4, CAM_MAIN),
        (53.3, (280.0, 540.0, 795.0)),
        (DUR, CAM_OPEN),
    ], t)


def curtain_y(t):
    """Screen y above which everything is dark: holds below the title while it's up, then
    rises like a curtain of light; lowers again over the loop seam."""
    up = float(ss5((t - (T_TITLE + 0.02)) / 1.4))
    down = float(ss5((t - (DUR - 1.7)) / 1.5))
    return 615.0 - 1000.0 * up + 1000.0 * down


def top_fade(y, t):
    """Title clearance: everything above the curtain is dark."""
    return ss((y - curtain_y(t)) / 55.0)


def cap_fade(y):
    """Caption band clearance."""
    return 1.0 - ss((y - (CAP_TOP - 90.0)) / 70.0)


# ---------------------------------------------------------------- drawing
class Out:
    def __init__(self, cam, t):
        self.S, self.ox, self.oy = cam
        self.t = t
        self.k = np.sqrt(self.S / 270.0)
        self.seg = []
        self.dot = []

    def to_px(self, p):
        p = np.asarray(p, float)
        return np.column_stack([self.ox + p[..., 0] * self.S, self.oy + p[..., 1] * self.S]) \
            if p.ndim == 2 else np.array([self.ox + p[0] * self.S, self.oy + p[1] * self.S])

    def poly(self, pts, inten, hw, closed=False, frac=1.0):
        pts = np.asarray(pts, float)
        if closed:
            pts = np.vstack([pts, pts[:1]])
        n = len(pts) - 1
        m = int(np.ceil(frac * n))
        if m < 1:
            return
        sp = self.to_px(pts[:m + 1])
        a, b = sp[:-1], sp[1:]
        inten = np.full(len(a), float(inten)) if np.ndim(inten) == 0 else np.asarray(inten)[:len(a)]
        hw = -abs(hw) * self.k
        self.seg.append(np.column_stack([a, b, inten, np.full(len(a), hw)]))

    def line(self, p0, p1, inten, hw, flat=True):
        a, b = self.to_px(p0), self.to_px(p1)
        self.seg.append(np.array([[a[0], a[1], b[0], b[1], inten,
                                   (-abs(hw) if flat else abs(hw)) * self.k]]))

    def dots(self, pts, inten, rad):
        pts = np.asarray(pts, float).reshape(-1, 2)
        if len(pts) == 0:
            return
        sp = self.to_px(pts)
        inten = np.broadcast_to(np.asarray(inten, float), (len(sp),))
        rad = np.broadcast_to(np.asarray(rad, float), (len(sp),)) * self.k
        self.dot.append(np.column_stack([sp, inten, rad]))

    def lines_out(self):
        if not self.seg:
            return np.zeros((0, 6), "f4")
        s = np.vstack(self.seg)
        y0 = np.minimum(s[:, 1], s[:, 3])
        y1 = np.maximum(s[:, 1], s[:, 3])
        s[:, 4] *= top_fade(y0, self.t) * cap_fade(y1)
        return s[s[:, 4] > 0.003].astype("f4")

    def dots_out(self):
        if not self.dot:
            return np.zeros((0, 4), "f4")
        d = np.vstack(self.dot)
        d[:, 2] *= top_fade(d[:, 1], self.t) * cap_fade(d[:, 1])
        return d[d[:, 2] > 0.003].astype("f4")


def rose_pts(i, c, t, scale=1.0):
    n, m = PETALS[i], INNER[i]
    th = np.linspace(0, 2 * np.pi, 97)
    rot = PHASE[i] + SPIN[i] * t
    a = R_ROSE * scale
    r1 = a * (1 - DEPTH[i] + DEPTH[i] * np.cos(n * (th - rot)))
    r2 = a * 0.48 * (0.62 + 0.38 * np.cos(m * (th + rot * 1.3) + 0.7))
    p1 = np.column_stack([c[0] + r1 * np.cos(th), c[1] + r1 * np.sin(th)])
    p2 = np.column_stack([c[0] + r2 * np.cos(th), c[1] + r2 * np.sin(th)])
    return p1, p2


def receive_glow(i, t):
    """Brief petal brightening when a gift lands (never a dimming)."""
    g = 0.0
    if i == YOU:
        g += 0.8 * bump(t, T_FOOD, 0.08, 0.6) + 0.8 * bump(t, T_SHELTER, 0.08, 0.6)
        g += 0.6 * bump(t, T_BESIDE, 0.3, 1.2)
    if i == COMP:
        g += 0.6 * bump(t, T_BESIDE, 0.3, 1.2)
    if i == APOLOGY_TO:
        g += 0.7 * bump(t, T_APOLOGY, 0.08, 0.6)
    if i == STRANGER:
        g += 1.0 * bump(t, T_STRANGER + 0.2, 0.6, 1.4)
        for k in range(len(REACH)):
            g += 0.6 * bump(t, T_NEEDS - 0.25 + 0.5 * k + 1.3, 0.08, 0.6)
    return g


def rose_scale(i, t):
    return 1.0 + 0.45 * bump(t, T_DIGNITY, 0.35, 1.5) + 0.35 * bump(t, T_MATTER, 0.35, 1.6)


def rose_glow(i, t):
    return 0.7 * bump(t, T_DIGNITY, 0.35, 1.5) + 0.7 * bump(t, T_MATTER, 0.35, 1.6)


def draw_people(O, P, alpha, t):
    for i in range(NPEOPLE):
        if alpha[i] <= 0.003:
            continue
        sc = rose_scale(i, t)
        p1, p2 = rose_pts(i, P[i], t, sc)
        g = receive_glow(i, t) + rose_glow(i, t)
        O.poly(p1, (0.50 + 0.35 * g) * alpha[i], 1.25)
        O.poly(p2, (0.32 + 0.30 * g) * alpha[i], 1.0)
        O.dots(P[i][None], 1.0 * alpha[i], 4.2)


def draw_edges(O, P, alpha, t):
    heads, hint = [], []
    for e in EDGES:
        sp = edge_span(e, t)
        if sp is None:
            continue
        a, b = sp
        pg, pr = P[e.g], P[e.r]
        d = pr - pg
        L = float(np.hypot(*d))
        if L < 1e-6:
            continue
        u = d / L
        # trim to the rosettes' edges so lines start and end at the person
        s0, s1 = R_ROSE * 1.1, L - R_ROSE * 1.1
        if s1 <= s0:
            continue
        sa, sb = s0 + (s1 - s0) * a, s0 + (s1 - s0) * b
        vis = alpha[e.g] * alpha[e.r]
        nseg = max(2, int((sb - sa) / 0.08))
        O.poly(pg + u * np.linspace(sa, sb, nseg + 1)[:, None], e.inten * vis, 1.1)
        # particles: evenly spaced comets, moving giver -> receiver
        spc = e.spc
        off = (SPEED * t / spc + e.phase) % 1.0
        ks = np.arange(0, int((s1 - s0) / spc) + 2)
        s = s0 + (ks + off) * spc
        ok = (s >= sa) & (s <= sb)
        if e.lead and t < e.on + e.don + 0.05:
            s = np.append(s[ok], sb)
            lead = np.zeros(len(s), bool); lead[-1] = True
        else:
            s = s[ok]; lead = np.zeros(len(s), bool)
        if len(s):
            env = ss((s - s0) / 0.05) * ss((s1 - s) / 0.05)
            env = np.where(lead, 1.0, env) * vis
            heads.append(pg + u * s[:, None]); hint.append(0.9 * env)
            for j, (l0, l1, it) in enumerate(((0.0, 0.03, 0.55), (0.03, 0.065, 0.30),
                                               (0.065, 0.10, 0.12))):
                t0 = np.maximum(s - l0, sa); t1 = np.maximum(s - l1, sa)
                m = t0 - t1 > 1e-4
                for a_, b_, ii in zip(t0[m], t1[m], (it * env)[m]):
                    O.line(pg + u * a_, pg + u * b_, ii, 1.6)
    if heads:
        O.dots(np.vstack(heads), np.concatenate(hint), 2.6)


# ---------------------------------------------------------------- price rings
def emissions(e, t):
    """Time since this edge last emitted a particle (s)."""
    return ((SPEED * t / e.spc + e.phase) % 1.0) * e.spc / SPEED


OUT_EDGES = {i: [e for e in EDGES if e.g == i] for i in range(NPEOPLE)}


def ring_radius(i, t):
    tot, tick = 0.0, 0.0
    for e in OUT_EDGES[i]:
        sp = edge_span(e, t)
        if sp is None:
            continue
        act = sp[1] - sp[0]
        tot += WEIGHT[i] * act
        tick += act * np.exp(-emissions(e, t) / 0.12)
    if tot <= 0:
        return 0.0, 0.0
    return 0.112 + 0.012 * (tot - 2.4), tick


def ring_state(i, t):
    """(radius scale, sweep 0..1, intensity) of person i's price ring."""
    if i in (YOU, STRANGER):
        return None
    start = T_PRICE - 0.25 + 0.045 * ((i + 6) % N12)       # wave from the top
    if t < start:
        return None
    sweep = float(ss((t - start) / 0.75))
    inten = 1.0
    sc = 1.0
    if t > T_VALUED:
        sc = 1.0 - 0.22 * float(ss((t - T_VALUED) / (T_THEM - 0.35 - T_VALUED)))
    if t > T_THEM - 0.32:
        u = float(ss((t - (T_THEM - 0.32)) / 0.32))
        sc = sc + (0.0 - sc) * u
        inten = 1.0 + 1.2 * u
    if t > T_THEM:
        inten = 2.2 * float(1.0 - ss((t - T_THEM) / 0.22))
        sc = 0.0
        if inten <= 0.003:
            return None
    return sc, sweep, inten


def draw_rings(O, P, alpha, t):
    for i in range(NPEOPLE):
        st = ring_state(i, t)
        if st is None:
            continue
        sc, sweep, inten = st
        r, tick = ring_radius(i, t)
        if r <= 0:
            continue
        r = R_ROSE * 1.02 + (r + 0.010 * tick - R_ROSE * 1.02) * sc
        th = -np.pi / 2 + np.linspace(0, 2 * np.pi * sweep, max(3, int(96 * sweep)) + 1)
        pts = P[i] + r * np.column_stack([np.cos(th), np.sin(th)])
        O.poly(pts, 0.30 * inten * alpha[i], 1.5)


def draw_proof(O, P, t):
    """The world's demand for proof: a ring drawing itself around you, breaking at 'exist'."""
    t0 = T_WORLD - 0.1
    if t < t0 or t > T_EXIST + 1.6:
        return
    r = 0.14
    sweep = 0.9 * float(ss((t - t0) / (T_EXIST - 0.05 - t0)))
    if t < T_EXIST:
        th = -np.pi / 2 + np.linspace(0, 2 * np.pi * sweep, max(3, int(96 * sweep)) + 1)
        O.poly(P[YOU] + r * np.column_stack([np.cos(th), np.sin(th)]), 0.32, 1.5)
        return
    u = (t - T_EXIST) / 1.6
    fade = float(1.0 - ss(u)) * (1.0 + 1.2 * np.exp(-(t - T_EXIST) / 0.12))
    nf = 10
    for k in range(nf):
        a0 = -np.pi / 2 + 2 * np.pi * sweep * (k + 0.1) / nf
        a1 = -np.pi / 2 + 2 * np.pi * sweep * (k + 0.9) / nf
        am = 0.5 * (a0 + a1)
        dr = 0.16 * float(eout(u)) * (0.8 + 0.4 * ((k * 7) % 5) / 4)
        spin = 0.5 * float(eout(u)) * (1 if k % 2 else -1)
        th = np.linspace(a0, a1, 9) + spin * 0.3
        c = P[YOU] + dr * np.array([np.cos(am), np.sin(am)])
        O.poly(c + r * np.column_stack([np.cos(th), np.sin(th)]), 0.32 * fade, 1.5)


def scene(t):
    O = Out(camera(t), t)
    P, alpha = positions(t)
    draw_edges(O, P, alpha, t)
    draw_rings(O, P, alpha, t)
    draw_proof(O, P, t)
    draw_people(O, P, alpha, t)
    return O


_cache = {}


def _get(t):
    if t not in _cache:
        _cache.clear()
        _cache[t] = scene(t)
    return _cache[t]


def lines(t):
    return _get(t).lines_out()


def dots(t):
    return _get(t).dots_out(), 1.0


BEATS = [(T_NOTHING, 0.8), (T_FOOD, 0.5), (T_SHELTER, 0.5), (T_BESIDE, 0.7),
         (T_DIGNITY, 0.6), (T_PRICE, 0.6), (T_THEM, 0.9), (T_APOLOGY, 0.4), (T_EXIST, 0.7),
         (T_STRANGER, 0.5), (T_FOR, 1.0), (T_MATTER, 0.6)]
CONTACT_T = [0.0, 1.0, 1.9, 4.2, 5.6, 7.4, 9.7, 10.8, 14.8, 16.0, 20.0, 26.8, 27.3, 29.98,
             32.6, 33.7, 36.5, 38.4, 40.6, 45.0, 47.8, 48.2, 48.8, 51.5, 54.8, 56.15]
