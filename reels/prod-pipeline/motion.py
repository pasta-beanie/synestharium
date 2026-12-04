"""
motion.py: easing, smooth keyframes, critically damped springs and spring cameras, shared by
every reel sim and YouTube chapter (render_visual.py and youtube.py run from this folder, so
a sim just does `import motion as M`).

Everything is a pure function of t: a spring is integrated once, up front, on a fixed grid
and then sampled, so any frame can be drawn in any order (contact sheets, stills, chapter
segments, motion-blur subframes) and come out the same.

Easing (x in [0, 1] -> [0, 1], clipped; numbers or numpy arrays)
    linear, smoothstep, smootherstep, sine_in_out, cubic_in, cubic_out, cubic_in_out,
    quart_out, quint_in_out, expo_out, expo_in_out, back_out
    ramp(t, a, d, ease)          0 before a, 1 after a + d, eased in between
    window(t, a, b, d, ease)     ramps up from a, back down to end at b

Keyframes: Track([(t0, v0), (t1, v1), ...], mode="smooth")
    v may be a float, a complex number (a 2D point) or a vector (a 3D point, ...).
    "smooth"  monotone cubic through the keys: velocity carries through each key (no dead
              stop at every key, the old kf() problem) and never overshoots (Fritsch-
              Carlson); two equal keys in a row make a true hold.
    "ease"    every segment eased with `ease` (default cubic_in_out): stops at each key, for
              deliberate beats.
    "linear"  straight lines (things that must not ease, e.g. a constant spin).
    track(t) evaluates at a number or an array of times.

Springs: Spring(target, halflife, t0, t1)
    A critically damped spring chasing target(t) (a Track, keys, any function of t, or a
    constant), integrated exactly per step on a 1/240 s grid over [t0, t1]. halflife = the
    time to close half the gap to a still target: 0.15 s snappy, 0.4 s weighted, 0.8 s
    floating. spring(t) = position, spring.vel(t) = velocity. A spring trails its target by
    about one halflife, so key a move that much early. order=2 chains two springs: the move
    eases in as well as out instead of leaving at full speed (the cameras use it). On a step target (keys that
    jump) every jump becomes a weighted move that never overshoots; on a smooth Track it
    rounds off the starts and stops.

drift(t, amp, period, seed, complex_out=False)
    Smooth deterministic wander (incommensurate sines), about +-amp: a camera that breathes.

Morphing (continuous transitions instead of dissolves)
    match(src, dst, method="polar")  -> (src rows re-ordered / repeated to pair with dst's
        rows, multiplicity). Rows are dots (x, y, I, r[, z]) or lines (x0, y0, x1, y1, ...);
        pairing uses each row's position (a line's midpoint). "polar" pairs by angle then
        radius around each set's own centre (no crossings for radial forms), "order" by
        index, "nearest" greedily by distance (small sets).
    morph(src, dst, u, ease=cubic_in_out, stagger=0.3, lead="centre")
        rows of dst's shape, every column interpolated from its matched src row; u in [0, 1]
        is the transition's progress. stagger spreads the start times so the change ripples
        (lead="centre": outwards from the middle, "edge": inwards, "x"/"y": a sweep). Sources
        used for several targets start dimmer so the light doesn't jump.

Cameras
    Camera2D(offset=, zoom=, roll=, halflife=, span=(t0, t1), focal=(FX, FY), drift_px=)
        offset (complex screen px), zoom (x) and roll (radians), each keys / Track / function
        / constant, spring-smoothed. cam.apply(z, t) maps layout coords (complex, around the
        focal point) to screen x, y.
    Camera3D(eye=, target=, fov=, roll=, halflife=, span=, focal=, height=, drift_amt=)
        eye / target are 3D points (keys of (x, y, z)), fov the vertical field of view in
        degrees. World axes: x right, y up, z away from a camera at -z (left-handed, as
        on screen); roll + turns the picture clockwise. cam.project(P, t) -> x, y (screen px), z (depth from the
        target plane, + = further: the dots / lines depth column for fog and size_fog) and
        s (perspective size scale, 1 at the target plane: multiply radii by it).
"""
from __future__ import annotations

