"""sim.py: reel 50, The Internet Is Learning What You Desire. See brief.md.

Vocabulary (same look everywhere):
  options   60 dim dots on a ring: everything you could be shown
  window    bright arc just outside the ring, 36 deg wide: the feed, what you're shown
  you       bright centre dot; needle = dotted line to one option: your fixed preference
  pick      line out to a lit option, a dot flies back and stacks on that option's spoke
            near the centre; the stacks are the portrait

World unit = ring radius. Users sit on a hex lattice (scene 3). Camera = eased keyframes of
(zoom px per unit, screen y of user 0); x is always 540. Every pick and every window move
is built once at import by a small rule-based event script (picks only come from inside
the window); each frame is a pure function of t.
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
TAU = 2 * np.pi
SCALE = 0.8                       # main ring radius 425 px full size -> 340 px
VIEW = 0.8                        # Ben, after the preview: the whole visual 0.8x again,
                                  # positions only, around the focal point (user 0's centre)
CX = W / 2

NOPT = 60
DA = TAU / NOPT                   # 6 deg between options
WIN_HALF = 3 * DA                 # window covers 7 options
R_WIN = 1.075                     # window arc radius
R0, STEP = 0.23, 0.062            # portrait: first stack dot radius, stack spacing
R_HUB = 0.07                      # pick lines start here

GLOW = 4.0
BLOOM = 0.35
MOTION_BLUR = 8                   # the hook sweep is fast: more subframes, no strobing


# ---------------------------------------------------------------- helpers
def ss(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return ss((t - a) / (b - a))


def bump(t, a, b, c, d):
    return ramp(t, a, b) * (1 - ramp(t, c, d))


def back_out(u, s=1.1):
    u = np.clip(u, 0.0, 1.0) ** 1.5
    v = u - 1
    return 1 + (s + 1) * v ** 3 + s * v ** 2


def poly(L, x, y, inten, hw, upto=1.0):
    """A smooth polyline: flat-ended segments (negative half-width in the renderer) that
    sum to exactly 1 along the line, so no beads at joints. upto = drawn fraction."""
    x, y = np.asarray(x, float), np.asarray(y, float)
    seg = np.hypot(np.diff(x), np.diff(y))
    cum = np.concatenate([[0.0], np.cumsum(seg)])
    tot = cum[-1] * upto
    if tot < 1e-3:
        return
    n = max(1, int(tot / 6.0))
    sl = np.linspace(0.0, tot, n + 1)
    px, py = np.interp(sl, cum, x), np.interp(sl, cum, y)
    for i in range(n):
        L.append((px[i], py[i], px[i + 1], py[i + 1], inten, -hw))


def wrap(a):
    return (a + np.pi) % TAU - np.pi


def opt_angle(k):
    return k * DA


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_ARRANGE = word_time("arrange")
T_SELECTS = word_time("selects")
T_YOU = word_time("you", after=8.0)
T_FROM = word_time("from", after=8.0)
T_CHOICE = word_time("choice")
T_DETERMINE = word_time("determine")
T_NEXT = word_time("next")
T_NEEDLE = (7.35, 8.25)           # the needle draws itself in the pause before "You"
T_ALLISON = word_time("alison")
T_LOOP = word_time("loop")
T_ALIKE = word_time("alike")
T_UNDER = word_time("underlying")
T_FIXED = word_time("fixed")
T_DESIRES = word_time("desires")
T_CLICK1 = word_time("click", after=32.0)
T_EVIDENCE = word_time("evidence")
T_WANTED = word_time("wanted")
T_CLICK2 = word_time("click", after=37.0)
T_THERE = word_time("there")
T_ALT = word_time("alternatives")
T_REACH = word_time("reach")
T_PORTRAIT = word_time("portrait")
T_OPTIONS = word_time("options")
T_GIVEN = word_time("given")
T_SETTLE = 47.85


# ---------------------------------------------------------------- camera
# (t, zoom px per unit, screen y of user 0's centre)
CAM = [
    (0.0, 330.0, 960.0), (3.3, 330.0, 960.0),
    (4.6, 425.0 * SCALE, 800.0), (T_ALLISON - 0.1, 425.0 * SCALE, 800.0),
    (16.9, 125.0, 820.0), (24.9, 125.0, 820.0),
    (26.5, 425.0 * SCALE, 800.0), (T_SETTLE, 425.0 * SCALE, 800.0),
    (DUR - 0.2, 330.0, 960.0),
]


def camera(t):
    if t <= CAM[0][0]:
        return CAM[0][1], CAM[0][2]
    for (t0, z0, y0), (t1, z1, y1) in zip(CAM, CAM[1:]):
        if t <= t1:
            e = ss((t - t0) / (t1 - t0)) if t1 > t0 else 1.0
            return float(np.exp(np.log(z0) + (np.log(z1) - np.log(z0)) * e)), y0 + (y1 - y0) * e
    return CAM[-1][1], CAM[-1][2]


# ---------------------------------------------------------------- users
HEX = 3.0
K_CONSENSUS = 18                  # where the shared loop pulls every window
USERS = [dict(pos=(0.0, 0.0), needle=8)]
for i, nd in enumerate([50, 34, 2, 42, 27, 14]):
    a = np.radians(60 * i)
    USERS.append(dict(pos=(HEX * np.cos(a), HEX * np.sin(a)), needle=nd))
START_OFF = [0, 1, -1, 2, -2, 1, -1]  # others' windows start near their own needles
LINKS = [(0, i) for i in range(1, 7)] + [(i, i % 6 + 1) for i in range(1, 7)]


def user_alpha(u, t):
    if u == 0:
        return 1.0
    return ramp(t, T_ALLISON + 0.1, T_ALLISON + 1.3) * (1 - ramp(t, 25.0, 25.9))


# ---------------------------------------------------------------- windows
class Win:
    """A window's angle: a start angle plus eased moves that blend into each other."""

    def __init__(self, a0):
        self.a0 = a0
        self.moves = []           # (t0, t1, target, kind)

    def add(self, t0, t1, target, kind="ss"):
        cur = self.at(t0)
        self.moves.append((t0, t1, cur + wrap(target - cur), kind))
        self.moves.sort(key=lambda m: m[0])

    def at(self, t):
        a = self.a0
        for t0, t1, tg, kind in self.moves:
            if t <= t0:
                break
            u = (t - t0) / (t1 - t0)
            e = back_out(u) if kind == "back" else ss(u)
            a = a + (tg - a) * e
        return a


