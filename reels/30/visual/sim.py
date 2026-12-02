"""sim.py: reel 30, "Loved or understood". See brief.md for scenes and beat sheet.

Vocabulary (same look everywhere):
  outline  a person: closed coastline of fine dense dots, detail at every scale
  trace    understanding: bright thin line fitting the outline with K harmonics (+ error)
  ring     care: soft dim circle that holds the outline without matching it
  pulse    disclosure: the outline's own shape expanding outward and fading
  dust     faint points inside the outline; brightens when accepted

World units are full-res px at zoom 1. Camera maps world -> screen with an eased log zoom.
Pure function of t and fixed seeds. dots(t) -> (array[N,4] x, y, intensity, radius px), gain.
"""
from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REEL = HERE.parent
TIMING = json.loads((REEL / "_build" / "timing.json").read_text())
WORDS = json.loads((REEL / "_build" / "words.json").read_text())["words"]

W, H = TIMING["width"], TIMING["height"]
DUR = TIMING["visual_s"]
CX, CY = 540.0, 720.0
TAU = 2 * math.pi


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_MISREAD = word_time("misreading")
T_PERFECT = word_time("perfectly")
T_HOME = word_time("got")
T_1998 = word_time("in", after=11.0)
T_DIARIES = word_time("diaries")
T_OPEN = word_time("opening")
T_RESP = word_time("responsive")
T_UNDER = word_time("understanding")
T_ACCEPT = word_time("accepting")
T_CARING = word_time("caring")
T_RESEARCH = word_time("in", after=32.0)
T_ARRIVE = word_time("arrived")
T_APART = word_time("come")
T_MISUND = word_time("misunderstood")
T_WITHOUT = word_time("care", after=46.0)
T_ACCUR = word_time("accuracy")
T_PRESS = word_time("press")
T_PERHAPS = word_time("perhaps")
T_FULLY = word_time("fully")
T_NOONE = word_time("no", after=58.0)
T_EVEN = word_time("even", after=60.0)
T_WHICH = word_time("which", after=63.0)
T_HOLD = word_time("hold")
T_END = WORDS[-1]["e"]


# ---------------------------------------------------------------- easing helpers
def ss(a, b, t):
    """smoothstep from a to b (0 before a, 1 after b)."""
    if b == a:
        return 1.0 if t >= b else 0.0
    x = min(max((t - a) / (b - a), 0.0), 1.0)
    return x * x * (3 - 2 * x)


def win(a, b, c, d, t):
    """rises a->b, falls c->d."""
    return ss(a, b, t) * (1.0 - ss(c, d, t))


def lerp(a, b, x):
    return a + (b - a) * x


# ---------------------------------------------------------------- shapes
KMAX = 420


class Shape:
    """r(theta) = 1 + sum_k a_k cos(k theta + phi_k + w_k t)."""

    def __init__(self, seed):
        rng = np.random.default_rng(seed)
        k = np.arange(2, KMAX + 1, dtype=np.float64)
        self.k = k
        base = 0.075 * k ** -0.92
        base[:4] *= np.array([1.5, 1.2, 1.0, 0.9])
        self.a = base * rng.uniform(0.6, 1.2, k.size)
        self.phi = rng.uniform(0, TAU, k.size)
        self.w = rng.uniform(-0.12, 0.12, k.size) / np.sqrt(k)
        self.err = rng.uniform(-1, 1, k.size)       # direction of misreading
        self.aerr = rng.uniform(0.4, 2.2, k.size)   # amplitude of misreading

    def radius(self, th, t, K=None, err=0.0, detail=1.0):
        """th: angles. K: harmonics kept (fractional, None = all). err: misreading.
        detail: scales which high harmonics are visible (grows with zoom)."""
        a = self.a.copy()
        if K is not None:
            a *= np.clip(K - self.k + 2, 0.0, 1.0)
        # high harmonics fade in with detail so the coastline gains edge as we zoom
        kvis = 40.0 * detail
        a *= np.clip(1.6 - self.k / kvis, 0.0, 1.0) if detail < 50 else 1.0
        ph = self.phi + self.w * t + err * self.err * 1.6
        a = a * (1.0 + err * (self.aerr - 1.0))
        live = a > 1e-6
        kk, aa, pp = self.k[live], a[live], ph[live]
        r = 1.0 + np.cos(np.outer(th, kk) + pp) @ aa
        if err:
            # misreading: a confident, smooth, wrong shape
            r = r + err * (0.11 * np.cos(2 * th + self.phi[5] + 0.05 * t)
                           + 0.06 * np.cos(3 * th + self.phi[9]))
        return r