import math

import numpy as np

# ----------------------------------------------------------------------------- easing


def _x(x):
    return np.clip(np.asarray(x, dtype=float), 0.0, 1.0)


def _ret(x, y):
    return float(y) if np.ndim(x) == 0 else y


def linear(x):
    return _ret(x, _x(x))


def smoothstep(x):
    x = _x(x)
    return _ret(x, x * x * (3 - 2 * x))


def smootherstep(x):
    x = _x(x)
    return _ret(x, x * x * x * (x * (6 * x - 15) + 10))


def sine_in_out(x):
    x = _x(x)
    return _ret(x, 0.5 - 0.5 * np.cos(np.pi * x))


def cubic_in(x):
    x = _x(x)
    return _ret(x, x ** 3)


def cubic_out(x):
    x = _x(x)
    return _ret(x, 1 - (1 - x) ** 3)


def cubic_in_out(x):
    x = _x(x)
    return _ret(x, np.where(x < 0.5, 4 * x ** 3, 1 - (-2 * x + 2) ** 3 / 2))


def quart_out(x):
    x = _x(x)
    return _ret(x, 1 - (1 - x) ** 4)


def quint_in_out(x):
    x = _x(x)
    return _ret(x, np.where(x < 0.5, 16 * x ** 5, 1 - (-2 * x + 2) ** 5 / 2))


_EK = 10.0
_EN = 1 - math.exp(-_EK)


def expo_out(x):
    """Fast start, long settle; exactly 0 at 0 and 1 at 1."""
    x = _x(x)
    return _ret(x, (1 - np.exp(-_EK * x)) / _EN)


def expo_in_out(x):
    x = _x(x)
    lo = (np.exp(_EK * (2 * x - 1)) - math.exp(-_EK)) / _EN / 2
    hi = 1 - (np.exp(_EK * (1 - 2 * x)) - math.exp(-_EK)) / _EN / 2
    return _ret(x, np.where(x < 0.5, lo, hi))


def back_out(x, s=1.2):
    """Overshoots a touch, then settles: for a deliberate snap, never for a camera."""
    y = _x(x) - 1
    return _ret(x, 1 + y * y * ((s + 1) * y + s))


EASES = {f.__name__: f for f in (linear, smoothstep, smootherstep, sine_in_out, cubic_in,
                                 cubic_out, cubic_in_out, quart_out, quint_in_out, expo_out,
                                 expo_in_out, back_out)}


def _ease_fn(ease):
    return EASES[ease] if isinstance(ease, str) else ease


def ramp(t, a, d, ease=cubic_in_out):
    """0 before a, 1 after a + d, eased in between."""
    return _ease_fn(ease)((np.asarray(t, dtype=float) - a) / max(d, 1e-9))


def window(t, a, b, d=1.0, ease=cubic_in_out):
    """Ramps up over [a, a + d] and back down over [b - d, b]."""
    return ramp(t, a, d, ease) * (1 - ramp(t, b - d, d, ease))


# ----------------------------------------------------------------------------- keyframes


def _is_keys(x):
    return (isinstance(x, (list, tuple)) and len(x) > 0 and isinstance(x[0], (list, tuple))
            and len(x[0]) == 2 and np.ndim(x[0][0]) == 0)


