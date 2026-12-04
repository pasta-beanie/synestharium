"""sim.py: reel 47, Certainty Is the Enemy of Curiosity. See brief.md.

Vocabulary (same look everywhere):
  root         bright dot low centre: the one inquiring
  tree         silver branching search, bright tips, pulses running root -> tips
  wedge        two straight lines from the root: the fixed assumption; nothing grows outside it
  observation  small pulsing dot with a thin ring: the conflicting answer

World: root at origin, y up, tree radius R. Screen = (CX + S*x, RY - S*y), S eased.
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
CX, RY = 540.0, 1230.0
R = 690.0
S_OPEN, S_MAIN = 0.62, 0.80


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_LISTEN = word_time("listening")
T_UNSETTLE = word_time("unsettle")
T_HARDEN = word_time("hardening")
T_CLOSES = word_time("closes")
T_CONVICT = word_time("convictions")
T_NOEV = word_time("no")
T_COUNT = word_time("count")
T_RECON = word_time("reconsider")
T_QUEST = word_time("question")
T_LEAVE = word_time("leave")
T_LOOSEN = word_time("loosen")


def ss(a, b, t):
    x = np.clip((t - a) / (b - a), 0.0, 1.0)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- tree
D = 5            # depths 0..D
DECAY = 0.78


def build_tree(seed, n_prim, spread, base_heading, radius, straight_spine):
    rng = np.random.default_rng(seed)
    L0 = radius / sum(DECAY ** d for d in range(D + 1))
    par, depth, head, length, phase = [], [], [], [], []

    def add(p, d, h, spine):
        i = len(par)
        par.append(p); depth.append(d); head.append(h)
        length.append(L0 * DECAY ** d * rng.uniform(0.85, 1.12))
        phase.append(rng.uniform(0, 2 * np.pi))
        if d < D:
            for k, sgn in enumerate((-1, 1)):
                dev = sgn * np.radians(rng.uniform(14, 27))
                child_spine = spine and k == 1
                add(i, d + 1, h if child_spine else h + dev, child_spine)

    angs = np.linspace(-spread, spread, n_prim)
    for j, a in enumerate(angs):
        jit = 0.0 if (straight_spine and abs(a) < 1e-9) else np.radians(rng.uniform(-6, 6))
        add(-1, 0, base_heading + np.radians(a) + jit, straight_spine and abs(a) < 1e-9)
    tr = dict(par=np.array(par), depth=np.array(depth), head=np.array(head),
              length=np.array(length), phase=np.array(phase))
    # base geometry (no sway): end points and polar angle of each end from the root
    n = len(par)
    end = np.zeros((n, 2)); start = np.zeros((n, 2))
    for i in range(n):
        p = par[i]
        start[i] = end[p] if p >= 0 else 0.0
        end[i] = start[i] + length[i] * np.array([np.sin(head[i]), np.cos(head[i])])
    tr["end0"] = end
    tr["polar"] = np.degrees(np.arctan2(end[:, 0], end[:, 1]))
    kids = [[] for _ in range(n)]
    for i, p in enumerate(par):
        if p >= 0:
            kids[p].append(i)
    tr["kids"] = kids
    tr["leaves"] = np.array([i for i in range(n) if not kids[i]])
    return tr


TREE = build_tree(47, 7, 56.0, 0.0, R, True)
SWAY_W = 2 * np.pi * 8 / DUR     # 8 whole cycles: loops cleanly


def geometry(tr, t, origin=(0.0, 0.0), amp_deg=1.6):
    """Swayed start/end points (world)."""
    par, head, L, d, ph = tr["par"], tr["head"], tr["length"], tr["depth"], tr["phase"]
    h = head + np.radians(amp_deg) * (0.4 + d / D) * np.sin(SWAY_W * t + ph)
    n = len(par)
    start = np.zeros((n, 2)); end = np.zeros((n, 2))
    for i in range(n):  # parents always precede children
        p = par[i]
        start[i] = end[p] if p >= 0 else origin
        end[i] = start[i] + L[i] * np.array([np.sin(h[i]), np.cos(h[i])])
    return start, end


# ---------------------------------------------------------------- wedge
OPEN = 100.0
# (time, duration, change) keyframes for each wall's polar angle in degrees
RIGHT_KF = [(T_LISTEN, 1.4, 68 - OPEN), (T_UNSETTLE, 3.2, 34 - 68), (T_HARDEN, 0.7, 3.5 - 34),
            (T_CONVICT, 2.6, 24 - 3.5), (T_RECON, 2.4, 62 - 24), (T_LOOSEN, 2.6, OPEN - 62)]
LEFT_KF = [(T_LISTEN, 1.4, -(68 - OPEN)), (T_UNSETTLE, 3.2, -(34 - 68)), (T_HARDEN, 0.7, -(3.5 - 34)),
           (T_CONVICT, 2.6, -(24 - 3.5)), (T_LOOSEN, 2.6, -(OPEN - 24))]


def walls(t):
    r = OPEN + sum(dv * ss(a, a + d, t) for a, d, dv in RIGHT_KF)
    l = -OPEN + sum(dv * ss(a, a + d, t) for a, d, dv in LEFT_KF)
    return l, r


def wedge_vis(t):
    return ss(T_LISTEN, T_LISTEN + 1.3, t) - ss(T_LOOSEN, T_LOOSEN + 2.6, t)


def wedge_mask(tr, t):
    """1 inside the assumption's wedge, 0 outside (instantaneous)."""
    l, r = walls(t)
    p = tr["polar"]
    return np.clip((p - l) / 3.0, 0, 1) * np.clip((r - p) / 3.0, 0, 1)