S_MAIN = Shape(30)
S_OTHER = Shape(7)

# ---------------------------------------------------------------- camera
def cam(t):
    """returns (target world x, y, zoom)."""
    return CX, CY, 1.0


def to_screen(x, y, cx, cy, z):
    return CX + (x - cx) * z, CY + (y - cy) * z


# ---------------------------------------------------------------- element builders
def outline_dots(out, shape, c, R, t, z, cam_xy, bright=1.0, n=2600, th0=0.0, span=TAU,
                 detail=1.0, dent=None, shade=None):
    if bright <= 1e-3:
        return
    th = th0 + np.linspace(0, span, n, endpoint=False)
    r = R * shape.radius(th, t, detail=detail)
    if dent is not None:
        dth, depth, width = dent
        d = np.angle(np.exp(1j * (th - dth)))
        r = r - depth * np.exp(-(d / width) ** 2)
    x = c[0] + r * np.cos(th)
    y = c[1] + r * np.sin(th)
    sx, sy = to_screen(x, y, *cam_xy, z)
    spacing = R * z * span / n
    inten = np.full(n, 0.24 * bright * min(spacing, 2.0))
    if shade is not None:
        inten = inten * shade(th)
    out.append(np.stack([sx, sy, inten, np.full(n, 1.3)], 1))


def trace_dots(out, shape, c, R, t, z, cam_xy, K, err, head, length, bright=1.0, n=1400,
               lift=1.012, detail=1.0, window=None, dent=None, gaps=None):
    """head: angle of the drawing head; length: fraction of the loop drawn behind it."""
    if bright <= 1e-3 or length <= 1e-3:
        return
    if window is not None and length >= 0.999:
        m = 2600
        th = window[0] + np.linspace(0, window[1], m)
        u = np.ones(m)
        span = window[1]
    else:
        m = max(int(n * length), 8)
        u = np.linspace(0, 1, m)              # 0 = tail end, 1 = head
        th = head - (1 - u) * length * TAU
        span = length * TAU
    r = R * lift * shape.radius(th, t, K=K, err=err, detail=detail)
    if dent is not None:
        dth, depth, width = dent
        d = np.angle(np.exp(1j * (th - dth)))
        r = r - depth * np.exp(-(d / width) ** 2)
    x = c[0] + r * np.cos(th)
    y = c[1] + r * np.sin(th)
    sx, sy = to_screen(x, y, *cam_xy, z)
    spacing = R * z * span / m
    tail = 0.35 + 0.65 * u ** 1.5 if length < 0.999 else np.ones(m)
    inten = 0.6 * bright * tail * min(spacing, 2.0)
    if gaps is not None:
        inten = inten * gaps(th)
    out.append(np.stack([sx, sy, inten, np.full(m, 0.9)], 1))
    # head glow
    if length < 0.999:
        hx, hy = sx[-1], sy[-1]
        out.append(np.array([[hx, hy, 2.2 * bright, 2.6]]))


def ring_dots(out, c, Rr, t, z, cam_xy, bright=1.0, n=360, seed=3):
    if bright <= 1e-3:
        return
    rng = np.random.default_rng(seed)
    th = np.linspace(0, TAU, n, endpoint=False) + rng.uniform(-0.01, 0.01, n) + 0.05 * t
    jit = 1 + 0.012 * np.sin(5 * th + 0.7 * t) + rng.normal(0, 0.006, n)
    br = 1 + 0.025 * math.sin(TAU * t / 6.0)
    x = c[0] + Rr * br * jit * np.cos(th)
    y = c[1] + Rr * br * jit * np.sin(th)
    sx, sy = to_screen(x, y, *cam_xy, z)
    inten = 1.05 * bright * (0.75 + 0.25 * np.sin(3 * th - 1.1 * t)) * (TAU * Rr * z / n) / 8
    out.append(np.stack([sx, sy, inten, np.full(n, 3.0)], 1))