class Track:
    """Values through keyframes; see the module docstring for the modes."""

    def __init__(self, keys, mode="smooth", ease=cubic_in_out):
        keys = sorted(keys, key=lambda k: k[0])
        if not keys:
            raise ValueError("Track needs at least one key")
        self.t = np.array([float(k[0]) for k in keys])
        if np.any(np.diff(self.t) <= 0):
            raise ValueError("Track keys need strictly increasing times")
        vals = [np.asarray(k[1]) for k in keys]
        self.complex = any(np.iscomplexobj(v) for v in vals)
        self.shape = vals[0].shape
        V = np.array([np.asarray(v, dtype=complex if self.complex else float) for v in vals])
        V = V.reshape(len(keys), -1)
        self.V = np.concatenate([V.real, V.imag], 1) if self.complex else V
        if mode not in ("smooth", "ease", "linear"):
            raise ValueError(f"unknown Track mode {mode!r}")
        self.mode, self.ease = mode, _ease_fn(ease)
        self.m = self._tangents() if mode == "smooth" else None

    def _tangents(self):
        """Fritsch-Carlson monotone cubic tangents, per component."""
        t, V = self.t, self.V
        n = len(t)
        m = np.zeros_like(V)
        if n < 2:
            return m
        h = np.diff(t)[:, None]
        d = np.diff(V, axis=0) / h
        m[0], m[-1] = d[0], d[-1]
        for i in range(1, n - 1):
            a, b = d[i - 1], d[i]
            w1, w2 = 2 * h[i] + h[i - 1], h[i] + 2 * h[i - 1]
            with np.errstate(divide="ignore", invalid="ignore"):
                hm = (w1 + w2) / (w1 / a + w2 / b)       # weighted harmonic mean
            m[i] = np.where(a * b > 0, hm, 0.0)
        for i in range(n - 1):                           # keep each segment monotone
            flat = d[i] == 0
            with np.errstate(divide="ignore", invalid="ignore"):
                al = np.where(flat, 0.0, m[i] / d[i])
                be = np.where(flat, 0.0, m[i + 1] / d[i])
            r = al * al + be * be
            k = np.where(r > 9, 3 / np.sqrt(np.maximum(r, 1e-12)), 1.0)
            m[i] = np.where(flat, 0.0, m[i] * k)
            m[i + 1] = np.where(flat, 0.0, m[i + 1] * k)
        return m

    def raw(self, t):
        t = np.atleast_1d(np.asarray(t, dtype=float))
        T, V = self.t, self.V
        if len(T) == 1:
            return np.repeat(V, len(t), 0)
        i = np.clip(np.searchsorted(T, t, side="right") - 1, 0, len(T) - 2)
        h = (T[i + 1] - T[i])[:, None]
        u = np.clip((t - T[i]) / h[:, 0], 0.0, 1.0)[:, None]
        a, b = V[i], V[i + 1]
        if self.mode == "linear":
            return a + (b - a) * u
        if self.mode == "ease":
            return a + (b - a) * np.asarray(self.ease(u))
        m0, m1 = self.m[i], self.m[i + 1]
        u2, u3 = u * u, u * u * u
        return ((2 * u3 - 3 * u2 + 1) * a + (u3 - 2 * u2 + u) * h * m0
                + (-2 * u3 + 3 * u2) * b + (u3 - u2) * h * m1)

    def __call__(self, t):
        out = self.raw(t)
        if self.complex:
            k = out.shape[1] // 2
            out = out[:, :k] + 1j * out[:, k:]
        return _shaped(out, self.shape, np.ndim(t) == 0)


def _shaped(out, shape, scalar_t):
    out = out.reshape((-1,) + shape)
    if scalar_t:
        out = out[0]
        return out.item() if out.ndim == 0 else out
    return out


def as_fn(x, mode="smooth"):
    """A Track, function of t, keys list or constant -> a function of t."""
    if isinstance(x, Track) or callable(x):
        return x
    if _is_keys(x):
        return Track(x, mode)
    c = np.asarray(x)
    return lambda t, _c=c: _c if np.ndim(t) == 0 else np.broadcast_to(_c, np.shape(t) + _c.shape)


# ----------------------------------------------------------------------------- springs


_HL = 1.6783469900                 # (1 + y) e^-y = 1/2: a critically damped spring from rest


def _omega(halflife):
    """Spring rate such that half the gap to a still target closes in `halflife` s."""
    return _HL / max(halflife, 1e-6)


