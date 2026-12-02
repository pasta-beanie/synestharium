"""sim.py: the scene for reel 17 (the eight thoughts and their log).

Everything is a pure function of time t (narration clock, seconds) and fixed seeds.
Scene(t) returns node positions/brightness, the point, its trail, and the edge log.
"""
from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REEL = HERE.parent
TIMING = json.loads((REEL / "_build" / "timing.json").read_text())
WORDS = json.loads((REEL / "_build" / "words.json").read_text())["words"]

W, H = TIMING["width"], TIMING["height"]
DUR = TIMING["visual_s"]

# ring layout (full-res pixels). Caption band ~1316-1483, platform UI top 250 / bottom 400.
CX, CY, R = 540.0, 770.0, 335.0
N = 8
NAMES = ["gluttony", "lust", "greed", "sadness", "anger", "restless", "vanity", "pride"]
VANITY, PRIDE = 6, 7
BEND = 0.20


def _norm(w):
    return "".join(c for c in w.lower() if c.isalpha())


def word_time(word, after=0.0, end=False):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["e"] if end else x["s"]
    raise KeyError(word)


# key moments
T_RECORD = word_time("record")
T_NAMES = [word_time(n, after=13.0) for n in NAMES]
T_PATTERNS = word_time("patterns")
T_FOLLOWS = word_time("follows")
T_UPTO = word_time("is", after=32.0)              # "is not up to us"
T_LINGER = word_time("linger")
T_LEAVE = word_time("is", after=T_LINGER)         # "Whether they linger is."
T_SEVEN = word_time("seven")
T_DEADLY_END = word_time("deadly", end=True)
T_CHARTED = word_time("charted")
T_HABIT = word_time("habit")
T_END = WORDS[-1]["e"]


def smooth(x):
    x = min(max(x, 0.0), 1.0)
    return x * x * (3 - 2 * x)


def ease_io(x):
    x = min(max(x, 0.0), 1.0)
    return 0.5 - 0.5 * math.cos(math.pi * x)


def ramp(t, a, b):
    return smooth((t - a) / (b - a)) if b > a else float(t >= a)


# ---------------------------------------------------------------- node geometry

def rotation(t):
    return math.radians(-90.0 - 22.5) + math.radians(14.0) * (t / DUR)   # slow drift


def node_positions(t):
    rot = rotation(t)
    breath = 1.0 + 0.012 * math.sin(2 * math.pi * t / 11.0)
    p = np.zeros((N, 2))
    for i in range(N):
        a = rot + 2 * math.pi * i / N
        p[i] = (CX + R * breath * math.cos(a), CY + R * breath * math.sin(a))
    # vanity folds into pride on "seven deadly sins"
    m = ease_io((t - T_SEVEN + 0.15) / (T_DEADLY_END + 0.9 - T_SEVEN))
    p[VANITY] = p[VANITY] * (1 - m) + p[PRIDE] * m
    return p


def merge_amount(t):
    return ease_io((t - T_SEVEN + 0.15) / (T_DEADLY_END + 0.9 - T_SEVEN))


def ctrl_point(a, b, bend=BEND):
    d = b - a
    L = float(np.hypot(*d)) + 1e-9
    perp = np.array([-d[1], d[0]]) / L
    return (a + b) / 2 + perp * bend * L


def bez(a, c, b, u):
    return (1 - u) ** 2 * a + 2 * (1 - u) * u * c + u * u * b


# ---------------------------------------------------------------- the walk

def transition_matrix(seed=17):
    rng = np.random.default_rng(seed)
    P = np.full((N, N), 0.015)
    for i in range(N):
        P[i, (i + 1) % N] = 0.42          # Evagrius' own order: each tends to follow the last
        P[i, (i + 2) % N] = 0.10
        for j in rng.choice([k for k in range(N) if k not in (i, (i + 1) % N)], 2, replace=False):
            P[i, j] += rng.uniform(0.10, 0.24)
        P[i, i] = 0.0
    return P / P.sum(1, keepdims=True)


@dataclass
class Hop:
    t0: float
    t1: float
    a: int
    b: int
    bend: float = BEND


def build_walk(seed=5):
    rng = np.random.default_rng(seed)
    P = transition_matrix()
    hops: list[Hop] = []

    # 1) the naming: the point arrives at each node on its word
    for i in range(1, N):
        t1 = T_NAMES[i]
        t0 = max(T_NAMES[i - 1] + 0.12, t1 - 0.55)
        hops.append(Hop(t0, t1, i - 1, i))

    # 2) the Markov walk, with fixed boundaries it must land on
    def hop_dur(t):
        if t < 31.0:
            return 1.30, 0.40
        if t < 45.0:
            return 1.05, 0.28
        if t < T_CHARTED:
            return 0.66 + 0.25 * (1 - ramp(t, 45.0, 49.0)), 0.14
        return 1.25, 0.50

    bounds = [(T_UPTO, "arrive"), (T_LEAVE, "depart"), (T_END - 0.25, "arrive")]
    cur, t = PRIDE, T_PATTERNS - 0.35
    bi = 0
    while bi < len(bounds):
        tb, kind = bounds[bi]
        if kind == "depart":
            t = tb
            bi += 1
            continue
        d, w = hop_dur(t)
        row = P[cur].copy()
        if t > T_SEVEN - 2.5:                      # vanity is gone into pride
            row[VANITY] = 0.0
        row /= row.sum()
        nxt = int(rng.choice(N, p=row))
        t1 = t + d
        if t1 + w + hop_dur(t1)[0] > tb:          # the next hop would overshoot: land on the bound
            t1 = tb
            bi += 1
        hops.append(Hop(t, t1, cur, nxt))
        cur = nxt
        t = t1 + w
    return hops


