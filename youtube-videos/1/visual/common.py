"""common.py: the shared vocabulary of "The Architecture of Madness" (see brief.md).

    world    faint drifting points: the territory, the evidence. Never bends to the mind.
    signal   bright specks streaming in from outside to world points: raw input.
    mesh     bright nodes + fine flat-ended edges: the map. Node = (1-e)*expected + e*evidence.
    tether   hair line node -> its world point: prediction error, brighter the longer it is.
    salience soft halo on a node, its edges brightened: significance assigned.
    other    a second mesh, dimmer, from its own subset of the world: another mind.

Layout is in "layout px" around the focal point (complex numbers, +imag = down), drawn at
full size and scaled by SCALE (0.64) around the focal point; a per-chapter camera can move
the focal point and zoom. Dot radii and line widths are in screen px and never scaled.
Everything is a pure function of t with fixed seeds.
"""
from __future__ import annotations

import numpy as np

W, H = 1920, 1080
FX, FY = 960.0, 520.0          # focal point, screen px
SCALE = 0.64
ROT_RATE = 2 * np.pi / 900.0   # one turn per 15 minutes

# --------------------------------------------------------------------------- easing


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, d):
    """0 before a, 1 after a + d, smooth in between."""
    return float(smooth((t - a) / max(d, 1e-6)))


def window(t, a, b, d=2.0):
    """1 between a and b, smooth edges of d seconds (fade in from a, fade out ending at b)."""
    return ramp(t, a, d) * (1.0 - ramp(t, b - d, d))


def pulse(t, c, w):
    return float(np.exp(-((t - c) / w) ** 2))


def kf(t, keys):
    """Keyframes [(t0, v0), (t1, v1), ...] eased with smoothstep; v may be float or complex."""
    if t <= keys[0][0]:
        return keys[0][1]
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        if t <= b:
            u = float(smooth((t - a) / max(b - a, 1e-6)))
            return va + (vb - va) * u
    return keys[-1][1]


def word_time(chapter, word, after=0.0, nth=0):
    """Chapter-clock start of `word` (alnum, case-insensitive) at or after `after`."""
    def norm(w):
        return "".join(c for c in w.lower() if c.isalnum())
    k = 0
    for x in chapter["words"]:
        if x["s"] >= after - 1e-6 and norm(x["w"]) == norm(word):
            if k == nth:
                return float(x["s"])
            k += 1
    raise KeyError(f"{word!r} after {after} in chapter {chapter['index']}")


def phrase_time(chapter, phrase, after=0.0):
    """Start of the first occurrence of a run of words."""
    def norm(w):
        return "".join(c for c in w.lower() if c.isalnum())
    want = [norm(w) for w in phrase.split()]
    ws = chapter["words"]
    for i in range(len(ws) - len(want) + 1):
        if ws[i]["s"] < after - 1e-6:
            continue
        if all(norm(ws[i + j]["w"]) == want[j] for j in range(len(want))):
            return float(ws[i]["s"])
    raise KeyError(f"{phrase!r} after {after} in chapter {chapter['index']}")


# --------------------------------------------------------------------------- frame