# hook: the window sweeps clockwise round the ring and brakes onto option 22 at T_LOCK
K_LOCK = 22
T_A, T_LOCK = 0.25, 1.3
OMEGA = -TAU / 1.25               # rad/s, clockwise on screen


def sweep(t):
    a_lock = opt_angle(K_LOCK)
    L = T_LOCK - T_A
    if t >= T_LOCK:
        return a_lock
    if t >= T_A:
        u = (t - T_A) / L
        return a_lock - OMEGA * L / 3 * (1 - u) ** 3
    return a_lock - OMEGA * L / 3 + OMEGA * (t - T_A)


WINS = [Win(opt_angle(K_LOCK))] + [Win(opt_angle(USERS[u]["needle"] + START_OFF[u]))
                                   for u in range(1, len(USERS))]


def win_angle(u, t):
    if u == 0 and t < T_LOCK:
        return sweep(t)
    a = WINS[u].at(t)
    if u == 0 and t > T_SETTLE + 0.3:     # settle: speed back up into the opening sweep
        b0 = WINS[0].at(T_SETTLE + 0.3)
        m = np.round((b0 - sweep(T_SETTLE + 0.3 - DUR)) / TAU)
        e = ramp(t, T_SETTLE + 0.3, DUR - 0.15)
        a = a + (sweep(t - DUR) + TAU * m - a) * e
    return a