def dust_dots(out, shape, c, R, t, z, cam_xy, bright=1.0, n=900, seed=11, lit=1.0):
    """lit < 1 leaves a dark sector (parts not yet seen / accepted)."""
    if bright <= 1e-3:
        return
    rng = np.random.default_rng(seed)
    th = rng.uniform(0, TAU, n)
    u = np.sqrt(rng.uniform(0.02, 0.92, n))
    drift = 0.04 * np.sin(t * 0.3 + rng.uniform(0, TAU, n))
    r = R * shape.radius(th, t, detail=0.3) * np.clip(u + drift, 0, 0.95)
    x = c[0] + r * np.cos(th)
    y = c[1] + r * np.sin(th)
    sx, sy = to_screen(x, y, *cam_xy, z)
    sector = 0.5 + 0.5 * np.cos(th - 2.3)       # dark side around angle 2.3+pi
    vis = lerp(sector ** 3, 1.0, lit)
    tw = 0.6 + 0.4 * np.sin(rng.uniform(0, TAU, n) + t * rng.uniform(0.5, 1.5, n))
    inten = 0.16 * bright * vis * tw
    out.append(np.stack([sx, sy, inten, np.full(n, 1.1)], 1))


def pulse_dots(out, shape, c, R, t, z, cam_xy, t0, strength=1.0, dur=2.6, n=900):
    a = (t - t0) / dur
    if a <= 0 or a >= 1:
        return
    s = 1 + 0.55 * (1 - (1 - a) ** 2)
    f = strength * (1 - a) ** 1.5 * ss(0, 0.08, a)
    th = np.linspace(0, TAU, n, endpoint=False)
    r = R * s * shape.radius(th, t, detail=0.3)
    x = c[0] + r * np.cos(th)
    y = c[1] + r * np.sin(th)
    sx, sy = to_screen(x, y, *cam_xy, z)
    inten = np.full(n, 0.5 * f * min(R * s * z * TAU / n, 2.0))
    out.append(np.stack([sx, sy, inten, np.full(n, 1.8)], 1))


# ---------------------------------------------------------------- scenes
R1 = 165.0
LEFT = (300.0, 720.0)
RIGHT = (780.0, 720.0)


def scene1(out, t, z, cxy, w):
    """Two people. Left: held by a ring, misread by a wrong trace.
    Right: traced perfectly, no ring; drifts away at 'got home'."""
    # left person glides to centre and grows after T_1998
    g = ss(T_1998, T_1998 + 3.0, t)
    lc = (lerp(LEFT[0], CX, g), LEFT[1])
    lR = lerp(R1, 300.0, g)
    lb = 1.0
    fade_in = ss(-0.01, 0.6, t)
    if g >= 1:
        lc = None
    else:
        outline_dots(out, S_MAIN, lc, lR, t, z, cxy, bright=lb * max(fade_in, 0.5))
        dust_dots(out, S_MAIN, lc, lR, t, z, cxy, bright=0.6, lit=0.0)
        ring_dots(out, lc, lR * lerp(1.32, 1.6, g), t, z, cxy,
                  bright=(0.4 + 0.6 * ss(0, 1.6, t)) * lerp(1.0, 0.35, g))
        # wrong trace: low K, large error, loops every 2.2 s, redrawn
        if t < T_1998 + 1.5:
            per = 2.3
            ph = (t + 0.9) / per
            head = -math.pi / 2 + TAU * ph
            length = min(ph, 1.0)
            fade = 1 - ss(T_1998 - 0.5, T_1998 + 1.0, t)
            trace_dots(out, S_MAIN, lc, lR, t, z, cxy, K=3.0, err=1.0, head=head,
                       length=0.85 if ph > 1 else length, bright=fade, lift=1.03)

    # right person
    if t < T_1998:
        away = ss(T_HOME - 0.1, T_HOME + 2.2, t)
        rc = (RIGHT[0] + 40 * away, RIGHT[1] - 520 * away ** 1.4)
        rb = (1 - ss(T_HOME + 0.6, T_HOME + 2.2, t)) * max(fade_in, 0.5)
        outline_dots(out, S_OTHER, rc, R1, t, z, cxy, bright=rb)
        dust_dots(out, S_OTHER, rc, R1, t, z, cxy, bright=0.6 * rb, seed=12, lit=1.0)
        # exact trace: draws from start of reel, closes at "perfectly"
        p = ss(0.0, T_PERFECT, t) * 0.4 + 0.6 * ss(T_PERFECT - 2.2, T_PERFECT, t)
        head = -math.pi / 2 + TAU * p
        flash = 1 + 1.6 * math.exp(-max(t - T_PERFECT, 0) / 0.35) * (t >= T_PERFECT)
        tb = flash * (1 - ss(T_HOME + 0.6, T_1998 - 0.2, t))
        # after the person leaves, the trace stays where they were
        trace_dots(out, S_OTHER, RIGHT, R1, min(t, T_HOME), z, cxy, K=None, err=0.0,
                   head=head, length=max(p, 0.02), bright=tb)


