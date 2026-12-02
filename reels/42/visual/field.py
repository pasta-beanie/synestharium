"""field.py: the physics for reel 42 (a wave-field reservoir with a trained readout).

A damped 2-D wave equation on a 128x128 grid covering a disc (radius 250 px, scene units,
centred on the origin), stepped at 240 Hz. Sources are Gaussian kicks. Everything is
deterministic (fixed seeds) and precomputed once, then cached in visual/cache/.

The readout is real: probe features are leaky-integrated local energies at five fixed
points, normalised; a ridge regression is fitted on simulated one- and two-input
sequences (target +1 if B came last, -1 if A came last) and tested on held-out ones. The
pointer in the visual is tanh of that readout on the live features, gated by how much
energy is left, then smoothed by a critically damped spring. Nothing about the answer is
scripted.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
CACHE = HERE / "cache"

R_DISC = 250.0
N = 128
L = 285.0                       # grid half-width (disc + sponge)
H = 2 * L / N
C = 170.0                       # wave speed, px/s
DT = 1 / 240
GAMMA = 0.22                    # damping, 1/s
FPS = 60
T0 = -1.5                       # pre-roll so frame one is already alive

xs = (np.arange(N) + 0.5) * H - L
GX, GY = np.meshgrid(xs, xs)                       # GY rows (y), GX cols (x)
GR = np.hypot(GX, GY)
SPONGE = GAMMA + 9.0 * np.clip((GR - R_DISC) / 30.0, 0, 1) ** 2
WALL = (GR < L - 2 * H).astype(float)            # fixed (zero) boundary beyond the sponge
K2 = 2.0 ** 2                                    # weak restoring force: no static offset survives

# ports: where inputs enter the disc (scene units, y down)
PORT = {"A": np.array([-210.0, -135.0]), "B": np.array([-210.0, 135.0])}
PORT = {k: v / np.hypot(*v) * (R_DISC - 6) for k, v in PORT.items()}
_a1 = np.deg2rad(np.arange(10) * 36 + 18); _a2 = np.deg2rad(np.arange(6) * 60)
PROBES = np.r_[np.c_[190 * np.cos(_a1), 190 * np.sin(_a1)], np.c_[95 * np.cos(_a2), 95 * np.sin(_a2)]]
OPEN_PULSES = [(-115.0, -55.0), (105.0, 75.0)]


def kick(x, y, sigma):
    """Zero-mean bump (a Gaussian minus a wider one of equal mass): a ripple, no offset."""
    d2 = (GX - x) ** 2 + (GY - y) ** 2
    g1 = np.exp(-d2 / (2 * sigma ** 2)); g2 = np.exp(-d2 / (2 * (2 * sigma) ** 2)) / 4
    return g1 - g2


def input_kicks(kind, t):
    """A = one kick at port A at t; B = two kicks at port B, 0.12 s apart."""
    p = PORT[kind]
    if kind == "A":
        return [(t, p[0], p[1], 1.0, 9.0)]
    return [(t - 0.12, p[0], p[1], 0.8, 9.0), (t, p[0], p[1], 0.8, 9.0)]


def simulate(kicks, t_start, t_end, sample_fn=None, sample_every=4):
    """Leapfrog wave equation. kicks: (t, x, y, amp, sigma). sample_fn(t, u, u_prev) is
    called every `sample_every` steps (240/4 = 60 Hz)."""
    u = np.zeros((N, N)); up = np.zeros((N, N))
    kicks = sorted(kicks)
    cache = {}
    ki = 0
    n = int(round((t_end - t_start) / DT))
    a = (C * DT / H) ** 2
    g = SPONGE * DT / 2
    for i in range(n + 1):
        t = t_start + i * DT
        lap = (np.roll(u, 1, 0) + np.roll(u, -1, 0) + np.roll(u, 1, 1) + np.roll(u, -1, 1) - 4 * u)
        un = (2 * u - up * (1 - g) + a * lap - (K2 * DT * DT) * u) / (1 + g)
        while ki < len(kicks) and kicks[ki][0] <= t:
            kt, kx, ky, amp, sig = kicks[ki]
            key = (kx, ky, sig)
            if key not in cache:
                cache[key] = kick(kx, ky, sig)
            un += amp * 0.9 * cache[key]
            ki += 1
        un *= WALL
        up, u = u, un
        if sample_fn is not None and i % sample_every == 0:
            sample_fn(t, u, up)
    return u


# ----------------------------------------------------------------------------- probes

def probe_idx():
    out = []
    for x, y in PROBES:
        c = int((x + L) / H); r = int((y + L) / H)
        out.append((slice(r - 1, r + 2), slice(c - 1, c + 2)))
    return out


PIDX = probe_idx()
OMEGA = C * 2 * np.pi / 40.0
TAUS = (0.4, 1.5, 4.0)               # two memory timescales per probe, like a liquid's fading traces


class Features:
    """Leaky-integrated local energy at each probe, at two timescales."""

    def __init__(self):
        self.f = np.zeros((len(TAUS), len(PROBES)))

    def update(self, u, up, dt):
        ut = (u - up) / DT
        e = np.array([np.mean(u[s] ** 2 + (ut[s] / OMEGA) ** 2) for s in PIDX])
        for i, tau in enumerate(TAUS):
            self.f[i] += dt / tau * (e - self.f[i])
        return self.f.copy()


def normalise(f):
    """Scale-free features: log energy of each probe relative to the mean, per timescale.
    Returns (features, total energy at the short timescale)."""
    lf = np.log(f + 1e-9)
    x = (lf - lf.mean(axis=1, keepdims=True)).ravel()
    return x, float(f[0].sum())


# ----------------------------------------------------------------------------- training

def make_sequences(rng, n):
    seqs = []
    for k in range(n):
        t1 = rng.uniform(0.3, 0.8)
        if k % 5 == 4:                                  # some single inputs
            last = "A" if rng.random() < 0.5 else "B"
            seqs.append(([(last, t1)], t1, last))
            continue
        first = "A" if rng.random() < 0.5 else "B"
        second = "B" if first == "A" else "A"
        t2 = t1 + rng.uniform(0.8, 4.5)
        seqs.append(([(first, t1), (second, t2)], t2, second))
    return seqs


def run_sequence(inputs, t_last, d_max=8.0):
    kicks = [k for kind, t in inputs for k in input_kicks(kind, t)]
    feats = Features()
    rows = []

    def sample(t, u, up):
        f = feats.update(u, up, DT * 4)
        d = t - t_last
        if 1.0 <= d <= d_max:
            rows.append((d, *normalise(f)))
    simulate(kicks, 0.0, t_last + d_max, sample)
    return rows


def train(seed=7, n_train=60, n_test=20):
    rng = np.random.default_rng(seed)
    data = []
    for split, n in (("train", n_train), ("test", n_test)):
        for inputs, t_last, last in make_sequences(rng, n):
            y = 1.0 if last == "B" else -1.0
            for d, xn, tot in run_sequence(inputs, t_last):
                data.append((split, d, xn, tot, y))
    X = np.array([np.r_[xn, 1.0] for s, d, xn, tot, y in data if s == "train"])
    Y = np.array([y for s, d, xn, tot, y in data if s == "train"])
    lam = 1.0
    w = np.linalg.solve(X.T @ X + lam * np.eye(X.shape[1]), X.T @ Y)
    test = [(d, xn, tot, y) for s, d, xn, tot, y in data if s == "test"]
    acc = np.mean([np.sign(np.r_[xn, 1.0] @ w) == y for d, xn, tot, y in test])
    for lo, hi in ((1, 2), (2, 4), (4, 6), (6, 8)):
        sel = [np.sign(np.r_[xn, 1.0] @ w) == y for d, xn, tot, y in test if lo <= d < hi]
        print(f"    held-out accuracy {lo}-{hi} s after the last input: {100 * np.mean(sel):.0f}% ({len(sel)} samples)")
    # energy left after one input, by delay: for the gate (no answer once it has settled)
    tots = {}
    for d, xn, tot, y in test:
        tots.setdefault(round(d), []).append(tot)
    e_by_d = {k: float(np.median(v)) for k, v in sorted(tots.items())}
    return w, float(acc), e_by_d


# ----------------------------------------------------------------------------- timeline

def timeline_inputs():
    """(kind, t) for every input in the reel, on the reel clock."""
    return [("A", 12.0), ("A", 22.06), ("B", 25.82), ("B", 33.94), ("A", 34.96), ("A", 54.98)]


def rain_kicks(rng, t0, t1, rate, amp=0.32):
    out = []
    t = t0
    while True:
        t += rng.exponential(1 / rate)
        if t >= t1:
            break
        r = R_DISC * 0.9 * np.sqrt(rng.random()); a = rng.uniform(0, 2 * np.pi)
        out.append((t, r * np.cos(a), r * np.sin(a), amp * rng.uniform(0.6, 1.0), 6.0))
    return out


def main_kicks(dur):
    rng = np.random.default_rng(42)
    k = []
    for t in (-1.0, dur - 1.0):                        # the opening pulses, and again at the end
        for x, y in OPEN_PULSES:
            k.append((t, x, y, 1.5, 11.0))
    k += rain_kicks(rng, T0, 8.6, 7.0)                 # scene 1 rain, stops for scene 2
    k += rain_kicks(rng, 57.6, dur, 5.0)               # rain returns for the ending
    for kind, t in timeline_inputs():
        k += input_kicks(kind, t)
    return k


def precompute(dur, lattice):
    """Field samples at the lattice points (60 fps), probe features, readout and pointer,
    plus a rain-only field for the other discs in scene 5. Cached by content hash."""
    key = hashlib.sha1(json.dumps([dur, lattice.shape[0], float(lattice.sum()), C, GAMMA,
                                   timeline_inputs(), 7]).encode()).hexdigest()[:12]
    path = CACHE / f"field_{key}.npz"
    if path.exists():
        z = np.load(path)
        return {k: z[k] for k in z.files}
    CACHE.mkdir(exist_ok=True)
    print("  field: training the readout (once, cached)...", flush=True)
    w, acc, e_by_d = train()
    print(f"  field: held-out accuracy {acc * 100:.1f}%", flush=True)

    # bilinear sampling weights for the lattice points
    gx = (lattice[:, 0] + L) / H - 0.5; gy = (lattice[:, 1] + L) / H - 0.5
    x0 = np.floor(gx).astype(int); y0 = np.floor(gy).astype(int)
    fx = gx - x0; fy = gy - y0

    def at_lattice(u):
        return ((1 - fx) * (1 - fy) * u[y0, x0] + fx * (1 - fy) * u[y0, x0 + 1]
                + (1 - fx) * fy * u[y0 + 1, x0] + fx * fy * u[y0 + 1, x0 + 1])

    n_frames = int(round(dur * FPS)) + 2
    field = np.zeros((n_frames, len(lattice)), np.float32)
    feats = np.zeros((n_frames, len(TAUS) * len(PROBES)), np.float32)
    tots = np.zeros(n_frames, np.float32)
    pe = np.zeros((n_frames, len(PROBES)), np.float32)       # raw short-timescale probe energy
    fe = Features()

    def sample_main(t, u, up):
        f = fe.update(u, up, DT * 4)
        k = int(round(t * FPS))
        if 0 <= k < n_frames:
            field[k] = at_lattice(u)
            xn, tot = normalise(f)
            feats[k] = xn; tots[k] = tot; pe[k] = f[0]
    print("  field: simulating the reel...", flush=True)
    simulate(main_kicks(dur), T0, dur + 2 / FPS, sample_main)

    rain = np.zeros((n_frames, len(lattice)), np.float16)

    def sample_rain(t, u, up):
        k = int(round(t * FPS))
        if 0 <= k < n_frames:
            rain[k] = at_lattice(u)
    rng = np.random.default_rng(5)
    simulate(rain_kicks(rng, -3.0, dur, 9.0), -3.0, dur + 2 / FPS, sample_rain)

    raw = np.tanh(2.2 * (np.c_[feats, np.ones(n_frames)] @ w))
    # gate: full answer while energy is above what's left ~7.5 s after one input, none by ~9.5 s
    ks = sorted(e_by_d)
    e_hi = np.interp(7.5, ks, [e_by_d[k] for k in ks])
    e_lo = np.interp(9.5, ks, [e_by_d[k] for k in ks])
    x = np.clip((np.log(tots + 1e-12) - np.log(e_lo)) / (np.log(e_hi) - np.log(e_lo)), 0, 1)
    gate = x * x * (3 - 2 * x)
    out = {"field": field, "rain": rain, "pe": pe, "feats": feats, "tots": tots, "raw": raw.astype(np.float32),
           "gate": gate.astype(np.float32), "w": w, "acc": np.array(acc)}
    np.savez(path, **out)
    return out


def spring(target, start_frame, omega=4.5, x0=0.0):
    """Critically damped spring following target[] from start_frame (x = x0 there)."""
    x = np.zeros_like(target); v = 0.0; xc = x0
    dt = 1 / FPS
    for k in range(start_frame, len(target)):
        a = omega * omega * (target[k] - xc) - 2 * omega * v
        v += a * dt; xc += v * dt
        x[k] = xc
    return x
