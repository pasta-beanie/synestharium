"""sim.py: reel 38, "steady is not still". See brief.md for the scenes and beat sheet.

Vocabulary (same look everywhere):
  point      small soft dot with a short trail: a bit of matter / energy, always moving
  loop/roll  an ellipse traced by circling points: the steady pattern
  heat line  thin bright horizontal line: the energy source
  stream     thread of points joining a loop and leaving it: matter passing through

Pure function of t. Positions are closed-form (orbit phases from cumulative speed tables,
sine-sum drift), so trails are just back-samples of the same function.
dots(t) -> (array[N,4] x, y, intensity, radius in full-res px, gain).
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
FX, FY = 540.0, 760.0           # focal point on screen
SCALE = 0.8
D = 1000.0                      # world offset of the scene-3 layer below scene 1/2


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_STILL = word_time("still")
T_TAKES = word_time("takes")
T_HEAT1 = word_time("heat")
T_BAL = word_time("balance")
T_ILYA = word_time("ilya")
T_DISS = word_time("dissipative")
T_ORD = word_time("ordered")
T_FLOWS = word_time("flows", after=20)
T_HEAT2 = word_time("heat", after=29)
T_ORG = word_time("organize")
T_CELLS = word_time("cells")
T_DIST = word_time("disturb")
T_SETTLE = word_time("settle")
T_CUT = word_time("cut")
T_DISAP = word_time("disappear")
T_FLAME = word_time("flame")
T_LIVING = word_time("living")
T_TRUE = word_time("true")
T_END = word_time("end", after=45)
T_PERH = word_time("perhaps")
T_PATT = word_time("pattern")
T_EVERY = word_time("everything")
T_WHAT = word_time("what", after=58)
T_LAST = WORDS[-1]["e"]


def ss(a, b, t):
    x = np.clip((np.asarray(t, dtype=float) - a) / (b - a), 0.0, 1.0)
    return x * x * (3 - 2 * x)


# ---------------------------------------------------------------- time tables
DT = 1.0 / 240.0
TT = np.arange(-4.0, DUR + 1.0, DT)


def _cum(speed):
    c = np.cumsum(speed) * DT
    return c - np.interp(0.0, TT, c)


# loop angular speed (rad/s), scene 1/2 loop
OMEGA = 2 * np.pi / 5.0
_s1 = OMEGA * (1.0 - 0.45 * (ss(T_DISS - 0.2, T_DISS + 0.8, TT) - ss(T_ORD - 0.3, T_ORD + 0.9, TT)))
PHI1 = _cum(_s1)


def phi1(t):
    return np.interp(t, TT, PHI1)


# ---------------------------------------------------------------- groups
rng = np.random.default_rng(38)

# loop group (scene 1-2)
C1 = np.array([540.0, 760.0])
LA, LB = 250.0, 180.0
N1 = 520
l_th0 = rng.uniform(0, 2 * np.pi, N1)
l_rho = 1.0 + rng.normal(0, 0.07, N1)
l_rho += np.where(rng.uniform(size=N1) < 0.12, rng.normal(0, 0.12, N1), 0)
l_spd = 1.0 + (l_rho - 1.0) * -0.6          # inner lanes a touch faster
l_int = rng.uniform(0.55, 1.0, N1)
l_dph = rng.uniform(0, 2 * np.pi, (N1, 3))


def loop_pos(t, centre=C1, thin=0.0):
    th = l_th0 + phi1(t) * l_spd
    rho = l_rho + (l_rho - 1.0) * thin * 1.5
    wob = 0.012 * np.sin(1.3 * t + l_dph[:, 0]) + 0.008 * np.sin(2.1 * t + l_dph[:, 1])
    r = rho + wob
    x = centre[0] + LA * r * np.cos(th)
    y = centre[1] + LB * r * np.sin(th)
    return x, y


# stream group: enters lower left, rides the loop ~3/4 turn, leaves upper right
def _bez(p0, p1, p2, p3, n=200):
    u = np.linspace(0, 1, n)[:, None]
    return ((1 - u) ** 3) * p0 + 3 * ((1 - u) ** 2) * u * p1 + 3 * (1 - u) * u * u * p2 + u ** 3 * p3


def _build_path():
    # loop runs with increasing theta (screen: clockwise). Enter at theta=pi (left).
    th_in, th_out = np.pi * 0.95, np.pi * 3.25
    def ep(th):
        return np.array([LA * np.cos(th), LB * np.sin(th)])
    def tang(th):
        v = np.array([-LA * np.sin(th), LB * np.cos(th)])
        return v / np.linalg.norm(v)
    a = ep(th_in)
    seg1 = _bez(np.array([-520.0, 560.0]), np.array([-470.0, 220.0]), a - tang(th_in) * 260, a)
    ths = np.linspace(th_in, th_out, 400)
    seg2 = np.stack([LA * np.cos(ths), LB * np.sin(ths)], 1)
    b = ep(th_out)
    seg3 = _bez(b, b + tang(th_out) * 260, np.array([150.0, -560.0]), np.array([330.0, -1000.0]))
    pts = np.concatenate([seg1, seg2[1:], seg3[1:]])
    d = np.r_[0, np.cumsum(np.linalg.norm(np.diff(pts, axis=0), axis=1))]
    return pts, d, len(seg1) - 1, len(seg1) + len(seg2) - 2


PATH, PATH_D, _I_IN, _I_OUT = _build_path()
PATH_LEN = PATH_D[-1]
S_IN, S_OUT = PATH_D[_I_IN] / PATH_LEN, PATH_D[_I_OUT] / PATH_LEN
V_STREAM = OMEGA * 0.5 * (LA + LB)            # px/s, matches loop speed
N2 = 260
s_s0 = rng.uniform(0, 1, N2)
s_off = rng.normal(0, 7.0, (N2, 2))
s_int = rng.uniform(0.6, 1.0, N2)


def stream_pos(t, centre=C1):
    s = (s_s0 + t * V_STREAM / PATH_LEN) % 1.0
    d = s * PATH_LEN
    x = np.interp(d, PATH_D, PATH[:, 0]) + centre[0] + s_off[:, 0]
    y = np.interp(d, PATH_D, PATH[:, 1]) + centre[1] + s_off[:, 1]
    return x, y, s


def stream_on(t):
    return ss(T_TAKES - 0.4, T_TAKES + 1.2, t) * (1 - ss(T_ILYA - 1.0, T_ILYA + 1.5, t))


def stream_int(t, t_in=None, t_out=None, t_pulse=None, scene5=False):
    t_in = T_TAKES if t_in is None else t_in
    t_out = T_HEAT1 if t_out is None else t_out
    t_pulse = T_BAL if t_pulse is None else t_pulse
    x, y, s = stream_pos(t)
    # inflow visible from t_in, outflow from t_out (the outgoing tail fades upward)
    a_in = ss(t_in - 0.4, t_in + 1.2, t)
    a_out = ss(t_out - 0.3, t_out + 1.2, t)
    fade_tail = 1 - ss(S_OUT + 0.05, 1.0, s)
    fade_head = ss(0.0, 0.08, s)
    w = np.where(s < S_OUT, a_in, a_out * fade_tail) * fade_head
    # "balance": brief shared pulse along the whole stream
    w = w * (1 + 0.8 * np.exp(-((t - t_pulse - 0.3) / 0.5) ** 2))
    if scene5:
        return w
    return w * (1 - ss(T_ILYA - 1.0, T_ILYA + 1.5, t))


# scene 2: heat line under the loop, rising heat points
Y_LINE2 = C1[1] + LB + 70.0
HALF2 = 380.0


def dip(t):
    return ss(T_DISS - 0.2, T_DISS + 0.8, t) - ss(T_ORD - 0.3, T_ORD + 0.9, t)


def heat2(t):
    """scene-2 heat level 0..1."""
    return ss(T_ILYA, T_ILYA + 2.0, t) * (1 - 0.7 * dip(t)) * (1 - ss(28.6, 29.4, t))


def pulse(y, t):
    """bright bands rising from the scene-2 line at 'flows'."""
    out = 0.0
    for k, t0 in enumerate((T_FLOWS - 0.1, T_FLOWS + 0.55)):
        yp = Y_LINE2 - (t - t0) * 520.0
        env = ss(t0, t0 + 0.2, t) * (1 - ss(t0 + 1.0, t0 + 1.6, t))
        out = out + env * np.exp(-((y - yp) / 45.0) ** 2) * (1.0 - 0.3 * k)
    return out


N3 = 120
h_x = rng.uniform(-0.75, 0.75, N3) * HALF2
h_u0 = rng.uniform(0, 1, N3)
h_sw = rng.uniform(0, 2 * np.pi, N3)


def heatpts_pos(t):
    u = (h_u0 + t * 0.2) % 1.0
    x = C1[0] + h_x + 10 * np.sin(2.0 * t + h_sw + u * 6)
    y = Y_LINE2 - 8 - u * 720.0
    return x, y, u


def heat_line_dots(t, cx, y, half, level):
    if level <= 1e-3:
        return []
    xs = np.arange(-half, half, 2.0)
    shimmer = 0.85 + 0.15 * np.sin(xs * 0.03 + t * 2.3) * np.sin(xs * 0.011 - t * 1.1)
    edge = 1 - ss(half * 0.7, half, np.abs(xs))
    sx, sy = to_screen(cx + xs, np.full_like(xs, y), t)
    i = level * 0.55 * shimmer * edge
    return [np.stack([sx, sy, i, np.full_like(sx, 1.1)], 1)]


# scene 3: layer of loose points heated into 5 counter-rotating rolls
C3 = np.array([540.0, C1[1] + D])
LH = 150.0                      # half height of the layer
PITCH = 300.0
RA, RB = 146.0, 142.0
Y_LINE3 = C3[1] + LH + 22.0
N4 = 2400
p_hx = rng.uniform(-230, 1310, N4)
p_hy = rng.uniform(C3[1] - LH, C3[1] + LH, N4)
p_j = np.clip(np.round((p_hx - 540) / PITCH), -2, 2)
p_cx = 540 + p_j * PITCH
p_dir = np.where(p_j % 2 == 0, 1.0, -1.0)
_dx, _dy = (p_hx - p_cx) / RA, (p_hy - C3[1]) / RB
p_r = np.sqrt(_dx ** 2 + _dy ** 2)
p_th = np.arctan2(_dy, _dx)
p_in = (p_r < 1.0).astype(float)
p_rq = np.clip(np.round((p_r - 0.12) / 0.17) * 0.17 + 0.12, 0.29, 0.97)
p_ph = rng.uniform(0, 2 * np.pi, (N4, 4))
p_fq = rng.uniform(0.25, 0.7, (N4, 2))
p_int = rng.uniform(0.5, 1.0, N4)


def heat3(t):
    return ss(T_HEAT2 - 0.2, T_HEAT2 + 2.4, t) * (1 - ss(T_CUT - 0.1, T_CUT + 0.6, t))


def order3(t):
    """how organised the rolls are."""
    return ss(T_ORG - 0.4, T_CELLS + 0.5, t) * (1 - ss(T_CUT + 0.3, T_DISAP + 1.3, t))


_s3 = OMEGA * 1.15 * (ss(T_ORG - 0.6, T_CELLS + 0.8, TT) * (1 - ss(T_CUT + 0.1, T_DISAP + 0.9, TT)))
PHI3 = _cum(_s3)


def phi3(t):
    return np.interp(t, TT, PHI3)


def agitation(t):
    """amplitude of loose drift (px): calm, agitated by heat, calmed by order."""
    a = 7.0 + 9.0 * ss(T_HEAT2, T_HEAT2 + 2.5, t)
    a = a * (1 - 0.85 * order3(t))
    return a


def shear(t):
    s1 = ss(T_DIST - 0.08, T_DIST + 0.35, t) - ss(T_DIST + 0.55, T_SETTLE + 0.8, t)
    over = np.exp(-((t - (T_SETTLE + 1.0)) / 0.35) ** 2)
    return 0.55 * s1 - 0.07 * over


def layer_pos(t):
    o = order3(t)
    r = p_r + (p_rq - p_r) * 0.65 * o * p_in
    th = p_th + p_dir * phi3(t) * p_in
    x = np.where(p_in > 0, p_cx + RA * r * np.cos(th), p_hx)
    y = np.where(p_in > 0, C3[1] + RB * r * np.sin(th), p_hy)
    amp = agitation(t)
    sp = 1.0 + 1.2 * ss(T_HEAT2, T_HEAT2 + 2.5, t)
    x = x + amp * (np.sin(p_fq[:, 0] * sp * t * 2.1 + p_ph[:, 0]) + 0.5 * np.sin(p_fq[:, 1] * 3.7 * t + p_ph[:, 1]))
    y = y + amp * (np.sin(p_fq[:, 1] * sp * t * 1.9 + p_ph[:, 2]) + 0.5 * np.sin(p_fq[:, 0] * 3.3 * t + p_ph[:, 3]))
    sh = shear(t)
    x = x + sh * (y - C3[1]) * (0.8 + 0.2 * np.sin(x / 210.0))
    return x, y


# scene 4: flame from the same points, then equilibrium (spread out, still, dim)
f_sel = rng.uniform(size=N4) < 0.42
f_u0 = rng.uniform(0, 1, N4)
f_side = rng.uniform(-1, 1, N4) * np.sqrt(rng.uniform(0, 1, N4))
f_lag = rng.uniform(-0.35, 0.35, N4)
def _tnorm(sd, lim, n):
    v = rng.normal(0, sd, n)
    bad = np.abs(v) > lim
    v[bad] = rng.uniform(-0.6, 0.6, bad.sum()) * lim
    return v


e_x = 540 + _tnorm(290, 660, N4)
e_y = C3[1] + _tnorm(230, 470, N4)
e_lag = rng.uniform(0, 0.9, N4)


def flame_w(t):
    tt = t - f_lag
    return ss(T_FLAME - 0.4, T_FLAME + 1.3, tt) * (1 - ss(T_LIVING - 0.1, T_LIVING + 1.1, tt)) * f_sel


def flame_pos(t):
    u = (f_u0 + t * 0.5) % 1.0
    w = 165.0 * (1 - u) ** 1.1 * (0.55 + 0.45 * np.sin(np.pi * 0.5 * np.minimum(u * 3.0, 1.0)))
    sway = (14.0 * np.sin(2.1 * t - u * 5.0) + 6.0 * np.sin(3.7 * t - u * 9.0)) * u
    x = 540.0 + w * f_side + sway
    y = Y_LINE3 - 8.0 - u * 390.0
    return x, y, u


def eq_w(t):
    return ss(T_LIVING + 0.2 + e_lag, T_END + 0.2 + e_lag * 0.4, t)


def still_amp(t):
    return 1.0 - ss(T_TRUE, T_END + 1.0, t)


def s34_pos(t):
    x, y = layer_pos(t)
    fx, fy, _ = flame_pos(t)
    fw = flame_w(t)
    x = x + (fx - x) * fw
    y = y + (fy - y) * fw
    ew = eq_w(t)
    a = 9.0 * still_amp(t)
    ex = e_x + a * np.sin(p_fq[:, 0] * 2.0 * t + p_ph[:, 0])
    ey = e_y + a * np.sin(p_fq[:, 1] * 2.0 * t + p_ph[:, 2])
    x = x + (ex - x) * ew
    y = y + (ey - y) * ew
    cw = capture_w(t)
    if np.any(cw > 0):
        ph = phi1(t) - phi1(T_PERH)
        r = c_re + (c_rt - c_re) * cw
        th = c_th + ph * cw
        cx = C3[0] + LA * r * np.cos(th)
        cy = C3[1] + LB * r * np.sin(th)
        x = np.where(cw > 0, cx, x)
        y = np.where(cw > 0, cy, y)
    return x, y


def s34_int(t):
    _, _, u = flame_pos(t)
    fw = flame_w(t)
    core = (1 - 0.6 * np.abs(f_side)) * (1 - ss(0.6, 1.0, u)) * ss(0.0, 0.06, u)
    loose = 1 - 0.6 * ss(T_FLAME - 0.4, T_FLAME + 1.2, t) * (1 - ss(T_LIVING, T_LIVING + 1.5, t))
    i = loose * (1 - fw) + fw * (0.25 + 0.5 * core)
    dim = 1 - 0.55 * ss(T_TRUE, T_END + 1.2, t)
    return i * dim


# scene 5: a stream wakes; part of the still field is swept back into the loop
c_sel = rng.uniform(size=N4) < 0.27
_ex, _ey = (e_x - C3[0]) / LA, (e_y - C3[1]) / LB
c_re = np.sqrt(_ex ** 2 + _ey ** 2)
c_th = np.arctan2(_ey, _ex)
c_rt = 1.0 + rng.normal(0, 0.07, N4)
c_lag = 0.3 + 1.6 * np.clip(c_re / 3.2, 0, 1) + rng.uniform(0, 0.4, N4)


def capture_w(t):
    return ss(T_PERH + c_lag, T_PERH + c_lag + 2.4, t) * c_sel


def s5_fade(t):
    return np.where(c_sel, 1.0 + 0.45 * capture_w(t), 1 - ss(T_PERH + 0.6, T_PATT + 1.6, t))


# ---------------------------------------------------------------- camera
def camera(t):
    """world point that sits at the focal point, and zoom."""
    cy = C1[1] + D * ss(28.4, 29.8, t)
    z = 1.0 - 0.12 * ss(T_ILYA, T_ILYA + 2.5, t) * (1 - ss(28.4, 29.8, t))
    return np.array([540.0, cy]), z


def to_screen(x, y, t):
    c, z = camera(t)
    k = SCALE * z
    return FX + (x - c[0]) * k, FY + (y - c[1]) * k


# ---------------------------------------------------------------- frame
def trail_len(t):
    """seconds of trail: long exposure at the start and end."""
    short = 0.22
    long_ = 2.6
    a = 1 - ss(T_STILL, T_STILL + 1.4, t)
    b = ss(T_WHAT, T_WHAT + 3.2, t)
    return short + (long_ - short) * max(a, b)


def _layer_dots(t, fn, inten, rad):
    out = []
    L = trail_len(t)
    exposure = (L - 0.22) / (2.6 - 0.22)
    K = int(round(16 + 104 * exposure))
    for k in range(K):
        tk = t - L * k / (K - 1)
        x, y = fn(tk)
        sx, sy = to_screen(x, y, t)
        f = (1 - k / K) ** (1.6 - 1.2 * exposure)
        f *= 1.0 / (1.0 + 6.0 * exposure)
        r = rad * (1.0 if k == 0 else 0.75)
        out.append(np.stack([sx, sy, inten * f, np.full_like(sx, r)], axis=1))
    return out


def dots(t):
    parts = []
    vis1 = 1 - ss(28.6, 29.6, t)
    if vis1 > 0:
        x0, y0 = loop_pos(t)
        boost = 1 + 1.4 * pulse(y0, t)
        thin_i = 1 - 0.45 * dip(t)
        parts += _layer_dots(t, lambda tk: loop_pos(tk, thin=dip(tk)), l_int * 0.5 * vis1 * boost * thin_i, 1.5)
    if T_ILYA - 0.5 < t < 30:
        draw = ss(T_ILYA, T_ILYA + 2.2, t)
        parts += heat_line_dots(t, C1[0], Y_LINE2, HALF2 * (0.05 + 0.95 * draw), heat2(t) / max(draw, 1e-3) * draw)
        hx, hy, u = heatpts_pos(t)
        w = heat2(t) * ss(0, 0.1, u) * (1 - ss(0.55, 1.0, u)) * (1 + 2.0 * pulse(hy, t)) * 0.35
        parts += _layer_dots(t, lambda tk: heatpts_pos(tk)[:2], w, 1.3)
    if t > T_TAKES - 1 and t < T_ILYA + 2:
        w = s_int * stream_int(t) * 0.6
        parts += _layer_dots(t, lambda tk: stream_pos(tk)[:2], w, 1.4)
    if 27.0 < t < 41.6:
        parts += heat_line_dots(t, 540.0, Y_LINE3, 800.0, heat3(t) * 1.15)
        vis = ss(28.3, 29.2, t)
        lit = 0.55 + 0.45 * ss(T_HEAT2, T_HEAT2 + 2.5, t) * (1 - 0.3 * ss(T_CUT, T_DISAP + 1, t))
        parts += _layer_dots(t, layer_pos, p_int * 0.34 * vis * lit, 1.4)
    if 41.6 <= t:
        lit = 0.55 + 0.45 * 0.7
        fl = ss(T_FLAME - 0.4, T_FLAME + 1.0, t) * (1 - ss(T_LIVING, T_LIVING + 1.0, t))
        parts += heat_line_dots(t, 540.0, Y_LINE3, 110.0, fl * 1.3)
        parts += _layer_dots(t, s34_pos, p_int * 0.34 * lit * s34_int(t) * s5_fade(t), 1.4)
    if t > T_PERH - 1:
        w = s_int * stream_int(t, T_PERH - 0.2, T_PERH + 2.6, T_EVERY, scene5=True) * 0.6
        parts += _layer_dots(t, lambda tk: stream_pos(tk, centre=C3)[:2], w, 1.4)
    if not parts:
        return np.zeros((1, 4)), 1.0
    a = np.concatenate(parts)
    m = (a[:, 2] > 1e-3) & (a[:, 0] > -40) & (a[:, 0] < W + 40) & (a[:, 1] > -40) & (a[:, 1] < H + 40)
    return a[m], 1.0