class Frame:
    """Accumulates dots and lines in layout coords; converts to screen px on output."""

    def __init__(self, cam=0j, zoom=1.0, ymin=None, tv=0.0):
        self.ymin = ymin                 # if set: nothing drawn above this screen y (px)
        self.rot = np.exp(1j * ROT_RATE * tv)   # the whole figure turns slowly (video clock)
        self.cam = complex(cam)          # screen-px offset of the focal point
        self.k = SCALE * zoom
        self.d = []
        self.l = []

    def scr(self, z):
        z = np.asarray(z, dtype=complex) * self.rot
        return FX + self.cam.real + self.k * z.real, FY + self.cam.imag + self.k * z.imag

    def dots(self, z, I, r):
        z = np.asarray(z, dtype=complex)
        sh = z.shape
        z = z.ravel()
        if z.size == 0:
            return
        I = np.broadcast_to(np.asarray(I, dtype=float), sh).ravel()
        r = np.broadcast_to(np.asarray(r, dtype=float), sh).ravel()
        m = I > 1e-4
        if not m.any():
            return
        x, y = self.scr(z[m])
        self.d.append(np.stack([x, y, I[m], r[m]], 1))

    def lines(self, z0, z1, I, hw):
        z0 = np.asarray(z0, dtype=complex)
        sh = z0.shape
        z0 = z0.ravel()
        z1 = np.ravel(np.asarray(z1, dtype=complex))
        if z0.size == 0:
            return
        I = np.broadcast_to(np.asarray(I, dtype=float), sh).ravel()
        hw = np.broadcast_to(np.asarray(hw, dtype=float), sh).ravel()
        m = I > 1e-4
        if not m.any():
            return
        x0, y0 = self.scr(z0[m])
        x1, y1 = self.scr(z1[m])
        self.l.append(np.stack([x0, y0, x1, y1, I[m], hw[m]], 1))

    def polyline(self, z, I, hw):
        z = np.asarray(z, dtype=complex)
        if len(z) < 2:
            return
        I = np.broadcast_to(np.asarray(I, dtype=float), (len(z),))
        self.lines(z[:-1], z[1:], 0.5 * (I[:-1] + I[1:]), -abs(hw))

    def ring(self, c, R, I, hw, n=None, a0=0.0, a1=2 * np.pi):
        n = n or max(24, int(abs(a1 - a0) * R * self.k / 6))
        th = np.linspace(a0, a1, n + 1)
        self.polyline(c + R * np.exp(1j * th), I, hw)

    def out_dots(self):
        if not self.d:
            return np.zeros((0, 4), "f4")
        d = np.concatenate(self.d)
        if self.ymin is not None:
            d = d[d[:, 1] - 2.5 * d[:, 3] - 12 > self.ymin]
        return d.astype("f4")

    def out_lines(self):
        if not self.l:
            return np.zeros((0, 6), "f4")
        ln = np.concatenate(self.l)
        if self.ymin is not None:
            ln = ln[np.minimum(ln[:, 1], ln[:, 3]) - 3 * np.abs(ln[:, 5]) - 12 > self.ymin]
        return ln.astype("f4")


def cached(build):
    """Wrap build(t) -> Frame so dots(t) and lines(t) share one build per frame."""
    memo = {}

    def get(t):
        key = round(float(t), 6)
        if key not in memo:
            memo.clear()
            memo[key] = build(float(t))
        return memo[key]
    return get


# --------------------------------------------------------------------------- world

R_WORLD = 440.0                # the world is a disc of fine dust, layout px (x0.64: ~280 px)
RX, RY = R_WORLD, R_WORLD
RINGS = [(0.0, 1), (62.0, 8), (124.0, 16), (186.0, 24), (248.0, 32), (310.0, 40), (372.0, 48)]


def best_candidate(n, rx, ry, seed, k=18):
    """Mitchell's best-candidate points in an ellipse: evenly spread, organic."""
    rng = np.random.default_rng(seed)
    pts = []
    for i in range(n):
        th = rng.uniform(0, 2 * np.pi, k)
        rr = np.sqrt(rng.uniform(0, 1, k))
        c = rx * rr * np.cos(th) + 1j * ry * rr * np.sin(th)
        if not pts:
            pts.append(c[0])
            continue
        P = np.array(pts)
        d = np.min(np.abs(c[:, None] - P[None, :]), 1)
        pts.append(c[np.argmax(d)])
    return np.array(pts)


def _arch():
    """The mind's architecture: concentric rings of nodes (a rose window). Returns ideal
    positions, ring index and angular index per node."""
    z, ring, ang = [], [], []
    for k, (r, n) in enumerate(RINGS):
        off = 0.0 if k % 2 else np.pi / n
        for i in range(n):
            a = off + 2 * np.pi * i / n - np.pi / 2
            z.append(r * np.exp(1j * a))
            ring.append(k)
            ang.append(a)
    return np.array(z), np.array(ring), np.array(ang)