class Spring:
    """A critically damped spring chasing target(t), pre-integrated on a fixed grid."""

    def __init__(self, target, halflife=0.35, t0=0.0, t1=60.0, dt=1 / 240, x0=None, v0=None,
                 order=1):
        fn = as_fn(target)
        if order == 2:
            # two springs in a row: eases in as well as out (one spring hit by a jump starts
            # at full speed). Stage half-lives are scaled so `halflife` keeps its meaning.
            fn = Spring(fn, halflife * _HL2, t0, t1, dt, x0, v0)
            halflife = halflife * _HL2
        elif order != 1:
            raise ValueError("Spring order must be 1 or 2")
        self.order = order
        self.t0, self.dt = float(t0), float(dt)
        n = max(2, int(math.ceil((float(t1) - self.t0) / self.dt)) + 2)
        ts = self.t0 + self.dt * np.arange(n)
        first = np.asarray(fn(self.t0))
        self.shape, self.complex = first.shape, np.iscomplexobj(first)
        try:
            g = np.asarray(fn(ts), dtype=complex).reshape(n, -1)
        except Exception:
            g = np.array([np.asarray(fn(float(t)), dtype=complex) for t in ts]).reshape(n, -1)
        w = _omega(halflife)
        e = math.exp(-w * self.dt)
        x = g[0].copy() if x0 is None else np.asarray(x0, dtype=complex).reshape(-1)
        v = np.zeros_like(x) if v0 is None else np.asarray(v0, dtype=complex).reshape(-1)
        X = np.empty_like(g)
        Vv = np.empty_like(g)
        X[0], Vv[0] = x, v
        dt = self.dt
        for k in range(1, n):
            gt = 0.5 * (g[k - 1] + g[k])                 # target held at its mid-step value
            j0 = x - gt
            j1 = v + j0 * w
            x = e * (j0 + j1 * dt) + gt                  # exact critically damped step
            v = e * (v - j1 * w * dt)
            X[k], Vv[k] = x, v
        self.X, self.V, self.n = X, Vv, n

    def _sample(self, t, which):
        t = np.atleast_1d(np.asarray(t, dtype=float))
        f = np.clip((t - self.t0) / self.dt, 0, self.n - 1 - 1e-9)
        i = np.floor(f).astype(int)
        u = (f - i)[:, None]
        x0, x1, v0, v1 = self.X[i], self.X[i + 1], self.V[i], self.V[i + 1]
        if which == "x":                                  # cubic Hermite: C1 between steps
            h = self.dt
            u2, u3 = u * u, u * u * u
            return ((2 * u3 - 3 * u2 + 1) * x0 + (u3 - 2 * u2 + u) * h * v0
                    + (-2 * u3 + 3 * u2) * x1 + (u3 - u2) * h * v1)
        return v0 + (v1 - v0) * u

    def _out(self, a, t):
        return _shaped(a if self.complex else a.real, self.shape, np.ndim(t) == 0)

    def __call__(self, t):
        return self._out(self._sample(t, "x"), t)

    def vel(self, t):
        return self._out(self._sample(t, "v"), t)


def _calibrate_order2():
    """Stage half-life (as a fraction of the overall one) for a two-spring chain."""
    lo, hi = 0.2, 1.0
    for _ in range(40):
        c = 0.5 * (lo + hi)
        w, dt = _omega(c), 1 / 2000
        e = math.exp(-w * dt)
        a = av = b = bv = 0.0
        t = 0.0
        while b < 0.5:
            for st in (0, 1):                         # stage 1 chases 1, stage 2 chases stage 1
                g = 1.0 if st == 0 else a
                x, v = (a, av) if st == 0 else (b, bv)
                j0 = x - g
                j1 = v + j0 * w
                x, v = e * (j0 + j1 * dt) + g, e * (v - j1 * w * dt)
                if st == 0:
                    a, av = x, v
                else:
                    b, bv = x, v
            t += dt
        lo, hi = (c, hi) if t < 1.0 else (lo, c)
    return 0.5 * (lo + hi)