def win_half(u, t):
    if u == 0:   # scene 2: the window closes to a point, then opens at "selects"
        return WIN_HALF * (1 - ramp(t, 3.5, 4.25) + ramp(t, T_SELECTS - 0.05, T_SELECTS + 0.75))
    return WIN_HALF


def needle_shown(u, t):
    if u == 0:
        return ramp(t, T_NEEDLE[0], T_NEEDLE[1])
    return 1.0


def membership(d, hw):
    """1 for options inside the window, a 3 deg soft edge."""
    return ss((hw + 0.6 * DA - np.abs(d)) / (0.5 * DA))


def lit_now(u, t):
    a = win_angle(u, t)
    hw = win_half(u, t)
    ks = np.arange(NOPT)
    return ks[membership(wrap(opt_angle(ks) - a), hw) > 0.99]


# ---------------------------------------------------------------- picks
CLICKS = []
PULSES = []                       # (from user, to user, t0, t1)
COUNTS = [np.zeros(NOPT, int) for _ in USERS]


def choose(u, t, rule, rng=None):
    lit = lit_now(u, t)
    a = win_angle(u, t)
    if rule == "pref":
        nd = opt_angle(USERS[u]["needle"])
        return int(lit[np.argmin(np.abs(wrap(opt_angle(lit) - nd)))])
    if rule == "fam":
        c = COUNTS[u][lit]
        best = lit[c == c.max()]
        return int(best[np.argmin(np.abs(wrap(opt_angle(best) - a)))])
    # "pos": what's at the top of the feed, nearest the window's centre, a little jitter
    order = lit[np.argsort(np.abs(wrap(opt_angle(lit) - a)))]
    j = int(rng.choice([0, 0, 0, 1, 1, 2])) if rng is not None else 0
    return int(order[min(j, len(order) - 1)])


def portrait_mean(u):
    cs = [c for c in CLICKS if c["u"] == u]
    w = 0.75 ** np.arange(len(cs))[::-1]
    ang = np.array([opt_angle(c["k"]) for c in cs])
    return float(np.arctan2((w * np.sin(ang)).sum(), (w * np.cos(ang)).sum()))


def add_click(u, k, t_out, reach, t_back, t_land, move_t0=None, move_dur=0.6):
    slot = int(COUNTS[u][k])
    COUNTS[u][k] += 1
    CLICKS.append(dict(u=u, k=k, t_out=t_out, reach=reach, t_back=t_back, t_land=t_land,
                       slot=slot))
    if move_t0 is not None:
        WINS[u].add(move_t0, move_t0 + move_dur, portrait_mean(u))