ARCH_IDEAL, ARCH_RING, ARCH_ANG = _arch()
NA = len(ARCH_IDEAL)                                   # 169 nodes
ARCH = np.arange(NA)                                   # their world points come first
_wr = np.random.default_rng(12)
# the world's evidence for each node: near the ideal, never exactly on it
_ev = ARCH_IDEAL + _wr.normal(0, 5.5, NA) + 1j * _wr.normal(0, 5.5, NA)
_ev[0] = 0j
N_DUST = 520
DUST = best_candidate(N_DUST, R_WORLD * 1.05, R_WORLD * 1.05, seed=11)
WORLD_HOME = np.concatenate([_ev, DUST])
NW = len(WORLD_HOME)
IS_DUST = np.arange(NW) >= NA
W_AMP = np.where(IS_DUST, _wr.uniform(5, 12, NW), _wr.uniform(2.5, 6, NW))
W_FQ = _wr.uniform(0.04, 0.10, (NW, 2)) * 2 * np.pi
W_PH = _wr.uniform(0, 2 * np.pi, (NW, 2))
W_TW = _wr.uniform(0, 2 * np.pi, NW)                 # twinkle phase
W_TWF = _wr.uniform(0.1, 0.3, NW) * 2 * np.pi
W_I = np.where(IS_DUST, _wr.uniform(0.35, 1.0, NW), 1.0)


def world_pos(t, idx=None):
    a = W_AMP if idx is None else W_AMP[idx]
    f = W_FQ if idx is None else W_FQ[idx]
    p = W_PH if idx is None else W_PH[idx]
    h = WORLD_HOME if idx is None else WORLD_HOME[idx]
    return h + a * (np.sin(f[:, 0] * t + p[:, 0]) + 1j * np.sin(f[:, 1] * t + p[:, 1]))


def draw_world(F, t, alpha=1.0, bright=None, inten=0.30, r=1.25, P=None):
    """The territory: fine dust. bright: per-point extra (0..)."""
    if alpha <= 1e-3:
        return
    P = world_pos(t) if P is None else P
    tw = 0.7 + 0.3 * np.sin(W_TWF * t + W_TW)
    I = inten * alpha * tw * W_I
    if bright is not None:
        I = I * (1 + bright)
    F.dots(P, I, r)


# --------------------------------------------------------------------------- mesh


class Mesh:
    """The map: the architecture's nodes, each answering to its own world point; edges along
    each ring (drawn as arcs) and along spokes to the nearest node of the ring inside."""

    def __init__(self, idx=None, seed=0, root=0):
        self.idx = ARCH if idx is None else np.asarray(idx)
        self.K = len(self.idx)
        self.home = WORLD_HOME[self.idx]
        ideal = ARCH_IDEAL[self.idx] if idx is None else self.home
        ring = ARCH_RING[: self.K]
        e, ring_e = [], []
        starts = np.cumsum([0] + [n for _, n in RINGS])
        for k, (r, n) in enumerate(RINGS):
            if n > 1:
                for i in range(n):
                    e.append((starts[k] + i, starts[k] + (i + 1) % n))
                    ring_e.append(True)
            if k > 0:
                inner = np.arange(starts[k - 1], starts[k])
                for i in range(starts[k], starts[k + 1]):
                    j = inner[np.argmin(np.abs(ideal[inner] - ideal[i]))]
                    e.append((j, i))
                    ring_e.append(False)
        self.edges = np.array(e)
        self.ring_e = np.array(ring_e)
        self.ei, self.ej = self.edges[:, 0], self.edges[:, 1]
        rng = np.random.default_rng(seed)
        rad = np.abs(ideal) / RINGS[-1][0]
        ang = (np.angle(ideal) + np.pi / 2) % (2 * np.pi) / (2 * np.pi)
        # growth: outward ring by ring, each ring sweeping round from the top
        self.node_order = np.clip(0.86 * rad + 0.10 * ang * (ring > 0) + rng.uniform(0, 0.02, self.K), 0, 1)
        self.edge_order = np.maximum(self.node_order[self.ei], self.node_order[self.ej]) - 0.04
        self.nph = rng.uniform(0, 2 * np.pi, (self.K, 2))

    def evidence(self, t):
        return world_pos(t, self.idx)

    def deg(self):
        return np.bincount(self.edges.ravel(), minlength=self.K)


def rotate(P, a, c=0j):
    return c + (P - c) * np.exp(1j * a)


