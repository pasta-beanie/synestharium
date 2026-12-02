"""sim.py: reel 32, "When Does Purpose Become a Prison?". See brief.md.

Vocabulary (same look everywhere):
  core     soft bright disc: the purpose
  self     brightest point with a fading comet trail: you
  life     faint scattered dots that flare when the self passes: the rest of your life
  grooves  the self's path that stops fading and stacks into rings: rigid persistence

World units are full-res px relative to the core. The camera only zooms and pans (scene 4
split). Pure function of t and fixed seeds. dots(t) -> (array[N,4] x, y, intensity,
radius in full-res px, gain).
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


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_FOR = word_time("for")
T_WASTED = word_time("wasted")
T_2003 = word_time("2003")
T_FREELY = word_time("freely")
T_LIFE = word_time("life", after=19.0)
T_OBS = word_time("obsessive")
T_PRESS = word_time("pressure")
T_WORTH = word_time("worth")
T_ICE = word_time("ice")
T_FROM = word_time("from", after=37.0)
T_STOP = word_time("stop")
T_PERHAPS = word_time("perhaps")
T_CHOOSING = word_time("choosing")
T_PRISON = word_time("prison")
T_LEAVE = word_time("leave")
T_DISAPP = word_time("disappeared")
T_THERE = word_time("there", after=57.0)
T_END = 58.66


# ---------------------------------------------------------------- helpers
def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, b):
    return ease((t - a) / (b - a))


def bump(t, c, w):
    return np.exp(-((t - c) / w) ** 2)


# ---------------------------------------------------------------- trajectories
DT = 0.001
TS = np.arange(0.0, DUR + 2.0, DT)


def _main_params(t):
    base = 700 - 400 * ramp(t, 0.6, T_FOR)                      # spiral in
    amp = 40 * ramp(t, 1.5, 3.0)
    amp = amp + 80 * ramp(t, T_WASTED + 0.5, T_2003)             # loosen
    # obsessive: contract, flatten
    k = ramp(t, T_OBS, T_OBS + 1.2)
    base = base - 40 * k - 70 * ramp(t, T_OBS + 1.2, 37.0)
    amp = amp * (1 - k)
    # ice: jitter in radius
    jw = ramp(t, T_ICE - 0.3, T_ICE + 0.1) * (1 - ramp(t, T_ICE + 1.0, T_ICE + 1.6))
    jit = jw * (9 * np.sin(t * 41.0) + 6 * np.sin(t * 67.0 + 1.3))
    # attempt to leave
    out = 210 * bump(t, T_CHOOSING, 0.55)
    # release: wide and loose again
    rel = ramp(t, T_LEAVE, T_LEAVE + 2.5)
    base = base + 110 * rel
    amp = amp + 100 * rel
    fin = ramp(t, T_DISAPP + 0.3, T_END + 1.5)
    base = base * (1 - 0.8 * fin)
    amp = amp * (1 - fin)
    V = 900 - 270 * ramp(t, T_WASTED, T_2003) + 270 * ramp(t, T_OBS, T_OBS + 1.5)
    V = V - 270 * rel
    V = V * (1 - 0.97 * ramp(t, T_DISAPP + 0.5, T_END + 1.2))
    return base, amp, jit + out, V


def _integrate(params, k_lobes, phase):
    base, amp, extra, V = params(TS)
    th = np.zeros_like(TS)
    r = np.zeros_like(TS)
    for i in range(1, len(TS)):   # simple explicit integration, deterministic
        ri = base[i - 1] + amp[i - 1] * np.sin(k_lobes * th[i - 1] + phase) + extra[i - 1]
        r[i - 1] = ri
        th[i] = th[i - 1] + V[i - 1] / max(ri, 40.0) * DT
    r[-1] = r[-2]
    return np.stack([r * np.cos(th), r * np.sin(th)], 1), r, th


def _left_params(t):
    n = np.ones_like(t)
    return 300 * n, 120 * n, 0 * n, 630 * n


_cache = HERE / "out" / "_traj.npz"
_cache.parent.mkdir(parents=True, exist_ok=True)
_key = Path(__file__).stat().st_mtime
if _cache.exists() and float(np.load(_cache)["key"]) == _key:
    _z = np.load(_cache)
    P, R, TH, PL = _z["P"], _z["R"], _z["TH"], _z["PL"]
else:
    P, R, TH = _integrate(_main_params, 2.6, 0.0)
    PL, _, _ = _integrate(_left_params, 2.6, 1.1)
    np.savez(_cache, P=P, R=R, TH=TH, PL=PL, key=_key)

# left self escapes on a tangent after "stop"
_is = int(T_STOP / DT)
_lv = (PL[_is + 1] - PL[_is - 1]) / (2 * DT)
_lp = PL[_is].copy()


def pos(arr, t):
    i = np.clip(np.asarray(t) / DT, 0, len(TS) - 2)
    i0 = i.astype(int)
    f = (i - i0)[..., None]
    return arr[i0] * (1 - f) + arr[i0 + 1] * f


def left_pos(t):
    t = np.asarray(t, dtype=float)
    p = pos(PL, np.minimum(t, T_STOP))
    tau = np.maximum(t - T_STOP, 0.0)[..., None]
    return np.where(tau > 0, _lp + _lv * 1.3 * (1 - np.exp(-tau / 1.3)), p)


# ---------------------------------------------------------------- life dots
rng = np.random.default_rng(32)
NL = 70
_lr = np.sqrt(rng.uniform(250 ** 2, 480 ** 2, NL))
_la = rng.uniform(0, 2 * np.pi, NL)
LIFE = np.stack([_lr * np.cos(_la), _lr * np.sin(_la)], 1)
LIFE_SZ = rng.uniform(2.0, 3.4, NL)

# flare: proximity of the self, with a decaying peak hold, at 100 Hz
_FS = 100
_tf = np.arange(0, DUR + 1, 1 / _FS)
_pf = pos(P, _tf)
_d = np.linalg.norm(_pf[:, None, :] - LIFE[None], axis=2)
_prox = np.exp(-(_d / 45.0) ** 2)
_recv = 1 - ramp(_tf, T_PRESS, T_PRESS + 2.5) + ramp(_tf, T_LEAVE, T_LEAVE + 2.0)
_prox *= np.clip(_recv, 0, 1)[:, None]
FLARE = np.zeros_like(_prox)
_dec = np.exp(-1 / (_FS * 1.1))
for i in range(1, len(_tf)):
    FLARE[i] = np.maximum(_prox[i], FLARE[i - 1] * _dec)


def life_base(t):
    b = 0.32 * ramp(t, 2.4, 4.0)
    b = b * (1 - 0.65 * ramp(t, T_WASTED - 0.2, T_WASTED + 0.6))
    b = b + 0.2 * ramp(t, T_2003, T_2003 + 1.5)
    b = b + 0.5 * bump(t, T_LIFE + 0.2, 0.6)
    b = b * (1 - ramp(t, T_PRESS, T_PRESS + 3.5))
    b = b + 0.26 * ramp(t, T_LEAVE + 0.5, T_LEAVE + 3.0)
    b = b + 0.12 * bump(t, T_THERE, 1.2)
    return b


# ---------------------------------------------------------------- dust (hook)
ND = 500
_dr0 = rng.uniform(120, 520, ND)
_da0 = rng.uniform(0, 2 * np.pi, ND)
_dd = rng.uniform(0.0, 1.0, ND)
_dsp = rng.uniform(1.2, 2.2, ND)


def dust(t):
    if t > 3.2:
        return np.zeros((0, 4))
    u = np.clip((t + 0.6 - 0.8 * _dd) / _dsp, 0, 1)        # already in motion at t=0
    r = _dr0 * (1 - ease(u)) + 4
    a = _da0 + 2.2 * ease(u)
    inten = 0.5 * np.sin(np.pi * u) ** 0.7 * (u < 1)
    return np.stack([r * np.cos(a), r * np.sin(a), inten, np.full(ND, 1.1)], 1)


# ---------------------------------------------------------------- pieces
def core_dots(c, level, t):
    if level <= 1e-3:
        return np.zeros((0, 4))
    br = 1 + 0.05 * np.sin(t * 1.7)
    u = np.linspace(0, 1, 24)
    rs = (12 + 52 * u ** 1.6) * br
    ii = 0.10 * np.exp(-2.5 * u) * level
    ii[0] += 0.5 * level
    return np.stack([np.full(24, c[0]), np.full(24, c[1]), ii, rs], 1)


def trail(arrfn, t, length, n, i0=1.0, w=1.3, t_min=0.0):
    ts = t - np.linspace(0, length, n)
    ok = ts >= t_min
    ts = ts[ok]
    p = arrfn(ts)
    f = np.linspace(1, 0, n)[ok] ** 1.6
    return np.column_stack([p, i0 * f, w * (0.5 + 0.5 * f)])


def head(p, level, size=3.2):
    return np.array([[p[0], p[1], 1.4 * level, size],
                     [p[0], p[1], 0.10 * level, 12.0]])


def grooves(t):
    if t < T_OBS + 1.2:
        return np.zeros((0, 4))
    t1 = min(t, T_LEAVE)
    n = int((t1 - T_OBS - 1.2) * 700)
    if n < 2:
        return np.zeros((0, 4))
    ts = np.linspace(T_OBS + 1.2, t1, n)
    p = pos(P, ts)
    age_on = ramp(t - ts, 0.0, 1.5)   # the head's fading trail hands over to the groove
    inten = 0.15 + 0.25 * bump(t, T_PRISON + 0.3, 0.5)
    inten = inten * age_on * (1 - ramp(t, T_STOP - 0.1, T_STOP + 0.4) * 0.15)
    # crack where the self pushes out
    ang_out = float(TH[int(T_CHOOSING / DT)])
    a = np.arctan2(p[:, 1], p[:, 0])
    da = np.angle(np.exp(1j * (a - ang_out)))
    crack = 1 - ramp(t, T_CHOOSING - 0.3, T_CHOOSING + 0.2) * np.exp(-(da / 0.18) ** 2)
    inten = inten * crack
    q = p.copy()
    if t > T_LEAVE:
        tau = t - T_LEAVE
        rr = np.linalg.norm(p, axis=1)[:, None]
        nrm = p / rr
        j = np.sin(ts * 37.0)[:, None]
        q = p + nrm * (90 * ease(tau / 2.2) * (1 + 0.6 * j)) + \
            np.column_stack([-nrm[:, 1], nrm[:, 0]]) * (8 * tau * j)
        inten = inten * (1 + 1.5 * bump(tau, 0.15, 0.25)) * (1 - ramp(tau, 0.2, 2.2))
    return np.column_stack([q, inten, np.full(len(q), 0.75)])


def thread(p, t):
    lv = 0.10 * ramp(t, T_WORTH, T_WORTH + 0.8) * (1 - ramp(t, T_LEAVE - 0.2, T_LEAVE + 0.3))
    if lv <= 1e-3:
        return np.zeros((0, 4))
    s = np.linspace(0.12, 0.96, 160)[:, None]
    q = p[None] * s
    return np.column_stack([q, np.full(160, lv), np.full(160, 0.6)])


def cam(t):
    k = ramp(t, T_FROM, T_FROM + 1.8) * (1 - ramp(t, T_PERHAPS - 0.8, T_PERHAPS + 1.0))
    s = np.exp(np.log(0.55) * k)
    F = np.array([-436.0, 0.0]) * k
    return s, F


LEFT_OFF = np.array([-873.0, 0.0])


# ---------------------------------------------------------------- frame
def dots(t):
    parts = []
    # main system
    core_lv = ramp(t, 0.0, 1.6)
    core_lv *= 1 - ramp(t, T_STOP, T_STOP + 0.6) * (1 - ramp(t, T_PERHAPS, T_PERHAPS + 1.2))
    core_lv *= 1 - ramp(t, T_DISAPP, T_DISAPP + 1.8)
    parts.append(core_dots((0, 0), core_lv, t))
    parts.append(dust(t))
    if t >= 0.6:
        sl = ramp(t, 0.6, 0.9)
        p = pos(P, t)
        tl = 1.5 if t < T_OBS else 1.5
        parts.append(trail(lambda s: pos(P, s), t, tl, 700, 0.7 * sl, t_min=0.6))
        parts.append(head(p, sl))
        parts.append(thread(p, t))
    parts.append(grooves(t))
    fi = int(np.clip(t * _FS, 0, len(_tf) - 1))
    li = np.clip(life_base(t) + 0.8 * FLARE[fi], 0, 1.2) * 1.3
    parts.append(np.column_stack([LIFE, li, LIFE_SZ]))

    # left system (scene 4 only)
    lv = ramp(t, T_FROM + 0.3, T_FROM + 1.6) * (1 - ramp(t, T_PERHAPS - 0.8, T_PERHAPS + 0.3))
    if lv > 1e-3:
        lc = core_dots((0, 0), lv * (1 - ramp(t, T_STOP, T_STOP + 0.6)), t)
        tr = trail(left_pos, t, 1.5, 700, 0.7 * lv)
        hd = head(left_pos(t), lv)
        L = np.concatenate([lc, tr, hd])
        L[:, :2] += LEFT_OFF
        parts.append(L)

    D = np.concatenate([x for x in parts if len(x)], 0)
    s, F = cam(t)
    s = s * 0.8   # global scale (Ben, checkpoint 2)
    out = D.copy()
    out[:, 0] = CX + s * (D[:, 0] - F[0])
    out[:, 1] = CY + s * (D[:, 1] - F[1])
    out[:, 3] = D[:, 3] * np.sqrt(s)
    tail = 1 - 0.15 * ramp(t, T_END + 0.3, DUR)
    return out, 1.0 * tail
