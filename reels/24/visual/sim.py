"""sim.py: reel 24, Does Your Brain Edit the Present? See brief.md for scenes and beats.

Vocabulary (same look everywhere):
  ring     solid silver ring: the physical moving object (constant velocity, never eased)
  flash    small white disk pulse at the ring centre, leaves a faint pin mark
  seen     dashed, dimmer ring: the percept (a model illustration, never the stimulus)
  window   faint band along the ring's path just after a moment, with end ticks;
           its sparks fly backwards to build the seen ring for that moment

dots(t) -> (array[N,4] x, y, intensity, radius in full-res px, gain). Pure function of t.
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
CX, CY = 540.0, 760.0
R = 56.0           # ring radius, px
BAND = 120.0       # window length along the path, px (same in every scene)
OFF = BAND / 2     # seen-ring offset for continuing motion


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_SAW = word_time("saw")
T_ILLUSION = word_time("illusion")
T_FLASH = word_time("flash")
T_PERCEIVE = word_time("perceive")
T_THEIR = word_time("their")
T_FOLLOWING = word_time("following")
T_EARLIER = word_time("earlier")
T_POST = word_time("postiction")
T_FRAME = word_time("frame")
T_OVERLAP = word_time("overlapping")
T_INST = word_time("instantaneous", after=46.0)
T_NOTICING = word_time("noticing")
T_PHOTO = word_time("photograph")
T_EDITED = word_time("edited")
T_NOW = word_time("now")
T_END = WORDS[-1]["e"]

RNG = np.random.default_rng(24)
ANG = np.linspace(0, 2 * np.pi, 240, endpoint=False)
# dashed ring: 16 dashes, each 50% of its segment
_DA = []
for k in range(16):
    a0 = k * 2 * np.pi / 16
    _DA += list(a0 + np.linspace(0, 0.5 * 2 * np.pi / 16, 9))
DASH = np.array(_DA)
SPARK_A = RNG.uniform(0, 2 * np.pi, 70)
SPARK_D = RNG.uniform(0, 1, 70)       # emission time within the window (0..1)
SPARK_J = RNG.uniform(0, 0.35, 70)    # travel delay jitter


# ---------------------------------------------------------------- helpers
def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    """0 before a, 1 after b, eased."""
    return float(ease((t - a) / (b - a)))


def win(t, a, b, fi=0.6, fo=0.6):
    return ramp(t, a, a + fi) * (1 - ramp(t, b - fo, b))


def edge_env(x):
    """Fade near the frame's left/right edges (intensity only, never position)."""
    return float(ease((x - 40) / 120) * ease((1040 - x) / 120))


class Dots:
    def __init__(self):
        self.parts = []

    def add(self, x, y, i, r):
        x = np.atleast_1d(np.asarray(x, float))
        y = np.broadcast_to(np.asarray(y, float), x.shape)
        i = np.broadcast_to(np.asarray(i, float), x.shape)
        r = np.broadcast_to(np.asarray(r, float), x.shape)
        self.parts.append(np.stack([x, y, i, r], 1))

    def ring(self, cx, cy, inten, s=1.0):
        if inten <= 1e-3:
            return
        self.add(cx + R * s * np.cos(ANG), cy + R * s * np.sin(ANG), 0.24 * inten, 1.3 * s)

    def seen(self, cx, cy, inten, s=1.0):
        if inten <= 1e-3:
            return
        self.add(cx + R * s * np.cos(DASH), cy + R * s * np.sin(DASH), 0.17 * inten, 1.0 * s)

    def flash(self, cx, cy, age, s=1.0, pin=1.0):
        """age: seconds since the flash frame (<0: nothing)."""
        if age < 0:
            return
        pulse = np.exp(-age / 0.22)
        if pulse > 0.01:
            rr = np.array([0, 2.5, 2.5, 2.5, 2.5, 5, 5, 5, 5, 5, 5])
            aa = np.array([0, 0, 1.57, 3.14, 4.71, 0, 1.05, 2.1, 3.14, 4.19, 5.24])
            self.add(cx + rr * s * np.cos(aa), cy + rr * s * np.sin(aa), 0.9 * pulse, 3.0 * s)
            self.add([cx], [cy], 3.0 * pulse, 9.0 * s)
        # pin mark
        self.add([cx], [cy], 0.7 * pin * ease(age / 0.3), 1.8 * s)

    def track(self, y, inten, x0=0, x1=W):
        if inten <= 1e-3:
            return
        xs = np.arange(x0, x1, 7.0)
        self.add(xs, y, 0.05 * inten, 0.6)

    def out(self):
        if not self.parts:
            return np.zeros((1, 4))
        return np.concatenate(self.parts, 0)