HOPS = build_walk()
_jr = np.random.default_rng(1700)
for _h in HOPS:                     # every logged transition is its own thread
    _h.bend = BEND + float(_jr.normal(0.0, 0.032))


def hop_u(h, t):
    return ease_io((t - h.t0) / (h.t1 - h.t0))


# ---------------------------------------------------------------- intro wander

def wander(t):
    """Before the naming: a lone thought drifting near the centre, then pulled to gluttony."""
    s = t * 0.55
    x = CX + 95 * math.sin(1.0 * s + 0.4) + 40 * math.sin(2.3 * s + 1.1)
    y = CY + 70 * math.sin(1.4 * s) + 35 * math.cos(2.9 * s + 0.3)
    return np.array([x, y])


def point_pos(t, nodes=None):
    nodes = node_positions(t) if nodes is None else nodes
    first = HOPS[0]
    t_g = T_NAMES[0]
    if t < t_g:
        p = wander(t)
        k = ease_io((t - (t_g - 3.2)) / 3.2)
        return p * (1 - k) + nodes[0] * k
    last = None
    for h in HOPS:
        if h.t0 <= t <= h.t1:
            a, b = nodes[h.a], nodes[h.b]
            return bez(a, ctrl_point(a, b, h.bend), b, hop_u(h, t))
        if h.t1 < t:
            last = h
    node = last.b if last else first.a
    p = nodes[node].copy()
    # lingering: orbit the node it refuses to leave
    if T_UPTO <= t <= T_LEAVE + 0.01:
        k = math.sin(math.pi * min(1, (t - T_UPTO) / (T_LEAVE - T_UPTO)))
        a = (t - T_UPTO) * 2.4
        p += k * 26 * np.array([math.cos(a), math.sin(a)])
    return p


def point_node(t):
    """Index of the node the point rests at (or None while travelling)."""
    last = None
    for h in HOPS:
        if h.t0 <= t <= h.t1:
            return None
        if h.t1 < t:
            last = h
    return last.b if last else 0


# ---------------------------------------------------------------- frame state

def edge_log(t, nodes):
    """One thread per transition made so far: (a, ctrl, b, brightness, progress, key)."""
    out = []
    for h in HOPS:
        if h.t0 > t:
            break
        prog = 1.0 if h.t1 <= t else hop_u(h, t)
        if prog <= 0:
            continue
        pa, pb = nodes[h.a], nodes[h.b]
        age = t - h.t1
        fresh = 1.0 + 0.9 * math.exp(-max(0.0, age) / 1.2)   # a new entry glows, then settles
        out.append((pa, ctrl_point(pa, pb, h.bend), pb, fresh, prog, (h.a, h.b)))
    return out


def node_brightness(t):
    b = np.zeros(N)
    for i in range(N):
        ti = T_NAMES[i]
        ign = ramp(t, ti - 0.08, ti + 0.18)
        flare = math.exp(-max(0.0, t - ti) / 0.7) * ign
        b[i] = 0.10 * ramp(t, 7.6, 12.5) + ign * 0.52 + 0.55 * flare
    # visit pulses
    for h in HOPS:
        if h.t1 <= t < h.t1 + 3:
            b[h.b] += 0.38 * math.exp(-(t - h.t1) / 0.55)
    # lingering swell
    n = point_node(T_UPTO + 0.5)
    if n is not None:
        b[n] += 0.45 * math.sin(math.pi * min(1, max(0, (t - T_UPTO) / (T_LEAVE + 0.4 - T_UPTO))))
    # vanity hands its light to pride
    m = merge_amount(t)
    b[PRIDE] += 0.25 * math.sin(math.pi * m)
    b[VANITY] *= (1 - m)
    return b


def globals_(t):
    fade_in = ramp(t, 0.15, 1.6)
    settle = 1.0 - 0.22 * ramp(t, T_END + 0.15, DUR - 0.3)
    map_gain = (0.85 + 0.15 * ramp(t, T_PATTERNS, T_FOLLOWS + 0.5)
                + 0.35 * math.exp(-((t - (T_CHARTED + 0.5)) / 1.3) ** 2))
    # "habit": the most worn path pulses once
    habit = math.exp(-((t - (T_HABIT + 0.25)) / 0.55) ** 2)
    point_gain = 1.0 - 0.35 * ramp(t, T_CHARTED, T_CHARTED + 2.5) - 0.2 * ramp(t, T_END, DUR)
    return fade_in, settle, map_gain, habit, point_gain


def trail(t, n=96, span=1.6):
    ts = np.linspace(t - span, t, n)
    pts = np.array([point_pos(max(0.0, s)) for s in ts])
    age = (t - ts) / span                         # 0 = now, 1 = oldest
    inten = np.clip(1 - age, 0, 1) ** 1.6 * (ts >= 0.9)
    return pts, inten


def most_worn(t):
    counts = np.zeros((N, N))
    for h in HOPS:
        if h.t1 <= t:
            counts[h.a, h.b] += 1
    return np.unravel_index(int(np.argmax(counts)), counts.shape), counts.max()


if __name__ == "__main__":
    print(f"{len(HOPS)} hops, {DUR:.2f}s")
    for h in HOPS:
        print(f"  {h.t0:6.2f}-{h.t1:6.2f}  {NAMES[h.a]:>9} -> {NAMES[h.b]}")
    (a, b), c = most_worn(DUR)
    print("most worn:", NAMES[a], "->", NAMES[b], int(c))
