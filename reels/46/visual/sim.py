"""sim.py: reel 46, Intelligence Alone Will Not Save Humanity. See brief.md.

Vocabulary (same look everywhere):
  source  one bright dot: us, capability. Every search starts here.
  paths   thin silver filaments with bright tips: the search. The winning path brightens.
  target  a thin ring above the source: the goal. Flashes when a path arrives.
  wake    a faint ring expanding from the target, one per arrival: consequence.
  others  small dim dots far out: people elsewhere and later. Flash as a wake crosses them.

World units: source (0, +1), target (0, -1), y down. Camera = unit px + world centre.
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
CX, CY = 540.0, 850.0
SCALE = 0.8
PI = np.pi

SRC = np.array([0.0, 1.0])
TGT = np.array([0.0, -1.0])


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_ATOMS = word_time("atoms")            # 1.36 first arrival
T_BESIDE = word_time("beside")          # 4.34 dot beside the path
T_EXTRA = word_time("extraordinary")    # 9.44 straight line snaps in
T_DECIDE = word_time("decide")          # 11.90 three targets
T_CARE1 = word_time("care")             # 14.02
T_JONAS = word_time("jonas")            # 18.90 first wake
T_BEYOND = word_time("beyond")          # 22.96 pull-out
T_EFF = word_time("efficient")          # 28.18
T_MACH = word_time("machines")          # 32.50
T_FASTER = word_time("faster")          # 35.62
T_STOP = word_time("stop")              # 41.12 the line releases
T_SPEAK = word_time("speak")            # 47.58
T_SILENCE = word_time("silence")        # 52.14 threads
T_CARE2 = word_time("care", after=50.0)  # 53.92 regrowth


# ---------------------------------------------------------------- easing

def ss(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return ss((np.asarray(t, dtype=float) - a) / (b - a))


def win(t, a, b, c, d):
    return ramp(t, a, b) * (1.0 - ramp(t, c, d))


def flash(t, t0, dur=0.5):
    x = (t - t0) / dur
    return float(np.exp(-x) * (1 - np.exp(-x * 12))) if x > 0 else 0.0


# ---------------------------------------------------------------- camera

# (t, unit px, world y at screen CY). Opening framing: unit 300, world 0 at screen 960.
OPEN = (300.0, (CY - 960.0) / 300.0)
MAIN = (240.0, 0.0)
WIDE = (55.0, -1.0 - (760.0 - CY) / 55.0)   # target at screen y 760
CAM = [(0.0, *OPEN), (3.1, *OPEN), (4.9, *MAIN), (16.0, *MAIN), (22.7, 190.0, 0.0),
       (25.8, *WIDE), (44.0, *WIDE), (51.5, 62.0, WIDE[1]), (53.2, 62.0, WIDE[1]),
       (DUR - 1.6, *OPEN), (DUR, *OPEN)]


def cam_at(t):
    keys = CAM
    if t <= keys[0][0]:
        return keys[0][1], keys[0][2]
    for (t0, u0, c0), (t1, u1, c1) in zip(keys, keys[1:]):
        if t <= t1:
            f = float(ss((t - t0) / (t1 - t0)))
            return float(np.exp(np.log(u0) + (np.log(u1) - np.log(u0)) * f)), c0 + (c1 - c0) * f
    return keys[-1][1], keys[-1][2]


class Cam:
    def __init__(self, t):
        self.u, self.c = cam_at(t)

    def xy(self, p):
        p = np.asarray(p, dtype=float)
        return CX + self.u * p[..., 0], CY + self.u * (p[..., 1] - self.c)


# ---------------------------------------------------------------- trees

def grow_tree(seed, n0, fan, sigma, pull, p_branch, step=0.055, max_tips=70, max_steps=120):
    """Tip-growth search from SRC toward TGT. Returns (segs[N,4], step[N], parent[N], win_path idx, n_steps)."""
    for attempt in range(200):
        rng = np.random.default_rng(seed + 7919 * attempt)
        segs, kstep, parent = [], [], []
        tips = []
        for i in range(n0):
            a = -PI / 2 + (i - (n0 - 1) / 2) * (2 * fan / max(n0 - 1, 1)) + rng.normal(0, 0.05)
            tips.append((SRC.copy(), a, -1))
        hit = -1
        for k in range(max_steps):
            new = []
            for pos, ang, par in tips:
                d = TGT - pos
                want = np.arctan2(d[1], d[0])
                da = (want - ang + PI) % (2 * PI) - PI
                ang = ang + pull * da + rng.normal(0, sigma)
                q = pos + step * np.array([np.cos(ang), np.sin(ang)])
                if abs(q[0]) > 1.45 or q[1] < -1.12 or q[1] > 1.15:
                    continue
                segs.append([pos[0], pos[1], q[0], q[1]])
                kstep.append(k)
                parent.append(par)
                idx = len(segs) - 1
                if np.linalg.norm(q - TGT) < 0.09:
                    hit = idx
                    break
                if rng.random() < p_branch:
                    sp = rng.uniform(0.35, 0.7)
                    new.append((q, ang - sp, idx))
                    new.append((q, ang + sp, idx))
                else:
                    new.append((q, ang, idx))
            if hit >= 0:
                break
            if len(new) > max_tips:
                keep = rng.choice(len(new), max_tips, replace=False)
                new = [new[j] for j in sorted(keep)]
            tips = new
            if not tips:
                break
        if hit >= 0:
            path = []
            j = hit
            while j >= 0:
                path.append(j)
                j = parent[j]
            return (np.array(segs), np.array(kstep, dtype=float), np.array(parent),
                    np.array(path[::-1]), kstep[hit] + 1)
    raise RuntimeError("tree never arrived")


TREE1 = grow_tree(11, n0=7, fan=1.15, sigma=0.30, pull=0.09, p_branch=0.10)
TREE2 = grow_tree(23, n0=3, fan=0.55, sigma=0.16, pull=0.20, p_branch=0.05)

# try 1: the opening burst. Grows from T1_START, arrives at T_ATOMS; the same growth is
# replayed at the end (tau = t - DUR) so the loop closes.
T1_START = -3.3
T2_START, T2_ARRIVE = 5.0, 7.5


def draw_tree(L, D, cam, tree, prog, arrive_t, t, fade, bright=1.0):
    """prog: growth in steps (float). arrive_t: when it arrived (None if not yet)."""
    segs, k, _, path, n = tree
    frac = np.clip(prog - k, 0.0, 1.0)
    on = frac > 0
    if not on.any() or fade <= 0:
        return
    s = segs[on]
    f = frac[on][:, None]
    x0, y0 = cam.xy(s[:, 0:2])
    x1, y1 = cam.xy(s[:, 0:2] + f * (s[:, 2:4] - s[:, 0:2]))
    # dead branches fade after arrival
    after = 0.0 if arrive_t is None else float(ramp(t, arrive_t + 0.2, arrive_t + 1.8))
    age = np.clip(prog - k[on], 0, None)
    I = 0.32 + 0.9 * np.exp(-age / 3.0)  # fresh growth is brighter
    ispath = np.isin(np.nonzero(on)[0], path)
    I = np.where(ispath, I, I * (1.0 - 0.85 * after))
    I = I * fade * bright
    hw = np.full(len(I), 1.3 * cam.u / 240.0)
    L.append(trimmed(x0, y0, x1, y1, I, hw))
    # bright tips at the growth front
    front = on & (frac < 1.0)
    if front.any():
        tx, ty = cam.xy(segs[front, 0:2] + frac[front][:, None] * (segs[front, 2:4] - segs[front, 0:2]))
        for a, b in zip(tx, ty):
            D.append([a, b, 1.1 * fade * bright, 2.6])
    # winning path, thicker, after arrival
    if arrive_t is not None and after > 0:
        p = segs[path]
        x0, y0 = cam.xy(p[:, 0:2])
        x1, y1 = cam.xy(p[:, 2:4])
        L.append(trimmed(x0, y0, x1, y1, np.full(len(p), 0.9 * after * fade * bright),
                         np.full(len(p), 2.2 * cam.u / 240.0)))


def trimmed(x0, y0, x1, y1, I, hw, k=1.6):
    """Pull each capsule's start forward so chained capsules don't double up at joints."""
    dx, dy = x1 - x0, y1 - y0
    ln = np.hypot(dx, dy) + 1e-9
    cut = np.minimum(k * hw, 0.45 * ln) / ln
    return np.stack([x0 + cut * dx, y0 + cut * dy, x1, y1, I, hw], 1)


def tree_prog(tree, t, t_start, t_arrive):
    n = tree[4]
    return n * (t - t_start) / (t_arrive - t_start)


# ---------------------------------------------------------------- fixed elements

def ring_pts(c, r, n=96):
    th = np.linspace(0, 2 * PI, n + 1)
    return np.stack([c[0] + r * np.cos(th), c[1] + r * np.sin(th)], -1)


def poly(L, cam, pts, I, hw):
    x, y = cam.xy(pts)
    n = len(x) - 1
    L.append(trimmed(x[:-1], y[:-1], x[1:], y[1:], np.full(n, I), np.full(n, hw)))


def draw_source(D, cam, t, I=1.0):
    x, y = cam.xy(SRC)
    br = 1.0 + 0.08 * np.sin(2 * PI * t / 3.1)
    D.append([x, y, 2.2 * I * br, 7.0 * cam.u / 240.0])


def draw_target(L, D, cam, t, c, hit_times, I=1.0):
    fl = min(1.1, sum(flash(t, h, 0.6) for h in hit_times))
    r = 0.1 * (1 + 0.35 * fl)
    poly(L, cam, ring_pts(c, r, 48), (0.55 + 0.9 * fl) * I, 1.5 * cam.u / 240.0)


# beside dot: the first of the others (scene 1); field comes later
BESIDE = np.array([0.78, -0.05])

_ang = np.deg2rad(36.0)
SIDE_TGTS = [np.array([-2 * np.sin(_ang), 1 - 2 * np.cos(_ang)]),
             np.array([2 * np.sin(_ang), 1 - 2 * np.cos(_ang)])]


def draw_line(L, D, cam, a, b, prog, I, tip=True):
    """Straight path a->b drawn to fraction prog, bright tip at the front."""
    if prog <= 0 or I <= 0:
        return
    n = 1
    f = np.linspace(0, prog, n + 1)[:, None]
    pts = a + f * (b - a)
    x, y = cam.xy(pts)
    hw = 2.0 * cam.u / 240.0
    L.append(trimmed(x[:-1], y[:-1], x[1:], y[1:], np.full(n, I), np.full(n, hw)))
    if tip and prog < 1:
        D.append([x[-1], y[-1], 1.4 * I, 3.0])


def scene2(t, cam, L, D):
    # the straight line snaps in at "extraordinary"
    p = float(ramp(t, T_EXTRA - 0.55, T_EXTRA))
    gone = float(ramp(t, T_DECIDE - 0.75, T_DECIDE - 0.5))
    if t < T_DECIDE - 0.5:
        draw_line(L, D, cam, SRC, TGT, p, 0.95 * (1 - gone))
    # three identical lines reach three targets at once on "decide"
    side_a = float(win(t, T_DECIDE - 1.1, T_DECIDE - 0.4, 15.0, 16.4))
    if side_a > 0:
        for c in SIDE_TGTS:
            draw_target(L, D, cam, t, c, [T_DECIDE], side_a)
    q = float(ramp(t, T_DECIDE - 0.5, T_DECIDE))
    if T_DECIDE - 0.5 <= t:
        for c in SIDE_TGTS:
            draw_line(L, D, cam, SRC, c, q, 0.95 * side_a)
    return q



# ---------------------------------------------------------------- arrivals and wakes

def _arrivals():
    a = [13.1, 16.4, T_JONAS, T_BEYOND, 25.4, 27.2, T_EFF, 29.7, 30.9, 31.8, T_MACH]
    t, p = T_MACH, 0.8
    while True:
        p = max(0.17, p * (0.9 if t < T_FASTER - 0.4 else 0.8))
        t += p
        if t > T_STOP - 0.05:
            break
        a.append(t)
    return np.array(a)


ARRIVALS = _arrivals()
WAKE_FROM = T_JONAS - 0.01      # arrivals before Jonas leave no wake
WAKE_V = 1.15                   # world units / s


def pulses(t, cam, D):
    """A bright pulse runs along the line to each arrival."""
    for i, ta in enumerate(ARRIVALS):
        gap = ta - (ARRIVALS[i - 1] if i else 12.0)
        d = min(0.55, 0.8 * gap)
        if ta - d <= t <= ta:
            f = float(ss((t - (ta - d)) / d))
            x, y = cam.xy(SRC + f * (TGT - SRC))
            D.append([x, y, 1.6, 3.4])


def wakes(t):
    """List of (radius, intensity) of live wake rings."""
    out = []
    for ta in ARRIVALS:
        if ta < WAKE_FROM or t < ta:
            continue
        age = t - ta
        r = 0.1 + WAKE_V * age
        I = 0.55 * np.exp(-age / 4.5) * float(ss(age / 0.15))
        if I > 0.01 and r < 14:
            out.append((r, I))
    return out


def draw_wakes(L, cam, W_):
    for r, I in W_:
        poly(L, cam, ring_pts(TGT, r, 160), 0.5 * I, 1.1)


def _field():
    rng = np.random.default_rng(46)
    pts = [BESIDE]
    g = 0.95
    for gx in np.arange(-9.4, 9.41, g):
        for gy in np.arange(-10.6, 9.0, g):
            q = np.array([gx, gy]) + rng.uniform(-0.38, 0.38, 2) * g
            if np.linalg.norm(q - TGT) < 1.25 or np.linalg.norm(q - SRC) < 0.7:
                continue
            if abs(q[0]) < 0.35 and -1 < q[1] < 1:
                continue
            if np.linalg.norm(q - BESIDE) < 0.6:
                continue
            pts.append(q)
    return np.array(pts), rng.uniform(0, 2 * PI, len(pts))


FIELD, FPHASE = _field()
FDIST = np.linalg.norm(FIELD - TGT, axis=1)


def draw_field(t, cam, D, L, W_):
    vis = float(win(t, 22.4, 24.6, 54.0, 55.6))
    x, y = cam.xy(FIELD)
    f = np.zeros(len(FIELD))
    for r, I in W_:
        f += 2.2 * I * np.exp(-((FDIST - r) / 0.22) ** 2)
    f = np.minimum(f, 1.3)
    breath = 0.04 * np.sin(2 * PI * t / 4.0 + FPHASE)
    I = (0.3 + breath + f) * vis
    I[0] = max(I[0], float(win(t, T_BESIDE - 0.2, T_BESIDE + 1.0, 54.0, 55.6)) * (0.6 + f[0]))
    rad = np.full(len(I), 3.2) * (1 + 0.3 * f)
    keep = (I > 0.005) & (x > -20) & (x < W + 20) & (y > -20) & (y < H + 20)
    D.extend(np.stack([x, y, I, rad], 1)[keep].tolist())
    # threads: each dot sends a faint line back to the source
    if t > T_SILENCE - 0.3:
        dS = np.linalg.norm(FIELD - SRC, axis=1)
        st = T_SILENCE - 0.3 + 0.12 * dS
        pr = ss((t - st) / 1.6)
        on = (pr > 0) & keep
        if on.any():
            a = FIELD[on]
            b = a + pr[on][:, None] * (SRC - a)
            ax, ay = cam.xy(a)
            bx, by = cam.xy(b)
            fade = 1 - float(ramp(t, 53.7, 55.2))
            L.append(np.stack([ax, ay, bx, by, np.full(len(ax), 0.11 * fade),
                               np.full(len(ax), 0.9)], 1))


# ---------------------------------------------------------------- frame

def frame(t):
    cam = Cam(t)
    L, D = [], []
    # try 1 (opening burst); replayed at the end for the loop
    if t < T2_START + 1.5:
        prog = min(tree_prog(TREE1, t, T1_START, T_ATOMS), TREE1[4])
        fade = 1.0 - float(ramp(t, T2_START - 0.3, T2_START + 1.5))
        draw_tree(L, D, cam, TREE1, prog, T_ATOMS if t >= T_ATOMS else None, t, fade)
    # try 2
    if T2_START <= t < T_EXTRA + 0.6:
        prog = min(tree_prog(TREE2, t, T2_START, T2_ARRIVE), TREE2[4])
        fade = 1.0 - float(ramp(t, T_EXTRA - 0.4, T_EXTRA + 0.6))
        draw_tree(L, D, cam, TREE2, prog, T2_ARRIVE if t >= T2_ARRIVE else None, t, fade)
    # the replayed opening burst (the loop)
    tau = t - DUR
    if tau > T1_START:
        prog = min(tree_prog(TREE1, tau, T1_START, T_ATOMS), TREE1[4])
        draw_tree(L, D, cam, TREE1, prog, None, tau, 1.0)
    if T_EXTRA - 0.6 <= t < T_STOP + 1.5:
        q = scene2(t, cam, L, D)
        rel = 1 - float(ramp(t, T_STOP, T_STOP + 1.1))
        if t >= T_DECIDE - 0.5:
            draw_line(L, D, cam, SRC, TGT, q, 0.95 * rel)
    pulses(t, cam, D)
    W_ = wakes(t)
    draw_wakes(L, cam, W_)
    draw_field(t, cam, D, L, W_)
    draw_source(D, cam, t)
    draw_target(L, D, cam, t, TGT, [T_ATOMS, T2_ARRIVE, T_EXTRA, T_DECIDE, *ARRIVALS])
    L = [l for l in L if len(l)]
    Dn = np.array(D, dtype=float).reshape(-1, 4)
    return Dn, (np.concatenate(L, 0) if L else np.zeros((0, 6)))


_cache = {}


def _get(t):
    if t not in _cache:
        if len(_cache) > 8:
            _cache.clear()
        _cache[t] = frame(t)
    return _cache[t]


def dots(t):
    lift = 1.0 - float(ramp(t, 3.0, 4.8)) + float(ramp(t, DUR - 2.4, DUR - 0.2))
    return _get(t)[0].astype("f4"), 1.0 + 0.5 * lift


def lines(t):
    return _get(t)[1].astype("f4")


BEATS = [(T_ATOMS, 1.0), (T_EXTRA, 0.8), (T_DECIDE, 0.9), (T_JONAS, 0.9), (T_BEYOND, 1.0),
         (T_MACH, 0.6), (T_STOP, 1.0), (T_SILENCE, 0.8), (T_CARE2, 0.6)]
CONTACT_T = [0.0, 1.5, 4.6, 9.6, 12.4, 18.0, 19.5, 21.5, 23.5, 25.0, 28.0, 33.0, 37.0, 40.5, 42.5, 46.0, 52.8, 54.0, 55.0, 56.0, 57.1]
