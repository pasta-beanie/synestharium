"""sim.py: reel 28, "meaning without belief". See brief.md for scenes and beat sheet.

Vocabulary (same look everywhere):
  point    soft dot; dim and drifting when free, brighter and still once tethered
  thread   fine bright dot-line drawn end to end; a spring between two points
  ring     faint dotted circle above the web; never connects to anything
  floor    long dim horizontal line where the chain of supports stops

World units are full-res px at zoom 1. The camera is keyframed (centre, zoom).
Points are simulated once at import (fixed 120 Hz step, fixed seed), so the visual is
a pure function of t. dots(t) -> (array[N,4] x, y, intensity, radius px), gain.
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
SX, SY = 540.0, 760.0          # screen point the camera centre maps to
HOME = np.array([540.0, 800.0])


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_PROMISE = word_time("promise")
T_MATTERS = word_time("matters")
T_FRANKL = word_time("frankl")
T_THREE = word_time("three")
T_CREATE = word_time("create")
T_LOVE = word_time("love")
T_SUFFER = word_time("suffering")
T_AVOID = word_time("avoid")
T_FAITH = word_time("faith")
T_PROMISE2 = word_time("promise", after=38.0)
T_PERMIT = word_time("permission")
T_CARING = word_time("caring")
T_CHAIN = word_time("chain")
T_BEDROCK = word_time("bedrock")
T_TURNED = word_time("turned")
T_RESTS = word_time("rests")
T_COMMIT = word_time("commitments")
T_FOREVER = word_time("forever")
T_END = WORDS[-1]["e"]

CONTACT_T = [0.0, 2.0, 5.0, 7.0, 12.0, 17.2, 19.4, 21.3, 22.9, 25.0, 29.0, 32.5, 35.0, 39.0, 41.5, 44.0, 47.0, 48.8, 50.0, 51.5, 52.5, 54.5, 56.0, 58.0, 61.0, 64.3]


def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return float(ease((t - a) / max(b - a, 1e-6)))


# ---------------------------------------------------------------- points
rng = np.random.default_rng(28)
N_WEB = 15                      # 0..14 web members (scripted), rest free
N_FREE = 150
N = N_WEB + N_FREE

pos0 = np.zeros((N, 2))
vel0 = np.zeros((N, 2))
r = 150 * np.sqrt(rng.random(N))
a = rng.random(N) * 2 * np.pi
pos0[:, 0] = HOME[0] + r * np.cos(a)
pos0[:, 1] = HOME[1] + r * np.sin(a) * 0.9
spd = 25 + 105 * rng.random(N)
vel0[:, 0] = np.cos(a) * spd
vel0[:, 1] = np.sin(a) * spd
# the first pair: close to centre, slow
pos0[0] = HOME + (-45, 6)
pos0[1] = HOME + (45, -6)
vel0[0] = (-14, 4)
vel0[1] = (16, -3)
# other web members start near centre and drift slowly
for k in range(2, N_WEB):
    ang = rng.random() * 2 * np.pi
    rr = 70 + 110 * rng.random()
    pos0[k] = HOME + (rr * np.cos(ang), rr * np.sin(ang) * 0.85)
    vel0[k] = np.array([np.cos(ang), np.sin(ang)]) * (6 + 10 * rng.random())

BUD = N_WEB - 1                 # the point that is "created" (budded from the web)
MEMBERS = list(range(2, BUD))   # attachable web members, in order of use
DRAW_S = 0.6                    # thread draw-on time

# scripted events: (time, kind). Pairings are chosen inside the sim at event time.
EVENTS = [
    (T_PROMISE, "pair"),
    (T_FRANKL, "attach"), (T_FRANKL + 0.9, "attach"), (T_FRANKL + 1.9, "close"),
    (13.4, "attach"), (14.4, "attach"), (15.6, "attach"), (T_THREE, "close"),
    (T_CREATE, "bud"), (T_LOVE, "love"),
    (26.6, "attach"), (28.4, "close"), (30.2, "attach"), (33.6, "close"), (35.6, "close"),
    (38.7, "attach"), (T_PROMISE2, "attach"), (T_CARING, "close"), (T_CARING + 0.7, "close"),
    (44.9, "weave"), (45.6, "weave"), (46.4, "weave"),
]

GUST_T = T_SUFFER - 0.25        # wavefront enters from the left
GUST_V = 1500.0                 # px/s


def _rest(d):
    return float(np.clip(d * 0.7, 100, 135))


# ---------------------------------------------------------------- simulation
DT = 1 / 120
NSTEP = int(np.ceil(DUR / DT)) + 2


def _flow(p, t):
    x, y = p[:, 0] * 0.004, p[:, 1] * 0.004
    vx = np.sin(y * 1.3 + t * 0.11) + 0.6 * np.sin(x * 0.7 - y * 1.9 + t * 0.07 + 1.3)
    vy = np.cos(x * 1.1 - t * 0.09 + 0.4) + 0.6 * np.cos(x * 1.7 + y * 0.6 + t * 0.05)
    return np.stack([vx, vy], 1)


def _gust(p, t):
    xf = -150 + (t - GUST_T) * GUST_V
    g = np.exp(-((p[:, 0] - xf) / 140.0) ** 2) * (t > GUST_T) * (xf < 1500)
    return np.stack([g * 5200.0, -g * 900.0], 1)


def _simulate():
    p = pos0.copy()
    v = vel0.copy()
    hist = np.zeros((NSTEP, N, 2), dtype=np.float32)
    bind_t = np.full(N, np.inf)
    born = np.zeros(N)
    born[BUD] = np.inf
    threads = []                # [i, j, t0, rest]
    pool = list(MEMBERS)
    ev = sorted(EVENTS)
    web = np.arange(N) < N_WEB

    def link(i, j, t):
        threads.append([i, j, t, None])
        for q in (i, j):
            bind_t[q] = min(bind_t[q], t + DRAW_S)

    def wired():
        s = {q for th in threads for q in th[:2]}
        return sorted(s)

    def connected(i, j):
        return any({th[0], th[1]} == {i, j} for th in threads)

    for n in range(NSTEP):
        t = n * DT
        while ev and ev[0][0] <= t:
            _, kind = ev.pop(0)
            w = wired()
            if kind == "pair":
                link(0, 1, t)
            elif kind == "attach":
                c = p[w].mean(0)
                k = min(pool, key=lambda q: np.hypot(*(p[q] - c)))
                pool.remove(k)
                near = sorted(w, key=lambda q: np.hypot(*(p[q] - p[k])))
                link(near[0], k, t)
                if len(near) > 1 and np.hypot(*(p[near[1]] - p[k])) < 330:
                    link(near[1], k, t + 0.35)
            elif kind == "close":
                best = None
                for a_ in w:
                    for b_ in w:
                        if a_ < b_ and not connected(a_, b_):
                            d = np.hypot(*(p[a_] - p[b_]))
                            if best is None or d < best[0]:
                                best = (d, a_, b_)
                if best:
                    link(best[1], best[2], t)
            elif kind == "weave":
                deg = {q: sum(q in th[:2] for th in threads) for q in w}
                q = min(w, key=lambda x: deg[x])
                cands = [x for x in w if x != q and not connected(x, q)]
                if cands:
                    link(q, min(cands, key=lambda x: np.hypot(*(p[x] - p[q]))), t)
            elif kind == "bud":
                c = p[w].mean(0)
                par = max(w, key=lambda q: np.hypot(*(p[q] - c)))
                d = p[par] - c
                d /= np.hypot(*d) + 1e-6
                p[BUD] = p[par]
                v[BUD] = d * 160.0
                born[BUD] = t
                link(par, BUD, t)
            elif kind == "love":
                c = p[w].mean(0)
                dist = np.hypot(*(p[N_WEB:] - c).T)
                y = p[N_WEB:, 1]
                score = np.abs(dist - 380) + np.where(y > c[1] - 60, 0, 400) \
                    + np.where((p[N_WEB:, 0] > 60) & (p[N_WEB:, 0] < 1020) & (y < 1150), 0, 1000)
                k = N_WEB + int(np.argmin(score))
                tgt = min(w, key=lambda q: np.hypot(*(p[q] - p[k])))
                link(tgt, k, t)
                web[k] = True
        hist[n] = p
        bound = bind_t <= t
        f = np.zeros_like(p)
        fm = np.where(bound, 0.15, np.where(web, 0.3, 1.0))
        f += _flow(p, t) * 37.0 * fm[:, None]
        f += _gust(p, t) * np.where(bound, 0.4, 1.0)[:, None]
        # soft containment: the free cloud wanders until the gust releases it,
        # unbound web members stay near the web
        rel = p - HOME
        dist = np.hypot(rel[:, 0], rel[:, 1] * 1.3) + 1e-6
        on = (~bound) & (~web) & (t < GUST_T + 0.2)
        f -= rel * (0.12 * on)[:, None]
        onw = (~bound) & web
        f -= (rel / dist[:, None]) * (np.maximum(dist - 230.0, 0) * 2.5 * onw)[:, None]
        damp = np.where(bound, 2.6, np.where(web, 1.2, 0.18))
        f -= v * damp[:, None]
        for th in threads:
            i, j, t0, _ = th
            if t < t0 + DRAW_S:
                continue
            d = p[j] - p[i]
            L = np.hypot(*d) + 1e-6
            if th[3] is None:
                th[3] = _rest(L)
            r0 = th[3] * (1 - 0.1 * ramp(t, T_PERMIT, T_PERMIT + 2.0))
            r0 *= 1 + 0.035 * np.sin(2 * np.pi * (t - 38.0) / 5.5) * ramp(t, 38.0, 41.0) \
                * (1 - ramp(t, DUR - 4.0, DUR - 1.0))
            fs = 7.0 * (L - r0) * d / L
            f[i] += fs
            f[j] -= fs
        if bound.any():
            c = p[bound].mean(0)
            f[bound] += (HOME - c) * 0.8
        # unborn points ride with nothing
        f[born > t] = 0
        v[born > t] = 0
        v += f * DT
        p += v * DT
    return hist, bind_t, born, [tuple(th[:3]) for th in threads]


HIST, BIND_T, BORN, THREADS = _simulate()


def positions(t):
    x = t / DT
    n = int(np.clip(np.floor(x), 0, NSTEP - 2))
    u = x - n
    return HIST[n] * (1 - u) + HIST[n + 1] * u


# ---------------------------------------------------------------- camera
def camera(t):
    cy = 800.0 + 120.0 * ramp(t, T_CHAIN - 2.0, T_BEDROCK + 0.5) - 30.0 * ramp(t, T_RESTS, T_RESTS + 3.8)
    z = 1.0 + 0.2 * ramp(t, T_CHAIN - 2.0, T_BEDROCK) - 0.55 * ramp(t, T_RESTS, T_RESTS + 3.8)
    sy = SY + 120.0 * ramp(t, T_CHAIN - 2.0, T_RESTS + 3.8)
    return np.array([540.0, cy]), z, sy


# ---------------------------------------------------------------- floor and chains
FLOOR_Y = 1110.0
WIRED = sorted({q for th in THREADS for q in th[:2]})


def _lowest(t, exclude=()):
    P = positions(t)
    return max((q for q in WIRED if q not in exclude), key=lambda q: P[q, 1])


def _chain_spec(top, t0, link_s, n=5):
    P0 = positions(t0)
    cx = P0[WIRED].mean(0)[0]
    x0 = float(P0[top, 0] + (P0[top, 0] - cx) * 0.5)
    return dict(top=top, t0=t0, link_s=link_s, n=n, x=x0,
                jit=np.array([0, 12, -10, 8, 0, 0])[: n + 1])


CHAINS = [_chain_spec(_lowest(T_CHAIN), T_CHAIN, (T_BEDROCK - T_CHAIN) / 4, n=4)]
_P = positions(T_RESTS)
_cand = sorted(WIRED, key=lambda q: -_P[q, 1])
_side = [q for q in _cand if abs(_P[q, 0] - _P[CHAINS[0]["top"], 0]) > 80]
for k, q in enumerate(_side[:1]):
    CHAINS.append(_chain_spec(q, T_RESTS + 0.3 + 0.5 * k, 0.2, n=3))
FLOOR_X0 = CHAINS[0]["x"]


def chain_nodes(c, P, t):
    """Nodes from the web point down to the floor, with the zigzag of reasons."""
    top = P[c["top"]]
    bot = np.array([c["x"], FLOOR_Y])
    u = np.linspace(0, 1, c["n"] + 1)[:, None]
    nodes = top * (1 - u) + bot * u
    nodes[:, 0] += c["jit"]
    if c is CHAINS[0]:
        # "my spade is turned": the last link folds flat onto the floor
        phi = 0.5 * np.pi * ramp(t, T_TURNED - 0.5, T_TURNED + 0.7)
        Ll = float(np.hypot(*(nodes[-2] - nodes[-1])))
        nodes[-2] = bot + Ll * np.array([np.sin(phi), -np.cos(phi)])
    return nodes


def chains(t, P):
    parts = []
    for c in CHAINS:
        if t < c["t0"]:
            continue
        nodes = chain_nodes(c, P, t)
        for k in range(c["n"]):
            tk = c["t0"] + k * c["link_s"]
            if t < tk:
                break
            frac = float(ease((t - tk) / max(c["link_s"] * 1.2, 0.25)))
            parts.append(_line(nodes[k], nodes[k + 1], frac, 0.16, 1.0, 2.2))
            if frac >= 1.0:
                br = 0.5 + 0.6 * ramp(t, tk + 0.3, tk + 0.8)
                parts.append(np.array([[*nodes[k + 1], br, 3.6]]))
    return parts


def floor(t):
    if t < T_BEDROCK:
        return np.zeros((0, 4))
    reach = 1600.0 * ramp(t, T_BEDROCK, T_BEDROCK + 2.0)
    span = 1500.0 - 450.0 * ramp(t, T_FOREVER, T_FOREVER + 2.5)
    x = np.arange(FLOOR_X0 - reach, FLOOR_X0 + reach + 1, 3.0)
    d = np.abs(x - 540.0)
    inten = 0.13 * np.exp(-(np.maximum(d - span * 0.35, 0) / (span * 0.4)) ** 2)
    out = np.zeros((len(x), 4))
    out[:, 0] = x
    out[:, 1] = FLOOR_Y
    out[:, 2] = inten
    out[:, 3] = 1.1
    return out


# ---------------------------------------------------------------- other lives
def _make_web(cx, cy, seed, n=9, nfeet=2):
    g = np.random.default_rng(seed)
    ang = np.sort(g.random(n)) * 2 * np.pi
    rr = np.sqrt(g.uniform(0.15, 1.0, n))
    pts = np.array([cx, cy]) + np.stack([np.cos(ang) * rr * 85, np.sin(ang) * rr * 105], 1)
    edges = set()
    for i in range(n):
        dd = np.hypot(*(pts - pts[i]).T)
        for j in np.argsort(dd)[1:5]:
            edges.add((min(i, int(j)), max(i, int(j))))
    order = np.argsort(-pts[:, 1])
    feet = [int(order[0])]
    for q in order[1:]:
        if abs(pts[q, 0] - pts[feet[0], 0]) > 60:
            feet.append(int(q))
            break
    feet = feet[:nfeet]
    return dict(pts=pts, edges=sorted(edges), feet=feet, ph=g.random(n) * 6.28, cx=cx)


OTHERS = [_make_web(-175.0, 900.0, 5, n=11), _make_web(1255.0, 890.0, 12, n=10, nfeet=2)]
_JIT = np.array([0, 10, -8, 0, 0])


def others(t):
    parts = []
    lit = ramp(t, T_COMMIT, T_COMMIT + 1.0)
    for o in OTHERS:
        P = o["pts"] + 4.0 * np.stack([np.sin(t * 0.7 + o["ph"]), np.cos(t * 0.6 + o["ph"])], 1)
        for i, j in o["edges"]:
            parts.append(_line(P[i], P[j], 1.0, 0.16, 1.0, 2.2))
        pts = np.zeros((len(P), 4))
        pts[:, :2] = P
        pts[:, 2] = 1.1
        pts[:, 3] = 4.4
        parts.append(pts)
        for f in o["feet"]:
            top = P[f]
            bot = np.array([top[0] + (top[0] - o["cx"]) * 0.5, FLOOR_Y])
            u = np.linspace(0, 1, 4)[:, None]
            nodes = top * (1 - u) + bot * u
            nodes[:, 0] += _JIT[:4]
            for k in range(3):
                parts.append(_line(nodes[k], nodes[k + 1], 1.0, 0.16, 1.0, 2.2))
            nd = np.zeros((3, 4))
            nd[:, :2] = nodes[1:]
            nd[:, 2] = 1.1
            nd[:, 3] = 3.6
            nd[-1, 2] += 0.6 * lit
            nd[-1, 3] += 1.5 * lit
            parts.append(nd)
    return parts


# ---------------------------------------------------------------- ring
RING_C = np.array([540.0, 420.0])
RING_R = 150.0
RING_N = 56                     # dotted: 72 short dashes


def ring(t):
    if t < T_FAITH:
        return np.zeros((0, 4))
    draw = ramp(t, T_FAITH, T_FAITH + 2.2)
    inten = 0.11 * (1.0 - 0.45 * ramp(t, T_PERMIT, T_PERMIT + 2.0))
    rot = -np.pi / 2 + t * 0.035
    u = np.linspace(0, 1, 900, endpoint=False)
    dash = (u * RING_N) % 1.0 < 0.45
    u = u[dash & (u <= draw)]
    ang = rot + u * 2 * np.pi
    out = np.empty((len(u), 4))
    out[:, 0] = RING_C[0] + RING_R * np.cos(ang)
    out[:, 1] = RING_C[1] + RING_R * np.sin(ang)
    out[:, 2] = inten
    out[:, 3] = 0.9
    if draw < 1 and len(out):
        out[-4:, 2] *= 4.0
    return out


# ---------------------------------------------------------------- drawing
def _line(a, b, frac, inten, rad, spacing):
    d = b - a
    L = float(np.hypot(*d)) * frac
    n = max(int(L / spacing), 1)
    s = np.linspace(0, frac, n)[:, None]
    pts = a + d * s
    out = np.empty((n, 4))
    out[:, :2] = pts
    out[:, 2] = inten
    out[:, 3] = rad
    # bright drawing tip
    if frac < 1.0:
        out[-3:, 2] *= 3.0
    return out


def dots(t):
    P = positions(t)
    cam, z, sy = camera(t)
    parts = []
    # points
    bi = np.clip((t - BIND_T) / 0.6, 0, 1)
    bi = bi * bi * (3 - 2 * bi)
    free_fade = 1.0 - ramp(t, 33.0, 42.0)
    inten = (0.5 + 0.6 * bi) * np.where(BIND_T < np.inf, 1.0, free_fade)
    rad = 3.0 + 1.4 * bi
    pts = np.empty((N, 4))
    pts[:, :2] = P
    pts[:, 2] = inten
    pts[:, 3] = rad
    pts = pts[BORN <= t]
    parts.append(pts)
    # threads
    for i, j, t0 in THREADS:
        if t < t0:
            continue
        frac = float(ease((t - t0) / DRAW_S))
        parts.append(_line(P[i], P[j], frac, 0.16, 1.0, 2.2))
    parts.append(ring(t))
    parts += chains(t, P)
    parts.append(floor(t))
    parts += others(t)
    D = np.concatenate(parts, 0)
    D[:, 2] *= 1.0 - 0.15 * ramp(t, 57.5, 61.5)
    # camera
    D[:, 0] = (D[:, 0] - cam[0]) * z + SX
    D[:, 1] = (D[:, 1] - cam[1]) * z + sy
    D[:, 3] *= z ** 0.6
    return D, 1.0