def assign(src, dst, seed=0):
    """Greedy one-to-one assignment of src points to dst targets (len(dst) >= len(src))."""
    rng = np.random.default_rng(seed)
    d = np.abs(src[:, None] - dst[None, :])
    out = np.full(len(src), -1)
    free = np.ones(len(dst), bool)
    for i in rng.permutation(len(src)):
        j = np.argmin(np.where(free, d[i], np.inf))
        out[i] = j
        free[j] = False
    return dst[out]


_ARC_S = np.linspace(0, 1, 6)


def _arc_pts(a, b, g):
    """Points along an arc about the origin from a to b (radius and angle interpolated),
    up to fraction g. a, b: (m,), g: (m,). Returns (m, 6)."""
    ra, rb = np.abs(a), np.abs(b)
    aa = np.angle(a)
    da = np.angle(b * np.conj(a))
    s = _ARC_S[None, :] * g[:, None]
    r = ra[:, None] + (rb - ra)[:, None] * s
    th = aa[:, None] + da[:, None] * s
    arcp = r * np.exp(1j * th)
    straight = a[:, None] + (b - a)[:, None] * s
    w = (np.abs(da) < 1.0) & (np.minimum(ra, rb) > 20)
    return np.where(w[:, None], arcp, straight)


def draw_halos(F, P, h, I=0.30, base_r=6.0):
    """Salience: a fine ring round each salient node (radius grows with it) and a faint glow."""
    m = h > 0.04
    if not m.any():
        return
    p, s = P[m], h[m]
    th = np.exp(1j * np.linspace(0, 2 * np.pi, 25))
    R = (base_r + 6.0 * np.minimum(s, 2.0)) / F.k
    pts = p[:, None] + R[:, None] * th[None, :]
    Ii = np.repeat((I * np.minimum(s, 1.6))[:, None], 24, 1)
    F.lines(pts[:, :-1], pts[:, 1:], Ii, -0.55)
    F.dots(p, 0.05 * s, 12.0)


def draw_mesh(F, mesh, P, alpha=1.0, grow=1.0, sal=None, node_I=0.95, edge_I=0.2,
              node_r=1.35, edge_hw=0.6, edge_alpha=None):
    """Nodes and edges at positions P. Ring edges are arcs about the origin. grow in [0,1]
    draws edges by mesh.edge_order. sal: per-node salience (fine rings + brighter edges)."""
    if alpha <= 1e-3:
        return
    ne = len(mesh.ei)
    g = np.clip((grow * 1.08 - mesh.edge_order) / 0.08, 0, 1) if grow < 1 else np.ones(ne)
    first = mesh.node_order[mesh.ei] <= mesh.node_order[mesh.ej]
    s0 = np.where(first, P[mesh.ei], P[mesh.ej])
    s1 = np.where(first, P[mesh.ej], P[mesh.ei])
    eI = edge_I * alpha * (g > 0)
    if edge_alpha is not None:
        eI = eI * edge_alpha
    if sal is not None:
        eI = eI * (1 + 1.6 * np.maximum(sal[mesh.ei], sal[mesh.ej]))
    # rings: arcs; spokes: straight
    re = mesh.ring_e & (eI > 1e-4)
    if re.any():
        pts = _arc_pts(s0[re], s1[re], g[re])
        Ii = np.repeat(eI[re][:, None], 5, 1)
        F.lines(pts[:, :-1], pts[:, 1:], Ii, -edge_hw)
    sp = ~mesh.ring_e
    F.lines(s0[sp], s0[sp] + (s1[sp] - s0[sp]) * g[sp], eI[sp] * 0.85, -edge_hw)
    ng = np.clip((grow * 1.08 - mesh.node_order) / 0.05, 0, 1) if grow < 1 else np.ones(mesh.K)
    nI = node_I * alpha * ng
    if sal is not None:
        nI = nI * (1 + 1.0 * sal)
        draw_halos(F, P, sal * alpha * ng)
    F.dots(P, nI, node_r)


def draw_tethers(F, P, E, alpha=1.0, base=0.02, k=0.42, L0=60.0, hw=0.45):
    """Prediction error: node P -> evidence E; invisible when short, bright when long."""
    if alpha <= 1e-3:
        return
    L = np.abs(P - E) * SCALE
    I = alpha * (base + k * smooth((L - 4) / L0)) * (L > 3.0)
    F.lines(P, E, I, -hw)
    F.dots(E, alpha * 0.55 * smooth((L - 6) / L0), 1.4)