def pass_x(t, tf, v, mode="go"):
    """Ring x for a pass flashing at x=CX at time tf. Linear in t (never eased)."""
    d = t - tf
    if d <= 0 or mode == "go":
        return CX + v * d
    if mode == "stop":
        return CX
    return CX - v * d


def smear(D, t, y, tf, v, mode, tw, inten):
    """Window: faint long-exposure copies of the ring over [tf, tf+tw], up to now,
    with two small ticks under the track marking its ends."""
    if inten <= 1e-3:
        return
    n = 0 if mode == "stop" else 8
    for i in range(n + 1):
        ti = tf + tw * i / max(n, 1)
        if ti > t:
            break
        D.ring(pass_x(ti, tf, v, mode), y, 0.22 * inten)
    xa, xb = CX, pass_x(min(t, tf + tw), tf, v, mode)
    ty = np.linspace(R + 12, R + 30, 10)
    for xx in (xa, xb):
        D.add(np.full_like(ty, xx), y + ty, 0.12 * inten, 0.8)


def trace(D, t, y, mode, t0, inten):
    """Timeline trace drawn left to right from t0: identical approach, then the future."""
    if inten <= 1e-3 or t < t0:
        return
    pr = ease((t - t0) / 2.2)
    xs = np.arange(120.0, CX, 2.5)
    xs = xs[xs <= 120 + (CX - 120) * min(1.0, pr * 1.6)]
    D.add(xs, y, 0.07 * inten, 0.8)
    q = ramp(pr, 0.62, 1.0)
    if q > 0 and mode != "stop":
        sgn = MODE_SIGN[mode]
        xs = CX + sgn * np.arange(0, BAND * q, 2.5)
        D.add(xs, y - 3 * sgn, 0.16 * inten, 0.9)


MODE_SIGN = {"go": 1.0, "stop": 0.0, "back": -1.0}


def trial(D, t, y, tf, v, mode, k, spark_t0=None, seen_t0=None, click=None):
    """One trial: ring pass flashing at (CX, y) at tf, then its future `mode`.
    spark_t0: when the window's sparks start flying back (None: no window).
    seen_t0: fade the seen ring in directly from this time (no sparks)."""
    tw = BAND / v
    x = pass_x(t, tf, v, mode)
    fade = 1.0 if mode == "go" else 1 - ramp(t, tf + tw + 1.0, tf + tw + 2.2)
    D.ring(x, y, k * edge_env(x) * fade)
    D.flash(CX, y, t - tf, pin=k)
    seen_x = CX + MODE_SIGN[mode] * OFF
    pop = 1.0
    if click is not None and t > click:
        pop = 1 + 1.2 * np.exp(-(t - click) / 0.35)
    if seen_t0 is not None:
        D.seen(seen_x, y, k * ramp(t, seen_t0, seen_t0 + 1.0) * pop)
    if spark_t0 is None or t < tf:
        return
    # window band grows with the ring, holds, fades once its sparks have left
    D_in = k * ramp(t, tf, tf + 0.15) * (1 - ramp(t, spark_t0 + 1.4, spark_t0 + 2.4))
    smear(D, t, y, tf, v, mode, tw, D_in)
    # sparks: picked up from the ring during the window, then flown back
    te = tf + SPARK_D * tw
    ts = spark_t0 + SPARK_J
    alive = t >= te
    if not alive.any():
        return
    ex = np.array([pass_x(a, tf, v, mode) for a in te]) + R * np.cos(SPARK_A)
    ey = y + R * np.sin(SPARK_A)
    tx = seen_x + R * np.cos(SPARK_A)
    for lag, w in ((0.0, 1.0), (0.05, 0.5), (0.10, 0.25), (0.15, 0.12)):
        pr = ease((t - lag - ts) / 1.3)
        flying = (pr > 0) & (pr < 1)
        xs = ex + (tx - ex) * pr
        inten = np.where(flying, 0.55, np.where(pr <= 0, 0.30, 0.0)) * w * k
        m = alive & (inten > 0)
        if lag > 0:
            m &= flying
        if m.any():
            D.add(xs[m], ey[m], inten[m], 1.1)
    arrived = float(np.mean(ease((t - ts) / 1.3) >= 0.999)) if t > spark_t0 else 0.0
    got = ramp(arrived, 0.0, 1.0)
    D.seen(seen_x, y, k * got * pop)