def build():
    # scene 1: the hook pick, to the lit option nearest the (still hidden) needle
    t_out = T_LOCK + 0.12
    add_click(0, choose(0, t_out, "pref"), t_out, 0.26, t_out + 0.42, T_ARRANGE + 0.05,
              move_t0=T_ARRANGE + 0.25, move_dur=0.75)

    # scene 2: one slow turn of the loop, to the lit option nearest the needle
    t_out = T_FROM - 0.05
    add_click(0, choose(0, t_out, "pref"), t_out, 0.34, T_CHOICE - 0.15, T_CHOICE + 0.5,
              move_t0=T_DETERMINE - 0.05, move_dur=0.85)
    # ... then the loop speeds up: mostly what's familiar or on top, sometimes you
    rng = np.random.default_rng(50)
    outs = [13.75, 14.45, 15.05, 15.6, 16.1, 16.55, 17.0, 17.45]
    rules = ["fam", "pos", "fam", "pos", "fam", "pos", "fam", "pos"]
    for t_out, rule in zip(outs, rules):
        t_land = t_out + 0.2 + 0.07 + 0.36
        add_click(0, choose(0, t_out, rule, rng), t_out, 0.2, t_out + 0.27, t_land,
                  move_t0=t_land + 0.04 if t_out < 17.0 else None, move_dur=0.5)

    # scene 3: seven users, one shared loop. Fixed pick times first ...
    sched = []
    for u in range(len(USERS)):
        t0, per = (18.0, 0.8) if u == 0 else (14.2 + 0.13 * u, 0.70 + 0.05 * u)
        t_out = t0
        while t_out < 24.2:
            sched.append((t_out, u))
            t_out += per
    sched.sort()
    # ... every landing sends a pulse to the linked users; each arrival nudges that
    # user's window part of the way to the consensus, and all snap into it on "alike"
    for (a, b) in LINKS:
        for t_out, u in sched:
            t_land = t_out + 0.16 + 0.06 + 0.34
            if t_land < T_LOOP or u not in (a, b):
                continue
            v = b if u == a else a
            PULSES.append((u, v, t_land, t_land + 0.55))
    c_ang = opt_angle(K_CONSENSUS)
    for v in range(len(USERS)):
        arr = sorted(p[3] for p in PULSES if p[1] == v and p[3] < T_ALIKE - 0.35)
        start = WINS[v].at(arr[0]) if arr else WINS[v].at(T_LOOP)
        d = wrap(c_ang - start)
        for i, ta in enumerate(arr):
            WINS[v].add(ta, ta + 0.3, start + d * 0.85 * (i + 1) / len(arr))
        WINS[v].add(T_ALIKE - 0.34, T_ALIKE, c_ang, kind="back")
    # ... then the picks themselves, in time order, from inside each window
    for t_out, u in sched:
        if u == 0 and t_out < 18.0:
            continue
        add_click(u, choose(u, t_out, "pos", rng), t_out, 0.16, t_out + 0.22, t_out + 0.56)

    # scene 5: one more pick, of what's familiar, because it's there
    t_out = T_CLICK2 - 0.05
    add_click(0, choose(0, t_out, "fam"), t_out, 0.3, T_THERE - 0.6, T_THERE)


def dark_level(u, k, t):
    """Scene 5: options outside the window go dark, sweeping away from its edges."""
    if u != 0 or t < T_ALT:
        return 0.0
    a = WINS[0].at(T_ALT)
    d = np.abs(wrap(opt_angle(k) - a)) - (WIN_HALF + 0.1 * DA)
    if d <= 0:
        return 0.0
    t_k = T_ALT + 0.15 + d / (np.pi - WIN_HALF) * (T_REACH - T_ALT - 0.45)
    return ramp(t, t_k, t_k + 0.3) * (1 - ramp(t, T_SETTLE + 0.2, T_SETTLE + 1.3))


def outline_r(phi):
    """User 0's portrait outline: one smooth petal from the centre round its stacks."""
    cs = [c for c in CLICKS if c["u"] == 0]
    h = np.zeros(NOPT)
    for c in cs:
        h[c["k"]] = max(h[c["k"]], R0 + c["slot"] * STEP + 0.09)
    h = np.maximum(h, 0.6 * (np.roll(h, 1) + np.roll(h, -1)) / 2)   # soften the crown
    e = np.zeros_like(phi)
    for k in np.nonzero(h)[0]:
        e = np.maximum(e, h[k] * np.exp(-(wrap(phi - opt_angle(k)) / (1.25 * DA)) ** 2))
    return e


build()