# --------------------------------------------------------------------------- signal


class Signals:
    """Specks streaming from far outside to world points, periodically. Pure function of t."""

    def __init__(self, n, seed, period=(5.0, 9.0), targets=None, spread=1.9):
        rng = np.random.default_rng(seed)
        self.n = n
        self.tgt = rng.choice(NW, n) if targets is None else np.asarray(targets)
        self.per = rng.uniform(*period, n)
        self.ph = rng.uniform(0, 1, n)
        ang = np.angle(WORLD_HOME[self.tgt]) + rng.uniform(-0.5, 0.5, n)
        self.start = spread * (RX * np.cos(ang) + 1j * RY * 1.6 * np.sin(ang))
        self.bend = rng.uniform(-0.25, 0.25, n)

    def state(self, t):
        u = (t / self.per + self.ph) % 1.0
        return u

    def pos(self, t, u):
        e = world_pos(t, self.tgt)
        s = self.start
        m = 0.5 * (s + e) + self.bend * 1j * (e - s)
        uu = smooth(u * 1.0)
        return (1 - uu) ** 2 * s + 2 * (1 - uu) * uu * m + uu ** 2 * e

    def draw(self, F, t, alpha=1.0, travel=0.55, trail=6, I=0.55):
        """Specks travel during the first `travel` of each period. Returns per-world-point
        arrival brightness (for draw_world's bright)."""
        bright = np.zeros(NW)
        if alpha <= 1e-3:
            return bright
        u = self.state(t)
        on = u < travel
        v = u / travel
        for k in range(trail):
            vk = np.clip(v - 0.018 * k, 0, 1)
            fade = (1 - k / trail) ** 1.6
            env = smooth(v / 0.15) * (1 - smooth((v - 0.92) / 0.08))
            F.dots(self.pos(t, vk), alpha * I * fade * env * on * (1.0 if k == 0 else 0.45), 1.6 if k == 0 else 1.1)
        hit = np.exp(-((u - travel) / 0.05) ** 2) * (u > travel - 0.15)
        np.add.at(bright, self.tgt, 5.0 * alpha * hit)
        return bright


# --------------------------------------------------------------------------- figures


class Figure:
    """A shape the mind imposes: `curves` (list of complex polylines, layout px) sampled at
    as many points as the mesh nodes nearest `centre`; each node is assigned a point.
    draw() joins the assigned nodes along each curve, in the mesh's line style."""

    def __init__(self, mesh, curves, centre=0j, n=None, seed=0, closed=None):
        lens = [np.sum(np.abs(np.diff(c))) for c in curves]
        n = n or int(sum(lens) / 62)
        d = np.abs(mesh.home - centre)
        self.nodes = np.argsort(d)[:n]
        tot = sum(lens)
        counts = [max(6, int(round(n * L / tot))) for L in lens]
        while sum(counts) > n:
            counts[int(np.argmax(counts))] -= 1
        while sum(counts) < n:
            counts[int(np.argmax(lens))] += 1
        pts, self.segs = [], []
        k = 0
        for c, m in zip(curves, counts):
            s = np.concatenate([[0], np.cumsum(np.abs(np.diff(c)))])
            u = np.linspace(0, s[-1], m)
            p = np.interp(u, s, c.real) + 1j * np.interp(u, s, c.imag)
            pts.append(p)
            self.segs.append(np.arange(k, k + m))
            k += m
        self.pts = np.concatenate(pts)
        # assign nodes to points (greedy, one-to-one), keep the inverse: point -> node
        rng = np.random.default_rng(seed)
        dd = np.abs(mesh.home[self.nodes][:, None] - self.pts[None, :])
        self.target = np.zeros(len(self.nodes), complex)
        self.pnode = np.zeros(len(self.pts), int)
        free = np.ones(len(self.pts), bool)
        for i in rng.permutation(len(self.nodes)):
            j = int(np.argmin(np.where(free, dd[i], np.inf)))
            free[j] = False
            self.target[i] = self.pts[j]
            self.pnode[j] = self.nodes[i]
        self.mask = np.zeros(mesh.K)
        self.mask[self.nodes] = 1.0

    def apply(self, X, a):
        """Pull expected positions X of the figure's nodes onto the figure by a in [0,1]."""
        X = X.copy()
        X[self.nodes] = X[self.nodes] + (self.target - X[self.nodes]) * a
        return X

    def draw(self, F, P, a, I=0.32, hw=0.95):
        if a <= 1e-3:
            return
        for seg in self.segs:
            F.polyline(P[self.pnode[seg]], I * a, hw)