def wedge_lines(t):
    v = wedge_vis(t)
    if v < 1e-3:
        return np.zeros((0, 6))
    l, r = walls(t)
    flare = np.exp(-max(t - T_COUNT, 0) / 0.45) * (t > T_COUNT - 0.05)
    out = []
    for a, extra in ((l, 0.0), (r, 1.1 * flare)):
        e = R * 1.06 * v * np.array([np.sin(np.radians(a)), np.cos(np.radians(a))])
        out.append([0.0, 0.0, e[0], e[1], 0.34 + extra, 1.3])
    return np.array(out)


def growth(tr, t):
    """Per-segment drawn fraction: tip-first retraction, root-first regrowth."""
    K, dt = 14, 0.13
    m = np.mean([wedge_mask(tr, t - k * dt) for k in range(K)], axis=0)
    par = tr["par"]
    mp = m.copy()
    for i in range(len(par)):
        if par[i] >= 0:
            mp[i] = min(mp[i], mp[par[i]])
    return np.clip(mp * (D + 1) - tr["depth"], 0.0, 1.0)


def wonder(t):
    """Brightness of tips and pulses: dark while inquiry is closed."""
    return 1.0 - 0.85 * ss(T_CLOSES, T_CLOSES + 1.2, t) * (1 - ss(T_CONVICT, T_CONVICT + 2.0, t))


def scale(t):
    return S_OPEN + (S_MAIN - S_OPEN) * (ss(3.3, 5.2, t) - ss(DUR - 3.0, DUR - 0.6, t))


# ---------------------------------------------------------------- pulses
_rng = np.random.default_rng(7)
PULSE_LEAVES = _rng.choice(TREE["leaves"], 56, replace=False)
PULSE_OFF = _rng.uniform(0, 1, 56)
PULSE_K = _rng.choice([5, 6, 7], 56)   # whole cycles over DUR


def path_of(tr, leaf):
    p, out = leaf, []
    while p >= 0:
        out.append(p); p = tr["par"][p]
    return out[::-1]


PATHS = [path_of(TREE, l) for l in PULSE_LEAVES]
OBS_PATH = path_of(TREE, 297)


# ---------------------------------------------------------------- observation
OBS_NODE = 297
P_OBS = TREE["end0"][OBS_NODE]
S_OBS = np.array([760.0, 1000.0])          # enters from the upper right
C_OBS = np.array([700.0, 560.0])           # bezier control
T_IN1, T_IN2, GLIDE = T_NOEV - 1.4, 39.0, 2.4
Q_WALL = 560.0 * np.array([np.sin(np.radians(24)), np.cos(np.radians(24))])
_r = np.random.default_rng(11)
SPARK_V = _r.normal(0, 1, (44, 2)) * _r.uniform(90, 300, (44, 1))
FAN = build_tree(65, 3, 38.0, np.radians(28), 300.0, False)


def glide(t0, t):
    u = ss(t0, t0 + GLIDE, t)
    return (1 - u) ** 2 * S_OBS + 2 * (1 - u) * u * C_OBS + u * u * P_OBS


def observation(t, en):
    """Position (world), brightness; and spark dots."""
    sparks = np.zeros((0, 4))
    if t < T_IN2 - 0.5:
        pos = glide(T_IN1, t)
        pos = pos + (Q_WALL - pos) * ss(T_IN1 + GLIDE + 0.15, T_COUNT, t) ** 2
        vis = ss(T_IN1, T_IN1 + 0.7, t) * (t < T_COUNT)
        if T_COUNT <= t < T_COUNT + 2.2:
            a = t - T_COUNT
            k = (1 - np.exp(-2.6 * a)) / 2.6
            sp = Q_WALL + SPARK_V * k
            sparks = np.column_stack([sp, np.full(len(sp), 1.4 * np.exp(-a / 0.6)), np.full(len(sp), 2.8)])
    else:
        pos = glide(T_IN2, t)
        k = ss(T_RECON, T_QUEST, t)
        pos = pos * (1 - k) + en[OBS_NODE] * k
        vis = ss(T_IN2, T_IN2 + 0.7, t) * (1 - ss(T_LOOSEN + 0.8, T_LOOSEN + 3.0, t))
    return pos, vis, sparks