R2 = 300.0
C2 = (CX, CY)
TH_PRESS = 0.55                 # lower-right
TH_ZOOM = -0.62                 # upper-right edge
T_MAIN = T_1998 + 3.0
ZMAX = 14.0
DIARY = [T_DIARIES + 1.3 * i for i in range(4)]


def zoom_f(t):
    return ss(T_FULLY - 0.6, T_NOONE + 1.6, t) * (1 - ss(T_WHICH - 0.3, T_WHICH + 2.4, t))


def zoom_target():
    r = R2 * S_MAIN.radius(np.array([TH_ZOOM]), T_FULLY, detail=ZMAX)[0]
    return C2[0] + r * math.cos(TH_ZOOM), C2[1] + r * math.sin(TH_ZOOM)


ZT = None


def cam(t):  # noqa: F811  (overrides the placeholder above)
    global ZT
    if ZT is None:
        ZT = zoom_target()
    f = zoom_f(t)
    z = math.exp(math.log(ZMAX) * f)
    # keep the target point sliding to centre in step with log zoom
    # target's screen offset from centre shrinks linearly with f, never overshoots
    k = 1 - (1 - f) / z
    return lerp(CX, ZT[0], k), lerp(CY, ZT[1], k), z


def gauss_gap(centres, width, depth=1.0):
    def f(th):
        g = np.ones_like(th)
        for c0 in centres:
            d = np.angle(np.exp(1j * (th - c0)))
            g *= 1 - depth * np.exp(-(d / width) ** 2)
        return g
    return f


