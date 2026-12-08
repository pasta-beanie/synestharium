"""sim.py: reel 63, Were You Ever a Separate Organism? See brief.md.

Vocabulary (same look everywhere):
  small ring   the bacterium / a mitochondrion: hairline membrane, radius RB
  outer skin   fainter second ring it gains on entering the host
  code loop    bright dots inside a ring (its genome); dots leave only by travelling
  large ring   the host cell, radius 1
  centre loop  the host nucleus: 96 slots, 24 lit at first, filled by arriving code dots
  tethers      hairlines from each small ring to the centre

World units: host radius 1 at the origin, y down. One continuous shot: screen =
anchor(t) + zoom(t) * (world - focus(t)). Pure function of t, fixed seeds.
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REEL = HERE.parent
sys.path.insert(0, str(REEL.parent / "prod-pipeline"))
import motion as M  # noqa: E402

TIMING = json.loads((REEL / "_build" / "timing.json").read_text())
WORDS = json.loads((REEL / "_build" / "words.json").read_text())["words"]
W, H = TIMING["width"], TIMING["height"]
DUR = TIMING["visual_s"]
XF = TIMING["loop_xfade_s"]


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_INDEP = word_time("independently")
T_MITO = word_time("mitochondria")
T_STRUCT = word_time("structures")
T_SUPPLY = word_time("supply")
T_CELLS = word_time("cells")
T_ENERGY = word_time("energy")
T_PARTNER = word_time("partnerships")
T_COMPLEX = word_time("complex")
T_OVER = word_time("over")
T_GENES = word_time("genes")
T_GENOME = word_time("genome")
T_THEIR = word_time("their")
T_INSEP = word_time("inseparable")
T_INHER = word_time("inherited")
T_IF = word_time("if", after=39.0)
T_ONE = word_time("one", after=40.0)
T_WHERE = word_time("where", after=40.0)
T_BOUND = word_time("boundary")
T_HOLD = DUR - XF - 1.5          # payoff framing reached and held from here

# ---------------------------------------------------------------- geometry
RB = 0.15                         # small ring radius
SKIN = 0.042                      # gap to the host-derived outer skin
NUC_R = 0.27                      # centre loop radius
NUC_ENV = 0.37                    # nucleus envelope
SLOT_R = 0.66                     # radius of the 8-fold ring
NM = 8
N_CODE = 12                       # code dots per small ring
KEEP = (0, 4, 8)                  # code dots that never leave
N_SLOTS = 96

OPEN_ZOOM = 260.0 / RB            # frame one: small ring 260 px radius
MAIN_ZOOM = 330.0
WIDE_ZOOM = 150.0
OPEN_ANCHOR = complex(540, 975)
MAIN_ANCHOR = complex(540, 860)
B_START = complex(0.0, -1.55)     # where the bacterium lives, above the host
B_INSIDE = complex(0.0, -0.62)

rng = np.random.default_rng(63)


def rampf(t, a, d, ease=M.cubic_in_out):
    return float(M.ramp(t, a, d, ease))


def bump(t, c, w):
    return float(np.exp(-((t - c) / w) ** 2))


# ---------------------------------------------------------------- the bacterium
def bact_pos(t):
    """World position of the original small ring (mito 0's lineage root)."""
    d = M.drift(t, amp=0.010, period=7.0, seed=3, complex_out=True)
    # a small free swerve on "independently"
    sw = 0.05 * np.sin(np.pi * np.clip((t - T_INDEP + 0.4) / 1.6, 0, 1)) * complex(1, 0.3)
    p = B_START + d + sw
    # the crossing: falls into the host, through the large ring at ~T_MITO
    u = rampf(t, 7.4, T_MITO + 1.0 - 7.4, M.sine_in_out)
    p = p + (B_INSIDE - B_START) * u
    return p


def t_cross():
    # time when the bacterium centre crosses the large ring (|p| = 1)
    ts = np.linspace(7.0, 12.0, 2001)
    r = np.array([abs(bact_pos(x)) for x in ts])
    return float(ts[np.argmax(r < 1.0)])


T_CROSS = t_cross()

# ---------------------------------------------------------------- integrated angles
_TG = np.linspace(0.0, DUR + 1.0, 12001)


def _cum(rate):
    r = rate(_TG)
    c = np.concatenate([[0.0], np.cumsum(0.5 * (r[1:] + r[:-1]) * np.diff(_TG))])
    return lambda t: float(np.interp(t, _TG, c))


T_LOCK0, T_LOCK1 = T_THEIR + 0.5, T_INSEP + 0.25
# whole-figure rotation: starts once everything is locked, eases to rest before the hold
ROT = _cum(lambda t: 0.06 * M.ramp(t, T_LOCK1, 1.0) * (1 - M.ramp(t, T_WHERE - 0.5, 2.6)))
# the centre loop spins on its own, then comes to rest before the code arrives
NPHI = _cum(lambda t: 0.18 * (1 - M.ramp(t, T_COMPLEX - 0.8, 2.0)))
NPHI_REST = NPHI(DUR)

# ---------------------------------------------------------------- divisions 1 -> 2 -> 4 -> 8
SPLIT_T = (T_STRUCT, T_SUPPLY, T_CELLS)
SPLIT_D = (0.48, 0.30, 0.21)
SPLIT_A = (0.0, np.pi / 2, np.pi / 4)
SPLIT_DUR = 0.75
SLOT_A = -np.pi / 2 + 2 * np.pi * np.arange(NM) / NM


def tree_pos(i, t):
    base = bact_pos(t) + (0j - B_INSIDE) * rampf(t, T_STRUCT, 3.0, M.sine_in_out)
    p = base
    for k in range(3):
        side = 1 if (i >> k) & 1 else -1
        e = rampf(t, SPLIT_T[k], SPLIT_DUR, M.cubic_out)
        p = p + side * e * SPLIT_D[k] * np.exp(1j * SPLIT_A[k])
    return p


# slot assignment: order the daughters by angle once they've settled from the tree
_ang = np.array([np.angle(tree_pos(i, T_CELLS + 2.0)) for i in range(NM)])
_order = np.argsort((_ang - SLOT_A[0]) % (2 * np.pi))
SLOT_OF = np.empty(NM, int)
SLOT_OF[_order] = np.arange(NM)
JIT_A = rng.uniform(-0.12, 0.12, NM)
JIT_R = rng.uniform(-0.05, 0.05, NM)


def mito_pos(i, t):
    """Unrotated world position of small ring i."""
    s = SLOT_OF[i]
    tp = tree_pos(i, t)
    loose = (SLOT_R + JIT_R[i]) * np.exp(1j * (SLOT_A[s] + JIT_A[i]))
    loose = loose + M.drift(t, amp=0.022, period=8.0, seed=10 + i, complex_out=True)
    p = tp + (loose - tp) * rampf(t, T_CELLS + 0.2, 2.4, M.cubic_in_out)
    slot = SLOT_R * np.exp(1j * SLOT_A[s])
    p = p + (slot - p) * rampf(t, T_PARTNER + 0.2, T_COMPLEX - T_PARTNER - 0.2, M.quint_in_out)
    return p


def born(i, t):
    if i == 0:
        return True
    return t >= SPLIT_T[int(np.floor(np.log2(i)))]


# ---------------------------------------------------------------- code loops and the transfer
MOVE_J = [j for j in range(N_CODE) if j not in KEEP]           # 9 per ring
T_MV0, T_MV1, MV_DUR = T_OVER + 0.6, T_GENOME - 0.55, 0.85
MOVERS = []                                                     # (ring, code idx, t_start, slot)
_m = 0
for jj, j in enumerate(MOVE_J):
    for i in range(NM):
        MOVERS.append([i, j, 0.0, -1])
order = sorted(range(len(MOVERS)), key=lambda m: (m % NM * 5) % NM + 8 * (m // NM))
for rank, m in enumerate(order):
    MOVERS[m][2] = T_MV0 + rank * (T_MV1 - T_MV0) / (len(MOVERS) - 1)
# each ring's code lands on the arc of the centre loop facing it
_slot_th = NPHI_REST + 2 * np.pi * np.arange(N_SLOTS) / N_SLOTS
_free = [q for q in range(N_SLOTS) if q % 4 != 0]
for i in range(NM):
    a = SLOT_A[SLOT_OF[i]]
    near = sorted(_free, key=lambda q: abs(np.angle(np.exp(1j * (_slot_th[q] - a)))))[:len(MOVE_J)]
    _free = [q for q in _free if q not in near]
    near = sorted(near, key=lambda q: np.angle(np.exp(1j * (_slot_th[q] - a))))
    mine = [mv for mv in MOVERS if mv[0] == i]
    mine.sort(key=lambda mv: mv[2])
    centre_out = sorted(range(len(near)), key=lambda k: abs(k - (len(near) - 1) / 2))
    for mv, k in zip(mine, centre_out):
        mv[3] = near[k]
SLOT_ARRIVE = {mv[3]: mv[2] + MV_DUR for mv in MOVERS}


def own_phase(i, t):
    w = 0.55 + 0.35 * ((i * 0.618) % 1.0)
    return (1 if i % 2 == 0 else -1) * w * t + i * 0.7


def code_phase(i, t):
    own = own_phase(i, t)
    L = rampf(t, T_LOCK0, T_LOCK1 - T_LOCK0, M.cubic_in_out)
    if L <= 0:
        return own
    # lock: every triangle of kept code points the same way relative to its slot
    target0 = SLOT_A[SLOT_OF[i]]
    o1 = own_phase(i, T_LOCK1)
    step = 2 * np.pi / 3
    target = target0 + step * np.round((o1 - target0) / step)
    common = target + (own_phase(i, t) - o1) * 0  # locked: no spin relative to the figure
    return (1 - L) * own + L * common


def code_world(i, j, t, c):
    return c + 0.6 * RB * np.exp(1j * (code_phase(i, t) + 2 * np.pi * j / N_CODE))


# ---------------------------------------------------------------- camera
TARGET = int(np.where(SLOT_OF == 0)[0][0])     # the ring at the top slot is the close-up at the end
OFF0 = bact_pos(0.0) - B_START


def rot(p, t):
    return np.asarray(p) * np.exp(1j * ROT(t))


Z_TRACK = M.Track([(0.0, np.log(OPEN_ZOOM)), (7.3, np.log(OPEN_ZOOM * 0.97)),
                   (11.4, np.log(MAIN_ZOOM)), (T_INHER - 0.5, np.log(MAIN_ZOOM)),
                   (T_INHER + 1.7, np.log(WIDE_ZOOM)), (T_IF - 0.2, np.log(WIDE_ZOOM * 1.06)),
                   (T_ONE + 0.4, np.log(MAIN_ZOOM * 1.05)),
                   (T_HOLD - 0.3, np.log(OPEN_ZOOM)), (DUR, np.log(OPEN_ZOOM))], mode="ease")


def camera(t):
    z = float(np.exp(Z_TRACK(t)))
    w = rampf(t, 7.3, 4.1, M.cubic_in_out)
    focus = B_START * (1 - w)
    anchor = OPEN_ANCHOR * (1 - w) + MAIN_ANCHOR * w
    e = rampf(t, T_ONE - 0.2, T_HOLD - 0.3 - (T_ONE - 0.2), M.cubic_in_out)
    if e > 0:
        tgt = rot(mito_pos(TARGET, t), t) - OFF0
        focus = focus * (1 - e) + tgt * e
        anchor = anchor * (1 - e) + OPEN_ANCHOR * e
    return focus, z, anchor


def to_screen(p, cam):
    focus, z, anchor = cam
    return anchor + z * (np.asarray(p) - focus)


def px_scale(z):
    return float(np.clip((z / MAIN_ZOOM) ** 0.5, 0.62, 2.6))


# ---------------------------------------------------------------- drawing helpers
class Out:
    """World-space primitives; rendered once per lattice copy."""

    def __init__(self):
        self.d = []      # (world pts, intensity, base radius px)
        self.l = []      # (world pts, intensity, base half-width px, closed)

    def dot(self, p, i, r):
        p = np.atleast_1d(np.asarray(p, complex))
        self.d.append((p, np.broadcast_to(np.asarray(i, float), p.shape), r))

    def poly(self, p, i, hw, closed=True):
        self.l.append((np.asarray(p, complex), i, hw, closed))

    def render(self, t, cam, copies):
        k = px_scale(cam[1])
        D, L = [], []
        for off, g in copies:
            for p, i, r in self.d:
                s = to_screen(rot(p, t) + off, cam)
                D.append(np.stack([s.real, s.imag, i * g, np.full(len(s), r * k)], 1))
            for p, i, hw, closed in self.l:
                s = to_screen(rot(p, t) + off, cam)
                if closed:
                    s = np.append(s, s[0])
                ii = np.broadcast_to(np.asarray(i, float) * g, (len(s),))
                L.append(np.stack([s[:-1].real, s[:-1].imag, s[1:].real, s[1:].imag,
                                   0.5 * (ii[:-1] + ii[1:]), np.full(len(s) - 1, -hw * k)], 1))
        d = np.concatenate(D) if D else np.zeros((0, 4))
        l = np.concatenate(L) if L else np.zeros((0, 6))
        return d, l


def ring_pts(c, r, n, t, seed, wob=1.0):
    th = np.linspace(0, 2 * np.pi, n, endpoint=False)
    rr = r * (1 + wob * (0.022 * np.sin(3 * th + 1.1 * t + seed)
                         + 0.012 * np.sin(5 * th - 0.8 * t + 2 * seed)))
    return c + rr * np.exp(1j * th)


SPECK = rng.uniform(0, 1, (170, 3))
HEX = [0j] + [2.7 * (a + b * np.exp(1j * np.pi / 3)) for a in range(-3, 4) for b in range(-3, 4)
              if (a, b) != (0, 0) and abs(a + b) <= 3]


# ---------------------------------------------------------------- frame
def build(t, cam):
    o = Out()
    z = cam[1]
    unison = 0.45 * bump(t, T_INSEP + 0.25, 0.35)
    dim = 1.0 - 0.6 * rampf(t, T_WHERE, 2.5)
    flare = 0.55 * bump(t, T_ENERGY + 0.15, 0.35) + 0.3 * bump(t, T_ENERGY + 1.75, 0.3)

    if z < OPEN_ZOOM * 0.9 or t > 20:
        o.poly(ring_pts(0j, 1.0, 360, t, 0.3, wob=0.35), (0.5 + flare + unison) * dim, 1.2)
        o.poly(ring_pts(0j, NUC_ENV, 160, t, 1.7, wob=0.5), (0.28 + 0.5 * unison) * dim, 1.0)
        nphi = NPHI(t)
        th = nphi + 2 * np.pi * np.arange(N_SLOTS) / N_SLOTS
        q = np.arange(N_SLOTS)
        lit = q % 4 == 0
        o.dot(NUC_R * np.exp(1j * th[lit]), 0.8 * dim, 2.1)
        arr = np.array([SLOT_ARRIVE.get(int(x), 1e9) for x in q[~lit]])
        a = np.clip((t - arr) / 0.12, 0, 1)
        on = a > 0
        if on.any():
            inten = dim * 0.8 * a[on] + 0.9 * np.exp(-np.maximum(t - arr[on], 0) / 0.35) * a[on]
            o.dot(NUC_R * np.exp(1j * th[~lit][on]), inten, 2.1)
        # the snap: a fine ring through every small ring's centre
        sn = bump(t, T_COMPLEX + 0.35, 0.45)
        if sn > 0.01:
            o.poly(ring_pts(0j, SLOT_R, 240, t, 0, wob=0), 0.55 * sn, 0.8)

    teth = rampf(t, T_PARTNER, 1.4, M.cubic_out)
    for i in range(NM):
        if not born(i, t):
            continue
        c = mito_pos(i, t)
        g_i = 1.0 if i == TARGET else dim
        o.poly(ring_pts(c, RB, 120, t, i * 1.3), g_i * 0.62 + unison + 0.6 * bump(t, T_BOUND + 0.1, 0.3) * (i == TARGET), 1.3)
        sk = rampf(t, T_CROSS - 0.1, 0.8, M.cubic_out)
        if sk > 0:
            n = max(2, int(140 * sk))
            th = -np.pi / 2 + np.linspace(-np.pi * sk, np.pi * sk, n)
            skin_i = g_i * 0.36 + 0.5 * unison + 0.6 * bump(t, T_BOUND + 0.45, 0.3) * (i == TARGET)
            o.poly(c + (RB + SKIN) * np.exp(1j * th), skin_i, 1.0, closed=sk > 0.995)
        js = [j for j in range(N_CODE)]
        for mv in MOVERS:
            if mv[0] == i and t >= mv[2]:
                js.remove(mv[1])
        o.dot(np.array([code_world(i, j, t, c) for j in js]), 0.95 * g_i, 3.0)
        # energy pulses out to the large ring
        for t0, g in ((T_ENERGY - 0.55, 1.0), (T_ENERGY + 1.15, 0.6)):
            u = (t - t0 - 0.02 * i) / 0.6
            if 0 <= u <= 1:
                d = c / abs(c) if abs(c) > 1e-3 else 1j
                p0 = c + d * (RB + SKIN)
                p = p0 + (d * 1.0 - p0) * M.cubic_in(u)
                o.dot(p, 1.1 * g * (1 - 0.3 * u), 2.4)
        # tethers
        if teth > 0:
            d = c / abs(c)
            a0 = abs(c) - (RB + SKIN)
            a1 = a0 + (NUC_ENV - a0) * float(np.clip(teth * 1.15 - 0.02 * i, 0, 1))
            ti = 0.24 * (1 - 0.5 * rampf(t, T_INSEP + 0.6, 1.5)) * (1 - rampf(t, T_WHERE, 2.0))
            o.poly(np.array([d * a0, d * a1]), ti, 0.9, closed=False)
        sp = float(np.clip((z - 700) / 600, 0, 1))
        if sp > 0 and (i == TARGET or t < 20):
            r = RB * 0.86 * np.sqrt(SPECK[:, 1])
            a = 2 * np.pi * SPECK[:, 0] + (0.5 + 0.5 * SPECK[:, 2]) * t * (1.2 - r / RB)
            o.dot(c + r * np.exp(1j * a), (0.22 + 0.2 * SPECK[:, 2]) * sp, 1.5)

    # code dots in flight
    for i, j, t0, q in MOVERS:
        u = (t - t0) / MV_DUR
        if 0 <= u <= 1:
            src = code_world(i, j, t0, mito_pos(i, t))
            dst = NUC_R * np.exp(1j * (NPHI(t) + 2 * np.pi * q / N_SLOTS))
            p = src + (dst - src) * M.cubic_in_out(u)
            o.dot(p, 1.25, 3.0)
    return o


def frame(t):
    cam = camera(t)
    o = build(t, cam)
    lat = rampf(t, T_INHER - 0.4, 1.4) * (1 - rampf(t, T_IF + 0.3, 1.6))
    copies = [(0j, 1.0)]
    if lat > 0:
        for off in HEX[1:]:
            g = 0.75 * lat * float(np.exp(-abs(off) / 4.5)) * float(np.clip(1.4 * lat - 0.25 * abs(off) / 2.7 + 0.25, 0, 1))
            if g > 0.01:
                copies.append((off, g))
    return o.render(t, cam, copies)


_cache = {}


def _get(t):
    if t not in _cache:
        _cache.clear()
        _cache[t] = frame(t)
    return _cache[t]


def dots(t):
    return _get(t)[0], 1.0


def lines(t):
    return _get(t)[1]


BEATS = [(T_CROSS + 0.3, 0.8), (T_STRUCT, 0.45), (T_ENERGY + 0.15, 0.7),
         (T_COMPLEX + 0.3, 0.9), (T_GENES, 0.4), (T_GENOME + 0.3, 0.8),
         (T_INSEP + 0.25, 0.9), (T_INHER + 0.3, 0.7), (T_BOUND + 0.1, 0.8)]
CONTACT_T = [0.0, 6.0, 9.3, 11.4, 13.0, 14.1, 17.0, 20.0, 22.9, 26.5, 29.0, 31.5, 34.3,
             37.6, 40.0, 42.5, 44.5, 46.5, 48.9]
LOOK_PARAMS = {"trail_s": 0.0}
