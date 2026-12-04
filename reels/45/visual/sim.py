"""sim.py: reel 45, What Happens When a System Understands Itself? See brief.md.

Vocabulary (same look everywhere):
  system   large silver closed curve, 7 bright vertex dots, faint echoes: the state
  model    the same curve, small, below: the self-description (a readout, 0.8 s late)
  obs      solid arc on the left, pulses running down: observation (always on)
  ret      dashed arc on the right, pulses running up: acting on the description
  nudge    a bright particle flying in: a disturbance that dents the system where it hits

Toy model, per instance (11-vector v: Fourier a_k, b_k for k = 2..6, then log size s):
  dv/dt = (D(t) + nudges - v)/TAU + Gu(t) KU SIG tanh(u.ms(t - LAG)/SIG) u + Gs(t) KS ms_s(t - LAG) e_s
  m      = low-pass of v(t - LAG)                     (the readout)
  ms     = m * (1 - smooth(t)) + bias_u(t) u + bias_s(t) e_s   (the description it gives)
D is kept orthogonal to u (the dent direction), so only a nudge can start a dent and only
the return loop can keep it. Instance A is the main loop; B forks it for scene 4.
Pure function of t: precomputed once at 240 Hz and interpolated.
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
SCALE = 0.8
PI = np.pi


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_UNREL = word_time("unreliable")          # 9.30 nudge hits
T_TOMOR = word_time("tomorrow")            # 11.44 return arc draws
T_VOLUN = word_time("volunteer")           # 12.94 return pulses arrive
T_ENTER = word_time("the", after=14.0)     # 14.78 loop pulse starts
T_DESCR = word_time("describes")           # 16.84 loop pulse closes
T_HEINZ = word_time("heinz")               # 19.24 pull back
T_INCL = word_time("include")              # 22.74 outline draws
T_SYS = word_time("system", after=23.0)    # 23.70 outline closes
T_ACCT = word_time("account")              # 26.50 pulse round the outline
T_THAT = word_time("that", after=27.5)     # 28.14 split
T_SELF = word_time("description", after=29.9) - 0.26   # 29.92 twin nudges
T_INTV = word_time("intervention")         # 34.92 twins clearly apart
T_PERH = word_time("perhaps")              # 37.60 merge
T_REVIS = word_time("revisable")           # 40.18 gap opens
T_ACTS = word_time("actions")              # 42.74 actions pulse
T_CIRC = word_time("circumstances")        # 44.22 nudge
T_PERSP = word_time("perspectives")        # 45.74 others connect
T_HARSH = word_time("harsh")               # 47.84
T_CHOSE = word_time("chose")               # 50.10
T_COMF = word_time("comforting")           # 51.50
T_ELSE = word_time("else")                 # 54.22
T_FINAL = word_time("final")               # 60.94
T_VERD = word_time("verdict")              # 61.24
T_END = WORDS[-1]["e"]

# ---------------------------------------------------------------- helpers
def ss(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return ss((np.asarray(t, dtype=float) - a) / (b - a))


def win(t, a, b, c, d):
    """0 before a, up a->b, hold, down c->d."""
    return ramp(t, a, b) * (1.0 - ramp(t, c, d))


def keys_interp(t, keys):
    ts = [k[0] for k in keys]
    if t <= ts[0]:
        return keys[0][1]
    for (t0, v0), (t1, v1) in zip(keys[:-1], keys[1:]):
        if t <= t1:
            return v0 + (v1 - v0) * float(ss((t - t0) / (t1 - t0)))
    return keys[-1][1]


# ---------------------------------------------------------------- geometry (instance-local px)
R_SYS = 240.0
SYS_C = np.array([0.0, -80.0])
R_MOD = 92.0
MOD_C = np.array([0.0, 390.0])
KS = np.arange(2, 7)                        # harmonics
NV = 2 * len(KS) + 1                        # state size
LAG = 0.8                                   # pulse travel time (s)


def harmonics_of(f, th):
    out = np.zeros(NV)
    dth = th[1] - th[0]
    for i, k in enumerate(KS):
        out[2 * i] = (f * np.cos(k * th)).sum() * dth / PI
        out[2 * i + 1] = (f * np.sin(k * th)).sum() * dth / PI
    return out


def radius_profile(v, th):
    r = np.ones_like(th)
    for i, k in enumerate(KS):
        r = r + v[..., 2 * i, None] * np.cos(k * th) + v[..., 2 * i + 1, None] * np.sin(k * th)
    return r * np.exp(v[..., -1, None])


_TH = np.linspace(0, 2 * PI, 2048, endpoint=False)
ALPHA = -0.80                                   # where the dent lands (screen angle, y down)
_dw = np.angle(np.exp(1j * (_TH - ALPHA)))
U = harmonics_of(-np.exp(-0.5 * (_dw / 0.42) ** 2), _TH)
U[-1] = 0.0
U = U / np.linalg.norm(U)
P_DEPTH = float(-radius_profile(U, np.array([ALPHA]))[0] + 1.0)   # radius drop per unit of u
E_S = np.zeros(NV)
E_S[-1] = 1.0

# ---------------------------------------------------------------- the dynamics
TAU = 0.5
KU = 1.8 / TAU
LOCK_DEPTH = 0.17
SIG = (LOCK_DEPTH / P_DEPTH) / 1.62
KS_GAIN = 0.6 / TAU
FS = 240
NT = int(np.ceil((DUR + 1.0) * FS))
TT = np.arange(NT) / FS
DL = int(LAG * FS)

rng = np.random.default_rng(45)
_FREQ = rng.uniform(0.04, 0.13, (NV, 2))
_PH = rng.uniform(0, 2 * PI, (NV, 2))
_AMP = np.array([0.06, 0.06, 0.045, 0.045, 0.03, 0.03, 0.02, 0.02, 0.012, 0.012, 0.015])


def disturbance(t):
    t = np.asarray(t, dtype=float)[..., None]
    d = (_AMP * (0.6 * np.sin(2 * PI * _FREQ[:, 0] * t + _PH[:, 0])
                 + 0.4 * np.sin(2 * PI * _FREQ[:, 1] * t + _PH[:, 1])))
    d = d - (d @ U)[..., None] * U           # nothing in D can start a dent
    return d


def dent_vec(alpha):
    dw = np.angle(np.exp(1j * (_TH - alpha)))
    v = harmonics_of(-np.exp(-0.5 * (dw / 0.42) ** 2), _TH)
    v[-1] = 0.0
    return v / np.linalg.norm(v)


NUDGE_Q = 0.42 / P_DEPTH
# (t_hit, screen angle, strength, instances)
NUDGES = [
    (T_UNREL, ALPHA, 1.0, ("A",)),
    (T_SELF, ALPHA, 1.0, ("A", "B")),
    (T_CIRC, PI + 0.55, 0.6, ("A",)),
]


def hump(t):
    x = np.maximum(np.asarray(t, dtype=float), 0.0) / 0.3
    return x * np.exp(1.0 - x)


def gain_u(name):
    g = ramp(TT, T_VOLUN - 0.05, T_VOLUN + 0.45) * (1 - ramp(TT, 27.4, 27.9))
    if name == "B":
        g = g + ramp(TT, 29.35, 29.8)
    else:
        g = g + 0.35 * ramp(TT, 39.0, 39.6) * (1 - ramp(TT, 62.4, 63.6))
    return g


def gain_s(name):
    if name == "B":
        return np.zeros_like(TT)
    return ramp(TT, 39.0, 39.6) * (1 - ramp(TT, 62.4, 63.6))


def bias_u(t):
    t = np.asarray(t, dtype=float)
    b1 = win(t, 10.15, 10.8, 19.5, 24.0)
    b2 = win(t, T_HARSH, T_HARSH + 0.6, T_CHOSE, T_CHOSE + 0.9)
    return (LOCK_DEPTH / P_DEPTH) * (0.85 * b1 + 0.7 * b2)


def bias_s(t):
    t = np.asarray(t, dtype=float)
    return (-0.24 * win(t, T_HARSH, T_HARSH + 0.6, T_CHOSE, T_CHOSE + 0.9)
            + 0.20 * win(t, T_COMF, T_COMF + 0.6, T_ELSE, T_ELSE + 0.9))


def smooth_amt(t):
    return 0.7 * win(t, T_COMF, T_COMF + 0.6, T_ELSE, T_ELSE + 0.9)


def simulate(name):
    D = disturbance(TT)
    for th, al, st, who in NUDGES:
        if name in who or (name == "B" and th < 27.0):
            D = D + (st * NUDGE_Q * hump(TT - th))[:, None] * dent_vec(al)[None, :]
    Gu, Gs = gain_u(name), gain_s(name)
    bu, bs, sm = bias_u(TT), bias_s(TT), smooth_amt(TT)
    hmask = np.ones(NV)
    hmask[-1] = 0.0
    v = np.zeros((NT, NV))
    m = np.zeros((NT, NV))
    ms = np.zeros((NT, NV))
    v[0] = D[0]
    m[0] = D[0]
    dt = 1.0 / FS
    am = dt / 0.25
    for i in range(1, NT):
        j = max(i - 1 - DL, 0)
        fb = ms[j]
        dv = (D[i - 1] - v[i - 1]) / TAU
        dv = dv + Gu[i - 1] * KU * SIG * np.tanh((fb @ U) / SIG) * U
        dv = dv + Gs[i - 1] * KS_GAIN * fb[-1] * E_S
        v[i] = v[i - 1] + dt * dv
        m[i] = m[i - 1] + am * (v[max(i - DL, 0)] - m[i - 1])
        ms[i] = m[i] * (1 - sm[i] * hmask) + bu[i] * U + bs[i] * E_S
    ms[0] = m[0]
    return v, ms


_V_A, _M_A = simulate("A")
_V_B, _M_B = simulate("B")


def _interp(arr, t):
    x = np.clip(t * FS, 0, NT - 1.001)
    i = int(x)
    f = x - i
    return arr[i] * (1 - f) + arr[i + 1] * f


def loop_blend(t):
    return float(ramp(t, DUR - 2.6, DUR - 0.15))


def state(name, t):
    V, M = (_V_A, _M_A) if name == "A" else (_V_B, _M_B)
    b = loop_blend(t)
    v = _interp(V, t) * (1 - b) + V[0] * b
    m = _interp(M, t) * (1 - b) + M[0] * b
    return v, m


# ---------------------------------------------------------------- staging
ZOOM = [(0.0, 1.0), (3.0, 1.0), (4.8, 1.0), (T_HEINZ, 1.0), (21.8, 0.80), (27.2, 0.80), (29.0, 1.08),
        (36.9, 1.08), (38.8, 1.0), (62.4, 1.0), (DUR - 0.15, 1.0)]
CAMY = [(0.0, -150.0), (3.0, -150.0), (4.8, 0.0), (T_HEINZ, 0.0), (21.8, 70.0), (27.2, 70.0), (29.0, 60.0),
        (36.9, 60.0), (38.8, 40.0), (62.4, 40.0), (DUR - 0.15, -150.0)]
T_SPLIT0, T_SPLIT1 = 27.7, 28.9
T_MERGE0, T_MERGE1 = 37.0, 38.7
TWIN_DX, TWIN_K = 205.0, 0.6


def placement(name, t):
    """(ox, oy, k, alpha) of an instance in world px."""
    sp = float(ramp(t, T_SPLIT0, T_SPLIT1)) * (1 - float(ramp(t, T_MERGE0, T_MERGE1)))
    k = 1.0 + (TWIN_K - 1.0) * sp
    sgn = -1.0 if name == "A" else 1.0
    ox = sgn * TWIN_DX * sp
    oy = 90.0 * sp
    a = 1.0 if name == "A" else float(win(t, T_SPLIT0, T_SPLIT0 + 0.6, T_MERGE0 - 0.2, T_MERGE0 + 0.8))
    return ox, oy, k, a


def ret_draw(name, t):
    """(draw progress 0..1, intensity) of the return arc."""
    if name == "B":
        return float(ramp(t, 28.55, 29.35)), 1.0
    on = float(win(t, T_TOMOR, T_TOMOR + 0.85, 27.3, 27.9)) + float(win(t, 38.4, 39.3, 62.4, 63.4))
    ghost = 0.16 * float(win(t, 27.3, 27.9, 38.4, 39.3))
    p = float(ramp(t, T_TOMOR, T_TOMOR + 0.85)) if t < 30 else float(ramp(t, 38.4, 39.3))
    if t >= 27.3 and t < 38.4:
        p = 1.0
    if t >= 62.4:
        p = 1.0
    return p, max(on, ghost)


def ret_active(name, te):
    if name == "B":
        return te >= 28.55
    return (12.1 <= te < 27.3) or (38.6 <= te < 62.3)


def gap_amount(t):
    g = 0.95 * float(ramp(t, T_REVIS - 0.3, T_REVIS + 0.6))
    g *= 1 - 0.94 * float(win(t, T_FINAL - 1.0, T_FINAL + 0.2, T_VERD + 0.05, T_VERD + 0.9))
    return g * (1 - float(ramp(t, 62.6, 64.3)))


def flash(t, tc, w=0.45):
    x = (t - tc) / w
    return float(np.exp(-x)) if 0 <= x < 8 else 0.0


# ---------------------------------------------------------------- drawing helpers
def bez(p0, p1, p2, s):
    s = np.asarray(s, dtype=float)[..., None]
    return (1 - s) ** 2 * p0 + 2 * (1 - s) * s * p1 + s * s * p2


OBS = (SYS_C + R_SYS * np.array([np.cos(2.15), np.sin(2.15)]), np.array([-400.0, 240.0]),
       MOD_C + R_MOD * np.array([np.cos(3.55), np.sin(3.55)]))
RET = (MOD_C + R_MOD * np.array([np.cos(-0.41), np.sin(-0.41)]), np.array([400.0, 240.0]),
       SYS_C + R_SYS * np.array([np.cos(0.99), np.sin(0.99)]))
OUT_C, OUT_RX, OUT_RY = np.array([0.0, 125.0]), 430.0, 505.0
OTHERS = [np.array([-255.0, 575.0]), np.array([255.0, 575.0])]
R_OTH = 44.0
NSEG = 220
_TH_D = np.linspace(0, 2 * PI, NSEG + 1)
N_VERT = 7


class Cam:
    def __init__(self, t):
        self.z = keys_interp(t, ZOOM)
        self.cy = keys_interp(t, CAMY)
        self.sz = self.z ** 0.6

    def scr(self, p):
        p = np.asarray(p, dtype=float)
        return CX + SCALE * self.z * p[..., 0], CY + SCALE * self.z * (p[..., 1] - self.cy)


def poly_lines(cam, pts, inten, hw, closed=False):
    x, y = cam.scr(pts)
    if closed:
        x, y = np.append(x, x[0]), np.append(y, y[0])
    n = len(x) - 1
    if n < 1:
        return np.zeros((0, 6))
    I = np.broadcast_to(np.asarray(inten, dtype=float), (n,)) if np.ndim(inten) == 0 else inten
    return np.stack([x[:-1], y[:-1], x[1:], y[1:], I, np.full(n, hw * cam.sz)], 1)


def curve_pts(v, centre, rad, th):
    r = rad * radius_profile(v, th)
    return np.stack([centre[0] + r * np.cos(th), centre[1] + r * np.sin(th)], -1)


def place(pts, pl):
    ox, oy, k, _ = pl
    return np.asarray(pts) * k + np.array([ox, oy])


# ---------------------------------------------------------------- the frame
OBS_EVERY, RET_EVERY = 0.32, 0.32


def arc_pulses(cam, path, t, every, active, pl, inten, rad, reverse=False):
    D = []
    n0 = int(np.floor((t - LAG) / every))
    for n in range(n0, n0 + int(LAG / every) + 2):
        te = n * every
        s = (t - te) / LAG
        if not (0.0 <= s <= 1.0) or not active(te):
            continue
        e = float(ss(s / 0.08) * ss((1 - s) / 0.08))
        p = place(bez(*path, s), pl)
        x, y = cam.scr(p)
        D.append([x, y, inten * e, rad * cam.sz])
    return D


def dashed(cam, path, prog, pl, inten, hw, phase, n=90, duty=0.55, dashes=13):
    s = np.linspace(0, prog, max(int(n * prog), 2))
    pts = place(bez(*path, s), pl)
    x, y = cam.scr(pts)
    mid = 0.5 * (s[:-1] + s[1:])
    on = ((mid * dashes - phase) % 1.0) < duty
    tip = ss((prog - mid) / 0.06) if prog < 1 else 1.0
    I = inten * on * (0.35 + 0.65 * tip)
    L = np.stack([x[:-1], y[:-1], x[1:], y[1:], I, np.full(len(mid), hw * cam.sz)], 1)
    return L[on]


def sys_flash(name, t):
    f = 1.3 * flash(t, T_DESCR, 0.6) + 0.6 * flash(t, T_VOLUN, 0.5)
    for th, al, st, who in NUDGES:
        if name in who and th > 20 or (th < 20):
            f += 0.8 * st * flash(t, th, 0.35)
    if name == "B":
        f += 0.7 * flash(t, T_INTV, 0.6)
    return f


def mod_flash(t):
    return (0.9 * flash(t, T_ACTS, 0.4) + 0.9 * flash(t, T_PERSP, 0.5)
            + 0.9 * flash(t, T_CHOSE, 0.5) + 0.9 * flash(t, T_ELSE, 0.5))


def draw_instance(name, t, cam, L, D):
    pl = placement(name, t)
    a = pl[3]
    if a <= 0.002:
        return
    k = pl[2]
    v, m = state(name, t)
    fl = sys_flash(name, t)
    vth = 2 * PI * np.arange(N_VERT) / N_VERT + 0.10 * t - PI / 2
    # system: echoes, inner contours, outline, vertices
    for j in (3, 2, 1):
        ve, _ = state(name, max(t - 0.13 * j, 0.0))
        L.append(poly_lines(cam, place(curve_pts(ve, SYS_C, R_SYS, _TH_D), pl), 0.22 * 0.6 ** j * a, 1.6 * k))
    for f, I in ((0.80, 0.26), (0.60, 0.15), (0.40, 0.08)):
        L.append(poly_lines(cam, place(curve_pts(v, SYS_C, R_SYS * f, _TH_D), pl), I * a, 1.1 * k))
    L.append(poly_lines(cam, place(curve_pts(v, SYS_C, R_SYS, _TH_D), pl), (0.95 + 0.5 * fl) * a, 2.4 * max(k, 0.75)))
    vp = place(curve_pts(v, SYS_C, R_SYS, vth), pl)
    x, y = cam.scr(vp)
    for i in range(N_VERT):
        D.append([x[i], y[i], (1.7 + 1.2 * fl) * a, 5.5 * cam.sz * max(k, 0.7)])
    # model (A carries the gap in scene 5)
    mf = mod_flash(t) if name == "A" else 0.0
    gap = gap_amount(t) if name == "A" else 0.0
    gc = PI / 2
    th = gc + gap / 2 + np.linspace(0, 2 * PI - gap, NSEG + 1)
    L.append(poly_lines(cam, place(curve_pts(m, MOD_C, R_MOD, th), pl), (0.85 + 0.6 * mf) * a, 1.9 * max(k, 0.75)))
    L.append(poly_lines(cam, place(curve_pts(m, MOD_C, R_MOD * 0.6, _TH_D), pl), 0.18 * a, 1.0 * k))
    mp = place(curve_pts(m, MOD_C, R_MOD, vth), pl)
    x, y = cam.scr(mp)
    for i in range(N_VERT):
        D.append([x[i], y[i], (1.2 + 0.8 * mf) * a, 3.6 * cam.sz * max(k, 0.7)])
    if gap > 0.05:   # bright ends of the open outline
        ends = place(curve_pts(m, MOD_C, R_MOD, np.array([gc + gap / 2, gc - gap / 2 + 2 * PI])), pl)
        x, y = cam.scr(ends)
        for i in range(2):
            D.append([x[i], y[i], 1.5 * a * min(gap / 0.4, 1), 3.2 * cam.sz])
    # observation arc (always on) and its pulses
    L.append(poly_lines(cam, place(bez(*OBS, np.linspace(0, 1, 60)), pl), 0.20 * a, 1.1 * k))
    for d in arc_pulses(cam, OBS, t, OBS_EVERY, lambda te: True, pl, 1.0 * a, 3.4 * max(k, 0.7)):
        D.append(d)
    # return arc: dashed, crawling upward, pulses only while active
    prog, ri = ret_draw(name, t)
    if prog > 0.01 and ri > 0.01:
        L.append(dashed(cam, RET, prog, pl, 0.55 * ri * a, 1.3 * k, phase=t * 0.9))
        if ri > 0.5:
            for d in arc_pulses(cam, RET, t, RET_EVERY, lambda te: ret_active(name, te), pl, 1.1 * a * ri,
                                3.6 * max(k, 0.7)):
                D.append(d)
    # nudges
    for th_, al, st, who in NUDGES:
        if name not in who:
            continue
        T0 = th_ - 1.1
        if T0 <= t < th_ + 0.9:
            hit = place(SYS_C + R_SYS * 1.02 * np.array([np.cos(al), np.sin(al)]), pl)
            far = hit + 820.0 * np.array([np.cos(al), np.sin(al)])
            if t < th_:
                for j in range(9):
                    tj = t - 0.025 * j
                    if tj < T0:
                        break
                    s = ((tj - T0) / 1.1) ** 2
                    x, y = cam.scr(far + (hit - far) * s)
                    D.append([x, y, (2.0 if j == 0 else 0.7 * 0.75 ** j) * st * a, (6.0 if j == 0 else 3.5) * cam.sz])
            else:
                s = (t - th_) / 0.9
                rr = 18 + 70 * float(ss(s))
                ring = hit + rr * k * np.stack([np.cos(_TH_D[::4]), np.sin(_TH_D[::4])], -1)
                L.append(poly_lines(cam, ring, 0.5 * (1 - s) ** 2 * st * a, 1.2))


def loop_pulse(t, cam, D):
    """Scene 2: one bright pulse runs the whole circuit, closing on 'describes'."""
    T0, T1 = T_ENTER, T_DESCR
    if not (T0 - 0.3 <= t <= T1 + 0.05):
        return
    pl = placement("A", t)
    seg = np.array([0.85, 0.36, 0.85])
    seg = seg / seg.sum() * (T1 - T0)
    for j in range(12):
        tj = min(max(t - 0.03 * j, T0), T1)
        u = tj - T0
        if u < seg[0]:
            p = bez(*OBS, u / seg[0])
        elif u < seg[0] + seg[1]:
            a0, a1 = 3.55, 3.55 - (2 * PI - 3.55 - 0.41) * 1.0
            th = a0 + (a1 - a0) * (u - seg[0]) / seg[1]
            p = MOD_C + R_MOD * np.array([np.cos(th), np.sin(th)])
        else:
            p = bez(*RET, (u - seg[0] - seg[1]) / seg[2])
        x, y = cam.scr(place(p, pl))
        e = float(ramp(t, T0 - 0.3, T0))
        D.append([x, y, (3.0 if j == 0 else 1.2 * 0.8 ** j) * e, (8.0 if j == 0 else 4.0) * cam.sz])


def outline(t, cam, L, D):
    """Scene 3: the account drawn around the whole loop."""
    a = float(1 - ramp(t, 27.5, 28.4))
    p = float(ramp(t, T_INCL - 0.35, T_SYS))
    if p <= 0 or a <= 0:
        return
    th = -PI / 2 + np.linspace(0, 2 * PI * p, max(int(260 * p), 2))
    pts = OUT_C + np.stack([OUT_RX * np.cos(th), OUT_RY * np.sin(th)], -1)
    L.append(poly_lines(cam, pts, 0.42 * a + 0.4 * flash(t, T_SYS, 0.6), 1.5))
    if p < 1:
        x, y = cam.scr(pts[-1])
        D.append([x, y, 2.2, 6.0 * cam.sz])
    s = (t - T_ACCT) / 1.3
    if 0 <= s <= 1:
        tq = -PI / 2 + 2 * PI * s
        for j in range(10):
            tj = tq - 0.04 * j
            x, y = cam.scr(OUT_C + np.array([OUT_RX * np.cos(tj), OUT_RY * np.sin(tj)]))
            D.append([x, y, (2.2 if j == 0 else 0.9 * 0.8 ** j) * a * float(ss(s / 0.1) * ss((1 - s) / 0.1)),
                      (6.5 if j == 0 else 3.5) * cam.sz])


def others(t, cam, L, D):
    """Scene 5: other systems, each sending its own observation line into the model."""
    a = float(win(t, T_PERSP - 1.2, T_PERSP - 0.2, 61.8, 63.0))
    if a <= 0:
        return
    vth = 2 * PI * np.arange(N_VERT) / N_VERT - 0.12 * t
    for i, c in enumerate(OTHERS):
        sgn = -1 if i == 0 else 1
        vo = 0.6 * disturbance(t * 1.3 + 17 * (i + 1))
        L.append(poly_lines(cam, curve_pts(vo, c, R_OTH, _TH_D), 0.45 * a, 1.3))
        x, y = cam.scr(curve_pts(vo, c, R_OTH, vth))
        for q in range(N_VERT):
            D.append([x[q], y[q], 0.7 * a, 2.8 * cam.sz])
        p0 = c + R_OTH * np.array([-sgn * 0.6, -0.8])
        p2 = MOD_C + R_MOD * np.array([sgn * 0.82, 0.57])
        p1 = 0.5 * (p0 + p2) + np.array([0.0, 40.0])
        path = (p0, p1, p2)
        dp = float(ramp(t, T_PERSP - 0.9, T_PERSP))
        L.append(poly_lines(cam, bez(*path, np.linspace(0, dp, 30)), 0.22 * a, 1.1))
        for d in arc_pulses(cam, path, t, 0.55, lambda te: te >= T_PERSP - LAG + 0.05, (0, 0, 1, 1), 0.9 * a, 3.2):
            D.append(d)
        for tc in (T_CHOSE, T_ELSE):       # the corrections: bigger pulses, landing on the cue
            s = (t - (tc - LAG)) / LAG
            if 0 <= s <= 1:
                x, y = cam.scr(bez(*path, s))
                D.append([x, y, 2.6 * a, 6.5 * cam.sz])


def actions_pulse(t, cam, D):
    s = (t - (T_ACTS - LAG)) / LAG
    if 0 <= s <= 1:
        x, y = cam.scr(place(bez(*OBS, s), placement("A", t)))
        D.append([x, y, 2.6, 7.0 * cam.sz])


def frame(t):
    cam = Cam(t)
    L, D = [], []
    for name in ("A", "B"):
        draw_instance(name, t, cam, L, D)
    loop_pulse(t, cam, D)
    outline(t, cam, L, D)
    others(t, cam, L, D)
    actions_pulse(t, cam, D)
    L = [l for l in L if len(l)]
    return (np.array(D, dtype=float).reshape(-1, 4), np.concatenate(L, 0))


_cache = {}


def _get(t):
    if t not in _cache:
        if len(_cache) > 8:
            _cache.clear()
        _cache[t] = frame(t)
    return _cache[t]


def dots(t):
    lift = 1.0 - float(ramp(t, 3.0, 4.8)) + float(ramp(t, DUR - 2.0, DUR))
    return _get(t)[0].astype("f4"), 1.0 + 0.9 * lift


def lines(t):
    return _get(t)[1].astype("f4")


BEATS = [(T_UNREL, 0.9), (T_VOLUN, 0.7), (T_DESCR, 1.0), (T_SYS, 0.9), (T_SELF, 0.9),
         (T_INTV, 1.0), (T_REVIS, 0.7), (T_PERSP, 0.7), (T_CHOSE, 0.7), (T_VERD, 1.0)]
CONTACT_T = [0.0, 2.0, 9.5, 11.0, 12.4, 15.9, 18.0, 21.0, 23.4, 26.9, 28.4, 30.4, 32.5,
             35.0, 38.0, 41.0, 46.0, 49.8, 53.5, 58.0, 61.0, 64.6]