# ---------------------------------------------------------------- drawing
def frame(t):
    z0, cy = camera(t)
    rs = (z0 / 340.0) ** 0.7                # dot and line size follow the zoom, softened
    z = z0 * VIEW                           # positions only
    D, L = [], []

    def P(ux, uy, r, ang):
        return CX + z * (ux + r * np.cos(ang)), cy - z * (uy + r * np.sin(ang))

    for u, us in enumerate(USERS):
        ux, uy = us["pos"]
        alpha = user_alpha(u, t)
        if alpha < 0.003:
            continue
        ks = np.arange(NOPT)
        ang = opt_angle(ks)

        # options, lit by the window now and briefly after it passes (comet trail)
        lit = np.zeros(NOPT)
        for lag in np.linspace(0.0, 0.9, 19):
            m = membership(wrap(ang - win_angle(u, t - lag)), win_half(u, t - lag))
            lit = np.maximum(lit, m * np.exp(-lag / 0.32) * (1.0 if lag == 0 else 0.8))
        base = np.full(NOPT, 0.34)
        base[us["needle"]] += 0.16 * needle_shown(u, t)
        if u == 0 and t > T_ALT:
            base *= 1 - 0.85 * np.array([dark_level(0, k, t) for k in ks])
        inten = base + (1.0 - base) * lit
        if u == 0:    # scene 5: the option you'd actually want flares, then goes dark
            inten[us["needle"]] += 0.9 * bump(t, T_ALT - 0.15, T_ALT + 0.1, T_ALT + 0.35, T_ALT + 0.9)
        rad = (4.0 + 3.0 * lit) * rs
        for c in CLICKS:                     # the picked option flares while it's reached
            if c["u"] == u:
                inten[c["k"]] += 0.6 * bump(t, c["t_out"] + c["reach"] * 0.6, c["t_out"] + c["reach"],
                                            c["t_back"], c["t_back"] + 0.25)
        x, y = P(ux, uy, 1.0, ang)
        D += list(zip(x, y, inten * alpha, rad))

        # rays: each lit option's light reaching you (only what the window shows)
        for k in np.nonzero(lit > 0.02)[0]:
            x0, y0 = P(ux, uy, 0.10, ang[k])
            x1, y1 = P(ux, uy, 0.955, ang[k])
            L.append((x0, y0, x1, y1, 0.16 * lit[k] * alpha, 1.0 * rs))
            for ph in (0.0, 0.5):             # light flowing in along the ray
                sk = (t * 0.5 + (k * 0.618034 + u * 0.37) % 1.0 + ph) % 1.0
                x, y = P(ux, uy, 0.94 - 0.78 * sk, ang[k])
                D.append((x, y, 0.65 * lit[k] * np.sin(np.pi * sk) ** 0.8 * alpha, 3.0 * rs))

        # window arc
        a = win_angle(u, t)
        hw = win_half(u, t)
        span = hw + 0.4 * DA
        aa = a + np.linspace(-span, span, 41)
        x, y = P(ux, uy, R_WIN, aa)
        wi = 1.0 + 0.9 * np.exp(-max(t - T_ALIKE, 0.0) / 0.45) * (t >= T_ALIKE - 0.02)
        if u == 0:
            for tw in (T_EVIDENCE, T_GIVEN):
                wi += 0.7 * np.exp(-max(t - tw, 0.0) / 0.5) * (t >= tw - 0.02)
        poly(L, x, y, wi * alpha, 3.6 * rs)
        for e in (aa[0], aa[-1]):            # end ticks
            x0, y0 = P(ux, uy, R_WIN - 0.035, e)
            x1, y1 = P(ux, uy, R_WIN + 0.035, e)
            L.append((x0, y0, x1, y1, 0.9 * alpha, 2.6 * rs))

        # needle: dotted line from you to the option you'd actually pick, drawn outward
        nd = opt_angle(us["needle"])
        nr = 0.13 + 0.054 * np.arange(16)
        if u == 0:
            vis = ramp(t, T_NEEDLE[0] + (T_NEEDLE[1] - T_NEEDLE[0]) * nr / 0.95 - 0.12,
                       T_NEEDLE[0] + (T_NEEDLE[1] - T_NEEDLE[0]) * nr / 0.95 + 0.05)
        else:
            vis = np.ones_like(nr)
        dist = np.hypot(ux, uy) / HEX
        boost = (0.9 * bump(t, T_UNDER + 0.35 * dist - 0.1, T_UNDER + 0.35 * dist + 0.25,
                            T_UNDER + 0.35 * dist + 0.5, T_UNDER + 0.35 * dist + 1.1)
                 + 1.1 * np.exp(-max(t - T_FIXED, 0.0) / 0.5) * (t >= T_FIXED - 0.02))
        if u == 0:    # pulses running out along the needle: intact ("desires", "wanted")
            for tp in (T_DESIRES - 0.35, T_WANTED - 0.3):
                boost = boost + 1.0 * np.exp(-((t - tp - 0.7 * nr) / 0.12) ** 2)
            vis = vis * (1 - ramp(t, T_SETTLE + 0.05 + 0.7 * (0.95 - nr), T_SETTLE + 0.25 + 0.7 * (0.95 - nr)))
        x, y = P(ux, uy, nr, nd)
        D += list(zip(x, y, (0.55 + boost) * vis * alpha, 2.8 * rs + 0 * x))
        if u == 0 and T_ALT < t < T_ALT + 1.2:   # an alternative's light dies before it reaches you
            q = ss((t - T_ALT - 0.1) / 0.95)
            x, y = P(ux, uy, 0.985 - 0.45 * q, nd)
            D.append((x, y, 0.95 * (1 - q) ** 1.5 * (t > T_ALT + 0.1), 5.0 * rs))

        # you
        x, y = P(ux, uy, 0.0, 0.0)
        D.append((x, y, 1.0 * alpha, 9.0 * rs))

        # picks and portrait
        cs0 = [c for c in CLICKS if c["u"] == u]
        for c in CLICKS:
            if c["u"] != u or t < c["t_out"]:
                continue
            ca = opt_angle(c["k"])
            r_s = R0 + c["slot"] * STEP
            p = ss((t - c["t_out"]) / c["reach"])
            if t < c["t_land"]:
                fade = 1 - ramp(t, c["t_back"], c["t_land"])
                tip = R_HUB + (0.985 - R_HUB) * p
                x0, y0 = P(ux, uy, R_HUB, ca)
                x1, y1 = P(ux, uy, tip, ca)
                li = (0.95 - 0.35 * ramp(t, c["t_out"] + c["reach"], c["t_back"])) * fade
                L.append((x0, y0, x1, y1, li * alpha, 2.2 * rs))
            if t >= c["t_back"]:
                q = ss((t - c["t_back"]) / (c["t_land"] - c["t_back"]))
                r = 0.985 + (r_s - 0.985) * q
                flash = np.exp(-max(t - c["t_land"], 0.0) / 0.25) if t >= c["t_land"] else 0.0
                fade = 1.0
                if u == 0:
                    i = cs0.index(c)
                    # scene 4: each click flashes in turn, then its tether runs back out to
                    # the option it came from, every one inside the window
                    tf = T_CLICK1 - 0.4 + 0.9 * i / len(cs0)
                    flash += 1.0 * bump(t, tf - 0.05, tf + 0.05, tf + 0.12, tf + 0.35)
                    tt = T_EVIDENCE - 0.95 + 0.85 * i / len(cs0)
                    if t > tt:
                        g = ss((t - tt) / 0.3)
                        ti = 0.42 * (1 - ramp(t, T_WANTED + 0.3, T_WANTED + 1.3))
                        if ti > 0.003:
                            x0, y0 = P(ux, uy, r_s + 0.03, ca)
                            x1, y1 = P(ux, uy, r_s + 0.03 + (0.955 - r_s - 0.03) * g, ca)
                            L.append((x0, y0, x1, y1, ti, 1.4 * rs))
                    # settle: the dots fly back out to their options and merge into them
                    tr = T_SETTLE + 0.65 * (len(cs0) - 1 - i) / len(cs0)
                    if t > tr:
                        g = ss((t - tr) / 0.55)
                        r = r_s + (0.985 - r_s) * g
                        fade = 1 - g ** 2
                inten = (1.0 if t < c["t_land"] else 0.92 + 0.9 * flash)
                rad = (7.5 if t < c["t_land"] else 6.5 + 2.5 * flash) * rs
                x, y = P(ux, uy, r, ca)
                if fade > 0.003:
                    D.append((x, y, inten * alpha * fade, rad))

        # scene 6: the portrait's outline, then a copy that rises onto the ring
        if u == 0 and t > T_PORTRAIT - 0.75:
            oa = 1 - ramp(t, T_SETTLE - 0.1, T_SETTLE + 0.5)
            n = 160
            phi = a + np.linspace(-np.pi / 3, np.pi / 3, n + 1)
            ro = outline_r(phi)
            keep = ro > 0.015
            x, y = P(ux, uy, ro, phi)
            draw = ramp(t, T_PORTRAIT - 0.75, T_PORTRAIT + 0.15)
            poly(L, x[keep], y[keep], 0.8 * oa, 1.8 * rs, upto=draw)
            q = ramp(t, T_OPTIONS - 0.1, T_GIVEN)
            if q > 0:
                body = ro > 0.5 * ro.max()
                rr = ro + (R_WIN - ro) * q
                x, y = P(ux, uy, rr, phi)
                land = np.exp(-max(t - T_GIVEN, 0.0) / 0.5) * (t >= T_GIVEN - 0.02)
                poly(L, x[body], y[body], (0.85 + 0.8 * land) * oa, (1.8 + 1.6 * q) * rs)

    # links between users and the pulses each landing sends along them
    la = ramp(t, T_LOOP - 0.35, T_LOOP + 0.25) * (1 - ramp(t, 24.6, 25.4))
    if la > 0.003:
        for (a, b) in LINKS:
            pa, pb = np.array(USERS[a]["pos"]), np.array(USERS[b]["pos"])
            dv = (pb - pa) / np.linalg.norm(pb - pa)
            s0, s1 = pa + dv * 1.2, pb - dv * 1.2
            x0, y0 = CX + z * s0[0], cy - z * s0[1]
            x1, y1 = CX + z * s1[0], cy - z * s1[1]
            L.append((x0, y0, x0 + (x1 - x0) * la, y0 + (y1 - y0) * la, 0.22, 1.1 * rs))
        for (a, b, p0, p1) in PULSES:
            if p0 <= t <= p1:
                pa, pb = np.array(USERS[a]["pos"]), np.array(USERS[b]["pos"])
                dv = (pb - pa) / np.linalg.norm(pb - pa)
                s0, s1 = pa + dv * 1.2, pb - dv * 1.2
                q = ss((t - p0) / (p1 - p0))
                sp = s0 + (s1 - s0) * q
                D.append((CX + z * sp[0], cy - z * sp[1], 0.9 * la * np.sin(np.pi * q) ** 0.5,
                          4.5 * rs))

    d = np.array(D, dtype="f4").reshape(-1, 4)
    l = np.array(L, dtype="f4").reshape(-1, 6)
    return d, l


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


BEATS = [(T_ARRANGE + 0.05, 0.8), (T_SELECTS, 0.7), (T_FROM + 0.25, 0.7),
         (T_DETERMINE, 0.6), (T_LOOP, 0.6), (T_ALIKE, 1.0), (T_FIXED, 0.8),
         (T_EVIDENCE, 0.7), (T_THERE, 0.7), (T_REACH, 0.8), (T_GIVEN, 1.0)]
CONTACT_T = [0.0, 1.0, 2.45, 4.6, 6.4, 8.0, 9.3, 12.0, 13.6, 15.6, 17.4, 19.4, 20.8, 23.4,
             26.6, 28.6, 32.8, 34.2, 38.3, 39.9, 41.3, 42.4, 44.6, 46.1, 46.7, 48.2, 49.0,
             49.75]