# ---------------------------------------------------------------- scenes
S1_PASSES = [(T_SAW, 140.0), (7.9, 200.0), (T_ILLUSION, 200.0)]
S2_V = 200.0
S3_V = 120.0
S3_MODES = (("go", CY - 200), ("stop", CY), ("back", CY + 200))


def scene12(t, D):
    k = 1 - ramp(t, 20.3, 21.4)
    for tf, v in S1_PASSES:
        x = pass_x(t, tf, v)
        D.ring(x, CY, edge_env(x))
        if t >= tf:
            D.flash(CX, CY, t - tf, pin=1 - ramp(t, tf + 2.0, tf + 3.2))
    if t > 13.0:
        trial(D, t, CY, T_FLASH, S2_V, "go", k, seen_t0=T_PERCEIVE)


def scene3(t, D, k):
    for mode, y in S3_MODES:
        trial(D, t, y, T_FOLLOWING, S3_V, mode, k, spark_t0=T_FOLLOWING + BAND / S3_V + 0.15, click=T_POST)
        trace(D, t, y, mode, 29.6, k)


def tracks(t, D):
    split = ramp(t, T_THEIR, T_THEIR + 1.6)
    out = 1 - ramp(t, 34.0, 35.5)
    D.track(CY, 1 - ramp(t, 34.3, 35.6))
    if split > 0:
        D.track(CY - 200 * split, split * out)
        D.track(CY + 200 * split, split * out)


# ---------------------------------------------------------------- scenes 4-5
V4 = 120.0               # world px per u-second; window = BAND / V4 = 1.0 u
TW4 = BAND / V4
TRAVEL = 0.6
DLAG = (TW4 + 0.1 + 0.25 + TRAVEL) * V4 - OFF   # where a finished percept lands, behind the ring
LEAD = 700.0
SNAP_DT = 1.0
WIN_DT = 0.5
SP4 = 32
_tt = np.linspace(0, DUR, 4001)
_rate = 1 - 0.7 * ease((_tt - T_END + 1.4) / 3.2)
_U = np.concatenate([[0], np.cumsum((_rate[1:] + _rate[:-1]) / 2 * np.diff(_tt))])


def u_of(t):
    return float(np.interp(t, _tt, _U))