def tree_draw(tr, t, frac, start, end, bright, out_lines, out_dots, w_t):
    d = tr["depth"]
    vis = frac > 1e-3
    tip = start + (end - start) * frac[:, None]
    inten = (0.72 - 0.08 * d) * bright
    hw = np.maximum(2.6 - 0.32 * d, 0.9)
    out_lines.append(np.column_stack([start[vis], tip[vis], inten[vis], hw[vis]]))
    # growth front: this segment drawn, no child drawn yet
    front = frac.copy()
    for i, ks in enumerate(tr["kids"]):
        if ks:
            front[i] *= 1.0 - max(frac[k] for k in ks)
    f = front > 1e-3
    out_dots.append(np.column_stack([tip[f], (0.55 + 0.25 * (d[f] < 3)) * front[f] * w_t * bright,
                                     np.full(f.sum(), 3.2)]))


def to_screen(p, s):
    return np.column_stack([CX + s * p[:, 0], RY - s * p[:, 1]])


_CACHE = {}


def frame(t):
    if t in _CACHE:
        return _CACHE[t]
    s = scale(t)
    lines_w, dots_w = [], []
    frac = growth(TREE, t)
    st, en = geometry(TREE, t)
    w_t = wonder(t)
    tree_draw(TREE, t, frac, st, en, 1.0, lines_w, dots_w, w_t)
    lines_w.append(wedge_lines(t))
    # pulses along root->leaf paths
    for j, path in enumerate(PATHS):
        u = (PULSE_K[j] * t / DUR + PULSE_OFF[j]) % 1.0
        seg = min(int(u * len(path)), len(path) - 1)
        loc = u * len(path) - seg
        i = path[seg]
        if loc > frac[i]:
            continue
        pos = st[i] + (en[i] - st[i]) * loc
        fade = np.sin(np.pi * u) ** 0.6
        dots_w.append(np.array([[pos[0], pos[1], 0.9 * fade * w_t, 2.4]]))
    dots_w.append(np.array([[0.0, 0.0, 1.3, 6.0]]))   # root
    pos, vis, sparks = observation(t, en)
    if vis > 1e-3:
        pul = 0.85 + 0.15 * np.sin(2 * np.pi * t / 1.3)
        dots_w.append(np.array([[pos[0], pos[1], 2.0 * vis * pul, 8.0]]))
        ang = np.linspace(0, 2 * np.pi, 33)
        rr = 26.0 / s
        ring = pos + rr * np.column_stack([np.cos(ang), np.sin(ang)])
        lines_w.append(np.column_stack([ring[:-1], ring[1:], np.full(32, 0.45 * vis), np.full(32, 1.1)]))
    # the branch that reached the observation lights up, root to dot
    hl = ss(T_QUEST - 0.8, T_QUEST + 0.3, t) * (1 - ss(T_LOOSEN, T_LOOSEN + 2.0, t))
    if hl > 1e-3:
        u = ss(T_QUEST - 0.8, T_QUEST + 0.6, t) * len(OBS_PATH)
        for k, i in enumerate(OBS_PATH):
            f = np.clip(u - k, 0, 1) * frac[i]
            if f > 0:
                e = st[i] + (en[i] - st[i]) * f
                lines_w.append(np.array([[st[i][0], st[i][1], e[0], e[1], 0.9 * hl, 2.4]]))
    if len(sparks):
        dots_w.append(sparks)
    # the new fan that grows out of the observation
    g2 = ss(T_LEAVE - 0.2, T_LEAVE + 2.4, t)
    f2 = 1 - ss(T_LOOSEN + 0.4, T_LOOSEN + 3.0, t)
    if g2 * f2 > 1e-3:
        fr2 = np.clip(g2 * (D + 1) - FAN["depth"], 0, 1)
        s2, e2 = geometry(FAN, t, origin=en[OBS_NODE])
        tree_draw(FAN, t, fr2, s2, e2, f2, lines_w, dots_w, w_t)
    dl = np.vstack(dots_w)
    scr = to_screen(dl[:, :2], s)
    out = np.column_stack([scr, dl[:, 2], dl[:, 3]])
    ll = np.vstack(lines_w)
    a = to_screen(ll[:, 0:2], s); b = to_screen(ll[:, 2:4], s)
    res = (out, np.column_stack([a, b, ll[:, 4], ll[:, 5]]))
    _CACHE.clear(); _CACHE[t] = res
    return res


def dots(t):
    return frame(t)[0], 1.0


def lines(t):
    return frame(t)[1]


CONTACT_T = [0.0, 3.0, 8.0, 14.5, 17.5, 23.0, 26.5, 31.0, 35.5, 36.6, 41.0, 44.0,
             47.0, 51.0, 54.5, 58.0]
BEATS = [
    (T_LISTEN, 0.6, 1),
    (T_UNSETTLE, 0.6, 2),
    (T_HARDEN + 0.35, 1.0, 0),
    (T_CLOSES + 0.4, 0.45, 0),
    (T_CONVICT + 0.6, 0.6, 3),
    (T_COUNT, 1.0, 4),
    (T_RECON + 0.5, 0.7, 2),
    (T_QUEST, 0.6, 3),
    (T_LEAVE + 0.4, 1.0, 5),
    (T_LOOSEN + 0.6, 0.5, 1),
]