def scene_main(out, t, z, cxy):
    c, R = C2, R2
    f = zoom_f(t)
    detail = max(z, 1.0)
    if f > 1e-4:
        half = min(math.pi, 1.5 * 1100 / (z * R))
        th0, span = TH_ZOOM - half, 2 * half
    else:
        th0, span = 0.0, TAU

    # press dent (scene 4), released before the zoom
    pd = ss(T_PRESS - 1.8, T_PRESS + 0.3, t) * (1 - ss(T_PRESS + 1.0, T_PERHAPS + 0.8, t))
    dent_o = (TH_PRESS, 0.20 * R * pd, 0.11) if pd > 0 else None
    dent_t = (TH_PRESS, 0.27 * R * pd, 0.09) if pd > 0 else None

    # "no one sees all of you" / "not even you": an unlit stretch in the zoomed view
    gap_t = ss(T_NOONE - 0.2, T_NOONE + 1.2, t) * (1 - ss(T_WHICH, T_WHICH + 2.0, t))
    gap_o = ss(T_EVEN - 0.3, T_EVEN + 1.0, t) * (1 - ss(T_WHICH, T_WHICH + 2.0, t))
    GAP = TH_ZOOM + 0.035
    shade = gauss_gap([GAP], 0.045, 0.95 * gap_o) if gap_o > 0 else None

    breathe = 1.0 + 0.06 * math.sin(TAU * (t - T_ARRIVE) / 5.0) * ss(T_ARRIVE, T_ARRIVE + 1, t)
    end_dim = 1 - 0.3 * ss(T_END, DUR, t)

    # --- outline
    ob = (1 - 0.35 * pd) * end_dim
    outline_dots(out, S_MAIN, c, R, t, z, cxy, bright=ob, th0=th0, span=span,
                 detail=detail, dent=dent_o, shade=shade)

    # --- dust (accepting)
    lit = ss(T_ACCEPT - 0.2, T_ACCEPT + 0.9, t) * (1 - 0.6 * ss(T_FULLY, T_EVEN + 1, t))
    db = (0.6 + 0.5 * ss(T_ACCEPT - 0.2, T_ACCEPT + 0.9, t)) * (1 - 0.6 * pd) * (1 - f) * end_dim
    dust_dots(out, S_MAIN, c, R, t, z, cxy, bright=db, lit=lit)

    # --- pulses (disclosure)
    for td in DIARY:
        pulse_dots(out, S_MAIN, c, R, t, z, cxy, td, strength=0.45)
    pulse_dots(out, S_MAIN, c, R, t, z, cxy, T_OPEN - 0.15, strength=1.3, dur=3.4)
    # response: converges back inward onto the outline, arriving at "understanding"
    a = (t - (T_RESP - 0.3)) / (T_UNDER - T_RESP + 0.3)
    if 0 < a < 1.15:
        sc = lerp(1.75, 1.03, ss(0, 1, a))
        fb = ss(0, 0.25, a) * (1 - ss(0.9, 1.15, a))
        th = np.linspace(0, TAU, 900, endpoint=False)
        r = R * sc * S_MAIN.radius(th, t, detail=0.3)
        sx, sy = to_screen(c[0] + r * np.cos(th), c[1] + r * np.sin(th), *cxy, z)
        out.append(np.stack([sx, sy, np.full(900, 0.9 * fb), np.full(900, 1.6)], 1))

    # --- trace (understanding)
    if t >= T_UNDER - 0.3:
        draw = ss(T_UNDER - 0.3, T_UNDER + 1.1, t)
        head = -math.pi / 2 + TAU * draw
        # misreading 43.6, accuracy 47.6
        mis = ss(T_MISUND - 1.4, T_MISUND + 0.1, t) * (1 - ss(T_ACCUR - 0.5, T_ACCUR + 0.15, t))
        K = lerp(80.0, 3.0, mis ** 0.5)
        # zoom: understanding keeps adding harmonics but stays a step behind
        if f > 1e-4:
            K = 40.0 * detail * 0.45 + 30
        err = mis
        tb = 1.0
        tb += 1.4 * math.exp(-max(t - (T_UNDER + 1.1), 0) / 0.35) * (t >= T_UNDER + 1.1)
        tb += 1.6 * math.exp(-max(t - (T_ACCUR + 0.15), 0) / 0.4) * (t >= T_ACCUR + 0.15)
        hard = ss(T_WITHOUT - 0.3, T_ACCUR + 0.3, t) * (1 - ss(T_PERHAPS, T_FULLY, t))
        tb *= (1 + 0.5 * hard) * breathe
        # which one matters most: emphasis rotates evenly between the three
        rot = win(T_ARRIVE + 1.8, T_ARRIVE + 2.4, T_APART - 1.2, T_APART - 0.2, t)
        ph = TAU * (t - T_ARRIVE) / 1.6
        tb *= 1 + 0.35 * rot * math.cos(ph)
        # closing: trace with gaps where it doesn't fit
        endg = ss(T_WHICH + 0.8, T_HOLD + 0.8, t)
        gaps = None
        if endg > 0:
            gaps = gauss_gap([2.6, 4.1, 0.9], 0.22, 0.95 * endg)
        if gap_t > 0:
            gaps = gauss_gap([GAP], 0.06, 0.98 * gap_t)
        lift = 1.012 + 0.03 * ss(T_APART - 0.3, T_APART + 1.0, t) * (1 - ss(T_PERHAPS, T_FULLY, t))
        trace_dots(out, S_MAIN, c, R, t, z, cxy, K=K, err=err, head=head, length=draw,
                   bright=tb * end_dim, lift=1 + (lift - 1) / z, detail=detail,
                   window=(th0, span) if f > 1e-4 else None, dent=dent_t, gaps=gaps)

    # --- ring (care)
    close = ss(T_CARING - 0.2, T_CARING + 1.3, t)
    tog = ss(T_ARRIVE - 0.3, T_ARRIVE + 1.0, t) * (1 - ss(T_APART - 0.2, T_APART + 1.2, t))
    Rr = R * lerp(lerp(1.6, 1.22, close), 1.075, tog)
    rb = lerp(0.35, 1.0, close)
    leave = ss(T_WITHOUT - 0.5, T_ACCUR + 0.2, t)
    Rr *= 1 + 0.35 * leave ** 1.5
    rb *= (1 - leave)
    back = ss(T_WHICH + 1.6, T_HOLD + 1.0, t)
    Rr = lerp(Rr, R * 1.24, back)
    rb = lerp(rb, 0.9, back) * end_dim
    rb *= breathe
    rot = win(T_ARRIVE + 1.8, T_ARRIVE + 2.4, T_APART - 1.2, T_APART - 0.2, t)
    rb *= 1 + 0.35 * rot * math.cos(TAU * (t - T_ARRIVE) / 1.6 - TAU / 3)
    rb *= (1 - f)
    ring_dots(out, c, Rr * (breathe ** 0.5), t, z, cxy, bright=rb)


def dots(t):
    out = []
    cx, cy, z = cam(t)
    if t < T_MAIN:
        scene1(out, t, z, (cx, cy), 1.0)
    else:
        scene_main(out, t, z, (cx, cy))
    if not out:
        return np.zeros((1, 4), "f4"), 1.0
    d = np.concatenate(out)
    f = zoom_f(t)
    if f > 0:
        # keep the zoomed edge out of the caption band
        y = d[:, 1]
        d[:, 2] *= 1 - 0.8 * f * np.clip((y - 1150) / 200, 0, 1)
    return d.astype("f4"), 1.0
