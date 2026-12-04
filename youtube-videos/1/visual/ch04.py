"""Chapter IV, Revelation and Disintegration: the mesh breathes in unison, its boundary
dissolves and it melts into the world (unity); turbulence; six assessment spokes, none
settling it; an experience (a glow) that interpretations reach for and never touch; glows
that arise and pass away unconnected; the mesh re-forms beneath them, grounded.
Pre-defined: W, H, FPS, DUR, T0, CHAPTER, TIMING, VIDEO, PARAMS."""
import numpy as np

from common import (Frame, Mesh, Signals, cached, draw_mesh, draw_tethers, draw_world, kf,
                    pulse, ramp, smooth, window, phrase_time, RX, RY, NW, WORLD_HOME)

C = CHAPTER  # noqa: F821
END = C["words"][-1]["e"]
_last = [C["first_word_s"]]


def pt(p, frac):
    try:
        v = phrase_time(C, p, _last[0])
    except KeyError:
        v = max(_last[0] + 2.0, frac * END)
    _last[0] = v
    return v


T_MYST = pt("Mystical experiences", 0.02)
T_UNITY = pt("profound unity", 0.03)
T_VIS = pt("Visions", 0.035)
T_SACR = pt("sacredness", 0.04)
T_DISS = pt("temporary dissolution", 0.045)
T_MEAN = pt("most meaningful", 0.09)
T_FRIGHT = pt("frightening", 0.1)
T_WHERE = pt("Where does a spiritual", 0.12)
T_RES = pt("Researchers investigating", 0.2)
DIMS = [pt(p, f) for p, f in (("degree of distress", 0.22), ("everyday functioning", 0.23),
                              ("cognitive disorganization", 0.24), ("cultural and religious", 0.25),
                              ("capacity to reflect", 0.26), ("duration and consequences", 0.27))]
T_NOSING = pt("No single characteristic", 0.28)
T_DEEP = pt("deeper distinction", 0.34)
T_INTERP = pt("experience and its interpretation", 0.35)
T_ADD = pt("additional claims", 0.44)
T_MUSIC = pt("piece of music", 0.47)
T_NEURO = pt("Neuroscience can investigate", 0.52)
T_BOTH = pt("Both conclusions exceed", 0.58)
T_COMF = pt("comfortable with experiences", 0.6)
T_BUDD = pt("Buddhist traditions", 0.63)
T_ARISE = pt("arise and pass away", 0.66)
T_OBS = pt("observed without immediately", 0.73)
T_INTENS = pt("acknowledge its intensity", 0.75)
T_BEAUTY = pt("acknowledge its beauty", 0.77)
T_DIFF = pt("acknowledge its difficulty", 0.79)
T_UNCERT = pt("remain uncertain", 0.81)
T_GROUND = pt("Spirituality and groundedness", 0.85)

MESH = Mesh(seed=4)
SIG = Signals(36, seed=15, period=(5.0, 9.0))
H0 = MESH.home
RN = np.abs(H0.real / RX + 1j * H0.imag / RY)
BOUND = smooth((RN - 0.72) / 0.18)                         # outer nodes: the boundary
_r = np.random.default_rng(16)
JIT = _r.normal(0, 1, (MESH.K, 2))
GLOW_C = -40 - 60j                                         # the experience
REACH = np.argsort(np.abs(H0 - GLOW_C))[12:30]             # nodes that interpret it
# arising glows: positions and times, unconnected
N_AR = 22
AR_T = np.sort(_r.uniform(0, 1, N_AR))
AR_P = (_r.uniform(-0.8, 0.8, N_AR) * RX + 1j * _r.uniform(-0.7, 0.6, N_AR) * RY)
SPOKE_A = -np.pi / 2 + np.arange(6) * np.pi / 3


def camera(t):
    z = kf(t, [(0, 1.0), (T_DISS, 1.0), (T_DISS + 8, 0.9), (T_WHERE, 0.92), (T_RES, 1.0),
               (T_INTERP, 1.0), (T_INTERP + 6, 1.3), (T_BUDD, 1.3), (T_ARISE + 4, 0.95),
               (T_GROUND, 0.95), (DUR, 1.0)])  # noqa: F821
    gc = window(t, T_INTERP, T_BUDD + 3, 4.0)
    return -0.64 * 1.3 * GLOW_C * gc * 0.6, z