_HL2 = _calibrate_order2()


# ----------------------------------------------------------------------------- drift

_DR = np.array([1.0, 1.618034, 2.414214, 3.302776])
_DA = np.array([1.0, 0.5, 0.28, 0.15]) / 1.93


def drift(t, amp=1.0, period=9.0, seed=0, complex_out=False):
    """Smooth deterministic wander, about +-amp, slowest period ~period s."""
    ph = np.random.default_rng(seed).uniform(0, 2 * np.pi, 8)
    t = np.asarray(t, dtype=float)
    w = 2 * np.pi / period * _DR

    def one(p):
        return amp * sum(_DA[k] * np.sin(w[k] * t + p[k]) for k in range(4))
    x = one(ph[:4])
    if complex_out:
        x = x + 1j * one(ph[4:])
    return x.item() if np.ndim(x) == 0 else x


# ----------------------------------------------------------------------------- morphing


def _pos(a):
    a = np.asarray(a, dtype=float)
    if a.shape[1] >= 6 and a.shape[1] != 5:                # lines: midpoint
        return 0.5 * (a[:, 0] + a[:, 2]) + 0.5j * (a[:, 1] + a[:, 3])
    return a[:, 0] + 1j * a[:, 1]


def _polar_order(z):
    c = z - z.mean()
    ang = np.mod(np.angle(c) + np.pi / 2, 2 * np.pi)          # start at 12 o'clock
    return np.lexsort((np.abs(c), np.round(ang, 3)))


def match(src, dst, method="polar"):
    """src rows re-ordered (and repeated or thinned) to pair one-to-one with dst's rows."""
    src = np.asarray(src, dtype=float)
    dst = np.asarray(dst, dtype=float)
    ns, nd = len(src), len(dst)
    if ns == 0 or nd == 0:
        raise ValueError("match needs rows in both src and dst")
    if method == "order":
        idx = np.floor(np.arange(nd) * ns / nd).astype(int)
    elif method == "polar":
        os_, od = _polar_order(_pos(src)), _polar_order(_pos(dst))
        idx = np.empty(nd, int)
        idx[od] = os_[np.floor(np.arange(nd) * ns / nd).astype(int)]
    elif method == "nearest":
        zs, zd = _pos(src), _pos(dst)
        cap = int(math.ceil(nd / ns))                         # how often one source may be reused
        used = np.zeros(ns, int)
        idx = np.empty(nd, int)
        for i in np.argsort(np.abs(zd - zd.mean())):          # centre first
            dd = np.abs(zs - zd[i]) + np.where(used >= cap, np.inf, 0.0)
            j = int(np.argmin(dd))
            idx[i] = j
            used[j] += 1
    else:
        raise ValueError(f"unknown match method {method!r}")
    mult = np.bincount(idx, minlength=ns)[idx]
    return src[idx], mult


def morph(src, dst, u, ease=cubic_in_out, stagger=0.3, lead="centre", method="polar"):
    """Rows of dst's shape, moving from their matched src rows as u goes 0 -> 1."""
    dst = np.asarray(dst, dtype=float)
    s, mult = match(src, dst, method)
    s = s[:, :dst.shape[1]] if s.shape[1] >= dst.shape[1] else np.hstack(
        [s, np.zeros((len(s), dst.shape[1] - s.shape[1]))])
    z = _pos(dst)
    if lead in ("centre", "center", "edge"):
        key = np.abs(z - z.mean())
        key = key if lead != "edge" else -key
    elif lead in ("x", "y"):
        key = z.real if lead == "x" else z.imag
    else:
        raise ValueError(f"unknown lead {lead!r}")
    rank = (key - key.min()) / max(key.max() - key.min(), 1e-9)
    st = min(max(float(stagger), 0.0), 0.95)
    ui = np.clip((float(u) - st * rank) / (1 - st), 0.0, 1.0)
    e = np.asarray(_ease_fn(ease)(ui))[:, None]
    out = s + (dst - s) * e
    icol = 2 if dst.shape[1] in (4, 5) else 4                  # intensity column
    out[:, icol] = s[:, icol] / mult * (1 - e[:, 0]) + dst[:, icol] * e[:, 0]
    return out


