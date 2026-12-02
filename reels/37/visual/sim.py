"""sim.py: reel 37, "Does understanding evil make it harder to condemn?". See brief.md.

Vocabulary (same look everywhere):
  figure   a ring of fine dots; its glare (halo + brightness) = how hot our judgment is
  crack    jagged bright fracture agent -> hurt ring; brightness NEVER changes once formed
  threads  streams of dots flowing from the edges into the agent: causes never chosen
  line     a clean straight line between the figures: accountability (scene 5 only)

World units are pre-scale px offsets from the focal point F. Camera: zoom + pan, then
SCALE about F. Pure function of t and fixed seeds.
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
F = np.array([540.0, 780.0])
SCALE = 0.8


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_TERRIBLE = word_time("terrible")
T_HATING = word_time("hating")
T_HARDER = word_time("harder")
T_HARM = word_time("harm")
T_MORAL = word_time("moral")
T_SHAPED = word_time("shaped")
T_TEMP = word_time("temperament")
T_CIRC = word_time("circumstances")
T_EVENTS = word_time("events")
T_NOBODY = word_time("nobody")
T_RESP = word_time("responsible")
T_HOLD = word_time("hold")
T_UNDER = word_time("understanding")
T_INJURY = word_time("injury")
T_PULL = word_time("pull")
T_ALREADY = word_time("already")
T_THREE = word_time("three")
T_WRONG = word_time("wrong")
T_BLAME2 = word_time("blame", after=45.0)
T_ACC = word_time("accountability")
T_HISTORY = word_time("history")
T_END = WORDS[-1]["e"]


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, d):
    return float(smooth((t - a) / d))


def ease_out(x):
    x = np.clip(x, 0.0, 1.0)
    return 1 - (1 - x) ** 3


# ---------------------------------------------------------------- layout
AGENT0 = np.array([-160.0, -200.0])
HURT0 = np.array([170.0, 180.0])
R_RING = 95.0
N_RING = 300

_rng = np.random.default_rng(37)
RING_A = np.sort(_rng.uniform(0, 2 * np.pi, N_RING))
RING_J = _rng.normal(0, 1.6, N_RING)
RING_PH = _rng.uniform(0, 2 * np.pi, N_RING)


def positions(t):
    """agent and hurt centres in world units (scene 5 separation)."""
    sep = ramp(t, T_THREE, 2.5)
    d = (HURT0 - AGENT0) / np.linalg.norm(HURT0 - AGENT0)
    return AGENT0 - d * 55 * sep, HURT0 + d * 55 * sep


def camera(t):
    """zoom and pan (world units)."""
    z = 1.0 - 0.18 * ramp(t, 9.5, 6.0) + 0.1 * ramp(t, T_THREE - 1.0, 5.0)
    pan = np.zeros(2)
    pull = ramp(t, T_PULL - 0.2, 1.8) * (1 - ramp(t, T_ALREADY, 1.6))
    pan += np.array([-260.0, -300.0]) * pull
    z *= 1 + 0.12 * pull
    return z, pan


def to_screen(p, t):
    z, pan = camera(t)
    return F + SCALE * z * (p - pan)


# ---------------------------------------------------------------- crack
def _jagged(a, b, depth, rough, rng):
    pts = [a, b]
    for k in range(depth):
        new = [pts[0]]
        for i in range(len(pts) - 1):
            p, q = pts[i], pts[i + 1]
            m = (p + q) / 2
            d = q - p
            n = np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1e-9)
            m = m + n * rng.normal(0, rough * np.linalg.norm(d))
            new += [m, q]
        pts = new
    return np.array(pts)


def _resample(poly, step):
    seg = np.linalg.norm(np.diff(poly, axis=0), axis=1)
    s = np.concatenate([[0], np.cumsum(seg)])
    u = np.arange(0, s[-1], step)
    x = np.interp(u, s, poly[:, 0])
    y = np.interp(u, s, poly[:, 1])
    return np.stack([x, y], 1), u / s[-1]


_crng = np.random.default_rng(3701)
_dir = (HURT0 - AGENT0) / np.linalg.norm(HURT0 - AGENT0)
CRACK_A = AGENT0 + _dir * (R_RING + 6)
CRACK_B = HURT0 - _dir * (R_RING - 26)          # bites into the hurt ring
CRACK_LOCAL = _jagged(np.zeros(2), CRACK_B - CRACK_A, 6, 0.17, _crng)
CRACK_PTS, CRACK_U = _resample(CRACK_LOCAL, 1.0)
# two small forks near the hurt end
FORKS = []
for k, (u0, ang, ln) in enumerate([(0.78, 0.7, 60), (0.9, -0.8, 45)]):
    i = int(u0 * len(CRACK_PTS))
    base = CRACK_PTS[i]
    rot = np.array([[np.cos(ang), -np.sin(ang)], [np.sin(ang), np.cos(ang)]])
    end = base + rot @ _dir * ln
    poly = _jagged(base, end, 4, 0.2, _crng)
    pts, u = _resample(poly, 1.0)
    FORKS.append((pts, u, u0))
HIT_ANGLE = np.arctan2(-_dir[1], -_dir[0])   # where the crack meets the hurt ring


def crack_dots(t, agent, hurt):
    """constant-brightness crack, revealed by an advancing front."""
    front = ease_out((t - T_TERRIBLE + 0.05) / 0.32)
    if front <= 0:
        return np.zeros((0, 4))
    # the crack is attached to the agent's current position and stretches to the hurt one
    a = agent + _dir * (R_RING + 6)
    b = hurt - _dir * (R_RING - 26)
    span0 = CRACK_B - CRACK_A
    M = _affine(span0, b - a)
    out = []
    z, _ = camera(t)
    dens = (SCALE * z) / 0.8                    # keep brightness per screen px constant
    keep = CRACK_U <= front
    p = (CRACK_PTS[keep]) @ M.T + a
    I = np.full(len(p), 0.30 * dens)
    # strike flash: brief, only during the strike itself
    I *= 1 + 1.2 * np.exp(-max(0.0, t - T_TERRIBLE) / 0.12) * (front < 1)
    out.append(np.column_stack([p, I, np.full(len(p), 0.9)]))
    for pts, u, u0 in FORKS:
        f = ease_out((front - u0) / (1 - u0 + 0.15)) if front > u0 else 0.0
        f = f * ramp(t, T_TERRIBLE + 0.25, 0.5) if f > 0 else 0.0
        k = u <= f
        if k.sum() == 0:
            continue
        q = (pts[k] - 0) @ M.T + a
        out.append(np.column_stack([q, np.full(len(q), 0.2 * dens), np.full(len(q), 0.7)]))
    return np.vstack(out)


def _affine(src, dst):
    """rotation+scale mapping vector src to dst."""
    s = np.linalg.norm(dst) / np.linalg.norm(src)
    a = np.arctan2(dst[1], dst[0]) - np.arctan2(src[1], src[0])
    c, si = np.cos(a) * s, np.sin(a) * s
    return np.array([[c, -si], [si, c]])


# ---------------------------------------------------------------- rings
def glare(t):
    g = 0.12
    g += 0.88 * ramp(t, T_HATING - 0.1, 0.45)
    g -= 0.30 * ramp(t, T_HARDER, 1.2)
    g -= 0.13 * ramp(t, T_TEMP, 0.8)
    g -= 0.12 * ramp(t, T_CIRC, 0.8)
    g -= 0.12 * ramp(t, T_EVENTS, 0.8)
    g += 0.12 * ramp(t, T_BLAME2 - 0.1, 0.4) * (1 - ramp(t, T_BLAME2 + 0.6, 1.5))
    return g


def ring_dots(c, t, inten, gap_angle=None, gap_open=0.0, disp=None):
    br = 1 + 0.025 * np.sin(t * 1.3 + RING_PH * 0.2)
    a = RING_A + 0.04 * t
    r = R_RING * br + RING_J + 1.2 * np.sin(t * 0.9 + RING_PH)
    p = c + np.stack([np.cos(a) * r, np.sin(a) * r], 1)
    if disp is not None:
        p = p + disp
    I = np.full(N_RING, inten) * (0.75 + 0.25 * np.sin(t * 1.7 + RING_PH))
    if gap_angle is not None and gap_open > 0:
        da = np.angle(np.exp(1j * (a - gap_angle)))
        w = 0.32 * gap_open
        I = I * (1 - smooth((w - np.abs(da)) / 0.06 + 0.5) * gap_open)
        # torn edges shoved outward
        p = p + np.stack([np.cos(a), np.sin(a)], 1) * (8 * gap_open * np.exp(-((np.abs(da) - w) / 0.08) ** 2))[:, None]
    return np.column_stack([p, I, np.full(N_RING, 1.1)])


_grng = np.random.default_rng(3702)
N_GLARE = 900
GL_A = _grng.uniform(0, 2 * np.pi, N_GLARE)
GL_R = R_RING + np.abs(_grng.normal(0, 1, N_GLARE)) * 38 * np.sign(_grng.uniform(-0.3, 1, N_GLARE))
GL_PH = _grng.uniform(0, 2 * np.pi, N_GLARE)


def glare_dots(c, t, g):
    if g < 0.02:
        return np.zeros((0, 4))
    a = GL_A + 0.06 * t
    r = R_RING + (GL_R - R_RING) * (0.5 + 1.1 * g) + 3 * np.sin(t * 2.0 + GL_PH)
    p = c + np.stack([np.cos(a) * r, np.sin(a) * r], 1)
    I = 0.13 * g * (0.6 + 0.4 * np.sin(t * 3.1 + GL_PH))
    return np.column_stack([p, I, np.full(N_GLARE, 0.8)])



# ---------------------------------------------------------------- threads
_trng = np.random.default_rng(3703)
SOURCES = [np.array([-220.0, -1100.0]), np.array([-1050.0, -650.0]), np.array([700.0, -1050.0])]
T_BUNDLE = [T_TEMP, T_CIRC, T_EVENTS]
N_PATH = 8
PATHS = []          # (bundle, ctrl[4,2] relative: end is an angle on the agent ring)
for k, src in enumerate(SOURCES):
    ang0 = np.arctan2(src[1] - AGENT0[1], src[0] - AGENT0[0])
    for j in range(N_PATH):
        ang = ang0 + (j - (N_PATH - 1) / 2) * 0.13 + _trng.normal(0, 0.03)
        s0 = src + _trng.normal(0, 110, 2)
        bend = _trng.normal(0, 160, 2)
        PATHS.append((k, ang, s0, bend))
UQ = np.linspace(0, 1, 420)


def path_pts(i, agent, u):
    k, ang, s0, bend = PATHS[i]
    end = agent + R_RING * np.array([np.cos(ang), np.sin(ang)])
    c1 = s0 + (end - s0) * 0.35 + bend
    c2 = end + np.array([np.cos(ang), np.sin(ang)]) * 170
    u = np.asarray(u)[:, None]
    return ((1 - u) ** 3) * s0 + 3 * ((1 - u) ** 2) * u * c1 + 3 * (1 - u) * u * u * c2 + u ** 3 * end


def bundle_strength(t, k):
    s = 0.45 * ramp(t, T_SHAPED - 1.0, 2.0) + 0.55 * ramp(t, T_BUNDLE[k] - 0.1, 0.6)
    s *= 1 - 0.65 * ramp(t, T_THREE, 2.0)
    s *= 1 + 0.9 * ramp(t, T_HISTORY - 0.3, 1.5)
    return s


N_BEAD = 26
_brng = np.random.default_rng(3704)
BEAD_U0 = _brng.uniform(0, 1, (len(PATHS), N_BEAD))
BEAD_SCAT = _brng.uniform([-750, -800], [650, 700], (len(PATHS), N_BEAD, 2))
BEAD_DRIFT = _brng.normal(0, 12, (len(PATHS), N_BEAD, 2))
BEAD_DELAY = _brng.uniform(0, 4.0, (len(PATHS), N_BEAD))
FLOW = 0.075


def thread_dots(t, agent):
    out = []
    luck_in = ramp(t, 9.0, 3.0)
    if luck_in <= 0:
        return np.zeros((0, 4))
    line_front = ease_out((t - T_SHAPED + 1.2) / 2.2)
    for i, (k, *_r) in enumerate(PATHS):
        st = bundle_strength(t, k)
        if line_front > 0:
            u = UQ[UQ <= line_front]
            p = path_pts(i, agent, u)
            out.append(np.column_stack([p, np.full(len(p), 0.026 * (0.35 + st)), np.full(len(p), 0.55)]))
        u = (BEAD_U0[i] + FLOW * max(0.0, t - T_MORAL)) % 1.0
        tgt = path_pts(i, agent, u)
        scat = BEAD_SCAT[i] + BEAD_DRIFT[i] * t
        m = smooth((t - T_MORAL - BEAD_DELAY[i]) / 2.5)[:, None]
        p = scat * (1 - m) + tgt * m
        env = (1 - m[:, 0]) * 0.10 + m[:, 0] * np.sin(np.pi * u) ** 0.5 * (0.10 + 0.2 * st)
        out.append(np.column_stack([p, env * luck_in, np.full(len(p), 0.9)]))
    return np.vstack(out)


# ---------------------------------------------------------------- scenes 3-5
_drng = np.random.default_rng(3705)
DISS_DIR = np.zeros((N_RING, 2))
for n in range(N_RING):
    src = SOURCES[n % 3]
    d = src - (AGENT0 + R_RING * np.array([np.cos(RING_A[n]), np.sin(RING_A[n])]))
    d = d / np.linalg.norm(d)
    DISS_DIR[n] = d * _drng.uniform(60, 200)


def dissolve(t):
    out = ease_out((t - T_NOBODY + 0.3) / 0.9)
    back = (t - T_RESP) / 0.45
    if back <= 0:
        return out
    b = np.clip(back, 0, 1)
    return out * (1 - b) ** 2 * np.cos(b * 1.4)  # quick snap with a slight overshoot


def ghost_amt(t):
    return ramp(t, T_HOLD - 0.25, 0.8) * (1 - ramp(t, 36.0, 1.4))


THIRD = np.array([-420.0, 230.0])


def scene4_dots(t, agent):
    out = []
    # backward pulses along the threads
    for i in range(len(PATHS)):
        t0 = T_UNDER + 0.2 + (i % N_PATH) * 0.07 + (i // N_PATH) * 0.15
        x = (t - t0) / 1.5
        if 0 < x < 1:
            u = 1 - ease_out(x)
            uu = np.clip(u - np.linspace(0, 0.08, 14), 0, 1)
            p = path_pts(i, agent, uu)
            I = 0.22 * np.linspace(1, 0.1, 14) * np.sin(np.pi * x)
            out.append(np.column_stack([p, I, np.full(14, 1.0)]))
    # a would-be second injury that never happens
    vis = ramp(t, T_UNDER + 0.4, 1.0) * (1 - ramp(t, T_INJURY + 0.2, 1.2))
    if vis > 0:
        r = ring_dots(THIRD, t + 3.0, 0.14 * vis)
        r[:, :2] = THIRD + (r[:, :2] - THIRD) * 0.55
        out.append(r)
        d = THIRD - agent
        L = np.linalg.norm(d)
        d = d / L
        a = agent + d * (R_RING + 6)
        front = 0.5 * ease_out((t - T_UNDER - 1.0) / (T_INJURY - T_UNDER - 1.0))
        u = np.arange(0, front, 0.012)
        if len(u):
            fizz = ramp(t, T_INJURY - 0.05, 0.9)
            p = a + np.outer(u, d) * (L - R_RING - 60)
            p = p + _drng_fixed[: len(u)] * (2 + 40 * fizz)
            out.append(np.column_stack([p, np.full(len(u), 0.24 * (1 - fizz)), np.full(len(u), 0.8)]))
    return np.vstack(out) if out else np.zeros((0, 4))


_drng_fixed = np.random.default_rng(3706).normal(0, 1, (200, 2))


def scene5_dots(t, agent, hurt):
    out = []
    z, _ = camera(t)
    dens = (SCALE * z) / 0.8
    # a shimmer runs the length of the crack on "wrong" (same crack, nothing added)
    x = (t - T_WRONG + 0.1) / 0.9
    if 0 < x < 1:
        a = agent + _dir * (R_RING + 6)
        b = hurt - _dir * (R_RING - 26)
        M = _affine(CRACK_B - CRACK_A, b - a)
        i = int(ease_out(x) * (len(CRACK_PTS) - 1))
        seg = CRACK_PTS[max(0, i - 30): i + 1] @ M.T + a
        out.append(np.column_stack([seg, np.full(len(seg), 0.25 * np.sin(np.pi * x) * dens),
                                    np.full(len(seg), 1.0)]))
    # accountability: a clean straight line drawn between the figures
    front = ease_out((t - T_ACC + 0.05) / 1.0)
    if front > 0:
        d = (hurt - agent) / np.linalg.norm(hurt - agent)
        n = np.array([d[1], -d[0]])
        a = agent + d * R_RING + n * 0
        a = agent + (d * np.cos(0.55) + n * np.sin(0.55)) * (R_RING + 6)
        b = hurt + (-d * np.cos(0.55) + n * np.sin(0.55)) * (R_RING + 6)
        L = np.linalg.norm(b - a)
        u = np.arange(0, front * L, 1.0) / L
        p = a + np.outer(u, b - a)
        out.append(np.column_stack([p, np.full(len(u), 0.13 * dens), np.full(len(u), 0.6)]))
    return np.vstack(out) if out else np.zeros((0, 4))

# ---------------------------------------------------------------- assemble
def world_dots(t):
    agent, hurt = positions(t)
    g = glare(t)
    parts = [thread_dots(t, agent)]
    a_in = 0.22 + 0.45 * g
    disp = DISS_DIR * dissolve(t)
    parts.append(ring_dots(agent, t, a_in, disp=disp))
    ga = ghost_amt(t)
    if ga > 0:
        parts.append(ring_dots(agent + np.array([30.0, -20.0]) * ga, t + 0.37, a_in * 0.55 * ga))
    parts.append(scene4_dots(t, agent))
    parts.append(scene5_dots(t, agent, hurt))
    parts.append(glare_dots(agent, t, g))
    hurt_in = 0.32 * ramp(t, 0.8, 1.4)
    gap = ramp(t, T_TERRIBLE + 0.25, 0.4)
    parts.append(ring_dots(hurt, t + 7.0, hurt_in, HIT_ANGLE, gap))
    parts.append(crack_dots(t, agent, hurt))
    return np.vstack(parts)


def dots(t):
    d = world_dots(t)
    z, _ = camera(t)
    xy = to_screen(d[:, :2], t)
    fade = 1.0 - 0.25 * ramp(t, T_END + 0.6, 1.8)
    gain = ramp(t, -0.2, 0.3) * fade
    return np.column_stack([xy, d[:, 2], d[:, 3]]), gain
