"""sim.py: reel 23, "The Eternal Return". See brief.md for scenes and beat sheet.

One structure, never cut: M closed strands (loops), each a function strand(j, u, t) -> 3D
point, u in [0,1). Every state of the reel (circle, sphere, Hopf hypersphere, tesseract,
cosmic web, collapse, torus) is a different shape for the same strands; stages blend with
per-strand staggered easing. Extra geometry: dust (matter, cosmic stage only), the core
point, and the nested-circle fractal (generated per frame, self-similar zoom).

Vocabulary: loop (silver line), traveller (bright comet on strand 0), dust, core point.
Strand 0 is "the first loop": the ring at t=0, fibre 0, the torus's core, the ring at t=T.

World units: ring radius 1 = 330 px at the focal centre (540, 780). Camera on +Z looking
at the origin, Y up. Pure function of t and fixed seeds; periodic with period DUR.
dots(t) -> (array[N,4] x, y, intensity, radius in full-res px; gain).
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
DUR = TIMING["visual_s"]                     # 177.0 s, the loop period
OFF = TIMING["narration_offset_s"]
CX, CY = 540.0, 780.0
D_CAM = 5.0
F = 330.0 * D_CAM                            # px per world unit at depth D_CAM
TAU = 2 * np.pi
M = 96                                       # strands
P_PREC = DUR / 4                             # ring precession period (44.25 s)
P_TRAV = DUR / 12                            # traveller lap (14.75 s = half a Shepard cycle)
K_LINE = 0.40                                # line brightness per px of spacing
SPACING = 0.8                                # target dot spacing along a line (full-res px)


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def wt(word, after=0.0):
    """Reel-clock start time of the first occurrence of word at or after `after` (reel clock)."""
    for x in WORDS:
        if x["s"] + OFF >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"] + OFF
    raise KeyError(word)


# ----------------------------------------------------------------------------- timeline
T_SPACE = wt("space", 20)          # 21.8  loop fans into a sphere
T_TIME = wt("time", 24)            # 25.8  great circles -> Hopf fibres
T_TIME2 = wt("time", 30)           # 30.3  4D rotation
T_FOUR = wt("four", 32)            # 33.1  -> tesseract
T_JOURNEY = wt("journey", 39)      # 40.1  traveller on the tesseract
T_UNIV = wt("universe", 44)        # 44.8  -> cosmic web
T_BANG = wt("bang", 47)            # 48.8
T_CONTRACT = wt("contract", 54)    # 55.3
T_DEATH = wt("death", 70)          # 71.5  all in the core point
T_BIRTH = wt("birth", 72)          # 73.0  point opens
T_FRACTALS = wt("fractals", 75)    # 76.1
T_MAGNIF = wt("magnification", 80)  # 81.6
T_CONTEMPL = wt("contemplate", 108)  # 110.0
T_TWO = wt("two", 117)             # 117.9
T_SPACETIME = wt("spacetime", 120)  # 121.5
T_LOCALLY = wt("locally", 137)     # 138.3
T_RETURN = wt("return", 148)       # 149.5
T_FIRST = wt("first", 152)         # 152.9
T_EVERY = wt("every", 154)         # 155.3
T_EITHER = wt("either", 170)       # 170.8


# ----------------------------------------------------------------------------- easing
def smoother(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * x * (x * (6 * x - 15) + 10)


def ramp(t, a, b):
    return smoother((t - a) / (b - a))


def stagger(t, a, b, order, spread=0.6):
    """Per-strand progress for a morph in [a, b]: strand with order o starts at a + spread*o*(b-a)."""
    dur = (b - a) * (1 - spread)
    return smoother((t - a - spread * order * (b - a)) / dur)


ORDER = np.arange(M) / (M - 1)               # default morph order: strand index


# ----------------------------------------------------------------------------- pose
BETA0 = 0.30                                 # ring tilt at the seam (rad)


def tilt(t):
    b = BETA0 + (0.80 - BETA0) * ramp(t, 3.0, 18.0)          # opening: depth revealed
    b += (0.0 - 0.80) * ramp(t, 62.0, 74.0)                   # face-on for the fractal
    b += 1.05 * ramp(t, 112.5, 124.0)                         # torus seen at 60 deg
    b += (BETA0 - 1.05) * ramp(t, 150.0, 168.0)               # back to the opening tilt
    return b


def pose(t):
    """Local -> camera rotation: ring normal tilted by tilt(t), precessing with period P_PREC."""
    psi = TAU * t / P_PREC
    beta = tilt(t)
    k = np.array([-np.sin(psi), np.cos(psi), 0.0])           # rotation axis in the XY plane
    K = np.array([[0, -k[2], k[1]], [k[2], 0, -k[0]], [-k[1], k[0], 0]])
    return np.eye(3) + np.sin(beta) * K + (1 - np.cos(beta)) * (K @ K)


# ----------------------------------------------------------------------------- 4D
D4 = 1.35                                    # 4D -> 3D perspective distance (unit S3 -> r<1.5)


def rot4_angles(t):
    """Accumulated 4D rotation angles (x-w plane, y-z plane): ramped angular velocity."""
    def acc(t0, t1, w):
        # integral of w * ramp(s, t0, t1) ds from -inf to t (smoothstep integral, closed form-ish)
        x = np.clip((t - t0) / (t1 - t0), 0, 1)
        ramp_int = (t1 - t0) * x ** 4 * (x * (x - 3) + 2.5)      # integral of smoother
        return w * (ramp_int + max(t - t1, 0.0))
    a = acc(T_TIME2 - 1.0, T_FOUR, 0.24) - acc(T_UNIV + 2.0, T_UNIV + 9.0, 0.24)
    b = acc(T_TIME2 + 1.0, T_FOUR + 2.0, 0.15) - acc(T_UNIV + 2.0, T_UNIV + 9.0, 0.15)
    return a, b


def rot4(P, a, b):
    x, y, z, w = P[:, 0], P[:, 1], P[:, 2], P[:, 3]
    ca, sa, cb, sb = np.cos(a), np.sin(a), np.cos(b), np.sin(b)
    return np.stack([ca * x - sa * w, cb * y - sb * z, sb * y + cb * z, sa * x + ca * w], 1)


def proj4(P):
    s = D4 / (D4 - P[:, 3])
    return P[:, :3] * s[:, None]


# Hopf base points: strand 0 at the pole (its fibre is the unit circle), then three latitude
# rings of fibres (nested tori).
_rings = [(0.30, 23), (0.47, 34), (0.64, 38)]
HB_TH = np.zeros(M)
HB_PH = np.zeros(M)
_j = 1
for _k, (_f, _n) in enumerate(_rings):
    for _i in range(_n):
        HB_TH[_j] = _f * np.pi
        HB_PH[_j] = TAU * (_i + 0.5 * _k) / _n
        _j += 1
assert _j == M


def hopf4(J, U):
    th, ph = HB_TH[J], HB_PH[J]
    psi = TAU * U
    c, s = np.cos(th / 2), np.sin(th / 2)
    return np.stack([c * np.cos(psi), c * np.sin(psi), s * np.cos(psi + ph), s * np.sin(psi + ph)], 1)


# Tesseract: 24 square faces (two coordinates vary, two fixed at +-H4), vertices on S3.
H4 = 0.5
_faces = []
for _a in range(4):
    for _b in range(_a + 1, 4):
        _rest = [c for c in range(4) if c not in (_a, _b)]
        for _s1 in (-1, 1):
            for _s2 in (-1, 1):
                _faces.append((_a, _b, _rest[0], _s1, _rest[1], _s2))
FACES = np.array(_faces)                       # 24 x 6


def tess4(J, U):
    f = FACES[J % 24]
    a, b, c1, s1, c2, s2 = f.T
    # walk the square perimeter: corners (+,+) -> (-,+) -> (-,-) -> (+,-), 4 edges of u-length 1/4
    q = (U * 4.0) % 4.0
    e = np.floor(q).astype(int)
    r = q - e
    cx = np.array([1, -1, -1, 1, 1])
    cy = np.array([1, 1, -1, -1, 1])
    px = cx[e] + (cx[e + 1] - cx[e]) * r
    py = cy[e] + (cy[e + 1] - cy[e]) * r
    # align phase with the Hopf fibre (u=0 at angle 0): rotate start by 45 deg
    P = np.zeros((len(J), 4))
    idx = np.arange(len(J))
    P[idx, a] = px * H4
    P[idx, b] = py * H4
    P[idx, c1] = s1 * H4
    P[idx, c2] = s2 * H4
    return P


# ----------------------------------------------------------------------------- states (local 3D)
def ring_sphere(J, U, t):
    """The ring (fan=0) fanning open into great circles about the local X axis."""
    fan = stagger(t, T_SPACE, T_SPACE + 3.2, 1 - ORDER, spread=0.35)[J]
    spin = 0.35 * max(t - T_SPACE, 0.0) * ramp(t, T_SPACE, T_SPACE + 4)
    g = (np.pi * J / M + spin * (J > 0)) * fan
    a = TAU * U
    x, y = np.cos(a), np.sin(a)
    return np.stack([x, y * np.cos(g), y * np.sin(g)], 1)


def quad4(J, U, t):
    """Hopf fibres -> tesseract faces, in R4, rotated and projected to 3D."""
    P = hopf4(J, U)
    if t > T_FOUR:
        w = stagger(t, T_FOUR, T_FOUR + 3.4, ORDER, spread=0.5)[J][:, None]
        P = P + (tess4(J, U - 0.125) - P) * w
    a, b = rot4_angles(t)
    return proj4(rot4(P, a, b))



# ----------------------------------------------------------------------------- helpers
def rint(t, t0, t1):
    """Integral of ramp(s, t0, t1) ds from -inf to t."""
    x = np.clip((t - t0) / (t1 - t0), 0.0, 1.0)
    return (t1 - t0) * x ** 4 * (x * (x - 3) + 2.5) + max(t - t1, 0.0)


J_ALL = np.arange(M)
T_C0 = T_CONTRACT + 0.3            # expansion halts, the fall begins
T_FOLD = T_CONTEMPL + 0.5          # fractal starts folding into the torus
RNG = np.random.default_rng(23)


# ----------------------------------------------------------------------------- cosmic web
def _web_faces():
    nodes = np.arange(-2.5, 2.6, 1.0)
    faces = []
    for ax in range(3):
        e1, e2 = [np.eye(3)[i] for i in range(3) if i != ax]
        for i in nodes:
            for j in nodes[:-1]:
                for k in nodes[:-1]:
                    p0 = np.zeros(3)
                    p0[ax] = i
                    rest = [c for c in range(3) if c != ax]
                    p0[rest[0]], p0[rest[1]] = j, k
                    corners = np.array([p0, p0 + e1, p0 + e1 + e2, p0 + e2])
                    if np.linalg.norm(corners, axis=1).max() < 3.0:
                        faces.append(corners)
    # tilt the lattice off the screen axes so filaments never line up into columns
    a, b, c = 0.55, 0.72, 0.31
    Rx = np.array([[1, 0, 0], [0, np.cos(a), -np.sin(a)], [0, np.sin(a), np.cos(a)]])
    Ry = np.array([[np.cos(b), 0, np.sin(b)], [0, 1, 0], [-np.sin(b), 0, np.cos(b)]])
    Rz = np.array([[np.cos(c), -np.sin(c), 0], [np.sin(c), np.cos(c), 0], [0, 0, 1]])
    return np.array(faces) @ (Rz @ Ry @ Rx).T


def _assign_web():
    from scipy.optimize import linear_sum_assignment
    allf = _web_faces()
    cen = allf.mean(1)
    d = np.linalg.norm(cen, axis=1)
    order = np.argsort(d + RNG.uniform(0, 0.05, len(d)))
    inner = order[:24]
    rest = order[24:]
    p = np.exp(-d[rest] / 1.6)
    outer = RNG.choice(rest, 72, replace=False, p=p / p.sum())
    outer = outer[np.argsort(d[outer])]
    # tesseract face centroids at the moment of the morph
    a, b = rot4_angles(T_UNIV + 2.0)
    tc = np.array([proj4(rot4(tess4(np.full(4, m), np.array([0.125, .375, .625, .875])), a, b)).mean(0)
                   for m in range(24)])
    out = np.zeros((M, 4, 3))
    worder = np.zeros(M)
    for shell in range(4):
        pool = inner if shell == 0 else outer[(shell - 1) * 24: shell * 24]
        pc = cen[pool]
        if shell == 0:
            cost = np.linalg.norm(tc[:, None, :] - pc[None, :, :] * 0.85, axis=2)
        else:
            tn = tc / (np.linalg.norm(tc, axis=1, keepdims=True) + 1e-9)
            pn = pc / np.linalg.norm(pc, axis=1, keepdims=True)
            cost = -tn @ pn.T
        r, c = linear_sum_assignment(cost)
        for m, f in zip(r, c):
            j = shell * 24 + m
            out[j] = allf[pool[f]]
            worder[j] = (shell + np.linalg.norm(pc[f]) / 3.0) / 4.5
    return out, worder / worder.max()


WEB_FACES, WEB_ORDER = _assign_web()
_NK = RNG.normal(0, 1, (5, 3))
_NK = _NK / np.linalg.norm(_NK, axis=1, keepdims=True) * RNG.uniform(1.0, 2.1, (5, 1))
_NP = RNG.uniform(0, TAU, (5, 3))


def web_disp(P):
    d = np.zeros_like(P)
    for i in range(5):
        ph = P @ _NK[i]
        d += 0.14 * np.sin(ph[:, None] + _NP[i][None, :])
    return d


WEB_S = 0.50                                   # lattice cell size at the start of the expansion


def expansion(t):
    x = np.clip((t - T_UNIV) / (T_C0 - T_UNIV), 0.0, 1.0)
    return WEB_S * (1.0 + 0.6 * np.sin(np.pi / 2 * x))


def web_base(J, U):
    corners = WEB_FACES[J]
    q = ((U - 0.125) * 4.0) % 4.0
    e = np.floor(q).astype(int)
    r = (q - e)[:, None]
    i = np.arange(len(J))
    p0 = corners[i, e]
    p1 = corners[i, (e + 1) % 4]
    P = p0 + (p1 - p0) * r
    return P + web_disp(P)


# free-fall collapse: rho(s) from the cycloid r = cos^2(eta), t ~ eta + sin(eta)cos(eta)
_eta = np.linspace(0, np.pi / 2, 2001)
_ff_s = (_eta + np.sin(_eta) * np.cos(_eta)) / (np.pi / 2)
_ff_r = np.cos(_eta) ** 2
RMAX = 3.0 * 1.6 * WEB_S * 1.15


def web_yaw(P, t):
    """Slow turn of the web about the local Y axis, for parallax (stops as the fall begins)."""
    a = 0.16 * (rint(t, T_UNIV, T_UNIV + 3.0) - 0.5 * rint(t, T_C0, T_C0 + 4.0)
                - 0.5 * rint(t, T_C0 + 6.0, T_C0 + 11.0))
    c, s_ = np.cos(a), np.sin(a)
    return np.stack([c * P[:, 0] + s_ * P[:, 2], P[:, 1], -s_ * P[:, 0] + c * P[:, 2]], 1)


def collapse(P, t):
    if t <= T_C0:
        return P
    r0 = np.linalg.norm(P, axis=1)
    t_end = 61.0 + (T_DEATH - 0.7 - 61.0) * np.clip(r0 / RMAX, 0, 1) ** 0.75
    s = np.clip((t - T_C0) / (t_end - T_C0), 0.0, 1.0)
    rho = np.interp(s, _ff_s, _ff_r)
    th = 0.55 * (1.0 / (rho + 0.05) - 1.0 / 1.05)           # spin-up: angular momentum
    c, sn = np.cos(th), np.sin(th)
    x, y, z = P[:, 0] * rho, P[:, 1] * rho, P[:, 2] * rho * rho ** 0.8
    return np.stack([c * x - sn * y, sn * x + c * y, z], 1)


def web_phase(J, U, t):
    W3 = web_yaw(web_base(J, U) * expansion(t), t)
    w = stagger(t, T_UNIV, T_UNIV + 6.0, WEB_ORDER, spread=0.6)[J][:, None]
    if t < T_UNIV + 6.0:
        W3 = quad4(J, U, t) * (1 - w) + W3 * w
    return collapse(W3, t)


# ----------------------------------------------------------------------------- dust
ND = 22000
D_HOST = RNG.integers(1, M, ND)
_corner = RNG.random(ND) < 0.55
D_U = np.where(_corner, 0.125 + RNG.integers(0, 4, ND) / 4 + RNG.normal(0, 0.03, ND), RNG.random(ND)) % 1.0
D_OFF = RNG.normal(0, 1, (ND, 3)) * np.where(_corner, 0.16, 0.07)[:, None]
D_INT = 0.18 + 0.55 * RNG.random(ND) ** 2.5
D_RAD = RNG.uniform(0.75, 1.35, ND)


def dust_dots(t, R):
    if t < T_UNIV + 1.5 or t > T_DEATH:
        return np.zeros((0, 4))
    shed = ramp(t, T_UNIV + 1.5, T_BANG + 3.0)
    P = web_base(D_HOST, D_U) + D_OFF * shed
    P = collapse(web_yaw(P * expansion(t), t), t)
    P = P @ R.T
    sx, sy, depth = project(P)
    near = D_CAM / depth
    vis = shed * np.clip((depth - 0.6) / 0.8, 0, 1)
    inten = D_INT * vis * np.clip(near, 0.3, 1.8) ** 1.4
    inten *= np.linalg.norm(P, axis=1) > 0.004
    return np.stack([sx, sy, inten, D_RAD * np.clip(near, 0.7, 1.8)], 1)


# ----------------------------------------------------------------------------- core point
_core = RNG.normal(0, 1, (900, 2))
CORE_XY = np.concatenate([_core[:350] * 1.3, _core[350:] * 13.0])
CORE_W = np.concatenate([np.full(350, 9.0 / 350), np.full(550, 7.0 / 550)])


def core_dots(t):
    k = ramp(t, 60.0, T_DEATH) * (1 - ramp(t, T_BIRTH, T_BIRTH + 1.8))
    if k <= 0:
        return np.zeros((0, 4))
    breath = 1.0 + 0.18 * np.sin(TAU * (t - T_DEATH) / 1.6) * ramp(t, T_DEATH - 0.5, T_DEATH + 0.5)
    i = CORE_W * k * breath
    return np.stack([CX + CORE_XY[:, 0], CY + CORE_XY[:, 1], i, np.full(len(i), 0.9)], 1)


def r_root(t):
    return 1.5 * smoother((t - T_BIRTH) / 2.2)


# ----------------------------------------------------------------------------- torus
RC, A_TUBE = 1.0, 0.5
FOLD1 = (T_FOLD, T_FOLD + 3.0)               # descendants and outer structure fold in
FOLD2 = (T_FOLD + 2.5, T_FOLD + 5.5)         # the six circles stand up as meridians
T_TFAN = (T_FOLD + 5.0, T_FOLD + 9.5)        # strands fan out round the torus
MER = (J_ALL >= 1) & (J_ALL <= 48)
LON = J_ALL >= 49
MER_K = J_ALL - 1
LON_K = J_ALL - 49
_snapm = (np.round(MER_K / 8.0) % 6) * 8
MER_ORDER = np.abs(MER_K - _snapm) / 4.0
_lth = TAU * LON_K / 47
_snapl = np.where(np.cos(_lth) >= 0, 0.0, np.pi)
LON_ORDER = np.abs(np.angle(np.exp(1j * (_lth - _snapl)))) / (np.pi / 2)
T_ORDER = np.where(MER, MER_ORDER, LON_ORDER).clip(0, 1)


def tube(t):
    return A_TUBE * (1 - ramp(t, T_RETURN, T_RETURN + 5.0))


def torus_spin(t):
    return 0.075 * rint(t, T_FOLD + 8.0, T_FOLD + 13.0)


def torus_geom(J, U, t):
    a = tube(t)
    f = stagger(t, *T_TFAN, T_ORDER, spread=0.5)[J]
    sp = torus_spin(t)
    P = np.zeros((len(J), 3))
    m = MER[J]
    if m.any():
        k = MER_K[J[m]]
        phi = ALPHA0 + TAU * (_snapm[J[m]] + (k - _snapm[J[m]]) * f[m]) / 48 + sp
        psi = TAU * U[m]
        rr = RC + a * np.cos(psi)
        P[m] = np.stack([rr * np.cos(phi), rr * np.sin(phi), a * np.sin(psi)], 1)
    lo = LON[J]
    if lo.any():
        th = _snapl[J[lo]] + np.angle(np.exp(1j * (_lth[J[lo]] - _snapl[J[lo]]))) * f[lo]
        phi = TAU * U[lo] + sp
        rr = RC + a * np.cos(th)
        P[lo] = np.stack([rr * np.cos(phi), rr * np.sin(phi), a * np.sin(th)], 1)
    z = J == 0
    if z.any():
        phi = TAU * U[z]
        P[z] = np.stack([RC * np.cos(phi), RC * np.sin(phi), 0 * phi], 1)
    return P


def torus_weights(t):
    w = np.zeros(M)
    appear = ramp(t, T_TFAN[0] - 0.3, T_TFAN[0] + 0.7)
    f = stagger(t, *T_TFAN, T_ORDER, spread=0.5)
    snap = (MER & (MER_K % 8 == 0)) | (LON & ((LON_K == 0) | (LON_K == 24)))
    grow = np.where(snap, appear, appear * np.clip(f * 3.0, 0, 1))
    w[MER] = 0.30 * grow[MER]
    w[LON] = 0.22 * grow[LON]
    gone = 1 - ramp(t, T_RETURN + 0.5, T_RETURN + 5.5)
    w[1:] *= gone
    spread = ramp(t, T_EVERY, T_EVERY + 2.5) - ramp(t, 161.0, 169.0)
    w[0] = (0.3 * ramp(t, T_TFAN[0] + 1.0, T_TFAN[0] + 3.5) + 0.7 * ramp(t, T_RETURN, T_RETURN + 4.5)) \
        * (1 + 0.55 * spread)
    return w


def torus_bright(J, U, t):
    b = np.ones(len(J))
    k = ramp(t, T_TFAN[1] - 1.0, T_TFAN[1] + 4.0) * (1 - ramp(t, T_RETURN, T_RETURN + 3.0))
    m, lo = MER[J], LON[J]
    phi = TAU * MER_K[J[m]] / 48
    wave = 0.5 + 0.5 * np.cos(phi - 0.5 * t)
    flow = (0.5 + 0.5 * np.cos(TAU * U[m] - 1.2 * t)) ** 4
    b[m] = 1 + k * (0.8 * wave ** 2 - 0.35 + 1.3 * flow * wave)
    flow_l = (0.5 + 0.5 * np.cos(TAU * 3 * U[lo] - 0.9 * t)) ** 6
    b[lo] = 1 + k * (1.1 * flow_l - 0.25)
    em = ramp(t, T_TWO - 0.4, T_TWO + 0.6) - ramp(t, T_TWO + 1.8, T_TWO + 2.8)
    el = ramp(t, T_SPACETIME - 1.4, T_SPACETIME - 0.3) - ramp(t, T_SPACETIME + 1.2, T_SPACETIME + 2.4)
    b[m] *= 1 + 1.0 * em - 0.45 * el
    b[lo] *= 1 + 1.0 * el - 0.45 * em
    return b


# ----------------------------------------------------------------------------- fractal
def zoom(t):
    a, b = T_MAGNIF, T_CONTEMPL + 0.4
    return 3.0 * rint(t, a, a + 3.0) / (b - a - 3.0) - 3.0 * rint(t, b - 3.0, b) / (b - a - 3.0)


def level_spin(t):
    return 0.07 * (rint(t, T_FRACTALS, T_FRACTALS + 3.0) - rint(t, T_CONTEMPL - 2.5, T_FOLD))


VIEW_R = 4.2                     # world units visible around the centre (face-on)
PXU = F / D_CAM                  # px per world unit at the focal plane (330)


def fractal_frame(L, tau):
    return ((-1) ** (L % 2)) * tau


ALPHA0 = None                    # angle of the six circles at the fold (set below)


def fractal_nodes(t):
    """Nested 7-circle packing, self-similar about the centre. Returns per-circle arrays."""
    Zs = 3.0 ** zoom(t)
    tau = level_spin(t)
    g_root = smoother((t - T_BIRTH) / 2.2)
    g_anc = smoother((t - 79.0) / 1.6)
    # level -1 ancestor; its centre child is the root (level 0)
    th = fractal_frame(-1, tau)
    lv = dict(c=np.array([0j]), r=np.array([1.5 + 3.0 * g_anc]), rn=np.array([4.5]),
              th=np.array([th]), tb=np.array([79.0]), g=np.array([1.0]),
              chain=np.array([True]), dV=np.array([-1]), tc=np.array([0j]), tr=np.array([0.0]))
    out = []
    L = -1
    rV = 1.5 / 27.0
    while True:
        c, r = lv["c"], lv["r"]
        rpx = r * Zs * PXU
        disk_in = np.abs(c) * Zs - r * Zs < VIEW_R          # disk meets the view: children may show
        ring_in = np.abs(np.abs(c) - r) * Zs < VIEW_R        # the circle itself crosses the view
        alive = (lv["g"] > 0) & disk_in
        draw = alive & ring_in & (rpx > 7.0)
        if L == -1:
            draw &= g_anc > 0
        out.append({k: v[draw] for k, v in lv.items()} | {"L": np.full(draw.sum(), L)})
        exp_ = alive & (rpx > 15.0)
        if not exp_.any():
            break
        # children
        P = {k: v[exp_] for k, v in lv.items()}
        n = exp_.sum()
        thc = P["th"] + fractal_frame(L + 1, tau) - fractal_frame(L, tau)
        k6 = np.arange(7)
        offs = np.where(k6 == 0, 0, (2.0 / 3.0) * np.exp(1j * (np.pi / 3) * (k6 - 1)))
        rn = np.repeat(P["rn"] / 3.0, 7)
        thr = np.repeat(thc, 7)
        off = np.tile(offs, n) * np.repeat(P["rn"], 7) * np.exp(1j * thr)
        tb_par = np.repeat(P["tb"], 7)
        chain_par = np.repeat(P["chain"], 7)
        is_centre = np.tile(k6 == 0, n)
        chain = chain_par & is_centre
        tb = np.maximum(tb_par + 0.75, T_FRACTALS - 0.2)
        if L == -1:                                      # root's siblings grow out of the root
            tb = np.where(chain, T_BIRTH, 79.0)
        g = np.where(chain & (L + 1 == 0), g_root, smoother((t - tb) / 1.3))
        gpar = np.repeat(P["g"] * (1.0 if L >= 0 else 1.0), 7)
        if L == -1:
            gpar = np.ones_like(gpar)
        g_eff = g * gpar
        c_new = np.repeat(P["c"], 7) + g * gpar * off
        r_new = rn * g_eff
        if L + 1 == 0:
            r_new = np.where(chain, 1.5 * g_root, r_new)
            c_new = np.where(chain, 0j, c_new)
        # fold bookkeeping relative to V (centre-chain node at level 3)
        dV_par = np.repeat(P["dV"], 7)
        dV = np.where(dV_par >= 0, dV_par + 1, -1)
        if L + 1 == 3:
            dV = np.where(chain, 0, dV)
        tc = np.repeat(P["tc"], 7)
        tr = np.repeat(P["tr"], 7)
        set1 = dV == 1
        tc = np.where(set1, c_new, tc)
        tr = np.where(set1, rn, tr)
        lv = dict(c=c_new, r=r_new, rn=rn, th=thr, tb=tb, g=g_eff, chain=chain, dV=dV, tc=tc, tr=tr)
        L += 1
        if L > 12:
            break
    nodes = {k: np.concatenate([o[k] for o in out]) for k in out[0]}
    nodes["Zs"] = Zs
    nodes["rV"] = rV
    return nodes


def _alpha0():
    n = fractal_nodes(T_FOLD)
    six = (n["dV"] == 1) & ~n["chain"]
    return float(np.angle(n["c"][six][0] / np.abs(n["c"][six][0])))


def fractal_dots(t, R):
    if t < T_FRACTALS - 0.4 or t > T_TFAN[0] + 1.6:
        return np.zeros((0, 4))
    n = fractal_nodes(t)
    Zs = n["Zs"]
    c, r = n["c"] * Zs, n["r"] * Zs
    f1 = ramp(t, *FOLD1)
    f2 = ramp(t, *FOLD2)
    dV, chain = n["dV"], n["chain"]
    isV = dV == 0
    six = (dV == 1) & ~chain
    centre1 = (dV == 1) & chain
    keep_full = isV | six | centre1
    rpx = r * PXU
    b = 0.8 * (np.minimum(rpx, 600.0) / 600.0) ** 0.45 * np.clip((rpx - 7.0) / 30.0, 0, 1) ** 0.8
    b = np.where(n["L"] == 0, ramp(t, T_FRACTALS + 3.2, T_FRACTALS + 4.2), b)
    b = np.where(n["L"] == -1, b * smoother((t - 79.0) / 1.6), b)      # outer ring fades in as it grows
    b = np.where(keep_full & (dV >= 0), b + (0.62 - b) * ramp(t, *FOLD1), b)
    if f1 > 0:
        deep = dV >= 2
        outer = dV < 0
        c = np.where(deep, c + (n["tc"] * Zs - c) * f1, c)
        r = np.where(deep, r + (n["tr"] * Zs - r) * f1, r)
        grow = 1.0 + 1.6 * f1 ** 1.5
        c = np.where(outer, c * grow, c)
        r = np.where(outer, r * grow, r)
        b = np.where(deep, b * (1 - f1) ** 2, b)
        b = np.where(outer, b * (1 - ramp(f1, 0.0, 0.6)), b)
    b = b * (1 - ramp(t, T_TFAN[0] - 0.2, T_TFAN[0] + 0.8))
    ok = b > 1e-7                    # no visible cut-off: whole levels share one brightness
    c, r, b, six = c[ok], r[ok], b[ok], six[ok]
    th0 = n["th"][ok]
    if len(r) == 0:
        return np.zeros((0, 4))
    rpx = r * PXU
    # sample: full circles, or only the visible arc of very large ones
    big = rpx > 1500
    nfull = np.clip((TAU * rpx / SPACING).astype(int), 12, 12000)
    half = np.where(big, np.minimum(np.pi, 1.4 * 1400 / np.maximum(rpx, 1)), np.pi)
    ns = np.where(big, np.clip((2 * half * rpx / SPACING).astype(int), 12, 12000), nfull)
    ctr = np.where(big, np.angle(-c + 1e-12), 0.0)
    ci = np.repeat(np.arange(len(r)), ns)
    starts = np.repeat(np.cumsum(ns) - ns, ns)
    k = np.arange(ns.sum()) - starts
    frac = (k + 0.5) / np.repeat(ns, ns)
    ang = np.where(big[ci], ctr[ci] - half[ci] + 2 * half[ci] * frac, th0[ci] + TAU * frac)
    cc, rr = c[ci], r[ci]
    ex, ey = np.cos(ang), np.sin(ang)
    X = cc.real + rr * ex
    Y = cc.imag + rr * ey
    Z = np.zeros_like(X)
    s6 = six[ci]
    if f2 > 0 and s6.any():
        # rotate the six about their radial axis: tangential component turns into +Z
        er = cc[s6] / np.abs(cc[s6])
        rel = (X[s6] - cc[s6].real) + 1j * (Y[s6] - cc[s6].imag)
        rad = (rel * np.conj(er)).real
        tan = (rel * np.conj(er)).imag
        gam = f2 * np.pi / 2
        p = cc[s6] + er * (rad + 1j * tan * np.cos(gam))
        X[s6], Y[s6], Z[s6] = p.real, p.imag, tan * np.sin(gam)
    P = np.stack([X, Y, Z], 1) @ R.T
    sx, sy, depth = project(P)
    nxt = np.arange(len(ci)) + 1
    last = starts + np.repeat(ns, ns) - 1 == np.arange(len(ci))
    nxt[last] = starts[last]
    sp = np.minimum(np.hypot(sx[nxt] - sx, sy[nxt] - sy), 3.0)
    near = D_CAM / depth
    inten = K_LINE * sp * b[ci] * np.clip(near, 0.3, 1.8) ** 1.5
    rad_ = 0.7 + 0.45 * np.clip(near, 0.5, 2.0)
    return np.stack([sx, sy, inten, rad_], 1)


# ----------------------------------------------------------------------------- strands
J_ALL = np.arange(M)
W_SPH = np.where(J_ALL % 4 == 0, 0.42, 0.045)       # sphere: 24 bright great circles
W_HOPF = np.where(J_ALL % 3 == 0, 0.30, 0.06)       # Hopf: a third of the fibres bright
W_TESS = np.full(M, 0.085)                           # tesseract: 12 strands share each edge
W_WEB = np.full(M, 0.24)
W_SPH[0] = W_HOPF[0] = 1.0
W_TESS[0] = 0.35
W_WEB[0] = 0.6


def strand_weights(t):
    if t >= T_FOLD:
        return torus_weights(t)
    fan = stagger(t, T_SPACE, T_SPACE + 3.2, 1 - ORDER, spread=0.35)
    hop = stagger(t, T_TIME, T_TIME + 4.0, HB_TH / HB_TH.max(), spread=0.55)
    tes = stagger(t, T_FOUR, T_FOUR + 3.4, ORDER, spread=0.5)
    web = stagger(t, T_UNIV, T_UNIV + 6.0, WEB_ORDER, spread=0.6)
    w = W_SPH * fan
    w = w + (W_HOPF - w) * hop
    w = w + (W_TESS - w) * tes
    w = w + (W_WEB - w) * web
    if t < T_FOUR:
        w[0] = 1.0
    if t >= T_DEATH - 0.4:
        w[1:] = 0.0
        w[0] = 1.0 - ramp(t, T_FRACTALS + 3.2, T_FRACTALS + 4.2)    # hand over to the fractal
    return w


def geom(J, U, t):
    """Local 3D positions of strand samples at time t."""
    if t < T_TIME:
        return ring_sphere(J, U, t)
    if t < T_UNIV:
        Q = quad4(J, U, t)
        if t < T_TIME + 4.0:
            w = stagger(t, T_TIME, T_TIME + 4.0, HB_TH / HB_TH.max(), spread=0.55)[J][:, None]
            return ring_sphere(J, U, t) * (1 - w) + Q * w
        return Q
    if t < T_DEATH - 0.4:
        return web_phase(J, U, t)
    if t < T_FOLD:
        a = TAU * U
        rr = r_root(t)
        return np.stack([rr * np.cos(a), rr * np.sin(a), 0 * a], 1)
    return torus_geom(J, U, t)


def traveller(t):
    """Comet amplitude on strand 0 (same value at both ends of the loop)."""
    a = 1.8
    a -= 0.6 * ramp(t, T_SPACE, T_SPACE + 3.0)
    a += 1.4 * (ramp(t, T_JOURNEY - 1.0, T_JOURNEY + 0.5) - ramp(t, T_JOURNEY + 2.5, T_JOURNEY + 5.0))
    a -= 1.2 * ramp(t, T_UNIV, T_UNIV + 6.0)
    a += 1.0 * ramp(t, 125.0, 130.0)
    a += 2.2 * (ramp(t, T_LOCALLY - 1.0, T_LOCALLY + 0.6) - ramp(t, T_LOCALLY + 2.5, T_LOCALLY + 5.0))
    a += 0.8 * ramp(t, T_RETURN, T_RETURN + 3.0)
    a += 1.2 * (ramp(t, T_FIRST - 0.8, T_FIRST + 0.5) - ramp(t, T_EVERY, T_EVERY + 2.5))
    a -= 1.8 * (ramp(t, T_EVERY, T_EVERY + 2.5) - ramp(t, 161.0, 169.0))
    return a


def comet(U, t, amp):
    """(brightness factor, shape 0..1) of the traveller along strand 0."""
    uh = (t / P_TRAV) % 1.0
    d = (uh - U) % 1.0                         # distance behind the head
    shape = np.exp(-d / 0.09) + np.exp(-(1.0 - d) / 0.006)
    return 1.0 + 3.0 * amp * shape, shape


def ring_level(t):
    """Strand 0 sits lower when it is the lone ring, so the traveller stands out (same at both ends)."""
    return 1.0 - 0.5 * (1 - ramp(t, T_SPACE, T_SPACE + 3.0)) - 0.5 * ramp(t, T_RETURN, T_RETURN + 3.0)


# ----------------------------------------------------------------------------- sampling
def project(P):
    depth = np.maximum(D_CAM - P[:, 2], 0.25)
    return CX + F * P[:, 0] / depth, CY - F * P[:, 1] / depth, depth


def sample_strands(t, R):
    wts = strand_weights(t)
    js = np.nonzero(wts > 1e-3)[0]
    if len(js) == 0:
        return np.zeros((0, 4))
    nc = 64
    Jc = np.repeat(js, nc)
    Uc = np.tile(np.arange(nc) / nc, len(js))
    sx, sy, _ = project(geom(Jc, Uc, t) @ R.T)
    sx, sy = sx.reshape(-1, nc), sy.reshape(-1, nc)
    seg = np.hypot(np.roll(sx, -1, 1) - sx, np.roll(sy, -1, 1) - sy).sum(1)
    n = np.clip((seg * 1.1 / SPACING).astype(int), 16, 9000)
    J = np.repeat(js, n)
    starts = np.repeat(np.cumsum(n) - n, n)
    nn = np.repeat(n, n)
    k = np.arange(n.sum()) - starts
    U = (k + 0.5) / nn
    P = geom(J, U, t) @ R.T
    sx, sy, depth = project(P)
    nxt = np.arange(len(J)) + 1
    last = starts + nn - 1 == np.arange(len(J))
    nxt[last] = starts[last]
    sp = np.minimum(np.hypot(sx[nxt] - sx, sy[nxt] - sy), 3.0)
    near = D_CAM / depth
    fog = np.clip(near, 0.3, 1.8) ** 1.5 * np.clip((depth - 0.6) / 0.8, 0, 1)
    bright = wts[J] * fog
    if t >= T_FOLD:
        bright *= torus_bright(J, U, t)
    on0 = J == 0
    cf, shape = comet(U[on0], t, traveller(t))
    bright[on0] *= cf * ring_level(t)
    inten = K_LINE * sp * bright
    rad = 0.7 + 0.45 * np.clip(near, 0.5, 2.0)
    rad[on0] *= 1.0 + 0.35 * shape * min(traveller(t), 1.8) / 1.8
    return np.stack([sx, sy, inten, rad], 1)


ALPHA0 = _alpha0()


# ----------------------------------------------------------------------------- frame
def dots(t):
    t = float(t) % DUR
    R = pose(t)
    out = [sample_strands(t, R), dust_dots(t, R), core_dots(t), fractal_dots(t, R)]
    data = np.concatenate(out)
    keep = (data[:, 0] > -40) & (data[:, 0] < W + 40) & (data[:, 1] > -40) & (data[:, 1] < H + 40) \
        & (data[:, 2] > 1e-5)
    return data[keep], 1.0