# ----------------------------------------------------------------------------- cameras


class Camera2D:
    """Spring-smoothed pan / zoom / roll around a focal point, for 2D sims."""

    def __init__(self, offset=0j, zoom=1.0, roll=0.0, halflife=0.4, span=(0.0, 60.0),
                 focal=(540.0, 960.0), drift_px=0.0, drift_period=11.0, seed=0):
        t0, t1 = span
        self.focal = complex(*focal)
        off = complex(offset) if np.ndim(offset) == 0 and not callable(offset) else offset
        self.offset = Spring(off, halflife, t0, t1, order=2)
        self.zoom = Spring(zoom, halflife, t0, t1, order=2)
        self.roll = Spring(roll, halflife, t0, t1, order=2)
        self.drift_px, self.drift_period, self.seed = drift_px, drift_period, seed

    def state(self, t):
        """(offset, zoom, roll) at t."""
        off = complex(self.offset(t))
        if self.drift_px:
            off += drift(t, self.drift_px, self.drift_period, self.seed, complex_out=True)
        return off, float(np.real(self.zoom(t))), float(np.real(self.roll(t)))

    def apply(self, z, t):
        """Layout coords (complex, around the focal point) -> screen x, y."""
        off, zoom, roll = self.state(t)
        s = np.asarray(z, dtype=complex) * (zoom * np.exp(1j * roll)) + self.focal + off
        return s.real, s.imag


class Camera3D:
    """Spring-smoothed look-at camera: eye, target, fov and roll, each from keys."""

    def __init__(self, eye, target=(0.0, 0.0, 0.0), fov=35.0, roll=0.0, halflife=0.5,
                 span=(0.0, 60.0), focal=(540.0, 960.0), height=1920.0,
                 drift_amt=0.0, drift_period=13.0, seed=0):
        t0, t1 = span
        self.eye = Spring(eye, halflife, t0, t1, order=2)
        self.target = Spring(target, halflife, t0, t1, order=2)
        self.fov = Spring(fov, halflife, t0, t1, order=2)
        self.roll = Spring(roll, halflife, t0, t1, order=2)
        self.fx, self.fy = focal
        self.height = float(height)
        self.drift_amt, self.drift_period, self.seed = drift_amt, drift_period, seed

    def basis(self, t):
        eye = np.asarray(self.eye(t), dtype=float)
        tgt = np.asarray(self.target(t), dtype=float)
        if self.drift_amt:
            tgt = tgt + np.array([drift(t, self.drift_amt, self.drift_period, self.seed + k)
                                  for k in range(3)])
        f = tgt - eye
        dist = float(np.linalg.norm(f))
        f = f / max(dist, 1e-9)
        r = np.cross(np.array([0.0, 1.0, 0.0]), f)       # world y is up; r points right
        if np.linalg.norm(r) < 1e-6:
            r = np.array([1.0, 0.0, 0.0])
        r /= np.linalg.norm(r)
        u = np.cross(f, r)
        a = float(np.real(self.roll(t)))
        r, u = r * math.cos(a) + u * math.sin(a), u * math.cos(a) - r * math.sin(a)
        fl = 0.5 * self.height / math.tan(math.radians(float(np.real(self.fov(t)))) / 2)
        return eye, r, u, f, dist, fl

    def project(self, P, t):
        """World points P[..., 3] -> (x, y, z, s): screen px, depth from the target plane
        (+ = further), and the perspective size scale (1 at the target plane)."""
        eye, r, u, f, dist, fl = self.basis(t)
        d = np.asarray(P, dtype=float) - eye
        cx, cy, cz = d @ r, d @ u, np.maximum(d @ f, 1e-3)
        k = fl / cz
        return self.fx + cx * k, self.fy - cy * k, cz - dist, dist / cz
