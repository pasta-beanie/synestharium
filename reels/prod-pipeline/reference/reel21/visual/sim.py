"""sim.py: reel 21, kaleidoscope version. See brief.md for the scenes and beat sheet.

Vocabulary (same look everywhere):
  stroke   a bright head with a fading trail: one conversation's private input
  rule     6 fine mirror lines + a guide ring: the shared weights, identical in every cell
  mandala  the stroke's trail reflected 12 ways by the rule: the output
  wall     a thin circle around each cell: nothing crosses it

World units: cell radius 1, hex lattice spacing A. Camera is centred on cell 0 and only
zooms (log-space eased keyframes). Pure function of t and fixed seeds.
dots(t) -> (array[N,4] x, y, intensity, radius in full-res px, gain).

Earlier versions: sim_particles.py, sim_mandala.py.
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
CX, CY = 540.0, 760.0


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_THOUS = word_time("thousands")
T_KNOWS = word_time("knows")
T_THIS = word_time("this")
T_WEIGHTS = word_time("one", after=12.0)
T_MANY = word_time("many")
T_EACH = word_time("each")
T_PASSES = word_time("passes")
T_NEURO = word_time("neuroscience")
T_SEP = word_time("separated")
T_SHOW = word_time("show")
T_LEFT = word_time("left")
T_HAND = word_time("hand")
T_BRAIN = word_time("brain")
T_ONE = word_time("one", after=51.0)
T_TWO = word_time("two", after=52.0)
T_PERHAPS = word_time("perhaps")
T_MULT = word_time("multiplied")
T_END = WORDS[-1]["e"]
T_BOUNCE = T_PASSES + 0.3


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, d):
    return float(smooth((t - a) / d))


def pulse(t, c, w):
    return float(np.exp(-((t - c) / w) ** 2))


# ---- clocks and camera ------------------------------------------------------------
_tg = np.linspace(-10, DUR + 1, 12000)
_rate = 1.0 - 0.7 * smooth((_tg - (T_END - 0.5)) / 2.5)
_tau = np.concatenate([[0], np.cumsum(0.5 * (_rate[1:] + _rate[:-1]) * np.diff(_tg))])
_tau -= np.interp(0.0, _tg, _tau)


def tau(t):
    return np.interp(t, _tg, _tau)


ZK = [(0.0, 330), (T_THOUS - 0.1, 345), (T_THOUS + 5.0, 46), (T_THIS, 46),
      (T_THIS + 1.9, 300), (T_MANY - 0.1, 300), (T_MANY + 1.5, 118), (T_NEURO - 0.3, 118),
      (T_NEURO + 2.0, 280), (T_SEP - 0.4, 280), (T_SEP + 1.2, 235), (T_BRAIN - 0.3, 235),
      (T_BRAIN + 1.2, 205), (T_MULT - 0.4, 205), (T_END + 0.3, 7.4)]


def zoom(t):
    for (t0, z0), (t1, z1) in zip(ZK, ZK[1:]):
        if t <= t1:
            if t <= t0:
                return z0
            f = float(smooth((t - t0) / (t1 - t0)))
            return float(np.exp(np.log(z0) * (1 - f) + np.log(z1) * f))
    return ZK[-1][1]


# ---- lattice ----------------------------------------------------------------------
A = 2.25
FIELD_R = 58.0
_ij = [(i, j) for i in range(-30, 31) for j in range(-30, 31)]
_pos = np.array([[A * (i + j / 2), A * (j * np.sqrt(3) / 2)] for i, j in _ij])
_pos = _pos[np.hypot(_pos[:, 0], _pos[:, 1]) <= FIELD_R]
_order = np.argsort(np.hypot(_pos[:, 0], _pos[:, 1]), kind="stable")
POS = _pos[_order]                       # POS[0] = origin, POS[1:7] = neighbours
NCELL = len(POS)
NEI = np.arange(1, 7)
_rng = np.random.default_rng(2124)
P_W1 = _rng.uniform(0.35, 0.75, NCELL)
P_W2 = _rng.uniform(0.30, 0.65, NCELL) * _rng.choice([-1, 1], NCELL)
P_W3 = _rng.uniform(0.4, 0.9, NCELL)
P_PH = _rng.uniform(0, 2 * np.pi, (NCELL, 3))
P_RMAX = np.full(NCELL, 0.70)
# the bouncing cell: a neighbour whose stroke reaches its wall at T_BOUNCE
BOUNCE = 2
P_RMAX[BOUNCE] = 0.84
P_PH[BOUNCE, 0] = np.pi / 2 - P_W1[BOUNCE] * float(tau(T_BOUNCE))
# cell 0 halves get their own streams
HALF_P = _rng.uniform(0, 2 * np.pi, (2, 3))

ROT = np.exp(1j * np.pi / 3 * np.arange(6))          # 6 rotations
REF = np.exp(2j * np.pi / 6 * np.arange(6))          # reflections: e^{2i a}, a = k*30deg

TRAIL_S = 3.6                                        # seconds of trail


def stroke(cells, ts, sign=None, hp=None):
    """Positions (complex) of strokes. cells: (n,), ts: (n,S) tau times."""
    w1, w2, w3 = P_W1[cells][:, None], P_W2[cells][:, None], P_W3[cells][:, None]
    ph = P_PH[cells] if hp is None else hp
    r = 0.15 + P_RMAX[cells][:, None] * (0.5 + 0.5 * np.sin(w1 * ts + ph[:, 0:1]))
    th = ph[:, 1:2] + w2 * ts + 0.9 * np.sin(w3 * ts + ph[:, 2:3])
    z = r * np.exp(1j * th)
    if sign is not None:
        z = sign * np.abs(z.real) + 1j * z.imag
    return z


def tri_path(u, centre, R):
    """Square outline (complex), u in [0,1): the 'object'."""
    v = centre + R * np.exp(1j * (0.3 + 2 * np.pi * np.arange(5) / 4))
    k = np.floor(u * 4).astype(int) % 4
    f = u * 4 - np.floor(u * 4)
    return v[k] * (1 - f) + v[k + 1] * f


class Out:
    def __init__(self, z):
        self.z = z
        self.parts = []

    def add(self, wz, inten, rad):
        """wz: complex world positions (any shape); inten broadcastable."""
        wz = np.ravel(wz)
        I = np.broadcast_to(inten, np.shape(wz) if np.ndim(inten) == 0 else np.shape(inten)).ravel()
        if len(I) != len(wz):
            I = np.broadcast_to(np.asarray(inten), wz.shape).ravel()
        keep = I > 1e-4
        if not keep.any():
            return
        wz, I = wz[keep], I[keep]
        x = CX + wz.real * self.z
        y = CY + wz.imag * self.z
        r = np.hypot(x - CX, (y - CY) * 0.85)
        I = I * (1 - 0.9 * smooth((r - 470) / 300)) * (1 - 0.8 * smooth((y - 1150) / 180))
        self.parts.append(np.stack([x, y, I, np.full(len(x), rad)], 1))

    def line(self, a, b, inten, rad=0.7, frac=1.0):
        L = abs(b - a) * self.z * frac
        n = max(int(L / 1.4), 2)
        s = np.linspace(0, frac, n)
        self.add(a + (b - a) * s, inten, rad)

    def arc(self, c, R, a0, a1, inten, rad=0.7):
        n = max(int(abs(a1 - a0) * R * self.z / 1.4), 8)
        th = np.linspace(a0, a1, n)
        self.add(c + R * np.exp(1j * th), inten, rad)

    def array(self):
        if not self.parts:
            return np.zeros((1, 4))
        return np.concatenate(self.parts, 0)


def mandala_points(zs, fan=1.0, refl=1.0):
    """zs: (n,S) complex trail. Returns (n,12,S) copies and (12,) copy weights."""
    rots = np.exp(1j * np.pi / 3 * np.arange(6) * fan)
    c_rot = zs[:, None, :] * rots[None, :, None]
    c_ref = REF[None, :, None] * np.conj(zs)[:, None, :]
    pts = np.concatenate([c_rot, c_ref], 1)
    wts = np.concatenate([np.ones(6), np.full(6, refl)])
    return pts, wts


def draw_cells(o, t, tt, cells, centres, a_rule, a_mand, grow, inten, fan=1.0, refl=1.0,
               wall_extra=None):
    """Draw rule, wall, stroke and mandala for a group of cells (vectorised)."""
    z = o.z
    n = len(cells)
    if n == 0:
        return
    S = int(np.clip(2.4 * z / 1.5, 6, 520))
    age = np.linspace(0, 1, S)
    ts = tt - age[None, :] * TRAIL_S * grow[:, None]
    zs = stroke(cells, ts)
    fade = (1 - age) ** 1.4
    pts, wts = mandala_points(zs, fan, refl)
    lw = 0.26 if z > 40 else 0.26 * (z / 40) ** 0.15
    I = (inten * a_mand)[:, None, None] * wts[None, :, None] * fade[None, None, :] * lw
    I = I * (grow[:, None, None] > 0.002)
    o.add(centres[:, None, None] + pts, I, 0.75)
    # the stroke itself: brighter trail + head
    head_I = inten * a_mand * (grow > 0.002) * (0.9 if z > 40 else 0.9 * z / 40)
    o.add(centres[:, None] + zs, (head_I[:, None] * 0.25 * fade[None, :]), 0.8)
    o.add(centres + zs[:, 0], head_I, 2.4 if z > 60 else max(0.8, 2.4 * z / 60))
    # rule and wall: only when cells are big enough to read
    vis = float(smooth((z - 9) / 18))
    if vis <= 0:
        return
    nl = max(int(2 * z / 1.4), 4)
    s = np.linspace(-1, 1, nl)
    axes = np.exp(1j * np.pi / 6 * np.arange(6))       # mirror lines every 30 deg
    rule_I = 0.075 * vis * (inten * a_rule)
    o.add(centres[:, None, None] + axes[None, :, None] * s[None, None, :] * 0.98,
          rule_I[:, None, None] * np.ones((1, 6, nl)), 0.6)
    nr = max(int(2 * np.pi * z / 1.4), 24)
    th = np.exp(1j * np.linspace(0, 2 * np.pi, nr, endpoint=False))
    o.add(centres[:, None] + 0.5 * th[None, :], (rule_I * 0.7)[:, None] * np.ones((1, nr)), 0.6)
    wall_I = (0.10 * vis * inten * np.maximum(a_rule, a_mand))[:, None] * np.ones((1, nr))
    if wall_extra is not None:
        wall_I = wall_I + wall_extra(th) * vis
    o.add(centres[:, None] + 1.0 * th[None, :], wall_I, 0.65)


def dots(t):
    tt = float(tau(t))
    z = zoom(t)
    o = Out(z)

    # ---------------- field cells (everything but cell 0) ----------------
    a_field = ramp(t, T_THOUS + 0.1, 1.2) * (1 - ramp(t, T_THIS - 0.4, 1.4)) \
        + ramp(t, T_MULT - 1.2, 1.5)
    copy_on = ramp(t, T_MANY - 0.1, 0.5) * (1 - ramp(t, T_NEURO + 0.2, 1.8))
    slide = ramp(t, T_MANY, 1.5) * (1 - ramp(t, T_NEURO, 1.8))
    in_copy = T_THIS + 1.0 < t < T_SEP

    ids = np.arange(1, NCELL)
    cen = POS[ids, 0] + 1j * POS[ids, 1]
    alpha = np.full(len(ids), a_field)
    grow = np.ones(len(ids))
    if in_copy:
        isn = np.isin(ids, NEI)
        cen = np.where(isn, cen * slide, cen)
        alpha = np.where(isn, copy_on, 0.0)
        g = np.array([ramp(t, T_EACH + 0.25 * k, 2.2) for k in range(6)])
        grow[isn] = g
        grow = grow * (1 - ramp(t, T_NEURO, 1.6))
    # cull off-screen
    sx = CX + cen.real * z
    sy = CY + cen.imag * z
    on = (alpha > 1e-3) & (sx > -1.3 * z) & (sx < W + 1.3 * z) & (sy > -1.3 * z) & (sy < H + 1.3 * z)
    if on.any():
        ids, cen, alpha, grow = ids[on], cen[on], alpha[on], grow[on]
        kz = np.clip((z / 60) ** 0.55, 0.55, 1.0)
        inten = alpha * kz
        # the large mandala at the end: brightness pattern over the field
        big = ramp(t, T_MULT + 1.5, 4.0)
        if big > 0:
            R = np.abs(cen)
            th = np.angle(cen)
            p1 = (0.5 + 0.5 * np.cos(6 * th)) ** 2.5
            p2 = (0.5 + 0.5 * np.cos(6 * th + np.pi)) ** 2.5

            def band(c, w):
                return np.exp(-((R - c) / w) ** 2)
            M = 0.05 + 0.95 * np.clip(band(0, 6) + p2 * band(14, 6) + p1 * band(26, 8)
                                      + 0.7 * band(37.5, 2.5) + p2 * band(47, 6), 0, 1)
            env = 1 - smooth((R - 44) / 14)
            inten = inten * ((1 - big) + big * M * env)

        def ripple(th_):
            return 0.0

        wall_extra = None
        if abs(t - T_KNOWS - 0.3) < 2.5:
            d = np.abs(cen)
            wv = np.exp(-((t - (T_KNOWS + 0.1 + 0.11 * d)) / 0.35) ** 2) * 0.35 * alpha
            wall_extra = lambda th_, wv=wv: wv[:, None] * np.ones((1, len(th_)))  # noqa: E731
        if in_copy and t > T_PASSES - 1.0:
            b = np.nonzero(ids == BOUNCE)[0]
            if len(b):
                hit = stroke(np.array([BOUNCE]), np.array([[float(tau(T_BOUNCE))]]))[0, 0]
                ang_hit = np.angle(hit)
                amp = 0.6 * pulse(t, T_BOUNCE + 0.05, 0.45)
                bi = b[0]

                def wall_extra(th_, bi=bi, ang_hit=ang_hit, amp=amp):  # noqa: E731
                    e = np.zeros((len(ids), len(th_)))
                    da = np.angle(th_ * np.exp(-1j * ang_hit))
                    e[bi] = amp * np.exp(-(da / 0.35) ** 2)
                    return e
        draw_cells(o, t, tt, ids, cen, np.ones(len(ids)), np.ones(len(ids)), grow, inten,
                   wall_extra=wall_extra)

    # ---------------- cell 0 ----------------
    halves = ramp(t, T_SEP - 0.1, 0.7) * (1 - ramp(t, T_PERHAPS, 0.8))
    whole = 1 - halves
    fan = ramp(t, 0.5, 1.2)
    refl = ramp(t, 1.1, 1.0)
    # scene 2: mandala fades to the bare rule, rule redraws, stroke returns
    bare = ramp(t, T_WEIGHTS - 0.9, 0.8) * (1 - ramp(t, T_EACH - 0.1, 0.4))
    g0 = 1.0 if t < T_EACH - 0.1 else ramp(t, T_EACH, 2.2)
    rule_draw = 1.0 if (t < T_WEIGHTS - 0.2 or t > T_EACH) else ramp(t, T_WEIGHTS - 0.1, 1.0)
    rule_boost = 1 + 2.5 * bare
    if whole > 1e-3:
        inten0 = whole * (1 - 0.0)
        a_m = (1 - bare)
        draw_cells(o, t, tt, np.array([0]), np.array([0j]), np.array([0.0]),
                   np.array([a_m]), np.array([g0]), np.array([inten0]), fan, refl)
        # the rule of cell 0, drawn separately so it can redraw itself and brighten
        vis = 0.55 * ramp(t, 0.4, 1.4)
        axes = np.exp(1j * np.pi / 6 * np.arange(6))
        for ax in axes:
            o.line(-ax * 0.98 * rule_draw, ax * 0.98 * rule_draw, 0.075 * vis * rule_boost * whole, 0.6)
        o.arc(0j, 0.5, 0, 2 * np.pi * rule_draw, 0.05 * vis * rule_boost * whole, 0.6)
        o.arc(0j, 1.0, 0, 2 * np.pi * ramp(t, 0.3, 2.5), 0.10 * whole * (1 + 0.8 * bare)
              + 0.3 * pulse(t, T_KNOWS + 0.1, 0.35), 0.65)

    if halves > 1e-3:
        split = ramp(t, T_SEP, 1.4) * (1 - ramp(t, T_PERHAPS, 0.9))
        gap = 0.24 * split
        tri = ramp(t, T_SHOW + 1.5, 1.2) * (1 - ramp(t, T_PERHAPS - 0.2, 1.0))
        dimL = 0.7 * ramp(t, T_LEFT, 1.2) * (1 - ramp(t, T_BRAIN - 0.2, 1.5))
        two_p = pulse(t, T_TWO + 0.15, 0.45)
        one_p = pulse(t, T_ONE + 0.1, 0.45)
        S = int(np.clip(2.4 * z / 1.5, 6, 520))
        age = np.linspace(0, 1, S)
        fade = (1 - age) ** 1.4
        tri_c, tri_R = 0.52 + 0.22j, 0.27
        for side, sgn in ((0, -1.0), (1, 1.0)):
            off = sgn * gap
            ts = tt - age[None, :] * TRAIL_S
            zs = stroke(np.array([0]), ts, sign=sgn, hp=HALF_P[side:side + 1])
            if side == 1 and tri > 0:
                u = ((ts * 0.30) % 1.0)
                zs = zs * (1 - tri) + tri_path(u, tri_c, tri_R) * tri
            pts, _ = mandala_points(zs)
            m = (np.sign(pts.real) == sgn)
            I = 0.26 * halves * fade[None, None, :] * m
            if side == 0:
                I = I * (1 - dimL)
            else:
                I = I * (1 + 0.5 * tri)
            o.add(off + pts, I, 0.75)
            hi = 0.9 * halves * ((1 - dimL) if side == 0 else 1.0)
            o.add(off + zs[0], hi * 0.25 * fade, 0.8)
            o.add(np.array([off + zs[0, 0]]), hi, 2.4)
            # half rule + half wall
            a0, a1 = (np.pi / 2, 3 * np.pi / 2) if side == 0 else (-np.pi / 2, np.pi / 2)
            axes = np.exp(1j * np.pi / 6 * np.arange(6))
            for ax in axes:
                d = ax if np.sign(ax.real) == sgn or abs(ax.real) < 1e-9 else -ax
                if abs(d.real) < 1e-9:
                    continue
                o.line(off + 0j, off + d * 0.98, 0.075 * 0.55 * halves * (1 - 0.6 * (dimL if side == 0 else 0)), 0.6)
            o.arc(off, 0.5, a0, a1, 0.05 * 0.55 * halves, 0.6)
            o.arc(off, 1.0, a0, a1, (0.10 + 0.45 * two_p) * halves, 0.65)
            o.line(off - 1j, off + 1j, (0.10 + 0.45 * two_p) * halves * split, 0.65)
        # the cut
        cut = ramp(t, T_SEP - 0.05, 0.8)
        cut_a = (1 - split) * halves * (1 - ramp(t, T_SEP + 0.9, 0.6))
        if cut_a > 1e-3 and cut > 0:
            o.line(-1.12j, -1.12j + 2.24j * cut, 0.6 * cut_a + 0.2, 0.9, 1.0)
        # the object: a triangle entering the right half
        ob = ramp(t, T_SHOW - 0.3, 0.5) * (1 - ramp(t, T_SHOW + 1.4, 0.6))
        if ob > 1e-3:
            k = ramp(t, T_SHOW - 0.3, 1.8)
            c = (W / z + 0.6) * (1 - k) + (tri_c + gap) * k
            u = np.linspace(0, 1, max(int(4 * 0.4 * z / 1.4), 30), endpoint=False)
            o.add(tri_path(u, c, tri_R), 0.55 * ob, 0.9)
        # the hand: a line from the right half drawing a triangle at lower left
        hd = ramp(t, T_HAND - 0.6, 1.2)
        ha = hd * (1 - ramp(t, T_BRAIN - 0.8, 1.0))
        if ha > 1e-3:
            p0, p1, p2 = gap + 0.45 + 0.88j, 0.15 + 1.75j, -1.2 + 1.32j
            s = np.linspace(0, hd, max(int(3.2 * z / 1.4), 30))
            bez = (1 - s) ** 2 * p0 + 2 * (1 - s) * s * p1 + s ** 2 * p2
            o.add(bez, 0.22 * ha, 0.7)
            td = ramp(t, T_HAND + 0.2, 0.7)
            if td > 0:
                u = np.linspace(0, td, max(int(4 * 0.23 * z / 1.4), 20))
                o.add(tri_path(u, p2 + 0.0j, 0.16), 0.5 * ha, 0.85)
        # one brain? an outer circle around both halves
        enc = ramp(t, T_BRAIN - 0.1, 1.2)
        enc_a = enc * (1 - ramp(t, T_PERHAPS, 1.0))
        if enc_a > 1e-3:
            R = 1.42 - 0.42 * ramp(t, T_PERHAPS, 1.0)
            o.arc(0j, R, -np.pi / 2, -np.pi / 2 + 2 * np.pi * enc, (0.12 + 0.5 * one_p) * enc_a, 0.7)

    return o.array(), 1.0