def build(t):
    cam, zoom = camera(t)
    F = Frame(cam, zoom, tv=t + T0)  # noqa: F821
    E = MESH.evidence(t)
    X = MESH.evidence(t - 1.0)

    # unison breathing, then dissolution into the world
    uni = window(t, T_MYST - 0.5, T_FRIGHT + 2, 3.0)
    breath = np.sin(2 * np.pi * (t - T_MYST) / 5.0)
    X = X * (1 + 0.035 * uni * breath)
    diss = window(t, T_DISS, T_INTERP - 2, 6.0) * (1 - 0.55 * window(t, DIMS[0] - 1, T_NOSING + 4, 3.0))
    fright = window(t, T_FRIGHT, T_WHERE + 4, 2.0)
    X = X + fright * 9 * (np.sin(5.3 * t + 6 * JIT[:, 0]) + 1j * np.sin(4.7 * t + 6 * JIT[:, 1]))
    P = X + (E - X) * (0.15 + 0.85 * diss)

    # dissolved: nodes fade toward world brightness, and the world lifts to meet them
    edge_a = (1 - diss) * (1 - 0.8 * BOUND * ramp(t, T_DISS - 1, 3) * (1 - ramp(t, T_RES, 4)))
    edge_a = np.minimum(edge_a[MESH.ei], edge_a[MESH.ej])
    node_a = 1 - 0.65 * diss
    world_lift = 1.0 + 1.6 * diss + 0.5 * uni * (0.5 + 0.5 * breath)
    bright = SIG.draw(F, t, 0.5 * (1 - diss))
    draw_world(F, t, world_lift, bright)

    # six assessment spokes, drawn one per dimension, none dominant
    spk = window(t, DIMS[0] - 0.5, T_DEEP + 1, 2.0)
    if spk > 1e-3:
        for k, tw in enumerate(DIMS):
            g = ramp(t, tw, 1.4)
            if g <= 0:
                continue
            L = 300 * g * (0.9 + 0.1 * np.sin(0.9 * t + k))
            d = np.exp(1j * SPOKE_A[k])
            F.lines(0.0 + 40 * d, (40 + L) * d, 0.16 * spk + 0.25 * pulse(t, tw + 0.5, 0.7), -0.8)
            F.dots((40 + L) * d, 0.6 * spk, 2.0)
        bal = ramp(t, T_NOSING, 3)
        F.ring(0j, 340, 0.06 * spk * bal, 0.7)

    sal = np.zeros(MESH.K)
    # the experience: a glow; interpretations reach toward it and stop short
    exp_a = window(t, T_INTERP - 1, T_BUDD + 2, 3.0)
    if exp_a > 1e-3:
        thr = 0.85 + 0.15 * np.sin(2 * np.pi * t / 6.0) + 0.3 * pulse(t, T_MUSIC + 1, 1.5)
        # the experience: a bright core breathing out fine concentric ripples
        F.dots(GLOW_C, 1.5 * exp_a * thr, 3.4)
        F.dots(GLOW_C, 0.06 * exp_a * thr, 16.0)
        for q in range(4):
            u = ((t - T_INTERP) / 6.0 + q / 4) % 1.0
            F.ring(GLOW_C, 14 + 90 * u, 0.22 * exp_a * (1 - u) ** 1.5 * smooth(u / 0.1), 0.5)
        reach = ramp(t, T_INTERP + 2, 6) * 0.55 + 0.25 * ramp(t, T_ADD, 4)
        reach = reach * (1 - ramp(t, T_BUDD, 6))
        for k, i in enumerate(REACH):
            p0 = P[i]
            d = GLOW_C - p0
            L = np.abs(d)
            stop = max(0.0, min(reach * (0.8 + 0.2 * np.sin(0.7 * t + k)), (L - 70) / L))
            F.lines(p0, p0 + d * stop, 0.20 * exp_a, -0.7)
            F.dots(p0 + d * stop, 0.35 * exp_a * (stop > 0.05), 1.6)
        # both conclusions exceed: two bright reaches from opposite sides, halting
        both = window(t, T_NEURO, T_COMF + 2, 2.0)
        for s in (-1, 1):
            a = GLOW_C + s * 520
            b = GLOW_C + s * (90 + 60 * (1 - ramp(t, T_BOTH, 2)))
            F.lines(a, a + (b - a) * ramp(t, T_NEURO + (0 if s < 0 else 4), 3), 0.28 * both, -0.9)

    # arising and passing away
    ar = window(t, T_ARISE - 1, END + 6, 3.0)
    if ar > 1e-3:
        span = (END + 4) - T_ARISE
        for k in range(N_AR):
            c = T_ARISE + AR_T[k] * span
            a = np.exp(-((t - c) / 3.0) ** 2) * ar
            if a > 1e-3:
                u = np.clip((t - c + 3.0) / 7.0, 0, 1)      # a ripple that arises and passes
                F.dots(AR_P[k], 0.75 * a, 2.0)
                F.ring(AR_P[k], 6 + 40 * u, 0.22 * a, 0.5)
        for k, tw in enumerate((T_INTENS, T_BEAUTY, T_DIFF)):
            a = window(t, tw, tw + 5, 1.5)
            p = (-360 - 120j, 20 - 200j, 380 - 90j)[k]
            u = np.clip((t - tw) / 5.0, 0, 1)
            F.dots(p, 0.9 * a, 2.4)
            F.ring(p, 8 + 46 * u, 0.3 * a * (1.4 if k == 0 else 1.0), 0.55)
            F.ring(p, 4 + 24 * u, 0.2 * a, 0.5)

    # regrounding: the mesh re-forms
    quiet = window(t, T_INTERP - 2, T_GROUND, 4.0)      # the glow leads; the mesh stays faint
    node_a = node_a * (1 - 0.3 * quiet)
    edge_a = edge_a * (1 - 0.35 * quiet)
    reg = ramp(t, T_GROUND, 8)
    edge_a = np.maximum(edge_a, reg)
    draw_mesh(F, MESH, P, max(node_a, reg), 1.0, sal=sal, edge_alpha=edge_a)
    draw_tethers(F, P, E, 0.35 * (1 - diss) + 0.6 * fright)
    return F


GET = cached(build)


def dots(t):
    return GET(t).out_dots(), 1.0


def lines(t):
    return GET(t).out_lines()


BEATS = ([(T_DISS + 2, 0.7), (T_FRIGHT, 0.5)] + [(d + 0.5, 0.35, k % 3) for k, d in enumerate(DIMS)]
         + [(T_INTERP, 0.6), (T_BOTH, 0.5), (T_ARISE, 0.5), (T_GROUND, 0.6)])