def scene45(t, D):
    u = u_of(t)
    S = 1 - 0.25 * ramp(t, 34.5, 37.5)
    k4 = ramp(t, 34.3, 35.6)
    glob = 1 - 0.5 * ramp(t, T_END - 0.5, DUR)
    scaff = min(1.0, (1 - ramp(t, T_NOTICING, T_NOTICING + 1.8)) + ramp(t, 59.0, 61.0))
    winon = scaff * (1 - ramp(t, T_END - 0.8, T_END + 0.9))
    rx = V4 * u
    row = ramp(t, 38.4, 40.2)
    YT, YB = CY - 90 * row, CY + 90 * row

    def sx(wx):
        return LEAD + (wx - rx) * S

    # scrolling track (world-fixed dots)
    wx0 = rx - (LEAD + 40) / S
    xs = np.arange(np.floor(wx0 / 7) * 7, rx + (W - LEAD + 40) / S, 7.0)
    D.add(sx(xs), YT, 0.05 * k4 * glob, 0.6)
    D.add(sx(xs), YB, 0.03 * row * glob, 0.6)
    # the moving ring
    D.ring(LEAD, YT, k4 * scaff * glob, S)
    # snapshots: one per SNAP_DT once "frame" is said
    for kk in range(int(np.ceil((u - 9) / SNAP_DT)), int(np.floor(u / SNAP_DT)) + 1):
        us = kk * SNAP_DT
        if us < T_FRAME:
            continue
        x = sx(V4 * us)
        if x < -60:
            continue
        age = u - us
        birth = ramp(age, 0, 0.12) * (1 + 1.2 * np.exp(-age / 0.25))
        D.ring(x, YT, 0.28 * birth * edge_env(x) * scaff * glob, S)
    # overlapping windows, each building a percept slightly behind the ring
    for kk in range(int(np.ceil((u - 5) / WIN_DT)), int(np.floor(u / WIN_DT)) + 1):
        uk = kk * WIN_DT
        if uk < T_OVERLAP:
            continue
        age = u - uk
        xk = V4 * uk
        # long-exposure smear of the window, fading after its sparks leave
        sm = winon * glob * ramp(age, 0, 0.1) * (1 - ramp(age, TW4 + 0.3, TW4 + 1.0))
        if sm > 1e-3:
            for i in range(6):
                ui = uk + TW4 * i / 5
                if ui > u:
                    break
                D.ring(sx(V4 * ui), YT, 0.07 * sm, S)
        # sparks
        rng = np.random.default_rng(1000 + kk)
        A = rng.uniform(0, 2 * np.pi, SP4)
        te = uk + rng.uniform(0, 1, SP4) * TW4
        ts = uk + TW4 + 0.1 + rng.uniform(0, 0.25, SP4)
        alive = u >= te
        ex = sx(V4 * te) + R * S * np.cos(A)
        ey = YT + R * S * np.sin(A)
        ty = YB + R * S * np.sin(A)
        tx = sx(xk + OFF) + R * S * np.cos(A)
        for lag, w in ((0.0, 1.0), (0.05, 0.45), (0.10, 0.2)):
            pr = ease((u - lag - ts) / TRAVEL)
            flying = (pr > 0) & (pr < 1)
            inten = np.where(flying, 0.5, np.where(pr <= 0, 0.22, 0.0)) * w * winon * glob
            m = alive & (inten > 0)
            if lag > 0:
                m &= flying
            if m.any():
                D.add((ex + (tx - ex) * pr)[m], (ey + (ty - ey) * pr)[m], inten[m], 1.0)
        got = float(np.mean(ease((u - ts) / TRAVEL) >= 0.999))
        life = 1 - ramp(age, 3.0, 4.5)
        x = sx(xk + OFF)
        D.seen(x, YB, 0.8 * got * life * edge_env(x) * winon * glob, S)
    # the finished, continuous "now"
    pop = 1 + 0.8 * np.exp(-max(0.0, t - T_NOW) / 0.4) * (t > T_NOW)
    D.seen(LEAD - DLAG * S, YB, ramp(t, 50.5, 53.0) * pop * glob, S)
    # photograph: one moment frozen bright, then left behind
    if t > T_PHOTO:
        xp = sx(V4 * u_of(T_PHOTO) - DLAG)
        age = t - T_PHOTO
        f = np.exp(-age / 1.2) * edge_env(xp)
        D.ring(xp, YB, 1.4 * f * glob, S)
        D.flash(xp, YB, age, S, pin=f)


def dots(t):
    D = Dots()
    tracks(t, D)
    if t < 21.5:
        scene12(t, D)
    if 21.0 < t < 36.0:
        scene3(t, D, 1 - ramp(t, 34.0, 35.5))
    if t > 34.0:
        scene45(t, D)
    return D.out(), 1.0


CONTACT_T = [34.5, 35.5, 37.0, 38.5, 40.5, 41.5, 43.0, 45.0, 47.0, 50.0, 52.5, 54.5, 56.95, 58.0, 60.5, 62.5, 65.4, 67.8, 69.5, 71.1]