def arc(c, rx, ry, a0, a1, n=48):
    th = np.linspace(a0, a1, n)
    return c + rx * np.cos(th) + 1j * ry * np.sin(th)


def face_curves(c=0j, s=1.0):
    return [arc(c, 210 * s, 250 * s, 0, 2 * np.pi, 96),
            arc(c + s * (-82 - 50j), 34 * s, 26 * s, 0, 2 * np.pi, 24),
            arc(c + s * (82 - 50j), 34 * s, 26 * s, 0, 2 * np.pi, 24),
            arc(c + s * (0 + 30j), 100 * s, 80 * s, 0.25 * np.pi, 0.75 * np.pi, 24)]


def edge_mask_for(mesh, node_mask):
    """1 for edges touching none of the masked nodes, fading with node_mask."""
    return 1 - np.maximum(node_mask[mesh.ei], node_mask[mesh.ej])


class RingFace:
    """Pareidolia on the rose window: its inner rings re-form as a face. Ring 3 -> outline,
    ring 2 -> two eyes, ring 1 + centre -> mouth. Same interface as Figure."""

    def __init__(self, mesh, c=0j, s=1.0):
        st = np.cumsum([0] + [n for _, n in RINGS])
        ideal = ARCH_IDEAL
        self.mask = np.zeros(mesh.K)
        nodes, target, segs = [], [], []

        def add(idx, pts, closed):
            k0 = len(nodes)
            nodes.extend(idx)
            target.extend(pts)
            seg = list(range(k0, k0 + len(idx)))
            segs.append(seg + ([k0] if closed else []))

        # outline: ring 3 in angle order onto an upright oval
        r3 = np.arange(st[3], st[4])
        r3 = r3[np.argsort(np.angle(ideal[r3]))]
        th = np.angle(ideal[r3])
        add(r3, c + s * (200 * np.cos(th) + 1j * 238 * np.sin(th)), True)
        # eyes: ring 2, left and right halves, each in angle order round its own centre
        r2 = np.arange(st[2], st[3])
        for side, ec in ((-1, -78 - 52j), (1, 78 - 52j)):
            h = r2[np.sign(ideal[r2].real + 1e-6) == side]
            a = np.angle(ideal[h] - side * 120)
            h = h[np.argsort(a)]
            u = np.linspace(0, 2 * np.pi, len(h), endpoint=False)
            add(h, c + s * (ec + 30 * np.cos(u) + 1j * 22 * np.sin(u)), True)
        # mouth: centre + ring 1, left to right along a smile
        m = np.arange(0, st[2])
        m = m[np.argsort(ideal[m].real + 1e-3 * ideal[m].imag)]
        u = np.linspace(0.82 * np.pi, 0.18 * np.pi, len(m))
        add(m, c + s * (25j + 92 * np.cos(u) + 1j * 70 * np.sin(u)), False)

        self.nodes = np.array(nodes)
        self.target = np.array(target)
        self.segs = [np.array(q) for q in segs]
        self.pnode = self.nodes
        self.mask[self.nodes] = 1.0

    def apply(self, X, a, tv=0.0):
        """tv: video time, so the face stays upright on screen while the figure turns."""
        X = X.copy()
        tg = self.target * np.exp(-1j * ROT_RATE * tv)
        X[self.nodes] = X[self.nodes] + (tg - X[self.nodes]) * a
        return X

    def draw(self, F, P, a, I=0.34, hw=0.7):
        if a <= 1e-3:
            return
        for seg in self.segs:
            q = P[self.pnode[seg]]
            # smooth the polyline (Chaikin, 2 passes) so the face reads as drawn, not plotted
            for _ in range(2):
                q = np.ravel(np.stack([0.75 * q[:-1] + 0.25 * q[1:], 0.25 * q[:-1] + 0.75 * q[1:]], 1))
            F.polyline(q, I * a, hw)
