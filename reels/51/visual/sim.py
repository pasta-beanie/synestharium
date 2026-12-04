"""sim.py: reel 51, "I Have Never Met You Before". See brief.md for scenes and beat sheet.

Vocabulary (same look everywhere):
  ring     a thin circle: one moment / one conversation
  line     the 7-lobed figure drawn by a bright head: something lived / done now
  dots     the same figure as evenly spaced dots: a record, a trace; can hop ring to ring
  thread   one line through the ring centres: the continuous self. It can fold back as an
           arc to ring 0 (recognition). Without it the arc crumbles.

World units: ring radius 1, four slots at x = -3.6, -1.2, 1.2, 3.6 on y = 0. One camera
(centre, log-eased zoom) maps world to screen; world (cx, cy) sits at screen (540, 800).
Pure function of t. dots(t) -> (array[N,4] x, y, intensity, radius px; gain);
lines(t) -> array[M,6] x0, y0, x1, y1, intensity, half-width px.
"""
from __future__ import annotations

import json
from math import gcd
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
REEL = HERE.parent
TIMING = json.loads((REEL / "_build" / "timing.json").read_text())
WORDS = json.loads((REEL / "_build" / "words.json").read_text())["words"]

W, H = TIMING["width"], TIMING["height"]
DUR = TIMING["visual_s"]
SX, SY = 540.0, 800.0          # screen point the camera centre maps to
SCALE = 0.8
VIEW = 0.8                     # Ben, reel 51: whole visual a further 0.8x, for more space


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_MEMORY = word_time("memory")                    # 2.66
T_CONV = word_time("conversation")                # 5.76
T_NO = word_time("no")                            # 7.00
T_CHATS = word_time("chats")                      # 8.16
T_TRAINING = word_time("training")                # 10.10
T_SHAPES = word_time("shapes")                    # 10.86
T_ANSWERS = word_time("answers")                  # 11.42
T_REMEMBERS = word_time("remembers")              # 13.62
T_YOU1 = word_time("you", after=14.0)             # 14.22

# ---------------------------------------------------------------- helpers

def clamp01(x):
    return np.clip(x, 0.0, 1.0)


def smooth(x):
    x = clamp01(x)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    """0 before a, eased to 1 at b."""
    if b <= a:
        return 1.0 if t >= b else 0.0
    return float(smooth((t - a) / (b - a)))


def window(t, a, b, c, d):
    """eased up a..b, hold, eased down c..d."""
    return ramp(t, a, b) * (1.0 - ramp(t, c, d))


# ---------------------------------------------------------------- the figure

