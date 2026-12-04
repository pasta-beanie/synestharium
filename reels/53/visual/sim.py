"""sim.py: reel 53, Who Owns the Information Inside Your Brain? See brief.md for scenes.

Vocabulary (same look everywhere):
  ring   thin bright circle with gaps (gates) that open and close: the person's boundary
  flow   soft streaks swirling inside the ring: private activity
  scan   a fine horizontal line sweeping down through the ring: the recording
  data   small evenly spaced bright dots in single file: recorded samples
  row    rounded dashes whose lengths are word lengths: a sentence, a written record

World units are full-size px; camera: screen = (540, SY) + (world - (540, CY)) * Z.
Pure function of t and fixed seeds. dots(t) -> (array[N,4], gain); lines(t) -> array[M,6].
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
RNG = np.random.default_rng(53)
SCALE = 0.64                      # main layout zoom (Ben's default)

MX, MY, R = 540.0, 720.0, 300.0   # ring centre and radius (world)
ROW_Y = 1230.0                    # output / record row
IN_Y = 230.0                      # input row
CW, GW = 13.0, 16.0               # dash width per character, gap between words (world)


# ---------------------------------------------------------------- helpers
def ss(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def track(keys, t):
    """Eased keyframes [(t, v), ...]: holds outside, smoothstep between consecutive keys."""
    t = np.asarray(t, float)
    out = np.full(t.shape, float(keys[0][1]))
    for (a, va), (b, vb) in zip(keys, keys[1:]):
        u = ss((t - a) / (b - a)) if b > a else (t >= a).astype(float)
        out = np.where(t >= a, va + (vb - va) * u, out)
    return out


def lin(keys, t):
    """Linear keyframes (for write heads: constant speed)."""
    ks = np.array(keys, float)
    return np.interp(t, ks[:, 0], ks[:, 1])


def bump(t, tc, amp=1.0, rise=0.08, fall=0.8):
    t = np.asarray(t, float)
    up = ss((t - (tc - rise)) / max(rise, 1e-6))
    return amp * np.where(t < tc, up, np.exp(-(t - tc) / fall))


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_SENT = word_time("sentence")
T_END = WORDS[-1]["e"]


# ---------------------------------------------------------------- camera
CAM_Z = [(0, 0.78), (3.3, 0.78), (4.8, SCALE), (28.4, SCALE), (30.4, 0.8), (35.6, 0.8), (37.6, SCALE), (53.7, SCALE), (55.7, 0.78)]
CAM_CY = [(0, 825.0), (3.3, 825.0), (4.8, 800.0), (28.4, 800.0), (30.4, 720.0), (35.6, 720.0), (37.6, 1000.0), (53.7, 1000.0), (55.7, 825.0)]
CAM_SY = [(0, 960.0), (3.3, 960.0), (4.8, 800.0), (28.4, 800.0), (30.4, 770.0), (35.6, 770.0), (37.6, 800.0), (53.7, 800.0), (55.7, 960.0)]


def camera(t):
    return float(track(CAM_Z, t)), float(track(CAM_CY, t)), float(track(CAM_SY, t))


def to_screen(x, y, cam):
    z, cy, sy = cam
    return 540.0 + (np.asarray(x) - 540.0) * z, sy + (np.asarray(y) - cy) * z


def seg_lines(X, Y, I, hw):
    """Polyline(s) -> flat-ended capsules. X, Y, I: (..., n) arrays."""
    X, Y, I = np.atleast_2d(X), np.atleast_2d(Y), np.atleast_2d(I)
    x0, y0, x1, y1 = X[:, :-1], Y[:, :-1], X[:, 1:], Y[:, 1:]
    ii = np.minimum(I[:, :-1], I[:, 1:])
    hw = np.broadcast_to(np.asarray(hw, float), ii.shape)
    out = np.stack([x0, y0, x1, y1, ii, -np.abs(hw)], -1).reshape(-1, 6)
    return out[out[:, 4] > 2e-3]


# ---------------------------------------------------------------- ring + gates
GATE_A = {"bottom": np.pi / 2, "top": -np.pi / 2, "left": np.pi, "right": 0.0}
GATES = {
    "bottom": [(0, 1.0)],
    "top": [(0, 0.0)],
    "left": [(0, 0.0)],
    "right": [(0, 0.0)],
}
RING_I = [(0, 0.9)]
NRING = 420


def draw_ring(t, cam, L, D, cx=MX, cy=MY, r=R, gates=None, inten=None, prog=1.0, a0=-np.pi / 2):
    gates = GATES if gates is None else gates
    inten = float(track(RING_I, t)) if inten is None else inten
    if prog <= 1e-3 or inten <= 1e-3:
        return
    n = max(3, int(NRING * prog) + 1)
    th = a0 + np.linspace(0, prog * TAU, n)
    m = np.ones_like(th)
    for name, keys in gates.items():
        g = float(track(keys, t))
        if g <= 1e-3:
            continue
        hg = 0.13 * g
        d = np.abs((th - GATE_A[name] + np.pi) % TAU - np.pi)
        m = m * ss((d - hg) / 0.025)
        for s in (-1, 1):                       # door posts
            a = GATE_A[name] + s * (hg + 0.012)
            X, Y = to_screen(cx + r * np.cos(a), cy + r * np.sin(a), cam)
            D.append([X, Y, 0.9 * g * inten, 2.6])
    X, Y = to_screen(cx + r * np.cos(th), cy + r * np.sin(th), cam)
    L.append(seg_lines(X, Y, inten * m, 1.6 * cam[0] / SCALE))


# ---------------------------------------------------------------- flow
NP = 900
P_R0 = R * 0.9 * np.sqrt(RNG.uniform(0.02, 1.0, NP))
P_TH = RNG.uniform(0, TAU, NP)
P_OM = TAU / 13.0 * (1.35 - 0.75 * P_R0 / R) * RNG.uniform(0.85, 1.15, NP)
P_I = RNG.uniform(0.16, 0.46, NP)
TRAIL = 0.5                       # s of trail per streak
P_F = RNG.uniform(0.6, 1.8, (NP, 4))           # turbulence frequencies
P_PH = RNG.uniform(0, TAU, (NP, 4))
TURB = [(0, 0.0)]


def flow_pos(t):
    """(NP,) x, y world at time t (scalar)."""
    th = P_TH + P_OM * t
    x = P_R0 * np.cos(th)
    y = P_R0 * np.sin(th)
    wx = 24 * np.sin(0.013 * y + 0.45 * t) + 14 * np.sin(0.021 * (x + y) - 0.31 * t)
    wy = 24 * np.sin(0.012 * x - 0.40 * t + 1.3) + 14 * np.sin(0.019 * (x - y) + 0.35 * t)
    x, y = x + wx, y + wy
    tu = float(track(TURB, t))
    if tu > 1e-3:
        x = x + tu * 42 * (np.sin(P_F[:, 0] * 3.1 * t + P_PH[:, 0]) + 0.6 * np.sin(P_F[:, 1] * 5.3 * t + P_PH[:, 1]))
        y = y + tu * 42 * (np.sin(P_F[:, 2] * 3.3 * t + P_PH[:, 2]) + 0.6 * np.sin(P_F[:, 3] * 4.9 * t + P_PH[:, 3]))
    rr = np.hypot(x, y) + 1e-6
    rmax, k = R * 0.94, R * 0.72
    rn = np.where(rr < k, rr, k + (rmax - k) * np.tanh((rr - k) / (rmax - k)))
    cw = float(track(CHAMBER_W, t))
    if cw > 1e-3:                                   # pushed out of the inner chamber
        r0 = RC + 26
        rn = rn + cw * (r0 + rn * (rmax - r0) / rmax - rn)
    return MX + x * rn / rr, MY + y * rn / rr


FLOW_GAIN = [(0, 1.35), (3.3, 1.35), (4.8, 1.0), (53.7, 1.0), (55.7, 1.35)]


def draw_flow(t, cam, L, D, sweeps):
    ps = [flow_pos(t - TRAIL * k / 4) for k in (4, 3, 2, 1, 0)]
    p2 = ps[-1]
    boost = np.zeros(NP)
    for ys, si in sweeps:
        boost += si * np.exp(-((p2[1] - ys) / 16.0) ** 2)
    tu = float(track(TURB, t - 0.25))
    I = P_I * (float(track(FLOW_GAIN, t)) + flow_bump(t) + 2.4 * boost) / (1.0 + 2.2 * tu)
    cw = float(track(CHAMBER_W, t))
    if cw > 1e-3:                                   # the flow brightens where it slides past the chamber
        rr = np.hypot(p2[0] - MX, p2[1] - MY)
        I = I * (1 + cw * chamber_glow(t) * 2.5 * np.exp(-((rr - RC - 26) / 22) ** 2))
    X = np.stack([p[0] for p in ps], -1)
    Y = np.stack([p[1] for p in ps], -1)
    X, Y = to_screen(X, Y, cam)
    Ii = I[:, None] * np.array([0.0, 0.3, 0.6, 0.85, 1.0])[None]
    L.append(seg_lines(X, Y, Ii, 1.1))
    hot = boost > 0.35
    if hot.any():
        hx, hy = to_screen(p2[0][hot], p2[1][hot], cam)
        for a, b, c in zip(hx, hy, boost[hot]):
            D.append([a, b, 0.9 * c, 1.8])


# ---------------------------------------------------------------- scan line
SWEEP_D = 1.8
SWEEPS = [(-0.75, SWEEP_D), (1.05, SWEEP_D),            # hook: t=0 is mid-sweep
          (7.15, 1.9)]                                  # scene 2: the decode


def scan_state(t):
    """[(ys, intensity)] for the sweeps active at t."""
    out = []
    for t0, d in SWEEPS:
        u = (t - t0) / d
        if 0.0 <= u <= 1.0:
            ys = MY - R - 25 + (2 * R + 50) * u
            out.append((ys, float(ss(u / 0.07) * ss((1 - u) / 0.07))))
    return out


def draw_scan(t, cam, L, sweeps):
    xs = np.linspace(MX - R - 70, MX + R + 70, 33)
    e = 1 - np.abs(np.linspace(-1, 1, 33)) ** 3
    for ys, i in sweeps:
        X, Y = to_screen(xs, np.full_like(xs, ys), cam)
        L.append(seg_lines(X, Y, 0.55 * i * e, 0.9))


# ---------------------------------------------------------------- rows
def row_dashes(lengths, cx=540.0):
    w = np.array(lengths, float) * CW
    total = w.sum() + GW * (len(w) - 1)
    x0 = cx - total / 2 + np.concatenate([[0], np.cumsum(w[:-1] + GW)])
    return np.stack([x0, x0 + w], -1), cx - total / 2, cx + total / 2


HOOK = row_dashes([4, 5, 4, 3, 6, 7, 6, 8])            # Your brain scan can become someone else's sentence
HEARD = row_dashes([1, 5, 4, 2, 8, 7, 3])               # I don't have my driver's license yet
DECODED_L = [3, 3, 3, 4, 7, 2, 5, 2, 5, 3]             # She has not even started to learn to drive yet
DECODED = row_dashes(DECODED_L)
ROW_RNG = np.random.default_rng(531)
SCAT = ROW_RNG.normal(0, 1, (64, 2))                    # scatter offsets for dash samples


class Row:
    """A written line. prog_keys: write progress (linear); alpha_keys: eased.
    dash_fn(t) may replace the static dashes (training passes)."""

    def __init__(self, dashes, y, prog_keys, alpha_keys, cut_keys=None, glow=None,
                 scatter=None, dash_fn=None):
        self.d, self.x0, self.x1 = dashes
        self.y, self.pk, self.ak = y, prog_keys, alpha_keys
        self.ck, self.glow, self.sk, self.dash_fn = cut_keys, glow, scatter, dash_fn

    def prog(self, t):
        return float(lin(self.pk, t))

    def head(self, t):
        return self.x0 + (self.x1 - self.x0) * self.prog(t)

    def cut(self, t):
        return -1e9 if self.ck is None else self.x0 - 1 + (self.x1 - self.x0 + 2) * float(lin(self.ck, t))

    def draw(self, t, cam, L, D):
        a = float(track(self.ak, t)) + (self.glow(t) if self.glow else 0.0)
        if a <= 1e-3:
            return
        dashes, dy = (self.d, np.zeros(len(self.d))) if self.dash_fn is None else self.dash_fn(t)
        xh, xc = self.head(t), self.cut(t)
        sc = float(track(self.sk, t)) if self.sk else 0.0
        z = cam[0]
        for k, (a0, a1) in enumerate(dashes):
            lo, hi = max(a0, xc), min(a1, xh)
            if hi <= lo:
                continue
            y = self.y + dy[k]
            if sc < 0.999:
                X, Y = to_screen(np.array([lo, hi]), np.array([y, y]), cam)
                L.append(np.array([[X[0], Y[0], X[1], Y[1], 0.95 * a * (1 - sc), 5.0 * z]]))
            if sc > 1e-3:                                   # scattered: dash breaks into dots
                n = max(2, int((hi - lo) / 9))
                xs = np.linspace(lo, hi, n)
                o = SCAT[(np.arange(n) + 7 * k) % 64]
                wob = np.sin(t * 9.0 + np.arange(n) * 1.7 + k)
                X, Y = to_screen(xs + sc * (o[:, 0] * 26 + 6 * wob), y + sc * (o[:, 1] * 34 + 6 * wob), cam)
                for u, v in zip(X, Y):
                    D.append([u, v, 0.95 * a * sc, 2.4])
        p = self.prog(t)
        if 0.0 < p < 1.0:
            X, Y = to_screen(xh, self.y, cam)
            D.append([float(X), float(Y), 1.5 * a, 3.6])


T_IN = word_time("in")                 # 4.76
T_JERRY = word_time("jerry")           # 6.52
T_RECON = word_time("reconstructed")   # 7.66
T_MEANING = word_time("meaning")       # 9.22
T_STORIES = word_time("stories")       # 13.14
T_PERSON = word_time("person")         # 18.82
T_COOP = word_time("cooperation")      # 21.18
T_DECODING = word_time("decoding")     # 22.88
T_NOT = word_time("not", after=24.0)   # 25.42
T_PRIVATE = word_time("private")       # 27.20

HOOK_ROW = Row(HOOK, ROW_Y, [(0, 0.38), (T_SENT + 0.25, 1.0)], [(0, 1.0), (3.5, 1.0), (4.6, 0.0)])

# scene 2: heard sentence at the top, dissolves into the top gate
T_DISS = T_JERRY - 0.05
IN_ROW = Row(HEARD, IN_Y, [(T_IN, 0.0), (T_IN + 1.45, 1.0)], [(0, 1.0)],
             cut_keys=[(T_DISS, 0.0), (T_DISS + 0.6, 1.0)])
IN_GHOST = Row(HEARD, IN_Y, [(0, 1.0)], [(T_DISS, 0.0), (T_DISS + 0.8, 0.16), (14.2, 0.16), (15.0, 0.0)],
               glow=lambda t: float(bump(t, T_STORIES + 0.05, 0.75, 0.25, 0.7)))


# scene 2 + 3: the decoded row, rewritten by training passes
PASS_T = [15.5, 16.2, 16.9, 17.6, 18.3]
PASS_D = 0.6
PASS_C = [0.0, 0.4, 0.65, 0.85, 1.0]
PASS_N = ROW_RNG.normal(0, 1, (len(PASS_T), len(DECODED_L), 2))


def decoded_dashes(t):
    k = int(np.searchsorted(PASS_T, t, side="right")) - 1
    if k < 0:
        return DECODED[0], np.zeros(len(DECODED_L))
    c = PASS_C[k]
    lens = np.array(DECODED_L, float) * np.clip(1 + 0.75 * (1 - c) * PASS_N[k, :, 0], 0.25, 3)
    d, _, _ = row_dashes(lens)
    return d, (1 - c) * 22 * PASS_N[k, :, 1]


_dp = [(0, 0.0), (T_RECON, 0.0), (T_MEANING + 0.08, 1.0), (PASS_T[0] - 0.01, 1.0)]
for _t in PASS_T:
    _dp += [(_t, 0.0), (_t + PASS_D, 1.0)]
_dp += [(T_COOP + 0.25, 1.0), (T_COOP + 0.26, 0.0), (T_DECODING - 0.05, 1.0)]
OUT_ROW = Row(DECODED, ROW_Y, _dp,
              [(0, 1.0), (14.6, 1.0), (15.2, 0.0), (15.45, 1.0), (T_NOT + 0.6, 1.0), (T_NOT + 1.8, 0.0)],
              glow=lambda t: float(bump(t, T_STORIES + 0.05, 0.6, 0.25, 0.7) + bump(t, T_PERSON + 0.1, 0.7, 0.05, 0.6)
                                  + bump(t, T_DECODING + 0.02, 0.6, 0.05, 0.6)),
              scatter=[(0, 0.0), (T_COOP, 0.0), (T_COOP + 0.45, 1.0), (T_DECODING - 0.12, 1.0), (T_DECODING + 0.05, 0.0)],
              dash_fn=decoded_dashes)


# ---------------------------------------------------------------- streams
def bezier(p0, c, p1, n=48):
    u = np.linspace(0, 1, n)[:, None]
    return (1 - u) ** 2 * p0 + 2 * (1 - u) * u * c + u ** 2 * p1


V = 380.0


def draw_stream(t, cam, D, path, emit_keys, v=V, spacing=17.0, inten=1.25, rad=2.6):
    seg = np.hypot(*np.diff(path, axis=0).T)
    cum = np.concatenate([[0], np.cumsum(seg)])
    Ltot = cum[-1]
    dt = spacing / v
    k1 = np.floor(t / dt)
    k0 = np.floor((t - Ltot / v) / dt)
    te = np.arange(k0, k1 + 1) * dt
    s = v * (t - te)
    ok = (s >= 0) & (s <= Ltot)
    te, s = te[ok], s[ok]
    e = track(emit_keys, te)
    keep = e > 1e-3
    te, s, e = te[keep], s[keep], e[keep]
    if len(s) == 0:
        return
    x = np.interp(s, cum, path[:, 0])
    y = np.interp(s, cum, path[:, 1])
    X, Y = to_screen(x, y, cam)
    for a, b, c in zip(X, Y, e):
        D.append([a, b, inten * c, rad])


OUT_EMIT = [(0, 1.0), (T_SENT + 0.05, 1.0), (T_SENT + 0.25, 0.0),
            (T_RECON - 0.6, 0.0), (T_RECON - 0.5, 1.0), (T_MEANING - 0.45, 1.0), (T_MEANING - 0.35, 0.0),
            (15.05, 0.0), (15.15, 1.0), (18.35, 1.0), (18.45, 0.0),
            (T_COOP - 0.2, 0.0), (T_COOP - 0.1, 1.0), (T_DECODING - 0.5, 1.0), (T_DECODING - 0.4, 0.0),
            (T_NOT - 0.9, 0.0), (T_NOT - 0.8, 1.0), (T_NOT - 0.02, 1.0), (T_NOT, 0.0)]


def out_path(t, row):
    g = np.array([MX, MY + R - 4])
    h = np.array([row.head(t), row.y - 6])
    return bezier(g, np.array([MX, (g[1] + h[1]) / 2 + 20]), h)


# heard sentence -> top gate -> into the flow
_hd = []
for a0, a1 in HEARD[0]:
    _hd += list(np.arange(a0 + 3, a1, 10.0))
IN_X = np.array(_hd)
IN_T0 = T_DISS + 0.6 * (IN_X - HEARD[1]) / (HEARD[2] - HEARD[1])
IN_END = np.stack([MX + ROW_RNG.uniform(-170, 170, len(IN_X)), MY + ROW_RNG.uniform(-170, 60, len(IN_X))], -1)


def draw_heard(t, cam, D):
    if t < T_DISS or t > T_DISS + 3.5:
        return
    gate = np.array([MX, MY - R + 2])
    for x0, t0, e in zip(IN_X, IN_T0, IN_END):
        if t < t0:
            continue
        p1 = bezier(np.array([x0, IN_Y]), np.array([0.5 * (x0 + MX), IN_Y + 120]), gate, 24)
        p2 = bezier(gate, np.array([MX, MY - R + 110]), e, 24)
        path = np.concatenate([p1, p2[1:]])
        seg = np.hypot(*np.diff(path, axis=0).T)
        cum = np.concatenate([[0], np.cumsum(seg)])
        sd = V * (t - t0)
        if sd > cum[-1]:
            continue
        f = 1.0 - ss((sd - cum[len(p1) - 1]) / (cum[-1] - cum[len(p1) - 1]))
        X, Y = to_screen(np.interp(sd, cum, path[:, 0]), np.interp(sd, cum, path[:, 1]), cam)
        D.append([float(X), float(Y), 1.25 * f, 2.6])


# ---------------------------------------------------------------- scene 2-3 tracks
GATES["top"] = [(0, 0.0), (T_DISS - 0.4, 0.0), (T_DISS + 0.1, 1.0), (T_DISS + 1.9, 1.0), (T_DISS + 2.4, 0.0)]
GATES["bottom"] = [(0, 1.0), (T_NOT - 0.05, 1.0), (T_NOT + 0.1, 0.0)]
RING_I[:] = [(0, 0.9), (T_NOT - 0.05, 0.9), (T_NOT + 0.1, 1.5), (T_NOT + 1.0, 1.05)]
SWEEPS += [(t0 - 0.5, 0.7) for t0 in PASS_T]
SWEEPS += [(T_COOP - 0.25, 1.05), (T_COOP + 0.85, 1.05), (T_NOT - 1.0, 1.7)]
TURB[:] = [(0, 0.0), (T_COOP - 0.1, 0.0), (T_COOP + 0.4, 1.0), (T_DECODING - 0.3, 1.0), (T_DECODING + 0.05, 0.0)]


def flow_bump(t):
    return float(bump(t, T_DISS + 1.2, 0.6, 0.4, 1.2) + bump(t, T_PRIVATE + 0.2, 0.7, 0.5, 1.2))


# ---------------------------------------------------------------- scene 4: the chamber
T_MURA = word_time("murakami")          # 29.58
T_PROCESS = word_time("process")        # 31.82
T_INSPECT = word_time("inspect")        # 34.24
RC = 105.0
CH_CLOSE = T_MURA + 0.85
CHAMBER_P = [(0, 0.0), (T_MURA, 0.0), (CH_CLOSE, 1.0), (35.5, 1.0), (36.3, 0.0)]
CHAMBER_W = [(0, 0.0), (T_MURA - 0.2, 0.0), (CH_CLOSE + 0.3, 1.0), (35.4, 1.0), (36.6, 0.0)]
CH_GATES = {"left": [(0, 0.0), (T_PROCESS - 0.6, 0.0), (T_PROCESS - 0.3, 0.55), (34.9, 0.55), (35.2, 0.0)],
            "right": [(0, 0.0), (T_PROCESS + 0.6, 0.0), (T_PROCESS + 0.9, 0.55), (35.6, 0.55), (35.9, 0.0)]}
GATES["left"] = [(0, 0.0), (30.0, 0.0), (30.35, 1.0), (35.3, 1.0), (35.7, 0.0)]
GATES["right"] = [(0, 0.0), (32.0, 0.0), (32.35, 1.0), (36.1, 1.0), (36.5, 0.0)]
V_F = 520.0


def chamber_glow(t):
    return float(0.35 + bump(t, CH_CLOSE, 0.8, 0.1, 0.8) + bump(t, T_INSPECT + 0.05, 1.3, 0.25, 0.9))


def _foreign_path():
    a = np.pi + np.arange(6) * (TAU * 2 / 5)            # pentagram {5/2}, closes on its start
    star = np.stack([MX + 0.8 * RC * np.cos(a), MY + 0.8 * RC * np.sin(a)], -1)
    pts = [np.array([MX - 760, MY]), np.array([MX - RC, MY])] + list(star) + [np.array([MX + RC, MY]),
                                                                               np.array([MX + 760, MY])]
    out = []
    for p0, p1 in zip(pts[:-1], pts[1:]):
        n = max(2, int(np.hypot(*(p1 - p0)) / 6))
        u = np.linspace(0, 1, n, endpoint=False)[:, None]
        out.append(p0 + (p1 - p0) * u)
    out.append(pts[-1][None])
    return np.concatenate(out)


FOREIGN_PATH = _foreign_path()
F_EMIT = [(0, 0.0), (T_PROCESS - 1.45, 0.0), (T_PROCESS - 1.35, 1.0), (T_PROCESS + 0.9, 1.0), (T_PROCESS + 1.0, 0.0)]


def draw_chamber(t, cam, L, D):
    p = float(track(CHAMBER_P, t))
    if p > 1e-3:
        draw_ring(t, cam, L, D, r=RC, gates=CH_GATES, inten=0.75 + 0.6 * (chamber_glow(t) - 0.35),
                  prog=p, a0=np.pi)
    if T_PROCESS - 1.5 < t < 38.5:
        draw_stream(t, cam, D, FOREIGN_PATH, F_EMIT, v=V_F, spacing=15.0)


# ---------------------------------------------------------------- scene 5: recording and copies
T_RECORDING = word_time("recording")     # 40.70
T_MEAN = word_time("mean")               # 41.68
T_DISCOVER = word_time("discovering")    # 47.78
T_DECIDE = word_time("decide")           # 52.04
T_REAL = word_time("real")               # 36.40
REC_ROW = Row(HOOK, ROW_Y, [(0, 0.0), (37.75, 0.0), (T_RECORDING + 0.05, 1.0)],
              [(0, 1.0), (53.8, 1.0), (54.5, 0.0)],
              glow=lambda t: float(bump(t, T_RECORDING + 0.05, 0.7, 0.05, 0.7)))
GATES["bottom"] += [(36.6, 0.0), (37.0, 1.0)]
SWEEPS += [(37.0, 1.75), (38.8, 1.75)]
OUT_EMIT += [(37.0, 0.0), (37.1, 1.0), (40.15, 1.0), (40.25, 0.0)]
RING_I += [(53.8, 1.05), (55.5, 0.9)]

V_B = 400.0
T_B0 = T_MEAN                             # the copies leave the row
B_EMIT = [(0, 0.0), (T_B0 - 0.01, 0.0), (T_B0, 1.0), (50.0, 1.0), (50.1, 0.0)]
T_IMAGINE = word_time("imagine")         # 45.14


class Edge:
    def __init__(self, pts, s0, alpha_keys, keys=None, inten=1.2):
        self.p = pts
        seg = np.hypot(*np.diff(pts, axis=0).T)
        self.cum = s0 + np.concatenate([[0], np.cumsum(seg)])
        self.s0, self.s1, self.ak = s0, self.cum[-1], alpha_keys
        self.keys = keys or B_EMIT
        self.inten = inten

    def alpha(self, t):
        return float(track(self.ak, t))

    def at(self, s):
        return np.interp(s, self.cum, self.p[:, 0]), np.interp(s, self.cum, self.p[:, 1])


def _line(a, b, n=12):
    u = np.linspace(0, 1, n)[:, None]
    return a + (b - a) * u


TREE_A = [(0, 1.0), (43.9, 1.0), (45.0, 0.0)]


def _build_tree():
    edges = []
    x1 = HOOK[2]
    for side in (1, -1):
        root = np.array([540 + side * (x1 - 540 + 14), ROW_Y])
        j1 = root + np.array([side * 90, 0])
        edges.append(Edge(_line(root, j1), 0.0, TREE_A))
        level = [(j1, edges[-1].s1)]
        for dx, dy in ((120, 110), (120, 60), (120, 32)):
            nxt = []
            for p, s0 in level:
                for sgn in (1, -1):
                    q = p + np.array([side * dx, sgn * dy])
                    e = Edge(_line(p, q), s0, TREE_A)
                    edges.append(e)
                    nxt.append((q, e.s1))
            level = nxt
        for p, s0 in level:                              # leave the frame
            edges.append(Edge(_line(p, p + np.array([side * 420, 0])), s0, TREE_A))
    return edges


EDGES = _build_tree()

# the study you agreed to: one straight path; then a new branch peels off it
STUDY_A = [(0, 1.0), (49.9, 1.0), (50.9, 0.0)]
_root = np.array([HOOK[2] + 14, ROW_Y])
STUDY = Edge(_line(_root, np.array([1480.0, ROW_Y]), 24), 0.0, STUDY_A,
             keys=[(0, 0.0), (T_IMAGINE - 0.01, 0.0), (T_IMAGINE, 1.0), (50.0, 1.0), (50.1, 0.0)], inten=1.3)
_sp_s = 120.0
_S = np.array(STUDY.at(_sp_s))
_sp_t0 = T_DISCOVER - _sp_s / V_B
SPROUT = Edge(bezier(_S, _S + np.array([150, -560]), np.array([1520.0, 280.0]), 60), _sp_s, STUDY_A,
              keys=[(0, 0.0), (_sp_t0 - 0.01, 0.0), (_sp_t0, 1.0), (50.0, 1.0), (50.1, 0.0)], inten=1.3)


def draw_edges(t, cam, L, D):
    if t < T_B0 or t > 51.0:
        return
    for e in EDGES + [STUDY, SPROUT]:
        a = e.alpha(t)
        if a <= 1e-3:
            continue
        te0 = next(k[0] for k in e.keys if k[1] > 0.5)     # first emission
        if e is SPROUT:
            te0 = T_DISCOVER - e.s0 / V_B
        front = V_B * (t - te0)
        if front <= e.s0:
            continue
        hi = min(front, e.s1)
        ss_ = np.linspace(e.s0, hi, 10)
        X, Y = to_screen(*e.at(ss_), cam)
        L.append(seg_lines(X, Y, np.full(10, 0.2 * a), 0.8))
        # data on this edge
        dt = 15.0 / V_B
        k0, k1 = np.floor((t - e.s1 / V_B) / dt), np.floor((t - e.s0 / V_B) / dt)
        te = np.arange(k0, k1 + 1) * dt
        sd = V_B * (t - te)
        ok = (sd >= e.s0) & (sd <= e.s1)
        te, sd = te[ok], sd[ok]
        em = track(e.keys, te)
        X, Y = to_screen(*e.at(sd), cam)
        for u, v, c in zip(X, Y, em):
            if c > 1e-3:
                D.append([u, v, e.inten * c * a, 2.4])


# ---------------------------------------------------------------- scene 6: the fork
F_TOP = np.array([540.0, ROW_Y + 14])
F_PT = np.array([540.0, ROW_Y + 150])
F_L = F_PT[1] - F_TOP[1]
Q_GAP = 12.0
Q_T0 = T_DECIDE - F_L / V                 # the first copy reaches the fork on "decide"
Q_TE = Q_T0 + np.arange(10) * (17.0 / V)
FORK_A = [(0, 0.0), (51.2, 0.0), (52.0, 1.0), (53.8, 1.0), (54.6, 0.0)]


def draw_fork(t, cam, L, D):
    a = float(track(FORK_A, t))
    if a <= 1e-3:
        return
    X, Y = to_screen(np.array([F_TOP[0], F_PT[0]]), np.array([F_TOP[1], F_PT[1]]), cam)
    L.append(seg_lines(X, Y, np.full(2, 0.22 * a), 0.8))
    for ang in (np.pi / 2 - 0.8, np.pi / 2, np.pi / 2 + 0.8):        # three unchosen ways
        ss_ = np.arange(20, 230, 17.0)
        x = F_PT[0] + ss_ * np.cos(ang)
        y = F_PT[1] + ss_ * np.sin(ang)
        I = 0.6 * a * (1 - ss_ / 245) * (0.75 + 0.25 * np.sin(t * 2.2 - ss_ * 0.03 + ang * 3))
        X, Y = to_screen(x, y, cam)
        for u, v, c in zip(X, Y, I):
            D.append([u, v, c, 2.2])
    for i, te in enumerate(Q_TE):
        if t < te:
            continue
        sd = min(V * (t - te), F_L - Q_GAP * i)
        pul = 1.0 + 0.25 * np.sin(TAU * 0.9 * (t - T_DECIDE) - i * 0.5) * float(t > T_DECIDE)
        X, Y = to_screen(F_TOP[0], F_TOP[1] + sd, cam)
        D.append([float(X), float(Y), 1.2 * a * pul, 2.4])


# ---------------------------------------------------------------- ending: back to frame one
HOOK_ROW.pk += [(54.0, 1.0), (54.01, 0.0), (DUR - 0.38 / ((1 - 0.38) / (T_SENT + 0.25)), 0.0), (DUR, 0.38)]
HOOK_ROW.ak += [(54.5, 0.0), (54.6, 1.0)]
SWEEPS += [(DUR - 0.75 - SWEEP_D, SWEEP_D), (DUR - 0.75, SWEEP_D)]
OUT_EMIT += [(DUR - 0.38 / ((1 - 0.38) / (T_SENT + 0.25)) - 0.62, 0.0),
             (DUR - 0.38 / ((1 - 0.38) / (T_SENT + 0.25)) - 0.55, 1.0)]


def active_row(t):
    if t < 5.0 or t >= 54.0:
        return HOOK_ROW
    return OUT_ROW if t < 36.0 else REC_ROW


# ---------------------------------------------------------------- frame
def frame(t):
    cam = camera(t)
    L, D = [], []
    sw = scan_state(t)
    draw_flow(t, cam, L, D, sw)
    draw_scan(t, cam, L, sw)
    draw_ring(t, cam, L, D)
    draw_heard(t, cam, D)
    row = active_row(t)
    draw_stream(t, cam, D, out_path(t, row), OUT_EMIT)
    HOOK_ROW.draw(t, cam, L, D)
    IN_ROW.draw(t, cam, L, D)
    IN_GHOST.draw(t, cam, L, D)
    OUT_ROW.draw(t, cam, L, D)
    draw_chamber(t, cam, L, D)
    REC_ROW.draw(t, cam, L, D)
    draw_edges(t, cam, L, D)
    draw_fork(t, cam, L, D)
    lines = np.concatenate(L) if L else np.zeros((0, 6))
    dots = np.array(D, float) if D else np.zeros((0, 4))
    return dots, lines


_cache = {}


def _get(t):
    if t not in _cache:
        _cache.clear()
        _cache[t] = frame(t)
    return _cache[t]


def dots(t):
    return _get(t)[0].astype("f4"), 1.0


def lines(t):
    return _get(t)[1].astype("f4")


BEATS = [(T_SENT + 0.25, 0.8), (T_JERRY, 0.6), (T_MEANING + 0.08, 0.7), (T_PERSON + 0.1, 0.7),
         (T_DECODING + 0.05, 0.7), (T_NOT + 0.1, 0.9), (CH_CLOSE, 0.7), (T_INSPECT + 0.05, 0.8),
         (T_RECORDING + 0.05, 0.7), (T_MEAN + 0.95, 0.8), (T_DISCOVER + 0.1, 0.7), (T_DECIDE, 0.9)]
CONTACT_T = [0.0, 1.5, 3.0, 6.0, 7.3, 8.4, 13.2, 16.0, 19.0, 21.9, 23.2, 26.0, 30.0, 33.5, 39.0, 42.8,
             46.5, 49.0, 52.6, 55.0, 56.4]
