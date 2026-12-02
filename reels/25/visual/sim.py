"""sim.py: reel 25, Kuramoto field with a live order-parameter readout. See brief.md.

Vocabulary (same look everywhere):
  node+hand   fixed point, a dot-chain hand at its phase, bright tip that flares at 12 o'clock
  phase dot   the same phase placed on the readout ring
  arrow       Z = mean(exp(i*theta)), recomputed from theta every frame
  halo        dotted circle around the perturbed node
  stream      tiny travelling dots node<->ring (scene 4 only)

Angles are clockwise from 12 o'clock: direction (sin th, -cos th) in screen coords.
dots(t) -> (array[N,4] x, y, intensity, radius full-res px), gain.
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
FX, FY = 540.0, 880.0          # field centre
RX, RY, RR = 540.0, 420.0, 125.0  # readout ring
SP = 68.0                       # hex spacing
HAND = 25.0


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_WANDER = word_time("wandering")
T_TIME = word_time("time")
T_PICTURE = word_time("picture")
T_EACH = word_time("each")
T_NUDGES = word_time("nudges")
T_STRONG = word_time("strongly")
T_BEAT1 = word_time("beat", after=17.0)
T_IN = word_time("in", after=19.0)
T_BEHAV = word_time("behavior")
T_ORDER = word_time("order")
T_TIMING = word_time("timing", after=29.0)
T_STRENGTH = word_time("strength")
T_PARTS = word_time("parts", after=33.0)
T_TURN = word_time("turn")
T_CIRC = word_time("circular")
T_KNOCK = word_time("knock")
T_PULLS = word_time("pulls", after=46.0)
T_SHIFTS = word_time("shifts")
T_NO = word_time("no", after=53.0)
T_SHAPE = word_time("shape")
T_END = WORDS[-1]["e"]


def ss(a, b, x):
    u = np.clip((x - a) / (b - a), 0.0, 1.0)
    return u * u * (3 - 2 * u)


# ---------------------------------------------------------------- lattice
_ax = [(q, r) for q in range(-4, 5) for r in range(-4, 5) if abs(q + r) <= 4]
_ax.sort(key=lambda a: (max(abs(a[0]), abs(a[1]), abs(a[0] + a[1])), np.arctan2(a[1], a[0])))
AX = np.array(_ax, float)
N = len(AX)
PX = SP * (AX[:, 0] + AX[:, 1] / 2)
PY = SP * (AX[:, 1] * np.sqrt(3) / 2)
RING = np.max(np.abs(np.stack([AX[:, 0], AX[:, 1], AX[:, 0] + AX[:, 1]])), axis=0)
FIRST3 = [0, 1, 4]                         # centre + two neighbours
HALO = int(np.argmin((PX - SP * 1.5) ** 2 + (PY + SP * 1.73) ** 2))  # ring-2 node, upper right

rng = np.random.default_rng(25)
OMEGA = 2 * np.pi * 0.4 + rng.normal(0, 0.5, N)
TH0_MAIN = rng.uniform(0, 2 * np.pi, N)
TH0_HOOK = rng.uniform(0, 2 * np.pi, N)

# ---------------------------------------------------------------- dynamics
DT = 1 / 240
KMAX = 2.4
KICK_RAD = 2.95
KICK_LEN = 0.25


def kick_rate(t, t0):
    # smooth bump on [t0, t0+KICK_LEN] whose integral is KICK_RAD
    u = (t - t0) / KICK_LEN
    if u <= 0 or u >= 1:
        return 0.0
    return KICK_RAD / KICK_LEN * 2 * np.sin(np.pi * u) ** 2


def deriv(th, K, kick):
    Z = np.mean(np.exp(1j * th))          # recomputed at every substep
    d = OMEGA + K * np.imag(Z * np.exp(-1j * th))
    d[HALO] += kick
    return d


def integrate(th0, t0, t1, Kf, kf):
    n = int(round((t1 - t0) / DT))
    out = np.empty((n + 1, N))
    th = th0.copy()
    out[0] = th
    for i in range(n):
        t = t0 + i * DT
        k1 = deriv(th, Kf(t), kf(t))
        k2 = deriv(th + DT / 2 * k1, Kf(t + DT / 2), kf(t + DT / 2))
        k3 = deriv(th + DT / 2 * k2, Kf(t + DT / 2), kf(t + DT / 2))
        k4 = deriv(th + DT * k3, Kf(t + DT), kf(t + DT))
        th = th + DT / 6 * (k1 + 2 * k2 + 2 * k3 + k4)
        out[i + 1] = th
    return out


T_MAIN0 = 6.0
T_KICK1 = T_WANDER - 0.15
T_KICK2 = word_time("off") - 0.1


def K_main(t):
    return KMAX * float(ss(T_NUDGES, T_BEAT1 - 1.5, t))


_CACHE = HERE / "out" / "theta_cache.npz"


def _build():
    # hook run: burn in locked, then play 0..7 with a kick
    burn = integrate(TH0_HOOK, -20.0, 0.0, lambda t: KMAX, lambda t: 0.0)[-1]
    hook = integrate(burn, 0.0, 7.0, lambda t: KMAX, lambda t: kick_rate(t, T_KICK1))
    main = integrate(TH0_MAIN, T_MAIN0, DUR + 0.1, K_main, lambda t: kick_rate(t, T_KICK2))
    ref = integrate(TH0_MAIN, T_MAIN0, DUR + 0.1, K_main, lambda t: 0.0)
    return hook, main, ref


def _load():
    key = np.array([N, DT, KMAX, KICK_RAD, T_KICK1, T_KICK2, T_NUDGES, T_STRONG, OMEGA.sum()])
    if _CACHE.exists():
        z = np.load(_CACHE)
        if z["key"].shape == key.shape and np.allclose(z["key"], key):
            return z["hook"], z["main"], z["ref"]
    hook, main, ref = _build()
    _CACHE.parent.mkdir(parents=True, exist_ok=True)
    np.savez(_CACHE, key=key, hook=hook, main=main, ref=ref)
    return hook, main, ref


HOOK, MAIN, REF = _load()


def _interp(arr, t0, t):
    x = (t - t0) / DT
    i = int(np.clip(np.floor(x), 0, len(arr) - 2))
    f = float(np.clip(x - i, 0, 1))
    return arr[i] * (1 - f) + arr[i + 1] * f


def theta_hook(t):
    return _interp(HOOK, 0.0, t)


def theta_main(t):
    return _interp(MAIN, T_MAIN0, t)


def theta_ref(t):
    return _interp(REF, T_MAIN0, t)


def order(th):
    return np.mean(np.exp(1j * th))


# ---------------------------------------------------------------- drawing helpers
def seg(x0, y0, x1, y1, inten, rad, step=1.6):
    """Dot chain from (x0,y0) to (x1,y1); arrays broadcast. Returns [M,4]."""
    x0, y0, x1, y1, inten = np.broadcast_arrays(*(np.atleast_1d(np.asarray(v, float)) for v in (x0, y0, x1, y1, inten)))
    L = np.hypot(x1 - x0, y1 - y0)
    n = int(np.ceil(L.max() / step)) + 1 if L.size else 1
    u = np.linspace(0, 1, n)[None, :]
    xs = x0[:, None] + (x1 - x0)[:, None] * u
    ys = y0[:, None] + (y1 - y0)[:, None] * u
    I = np.repeat(inten[:, None], n, 1)
    # density correction: shorter chains have denser dots -> scale intensity
    I = I * np.clip(L[:, None] / max(L.max(), 1e-6), 0, 1) ** 0 * (step / np.maximum(L[:, None] / (n - 1), 1e-3)).clip(0, 1)
    R = np.full_like(xs, rad)
    return np.stack([xs.ravel(), ys.ravel(), I.ravel(), R.ravel()], 1)


def circle(cx, cy, r, inten, rad, step=2.0, frac=1.0, start=0.0):
    n = max(int(2 * np.pi * r * frac / step), 2)
    a = start + np.linspace(0, 2 * np.pi * frac, n, endpoint=frac < 1)
    return np.stack([cx + r * np.sin(a), cy - r * np.cos(a), np.full(n, inten), np.full(n, rad)], 1)


def flare(th):
    w = (th + np.pi) % (2 * np.pi) - np.pi
    return np.exp(-w * w / (2 * 0.28 ** 2))


def bump(t, c, w):
    return float(np.exp(-((t - c) / w) ** 2))


def edir(th):
    return np.sin(th), -np.cos(th)


# ---------------------------------------------------------------- layouts
CX, CY = 540.0, 760.0           # mandala / chain centre
RRING = 330.0                   # hands' circle in scenes 4-6
SEG = 280.0 / N                 # link length: full coherence reaches 280 px
HEXX, HEXY = FX + PX, FY + PY
_ang = np.mod(np.arctan2(PX, -PY), 2 * np.pi) + 1e-3 * np.hypot(PX, PY)
_slot = np.empty(N, int)
_slot[np.argsort(_ang)] = np.arange(N)
SLOT_A = 2 * np.pi * _slot / N + np.pi / N
RINGX, RINGY = CX + RRING * np.sin(SLOT_A), CY - RRING * np.cos(SLOT_A)
T_MORPH0, T_MORPH1 = 32.5, 34.3


def layout(t):
    """world node positions (screen px at zoom 1)."""
    if t < T_MORPH0:
        return HEXX, HEXY
    u = float(ss(T_MORPH0, T_MORPH1, t))
    # glide along a gentle swirl so the rearrangement reads as one motion
    x = HEXX + (RINGX - HEXX) * u
    y = HEXY + (RINGY - HEXY) * u
    sw = 0.35 * np.sin(np.pi * u)
    dx, dy = x - CX, y - CY
    return CX + dx * np.cos(sw) - dy * np.sin(sw), CY + dx * np.sin(sw) + dy * np.cos(sw)


def camera(t):
    """-> zoom, focus (world), where the focus lands (screen). screen = S + z*(p - F)."""
    if t < 7.0:
        hx, hy = HEXX[HALO], HEXY[HALO]
        w = float(ss(3.9, 6.0, t))
        z = 3.6 + (1.0 - 3.6) * w
        F = (hx + (FX - hx) * w, hy + (FY - hy) * w)
        S = (540 + (FX - 540) * w, 800 + (FY - 800) * w)
        return z, F, S
    if t < 30.0:
        z = 2.4 + (1.0 - 2.4) * float(ss(T_EACH - 0.2, T_EACH + 3.2, t))
        return z, (FX, FY), (FX, FY)
    w = float(ss(44.0, 45.3, t)) * (1 - float(ss(52.8, 54.8, t)))
    z = 1.0 + 0.38 * w - 0.08 * float(ss(56.0, DUR, t))
    F = ((RINGX[HALO] + CX) / 2, (RINGY[HALO] + CY) / 2)
    S = (F[0] + (540 - F[0]) * w, F[1] + (780 - F[1]) * w)
    if w == 0:
        F = S = (CX, CY)
    return z, F, S


def proj(cam, x, y):
    z, F, S = cam
    return S[0] + z * (np.asarray(x) - F[0]), S[1] + z * (np.asarray(y) - F[1])


def trail_len(t):
    if t < 7.0:
        return 0.32
    return 0.32 + 0.33 * float(ss(7.0, 8.0, t)) * (1 - float(ss(19.5, 22.0, t))) + 0.1 * float(ss(22.0, 24.0, t))


def field(thf, t, vis, cam, bright=1.0):
    """nodes + hands + tip trails."""
    m = vis > 1e-3
    if not m.any():
        return np.zeros((0, 4))
    z = cam[0]
    wx, wy = layout(t)
    x, y = proj(cam, wx[m], wy[m])
    a = thf(t)[m]
    v = vis[m] * bright
    L = HAND * z * (0.4 + 0.6 * vis[m])
    ex, ey = edir(a)
    tx, ty = x + L * ex, y + L * ey
    fl = flare(a)
    sz = z ** 0.5
    out = [
        np.stack([x, y, 0.28 * v, np.full_like(x, 2.0 * sz)], 1),
        seg(x, y, tx, ty, 0.45 * v, 1.25 * sz),
        np.stack([tx, ty, (0.55 + 0.9 * fl) * v, (2.2 + 1.4 * fl) * sz], 1),
    ]
    TL = trail_len(t)
    K = 22
    for k in range(1, K):
        ak = thf(t - TL * k / K)[m]
        f = (1 - k / K) ** 1.4
        ex, ey = edir(ak)
        out.append(np.stack([x + L * ex, y + L * ey, 0.32 * f * v, np.full_like(x, 1.5 * sz)], 1))
    return np.concatenate(out)


def halo(t, cam, a):
    if a <= 1e-3:
        return np.zeros((0, 4))
    wx, wy = layout(t)
    x, y = proj(cam, wx[HALO], wy[HALO])
    return circle(x, y, (HAND + 10) * cam[0], 0.7 * a, 1.3, step=4.0, start=0.3 * t)


# ---------------------------------------------------------------- scenes
def scene1(t):
    cam = camera(t)
    vis = np.ones(N) * (1 - ss(5.8, 6.9, t))
    h = ss(1.6, 2.4, t) * (1 - ss(5.3, 6.2, t))
    return [field(theta_hook, t, vis, cam), halo(t, cam, h * vis[0])]


def main_vis(t):
    vis = np.zeros(N)
    vis[FIRST3] = ss(T_PICTURE - 0.4, T_PICTURE + 0.8, t)
    rest = np.setdiff1d(np.arange(N), FIRST3)
    d = np.hypot(PX[rest], PY[rest]) / (4 * SP)
    t0 = T_EACH - 0.1 + 2.3 * d
    vis[rest] = ss(t0, t0 + 0.9, t)
    return vis


ORDER_IDX = np.arange(N) / N          # centre-out arrival order
T_FLY = T_BEHAV - 0.1
T_BACK = T_NO + 0.15


def chain(t, th, cam):
    """links fly from hands, attach tip to tail; the chain end is N*SEG*Z."""
    out = []
    z = cam[0]
    ex, ey = edir(th)
    # cumulative chain vertices in arrival order (index order)
    vx = CX + SEG * np.concatenate([[0], np.cumsum(ex)])
    vy = CY + SEG * np.concatenate([[0], np.cumsum(ey)])
    tl = T_FLY + 2.6 * ORDER_IDX
    u = ss(tl, tl + 0.8, t)
    tb = T_BACK + 1.9 * (1 - ORDER_IDX)
    u2 = ss(tb, tb + 0.9, t)
    wx, wy = layout(t)
    attached = (u >= 1) & (u2 <= 0)
    flying = ((u > 0) & (u < 1)) | ((u2 > 0) & (u2 < 1))
    # attached links as one continuous bright line
    idx = np.nonzero(attached)[0]
    # attached links form a prefix 0..m-1: draw them straight from the centre to their
    # true summed endpoint (vx[m], vy[m]), evenly spaced; links in flight aim at that tip
    m = idx.max() + 1 if len(idx) else 0
    k = np.arange(m + 1) / max(m, 1)
    vx = vx.copy(); vy = vy.copy()
    vx[:m + 1] = CX + k * (vx[m] - CX)
    vy[:m + 1] = CY + k * (vy[m] - CY)
    vx[m + 1:] = vx[m]
    vy[m + 1:] = vy[m]
    if len(idx):
        sx, sy = proj(cam, vx[idx], vy[idx])
        ox, oy = proj(cam, vx[idx + 1], vy[idx + 1])
        pulse = 1 + 0.6 * bump(t, T_STRENGTH + 0.2, 0.4)
        out.append(seg(sx, sy, ox, oy, 0.55 * pulse, 1.7, step=1.3))
        out.append(np.stack([sx, sy, np.full(len(sx), 0.35), np.full(len(sx), 1.9)], 1))
        last = idx.max()
        if attached.all():
            tf = bump(t, T_TIMING + 0.15, 0.3)
            ux, uy = proj(cam, vx[-1], vy[-1])
            out.append(np.array([[ux, uy, 1.2 + 0.9 * tf, (3.6 + 2.5 * tf) * z ** 0.5]]))
        else:
            ux, uy = proj(cam, vx[last + 1], vy[last + 1])
            out.append(np.array([[ux, uy, 0.9, 3.0 * z ** 0.5]]))
    # links in flight: true direction always, length morphs hand <-> link
    fi = np.nonzero(flying)[0]
    if len(fi):
        w = np.where(u2[fi] > 0, 1 - u2[fi], u[fi])
        hx, hy = wx[fi], wy[fi]
        bx = hx + (vx[fi] - hx) * w
        by = hy + (vy[fi] - hy) * w
        L = HAND + (SEG - HAND) * w
        sx, sy = proj(cam, bx, by)
        ox, oy = proj(cam, bx + L * ex[fi], by + L * ey[fi])
        out.append(seg(sx, sy, ox, oy, 0.75, 1.5 * z ** 0.5, step=1.2))
        out.append(np.stack([ox, oy, np.full(len(fi), 1.0), np.full(len(fi), 2.4 * z ** 0.5)], 1))
    return out


def reach_ring(t, cam):
    frac = float(ss(T_IN, T_IN + 1.8, t))
    a = 1 - float(ss(T_MORPH0 - 0.3, T_MORPH0 + 1.0, t))
    if frac <= 0 or a <= 0:
        return []
    z = cam[0]
    x, y = proj(cam, CX, CY)
    I = (0.16 + 0.35 * bump(t, T_STRENGTH + 0.3, 0.45)) * a
    return [circle(float(x), float(y), N * SEG * z, I, 1.1, step=2.5, frac=frac),
            np.array([[float(x), float(y), 0.5 * a * frac, 2.2]])]


def mandala(t, th, cam):
    """spokes, inward beat pulses from each hand, outward rings from the chain."""
    out = []
    z = cam[0]
    a_sp = float(ss(T_MORPH1 - 0.6, T_MORPH1 + 0.6, t)) * (1 - 0.6 * float(ss(T_NO, T_NO + 2.5, t)))
    a_in = (float(ss(T_PARTS - 0.4, T_PARTS + 0.4, t)) * (1 - 0.75 * float(ss(T_TURN - 0.6, T_TURN + 0.2, t)))
            + 0.75 * float(ss(T_CIRC - 0.6, T_CIRC + 0.2, t))) * (1 - 0.35 * float(ss(T_NO + 2.0, DUR, t)))
    a_out = float(ss(T_TURN - 0.4, T_TURN + 0.4, t)) * (1 - float(ss(T_NO, T_NO + 1.2, t)))
    cx, cy = proj(cam, CX, CY)
    sx, sy = proj(cam, RINGX, RINGY)
    if a_sp > 0:
        out.append(seg(np.full(N, cx), np.full(N, cy), sx, sy, 0.05 * a_sp, 1.0, step=3.0))
    if a_in > 0:
        f = np.mod(th, 2 * np.pi) / (2 * np.pi)
        g = np.clip(f / 0.72, 0, 1)
        e = g * g * (3 - 2 * g)
        r = 1 - 0.94 * e
        I = a_in * 1.0 * np.sin(np.pi * g) ** 0.6 * (f < 0.72)
        for k, lag in enumerate((0.0, 0.012, 0.024)):
            rr = np.clip(r + lag * 6, 0, 1)
            out.append(np.stack([cx + (sx - cx) * rr, cy + (sy - cy) * rr, I * (1 - 0.3 * k),
                                 np.full(N, 2.3 - 0.4 * k)], 1))
    if a_out > 0:
        psi = np.angle(order(th) * 1j)                     # clockwise-from-up phase
        psi = np.angle(np.mean(np.exp(1j * th)))
        f = np.mod(psi - 0.72 * 2 * np.pi, 2 * np.pi) / (2 * np.pi)
        g = min(f / 0.72, 1.0)
        e = g * g * (3 - 2 * g)
        rad = (20 + (RRING - 50) * e) * z
        I = a_out * 0.55 * np.sin(np.pi * g) ** 0.6 * (f < 0.72)
        if I > 0.005:
            out.append(circle(float(cx), float(cy), rad, I, 1.6, step=3.0))
    return out


def trace(t, cam):
    """chain-end deviation from the no-kick run, magnified x8, in the co-rotating frame."""
    a = ss(T_KICK2 - 0.1, T_KICK2 + 0.2, t) * (1 - ss(51.5, 53.0, t))
    if a <= 0:
        return []
    ts = np.arange(T_KICK2 - 0.1, t, 1 / 120)
    if len(ts) < 2:
        return []
    Zm = np.array([order(theta_main(s_)) for s_ in ts])
    Zr = np.array([order(theta_ref(s_)) for s_ in ts])
    Zr_now = order(theta_ref(t))
    D = 8 * (Zm - Zr) * np.conj(Zr / np.abs(Zr)) * (Zr_now / abs(Zr_now))
    P = Zr_now + D                                       # complex, cos/sin convention
    wx = CX + N * SEG * P.imag
    wy = CY - N * SEG * P.real
    x, y = proj(cam, wx, wy)
    I = 0.8 * a * (1 + 1.2 * bump(t, T_SHIFTS + 0.2, 0.4)) * np.exp(-(t - ts) / 4.0)
    return [np.stack([x, y, I, np.full(len(x), 1.8)], 1)]


def scene_main(t):
    cam = camera(t)
    th = theta_main(t)
    dim = 1 - 0.65 * float(ss(20.3, 21.6, t)) * (1 - float(ss(T_MORPH0, T_MORPH1, t)))
    bright = dim * (1.0 + 0.5 * bump(t, T_BEAT1, 0.35) + 0.4 * bump(t, T_SHAPE + 0.1, 0.4))
    parts = [field(theta_main, t, main_vis(t), cam, bright)]
    if t > T_IN - 0.1:
        parts += reach_ring(t, cam)
        parts += chain(t, th, cam)
    if t > T_MORPH1 - 0.7:
        parts += mandala(t, th, cam)
    h = ss(T_KICK2 - 1.0, T_KICK2 - 0.3, t) * (1 - ss(50.5, 52.0, t))
    if h > 0:
        parts.append(halo(t, cam, h))
    if T_KICK2 - 0.2 < t < 53.5:
        parts += trace(t, cam)
    return parts


def dots(t):
    parts = []
    if t < 7.0:
        parts += scene1(t)
    if t >= T_PICTURE - 0.5:
        parts += scene_main(t)
    parts = [p for p in parts if len(p)]
    gain = 1.0 - 0.22 * float(ss(T_END + 0.3, DUR, t))
    if not parts:
        return np.zeros((1, 4)), gain
    return np.concatenate(parts), gain


if __name__ == "__main__":
    # diagnostics
    th = MAIN[1000]
    Z = order(th)
    mf = OMEGA + 2.0 * np.imag(Z * np.exp(-1j * th))
    pw = OMEGA + 2.0 / N * np.sin(th[None, :] - th[:, None]).sum(1)
    print("mean-field vs pairwise max diff:", np.abs(mf - pw).max())
    for tt in [0, 3.5, 4, 4.5, 5, 5.5, 6]:
        print(f"hook t={tt}: R={abs(order(theta_hook(tt))):.3f}")
    for tt in [7, 10, 12, 14, 15, 16, 17, 18, 20, 44.5, 45.2, 46, 46.5, 47, 47.5, 48, 50]:
        print(f"main t={tt}: R={abs(order(theta_main(tt))):.3f}  K={K_main(tt):.2f}")
    print("N", N, "HALO", HALO)