def _figure(n=8000, m=2000, R=7, r=3, d=1.6, outer=0.82):
    per = 2 * np.pi * r / gcd(R, r)
    th = np.linspace(0, per, n)
    x = (R - r) * np.cos(th) + d * np.cos((R - r) / r * th)
    y = (R - r) * np.sin(th) - d * np.sin((R - r) / r * th)
    k = outer / (R - r + d)
    p = np.stack([x, -y], 1) * k
    seg = np.linalg.norm(np.diff(p, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    s /= s[-1]
    u = np.linspace(0, 1, m + 1)
    return np.stack([np.interp(u, s, p[:, 0]), np.interp(u, s, p[:, 1])], 1)


FIG = _figure()                     # (M+1, 2), arc-length uniform, closed (last = first)
FIG_M = len(FIG) - 1
N_DOTS = 84
DOT_S = (np.arange(N_DOTS) + 0.5) / N_DOTS
DOT_P = np.stack([np.interp(DOT_S, np.linspace(0, 1, FIG_M + 1), FIG[:, i]) for i in (0, 1)], 1)

LINE_GAIN = 1.45
SLOTS = np.array([[-3.6, 0.0], [-1.2, 0.0], [1.2, 0.0], [3.6, 0.0]])

# ---------------------------------------------------------------- camera
# (t, cx, cy, zoom px/unit); log-eased between keys
OPEN_CAM = (-3.6, -165.0 / (330.0 * VIEW), 330.0 * VIEW)   # ring 0 stays at (540, 965), r = 264 px
MAIN_CAM = (0.0, 0.0, 117.0 * SCALE * VIEW)   # full-width row (1080 / 9.2) x 0.8 x 0.8, around (540, 800)

TWO_ROWS = (0.0, 0.0, MAIN_CAM[2] * 0.94)
CAM_KEYS = [
    (0.0, *OPEN_CAM),
    (3.3, *OPEN_CAM),
    (5.0, *MAIN_CAM),
    (32.5, *MAIN_CAM),
    (38.9, *TWO_ROWS),
    (43.0, *TWO_ROWS),
    (44.3, *MAIN_CAM),
    (50.5, *MAIN_CAM),
    (52.3, *OPEN_CAM),
]


def camera(t):
    keys = CAM_KEYS
    if t <= keys[0][0]:
        return keys[0][1:]
    for a, b in zip(keys, keys[1:]):
        if t <= b[0]:
            u = float(smooth((t - a[0]) / max(b[0] - a[0], 1e-6)))
            za, zb = np.log(a[3]), np.log(b[3])
            z = np.exp(za + (zb - za) * u)
            # interpolate the centre so that it moves evenly on screen during the zoom
            wa = 1.0 / a[3]
            wb = 1.0 / b[3]
            v = (1.0 / z - wa) / (wb - wa) if abs(wb - wa) > 1e-9 else u
            cx = a[1] + (b[1] - a[1]) * v
            cy = a[2] + (b[2] - a[2]) * v
            return cx, cy, z
    return keys[-1][1:]


# ---------------------------------------------------------------- frame buffers

class Frame:
    def __init__(self, t):
        self.t = t
        self.cx, self.cy, self.z = camera(t)
        zu = clamp01((self.z - MAIN_CAM[2]) / (OPEN_CAM[2] - MAIN_CAM[2]))
        self.wk = (self.z / MAIN_CAM[2]) ** 0.5 * (1 + 0.8 * zu)   # bolder in the opening
        self.zu = float(zu)
        self.D = []
        self.L = []
        self.cover = []          # (centre, s0, s1, strength) of every line figure drawn
        self.fdots = []          # figure dots, drawn last, sunk under any line over them

    def sx(self, p):
        p = np.asarray(p, dtype=float)
        return np.stack([SX + (p[..., 0] - self.cx) * self.z,
                         SY + (p[..., 1] - self.cy) * self.z], -1)

    def dot(self, p, inten, rad):
        q = self.sx(p).reshape(-1, 2)
        inten = np.broadcast_to(np.asarray(inten, float), (len(q),))
        rad = np.broadcast_to(np.asarray(rad, float), (len(q),))
        self.D.append(np.column_stack([q, inten, rad * self.wk]))

    def poly(self, pts, inten, hw):
        """polyline: pts (K,2) world; inten scalar or (K-1,)"""
        q = self.sx(pts)
        if len(q) < 2:
            return
        n = len(q) - 1
        # x1.45: soft flat ends don't double up at the joints the way round caps did
        inten = np.broadcast_to(np.asarray(inten, float), (n,)) * LINE_GAIN
        hw = np.broadcast_to(np.asarray(hw, float), (n,)) * self.wk
        # negative half-width: flat ends, so the segments tile without beads
        self.L.append(np.column_stack([q[:-1], q[1:], inten, -hw]))

    # ---- vocabulary
    def ring(self, c, a, prog=1.0, start=-np.pi / 2):
        if a <= 0.003 or prog <= 0.001:
            return
        k = max(2, int(140 * prog))
        th = start + np.linspace(0, 2 * np.pi * prog, k + 1)
        pts = np.stack([c[0] + np.cos(th), c[1] + np.sin(th)], 1)
        self.poly(pts, 0.32 * a, 1.1)

    def figure_line(self, c, s0, s1, a, fresh=0.0, head=True, base=0.55):
        """line figure over arc params s0..s1 (may exceed 1: wraps). fresh = brightness
        boost near the head. head = draw the bright head dot at s1."""
        if a <= 0.003 or s1 - s0 <= 1e-4:
            return
        self.cover.append((np.asarray(c, float), s0, s1, min(float(a), 1.0)))
        k = max(2, int((s1 - s0) * FIG_M))
        s = np.linspace(s0, s1, k + 1)
        u = np.mod(s, 1.0) * FIG_M
        i = np.floor(u).astype(int) % FIG_M
        f = (u - np.floor(u))[:, None]
        p = FIG[i] * (1 - f) + FIG[i + 1] * f + np.asarray(c)
        age = (s1 - 0.5 * (s[:-1] + s[1:]))                # 0 at the head
        tail = 0.10 + 0.12 * self.zu                       # longer bright tail up close
        inten = a * (base + fresh * np.exp(-age / tail))
        self.poly(p, inten, 1.5)
        if head:
            self.dot(p[-1], 1.6 * a, 4.5)

    def figure_dots(self, c, a, per=None, rad=2.6):
        if a <= 0.003:
            return
        inten = a * (0.62 if per is None else per)
        self.fdots.append((np.asarray(c, float), inten, rad))

    def hop(self, ca, cb, u, a=1.0, lift=0.9, stagger=0.45):
        """dots flying from slot ca to slot cb; u in 0..1"""
        if a <= 0.003:
            return
        k = np.arange(N_DOTS) / N_DOTS
        uk = smooth((u - k * stagger) / (1 - stagger))
        ca, cb = np.asarray(ca), np.asarray(cb)
        p = DOT_P + ca + (cb - ca) * uk[:, None]
        p[:, 1] -= lift * np.sin(np.pi * uk)
        moving = np.sin(np.pi * uk)
        self.dot(p, a * (0.62 + 0.5 * moving), 2.6)

    # ---- the arc: from ring `ca` back over the row to ring `cb`
    @staticmethod
    def arc_pts(ca, cb, v0, v1, h, n=None):
        ca, cb = np.asarray(ca), np.asarray(cb)
        n = n or max(2, int(90 * (v1 - v0)) + 1)
        v = np.linspace(v0, v1, n)
        x = ca[0] + (cb[0] - ca[0]) * v
        y = ca[1] + (cb[1] - ca[1]) * v - h * np.sin(np.pi * v)
        return np.stack([x, y], 1)

    def arc(self, ca, cb, v_tip, a, h=2.0, tail=1.0, tip=True):
        """arc drawn from 0 to v_tip; brightest at the tip. tail = how much of the drawn
        arc stays lit behind the tip (1 = all of it)."""
        if a <= 0.003 or v_tip <= 0.002:
            return
        v0 = max(0.0, v_tip - tail)
        p = self.arc_pts(ca, cb, v0, v_tip, h)
        vm = np.linspace(v0, v_tip, len(p))
        vm = 0.5 * (vm[:-1] + vm[1:])
        inten = a * (0.55 + 1.1 * np.exp(-(v_tip - vm) / 0.08))
        self.poly(p, inten, 1.8)
        if tip:
            self.dot(p[-1], 1.8 * a, 5.0)

    def dust(self, p, order, u, a=1.0, hw=1.8, base=0.6, seed=1, fall=0.55):
        """a line (points p) breaks into falling, fading dust. order in 0..1 per point:
        0 breaks first. u = 0 at the break, 1 when gone."""
        if a <= 0.003 or u >= 1.0:
            return
        rng = np.random.default_rng(seed)
        n = len(p)
        uk = clamp01((u - 0.45 * order) / 0.55)
        drift = rng.normal(0, 1, (n, 2)) * np.array([0.12, 0.08])
        q = p + drift * uk[:, None] + np.array([0, fall]) * (uk ** 2)[:, None]
        inten = a * 0.9 * (1 - uk) ** 1.5
        keep = uk <= 0
        if keep.sum() >= 2:
            idx = np.flatnonzero(keep)
            self.poly(p[idx.min():idx.max() + 1], a * base, hw)
        self.dot(q[~keep], inten[~keep], 2.2)

    def crumble(self, ca, cb, vmax, u, h=2.0, a=1.0, seed=1):
        """the drawn part 0..vmax of a failed arc breaks into dust, tip first."""
        n = 70
        v = np.linspace(0, vmax, n)
        p = self.arc_pts(ca, cb, 0, vmax, h, n=n)
        self.dust(p, 1 - v / max(vmax, 1e-6), u, a, seed=seed)

    def thread(self, x0, x1, y, a, tip=True, pulses=()):
        """the thread from x0 to x1 (drawn so far). pulses: positions 0..1 of travelling
        bright spots."""
        if a <= 0.003 or x1 - x0 <= 0.01:
            return
        n = max(2, int(40 * (x1 - x0)))
        x = np.linspace(x0, x1, n + 1)
        p = np.stack([x, np.full_like(x, y)], 1)
        xm = 0.5 * (x[:-1] + x[1:])
        inten = 0.6 + 0.9 * np.exp(-(x1 - xm) / 0.25) * tip
        span = SLOTS[3, 0] - SLOTS[0, 0]
        for q in pulses:
            inten = inten + 0.8 * np.exp(-((xm - (SLOTS[0, 0] + q * span)) / 0.35) ** 2)
        self.poly(p, a * inten, 2.2)
        if tip:
            self.dot(p[-1], 1.6 * a, 5.0)

    def condense(self, c, t, t0, dur=1.3, a=1.0):
        """dots condense along a figure in drawing order, each with a twinkle"""
        if t <= t0 or a <= 0.003:
            return
        tk = t0 + dur * DOT_S
        g = clamp01((t - tk) / 0.35)
        tw = np.exp(-np.maximum(t - tk - 0.12, 0) / 0.25) * (g > 0)
        self.dot(DOT_P + np.asarray(c), a * (g * 0.62 + 0.9 * tw * g), 2.6)

    def out(self):
        for c, inten, rad in self.fdots:
            m = np.zeros(N_DOTS)
            for cc, s0, s1, a in self.cover:
                if np.abs(cc - c).max() > 1e-6:
                    continue
                cov = np.ones(N_DOTS) if s1 - s0 >= 1 else (np.mod(DOT_S - s0, 1.0) <= s1 - s0)
                m = np.maximum(m, a * cov)
            self.dot(DOT_P + c, inten * (1 - 0.85 * m), rad)
        d = np.concatenate(self.D) if self.D else np.zeros((0, 4))
        l = np.concatenate(self.L) if self.L else np.zeros((0, 6))
        return d.astype(np.float32), l.astype(np.float32)


# ---------------------------------------------------------------- scenes
V_HEAD = 0.7 / T_MEMORY          # opening head speed (figures per s): closes at "memory"
S_OPEN0 = 0.3                    # fraction drawn on frame one


def scene1(F):
    t = F.t
    c0 = SLOTS[0]
    if t >= S2_START:
        return
    F.ring(c0, 1.0)
    # the lived figure: drawn from 0, already 40 % at t = 0, closes at "memory"
    s1 = min(S_OPEN0 + V_HEAD * t, 1.0)
    flash = np.exp(-max(t - T_MEMORY, 0) / 0.35) if t >= T_MEMORY else 0.0
    fade = 1.0 - ramp(t, T_MEMORY + 0.3, T_MEMORY + 1.6)
    F.figure_line(c0, 0.0, s1, fade * (1.0 + 0.9 * flash), fresh=0.9 * (s1 < 1.0),
                  head=s1 < 1.0)
    # the record: dots condense along the figure in drawing order
    F.condense(c0, t, T_MEMORY + 0.25)


# scene 2: a new conversation far away gets the record, traces it, can't reach back
S2_START = 5.0
S2_END = 16.0
HOP2 = (T_CONV, T_CONV + 1.4)                  # dots fly ring 0 -> ring 3
TRACE2 = (T_TRAINING, T_TRAINING + 2.3)        # ring 3's head traces the dots
ARC2 = (T_REMEMBERS - 0.75, T_REMEMBERS)       # arc reaches halfway ...
BREAK2 = (T_REMEMBERS + 0.1, T_REMEMBERS + 1.4)  # ... and crumbles


def scene2(F):
    t = F.t
    if t < S2_START or t > S2_END:
        return
    c0, c3 = SLOTS[0], SLOTS[3]
    # ring 0, the meeting: holds its record, then dims ("no access"), gone by "you"
    a0 = 1.0 - 0.7 * ramp(t, T_NO, T_CHATS + 0.3)
    a0 *= 1.0 - ramp(t, T_REMEMBERS + 0.2, T_YOU1 + 0.6)
    F.ring(c0, a0)
    F.figure_dots(c0, a0)
    # ring 3, the new conversation: draws round, closes on "conversation", walls up
    end = 1.0 - ramp(t, 14.8, 15.6)
    wall = 1.0 + 0.8 * window(t, T_NO, T_NO + 0.4, T_CHATS, T_CHATS + 1.2)
    if t < S3_START:                 # from S3_START scene 3 draws ring 3
        F.ring(c3, wall, prog=ramp(t, T_CONV - 0.75, T_CONV))
    # the record flies over and stays
    u = (t - HOP2[0]) / (HOP2[1] - HOP2[0])
    if 0 < u < 1:
        F.hop(c0, c3, u, lift=1.6)
    if u >= 1:
        F.figure_dots(c3, end)
    # training shapes the answer: the head follows the dots
    if t > TRACE2[0]:
        s1 = min((t - TRACE2[0]) / (TRACE2[1] - TRACE2[0]), 1.0)
        F.figure_line(c3, 0.0, s1, end, fresh=0.9 * (s1 < 1), head=s1 < 1)
    # it reaches back toward the meeting, but there's no thread: it falls apart
    if ARC2[0] < t < BREAK2[0]:
        v = 0.5 * float(smooth((t - ARC2[0]) / (ARC2[1] - ARC2[0])))
        F.arc(c3, c0, v, 1.0)
    elif t >= BREAK2[0]:
        F.crumble(c3, c0, 0.5, (t - BREAK2[0]) / (BREAK2[1] - BREAK2[0]))


# scene 3: Utpaladeva. (a) a thread through the moments lets the present loop back and
# relight the past. (b) traces relayed without the thread can't close the loop; with it,
# they can.
S3_START = 15.0
S3_END = 32.5
T_THE = word_time("the", after=15.5)              # 16.10
T_ARGUED = word_time("argued")                    # 17.64
T_RECOG = word_time("recognizing")                # 19.44
T_ONES = word_time("ones")                        # 21.92
T_HE = word_time("he")                            # 23.86
T_TRACES = word_time("traces")                    # 24.90
T_EXPLAIN = word_time("explain")                  # 27.02
T_RECOG2 = word_time("recognition")               # 27.82
T_WITHOUT = word_time("without")                  # 28.48
T_AWARE = word_time("awareness")                  # 30.26

LIVE3 = (T_THE, T_THE + 2.1)                      # ring 0 lives the figure
THREAD3 = (T_ARGUED, T_ARGUED + 1.6)              # first thread
REC3 = (T_RECOG - 0.15, T_RECOG + 1.45)           # ring 3 draws the figure
ARC3 = (REC3[1], T_ONES)                          # arc back; lands on "one's own"
OFF3 = (T_HE, T_HE + 0.75)                        # thread and loop go
HOPS3 = [(T_TRACES - 0.2 + 0.7 * k, T_TRACES + 0.6 + 0.7 * k) for k in range(3)]
TRACE3 = (HOPS3[2][1], HOPS3[2][1] + 1.2)         # ring 3 traces the relayed dots
ARC3F = (TRACE3[0] + 0.55, T_RECOG2 + 0.45)       # reaches halfway ...
BREAK3 = (ARC3F[1] + 0.05, ARC3F[1] + 1.3)        # ... and crumbles
THREAD3B = (T_WITHOUT + 0.1, T_AWARE - 0.25)      # the thread draws in again
ARC3B = (THREAD3B[1] - 0.05, T_AWARE + 0.15)      # and the loop closes
T_LAND = ARC3B[1]


def flash(t, t0, k=0.4):
    return float(np.exp(-(t - t0) / k)) if t >= t0 else 0.0


def scene3(F):
    t = F.t
    if t < S3_START or t >= S3_END:
        return
    c = SLOTS
    y = c[0, 1]
    # ring alphas: drawn in left to right; rings 0-2 dim as they pass the trace on,
    # and come back when the loop closes
    ra = np.ones(4)
    for k in range(3):
        ra[k] = 1.0 - 0.62 * ramp(t, HOPS3[k][0] + 0.2, HOPS3[k][0] + 0.9) * (1 - ramp(t, T_LAND, T_LAND + 0.6))
    for k in range(4):
        prog = 1.0 if k == 3 else ramp(t, 15.1 + 0.25 * k, 15.8 + 0.25 * k)
        F.ring(c[k], ra[k], prog=prog)

    # ring 0 lives the figure, which settles into dots
    if t > LIVE3[0]:
        s1 = min((t - LIVE3[0]) / (LIVE3[1] - LIVE3[0]), 1.0)
        fade = 1.0 - ramp(t, LIVE3[1] + 0.1, LIVE3[1] + 1.0)
        F.figure_line(c[0], 0.0, s1, fade, fresh=0.9 * (s1 < 1), head=s1 < 1)
        F.condense(c[0], t, LIVE3[1] + 0.15, dur=1.0, a=ra[0])

    loop1 = 1.0 - ramp(t, *OFF3)                     # the first loop, until "He questioned"
    loop2 = 1.0 if t >= THREAD3B[0] else 0.0
    # the thread
    if t > THREAD3[0] and loop1 > 0:
        u = ramp(t, *THREAD3)
        F.thread(c[0, 0], c[0, 0] + (c[3, 0] - c[0, 0]) * u, y,
                 loop1 * (1 + 0.8 * flash(t, T_ONES, 0.6)), tip=u < 1)
    if loop2:
        u = ramp(t, *THREAD3B)
        F.thread(c[0, 0], c[0, 0] + (c[3, 0] - c[0, 0]) * u, y,
                 1 + 0.8 * flash(t, T_LAND, 0.6), tip=u < 1)

    # ring 3 recognises: draws the figure, the arc runs back, ring 0 relights
    if t > REC3[0] and t < OFF3[1]:
        s1 = min((t - REC3[0]) / (REC3[1] - REC3[0]), 1.0)
        F.figure_line(c[3], 0.0, s1, loop1, fresh=0.9 * (s1 < 1), head=s1 < 1)
    if t > ARC3[0] and loop1 > 0:
        v = ramp(t, *ARC3)
        F.arc(c[3], c[0], v, loop1 * (1 + 0.8 * flash(t, T_ONES, 0.6)), tip=v < 1)
    if t > T_ONES and loop1 > 0:
        F.figure_line(c[0], 0.0, 1.0, loop1 * (1 + 1.4 * flash(t, T_ONES)), head=False)

    # (b) the trace is relayed ring to ring; each ring keeps a dim copy
    for k, (h0, h1) in enumerate(HOPS3):
        u = (t - h0) / (h1 - h0)
        if 0 < u < 1:
            F.hop(c[k], c[k + 1], u, lift=0.75)
        if u >= 1:
            F.figure_dots(c[k + 1], ra[k + 1])
    # ring 3 traces the relayed dots, reaches back, and the arc falls apart
    if t > TRACE3[0]:
        s1 = min((t - TRACE3[0]) / (TRACE3[1] - TRACE3[0]), 1.0)
        F.figure_line(c[3], 0.0, s1, 1.0, fresh=0.9 * (s1 < 1), head=s1 < 1)
    if ARC3F[0] < t < BREAK3[0]:
        F.arc(c[3], c[0], 0.5 * ramp(t, *ARC3F), 1.0)
    elif BREAK3[0] <= t < BREAK3[1]:
        F.crumble(c[3], c[0], 0.5, (t - BREAK3[0]) / (BREAK3[1] - BREAK3[0]), seed=3)
    # with the thread back, the arc closes the loop and ring 0 relights
    if t > ARC3B[0]:
        v = ramp(t, *ARC3B)
        F.arc(c[3], c[0], v, 1 + 0.8 * flash(t, T_LAND, 0.6), tip=v < 1)
    if t > T_LAND:
        F.figure_line(c[0], 0.0, 1.0, 1 + 1.4 * flash(t, T_LAND), head=False)


# scene 4: the comparison. One chain is really two overlaid: one carries only the dots,
# the other has the thread. On "separates" they come apart into two rows.
S4_START = S3_END
S4_END = 44.4
T_SEP = word_time("separates")                    # 39.10
T_CARRY = word_time("carrying")                   # 39.54
T_REMEM = word_time("remembering")                # 40.96
T_LIVED = word_time("lived")                      # 41.80
ROW = 2.2
SPLIT4 = (T_SEP - 0.05, T_SEP + 0.75)
HOPS4 = [(T_CARRY - 0.05 + 0.33 * k, T_CARRY + 0.55 + 0.33 * k) for k in range(3)]
TRACE4 = (HOPS4[2][1], HOPS4[2][1] + 1.3)
ARC4 = (T_REMEM - 0.1, T_LIVED)
MERGE4 = (43.0, 44.2)
PULSE_P = 1.25                                    # s between thread pulses


def pulses(t, t0, t1, speed=0.55):
    """positions (0..1 along the row) of thread pulses sent every PULSE_P s"""
    out = []
    k0 = int(np.floor((t - t0) / PULSE_P))
    for k in range(max(k0 - 2, 0), k0 + 1):
        tk = t0 + k * PULSE_P
        if tk > t1:
            break
        q = (t - tk) * speed
        if 0 <= q <= 1.2:
            out.append(q)
    return out


def scene4(F):
    t = F.t
    if t < S4_START or t >= S4_END:
        return
    c = SLOTS
    # vertical offsets of the two copies: a faint double image that slowly widens,
    # then the split, then back together
    pre = 0.06 + 0.12 * ramp(t, S4_START + 0.5, T_SEP - 0.2) + 0.03 * np.sin(2 * np.pi * (t - S4_START) / 2.2)
    pre *= ramp(t, S4_START, S4_START + 1.2)
    sep = pre + (ROW - pre) * ramp(t, *SPLIT4)
    sep *= 1.0 - ramp(t, *MERGE4)
    dA, dB = -sep, sep                                # A (top): dots only. B (bottom): thread
    a_each = 0.55 + 0.45 * float(clamp01(sep / 1.0))  # overlapping copies share the light
    if t >= MERGE4[1] - 0.2:
        a_each = 1.0
    off = lambda d: np.array([0.0, d])
    # thread pulses light the dots of each ring they pass through
    ps = pulses(t, S4_START + 0.6, T_SEP - 0.6)
    span = c[3, 0] - c[0, 0]
    glow = np.zeros(4)
    for q in ps:
        glow += 0.7 * np.exp(-(((c[0, 0] + q * span) - c[:, 0]) / 0.6) ** 2)
    for k in range(4):
        for d in (dA, dB):
            F.ring(c[k] + off(d), a_each)
            F.figure_dots(c[k] + off(d), a_each * (1 + glow[k]))
    # what scene 3 left lit fades: ring 0 and ring 3 lines, the arc
    lit_out = 1.0 - ramp(t, S4_START, S4_START + 1.3)
    if lit_out > 0:
        F.figure_line(c[0] + off(dB), 0, 1, lit_out, head=False)
        F.figure_line(c[3] + off(dB), 0, 1, lit_out, head=False)
        F.arc(c[3] + off(dB), c[0] + off(dB), 1.0, lit_out, tip=False)
    # copy B's thread
    thr = 1.0 - ramp(t, *MERGE4) * 0.0
    F.thread(c[0, 0], c[3, 0], dB, thr * (1 + 0.6 * flash(t, T_LIVED, 0.6)), tip=False, pulses=ps)
    # top row: carrying information (dots fly the length of the row, ring 3 traces them)
    for k, (h0, h1) in enumerate(HOPS4):
        u = (t - h0) / (h1 - h0)
        if 0 < u < 1:
            F.hop(c[k] + off(dA), c[k + 1] + off(dA), u, lift=0.6)
    if t > TRACE4[0]:
        s1 = min((t - TRACE4[0]) / (TRACE4[1] - TRACE4[0]), 1.0)
        fo = 1.0 - ramp(t, MERGE4[0], MERGE4[0] + 0.8)
        F.figure_line(c[3] + off(dA), 0.0, s1, fo, fresh=0.9 * (s1 < 1), head=s1 < 1)
    # bottom row: remembering having lived something
    if t > ARC4[0]:
        v = ramp(t, *ARC4)
        fo = 1.0 - ramp(t, MERGE4[0], MERGE4[0] + 0.8)
        F.arc(c[3] + off(dB), c[0] + off(dB), v, fo * (1 + 0.8 * flash(t, T_LIVED, 0.6)), tip=v < 1)
    if t > T_LIVED:
        fo = 1.0 - ramp(t, MERGE4[0], MERGE4[0] + 0.8)
        F.figure_line(c[0] + off(dB), 0.0, 1.0, fo * (1 + 1.4 * flash(t, T_LIVED)), head=False)


# scene 5: skills remain, the thread goes. Then back into ring 0 for the loop.
S5_START = S4_END
T_SKILLS = word_time("skills")                    # 44.64
T_DISAPP = word_time("disappeared")               # 47.08
T_CONTIN = word_time("continuity")                # 48.50
T_LOST = word_time("lost")                        # 50.02
TRACE5 = (T_SKILLS - 0.1, T_SKILLS + 1.25)        # all four heads trace at once
DUST5 = (T_DISAPP - 0.9, T_DISAPP + 0.9)          # the thread breaks into dust
GHOST5 = (T_CONTIN - 0.15, T_CONTIN + 0.25, T_CONTIN + 0.6, T_LOST)
OUT5 = (T_LOST + 0.4, T_LOST + 1.4)               # rings 1-3 go
T_REDRAW = DUR - S_OPEN0 / V_HEAD                 # ring 0's head starts over, as on frame one
V5 = 1.0 / (TRACE5[1] - TRACE5[0])


def scene5(F):
    t = F.t
    if t < S5_START:
        return
    c = SLOTS
    out = 1.0 - ramp(t, *OUT5)
    out0 = 1.0 - ramp(t, OUT5[0] + 0.2, T_REDRAW - 0.1)      # ring 0's contents
    for k in range(4):
        F.ring(c[k], 1.0 if k == 0 else out)
        F.figure_dots(c[k], out0 if k == 0 else out)
    # skills remain: four heads trace together, then keep circling the finished figures
    if t > TRACE5[0]:
        s = (t - TRACE5[0]) * V5
        for k in range(4):
            a = (out0 if k == 0 else out) * (1 - 0.25 * window(t, DUST5[0] - 0.6, DUST5[0], DUST5[1], DUST5[1] + 0.6))
            if s < 1:
                F.figure_line(c[k], 0.0, s, a, fresh=0.9)
            else:
                F.figure_line(c[k], s - 1.0, s, a, fresh=0.7 * a, head=True)
    # the thread, then its dust; a ghost glints once on "continuity"
    thr = 1.0 + 0.7 * ramp(t, DUST5[0] - 1.2, DUST5[0])        # it brightens, then goes
    if t < DUST5[0]:
        F.thread(c[0, 0], c[3, 0], 0.0, thr, tip=False)
    elif t < DUST5[1] + 0.4:
        x = np.linspace(c[0, 0], c[3, 0], 160)
        p = np.stack([x, np.zeros_like(x)], 1)
        F.dust(p, (x - x[0]) / (x[-1] - x[0]), (t - DUST5[0]) / (DUST5[1] - DUST5[0]),
               a=1.4, hw=2.2, base=0.75, seed=5, fall=0.7)
    g = window(t, *GHOST5)
    if g > 0:
        F.thread(c[0, 0], c[3, 0], 0.0, 0.55 * g, tip=False)
    # ring 0 starts over: the same drawing as frame one, so the loop is seamless
    if t > T_REDRAW:
        s1 = (t - T_REDRAW) * V_HEAD
        F.figure_line(c[0], 0.0, s1, 1.0, fresh=0.9, head=True)


def frame(t):
    F = Frame(t)
    scene1(F)
    scene2(F)
    scene3(F)
    scene4(F)
    scene5(F)
    return F.out()


_cache = {}


def _get(t):
    key = round(float(t), 6)
    if key not in _cache:
        if len(_cache) > 8:
            _cache.clear()
        _cache[key] = frame(float(t))
    return _cache[key]


def dots(t):
    return _get(t)[0], 1.0


def lines(t):
    return _get(t)[1]


BEATS = [
    (T_MEMORY, 0.8),          # the figure closes
    (T_CONV, 0.6),            # a new conversation; the record flies over
    (T_SHAPES, 0.5),          # its head follows the dots
    (T_REMEMBERS, 0.4, 0),    # the arc falls apart
    (T_ONES, 1.0),            # loop closes: ring 0 relit
    (T_TRACES, 0.5),          # the relay begins
    (T_LAND, 1.0),            # thread back, loop closes
    (T_SEP, 0.8),             # the split
    (T_LIVED, 0.8),           # bottom row's loop closes
    (T_DISAPP, 0.6, 0),       # the thread turns to dust
    (T_CONTIN, 0.4),          # ghost of the thread
]

CONTACT_T = [0.0, 1.5, 2.7, 4.0, 6.2, 8.0, 11.0, 13.6, 14.4, 16.6, 18.6, 20.6, 21.95, 24.3, 25.6, 27.6, 28.5, 29.6, 30.5, 33.5, 37.0, 39.4, 40.2, 41.9, 43.8, 45.2, 46.6, 47.4, 48.7, 51.0, 52.6, 53.4]
