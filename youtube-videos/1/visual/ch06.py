"""Chapter VI, The Problem of Certainty: one belief node with a confidence halo; its halo
says nothing about its tether (certain and wrong); the evaluator ring that should measure
the tether; an elaborate web defending a wrong node; every incoming signal bent into the
belief (unfalsifiable); then the belief exposes itself to four probes. Last, the mesh
closes into a perfect circle (an explanation into which everything fits) and the world
breaks it open.
Pre-defined: W, H, FPS, DUR, T0, CHAPTER, TIMING, VIDEO, PARAMS."""
import numpy as np

from common import (Frame, Mesh, Signals, cached, draw_mesh, draw_tethers, draw_world, kf,
                    pulse, ramp, smooth, window, phrase_time, world_pos, RX, RY, NW, draw_halos)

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


T_FEEL = pt("feelings about our beliefs", 0.01)
T_CONF = pt("Confidence", 0.02)
T_DOUBT = pt("Doubt", 0.03)
T_CONV = pt("Conviction", 0.035)
T_UNC = pt("Uncertainty", 0.04)
T_NOTVER = pt("not an independent verification", 0.07)
T_OBJ = pt("placing an object", 0.09)
T_STRANGER = pt("they are a stranger", 0.11)
T_RECALL = pt("You recall the details", 0.12)
T_WRONG = pt("And yet you were wrong", 0.16)
T_GEN = pt("mechanisms that generate", 0.18)
T_META = pt("metacognition", 0.21)
T_HOW = pt("How well do you know", 0.24)
T_INTEL = pt("Intelligence does not", 0.32)
T_SOPH = pt("sophisticated explanations", 0.34)
T_INV = pt("Reasoning can be used to investigate", 0.36)
T_DEF = pt("used to defend one", 0.37)
T_REV = pt("willingness to revise", 0.39)
T_EVERY = pt("every possible outcome", 0.41)
T_POPPER = pt("Karl Popper", 0.46)
T_EXPOSE = pt("expose itself", 0.48)
T_NOTEV = pt("Not every meaningful", 0.5)
T_Q1 = pt("What would we expect", 0.57)
T_Q2 = pt("What alternative explanations", 0.59)
T_Q3 = pt("What observations would count", 0.6)
T_Q4 = pt("Can someone else", 0.62)
T_PROTECT = pt("They protect it", 0.65)
T_TEMPT = pt("highest form of awareness", 0.68)
T_FINAL = pt("A final understanding", 0.7)
T_FITS = pt("everything fits", 0.71)
T_RESIST = pt("resistance to our desire", 0.74)
T_EVERYG = pt("Every generation", 0.76)
T_MATUR = pt("intellectual maturity", 0.82)
T_ABIL = pt("The ability to say", 0.86)
T_HUMAN = pt("inherent in being human", 0.97)

MESH = Mesh(seed=6)
SIG = Signals(60, seed=23, period=(4.0, 7.0))
H0 = MESH.home
BEL = int(np.argmin(np.abs(H0 - (-120 - 20j))))
NBR = np.argsort(np.abs(H0 - H0[BEL]))[1:22]
WRONGS = [int(np.argmin(np.abs(H0 - c))) for c in (-480 + 120j, 360 - 150j, 430 + 160j)]
_r = np.random.default_rng(24)
# the defending web: many short arcs wrapped around the belief
N_WEB = 40
WEB_A = _r.uniform(0, 2 * np.pi, N_WEB)
WEB_R = _r.uniform(40, 150, N_WEB)
WEB_S = _r.uniform(0.6, 1.6, N_WEB)
PROBE_D = np.exp(1j * (np.array([-0.6, 0.9, 2.5, 3.9])))
# the circle everything fits on
ORDER = np.argsort(np.angle(H0 * np.exp(-1j * 0.1)))
CIRC = np.zeros(MESH.K, complex)
CIRC[ORDER] = 330 * np.exp(1j * np.linspace(-np.pi, np.pi, MESH.K, endpoint=False))


def camera(t):
    foc = window(t, T_FEEL - 2, T_PROTECT + 4, 5.0)
    z = kf(t, [(0, 1.0), (T_FEEL, 1.0), (T_CONF + 2, 1.45), (T_OBJ - 2, 1.45), (T_OBJ + 2, 1.0),
               (T_WRONG + 4, 1.0), (T_META, 1.5), (T_SOPH, 1.6), (T_EVERY + 4, 1.5),
               (T_PROTECT, 1.4), (T_TEMPT + 3, 1.0), (DUR, 0.98)])  # noqa: F821
    away = window(t, T_OBJ - 1, T_WRONG + 4, 3)
    return -0.64 * z * H0[BEL] * foc * (1 - away), z


def build(t):
    cam, zoom = camera(t)
    F = Frame(cam, zoom, tv=t + T0)  # noqa: F821
    E = MESH.evidence(t)
    X = MESH.evidence(t - 1.0)
    sal = np.zeros(MESH.K)

    # the belief: expected position held off its evidence for most of the chapter
    held = window(t, T_NOTVER - 2, T_EXPOSE + 12, 4.0)
    X[BEL] = X[BEL] + held * (95 - 55j)
    X[NBR] = X[NBR] + held * 0.35 * (95 - 55j)
    conf = kf(t, [(0, 0.3), (T_CONF, 1.2), (T_DOUBT, 0.35), (T_CONV, 1.6), (T_UNC, 0.6),
                  (T_UNC + 4, 1.0), (T_NOTVER, 1.4), (T_WRONG + 2, 1.3), (T_GEN, 1.4),
                  (T_EXPOSE, 1.4), (T_EXPOSE + 10, 0.6), (T_PROTECT, 0.5), (DUR, 0.4)])  # noqa: F821
    if T_UNC < t < T_UNC + 4:
        conf *= 0.75 + 0.25 * np.sin(11 * t)
    sal[BEL] += conf * window(t, 1, T_TEMPT + 6, 3)

    # three ordinary mistakes: certain, then corrected (the node snaps to its evidence)
    for k, (a, b) in enumerate(((T_OBJ, T_STRANGER), (T_STRANGER, T_RECALL), (T_RECALL, T_WRONG + 1.5))):
        i = WRONGS[k]
        on = window(t, a - 0.5, b + 2.5, 1.0)
        snap = ramp(t, b - 0.3, 0.6)
        X[i] = X[i] + on * (1 - snap) * 110 * np.exp(1j * (1.1 + 2 * k))
        sal[i] += on * 1.4 * (1 - 0.85 * snap)

    # the perfect circle, then the world breaks it open
    circ = window(t, T_FINAL - 1, T_RESIST + 3, 3.0)
    X = X + (CIRC - X) * circ
    P = X + (E - X) * 0.12

    # signals: bent into the belief while every outcome confirms it
    sink = window(t, T_EVERY - 1, T_POPPER + 2, 2.0)
    bright = np.zeros(NW)
    u = SIG.state(t)
    v = u / 0.55
    on = (u < 0.55)
    bel = P[BEL]
    for k in range(5):
        vk = np.clip(v - 0.02 * k, 0, 1)
        p = SIG.pos(t, vk)
        p = p + (bel - p) * sink * smooth(vk)
        env = smooth(v / 0.15) * (1 - smooth((v - 0.92) / 0.08))
        F.dots(p, 0.5 * (1 - k / 5) ** 1.6 * env * on * (1.0 if k == 0 else 0.45), 1.6 if k == 0 else 1.1)
    hit = np.exp(-((u - 0.55) / 0.05) ** 2) * (u > 0.4)
    np.add.at(bright, SIG.tgt, 5.0 * hit * (1 - sink))
    sal[BEL] += sink * 0.6 * np.sum(hit) / 3
    # beyond the circle: new signals arriving outside it (resistance to completeness)
    out = window(t, T_RESIST - 1, T_MATUR, 3.0)
    if out > 1e-3:
        PW = world_pos(t)
        far = np.abs(PW.real / RX + 1j * PW.imag / RY) > 0.78
        bright = bright + 2.5 * out * far * (0.5 + 0.5 * np.sin(1.3 * t + np.arange(NW)))

    draw_world(F, t, 1.0, bright)
    focus = window(t, T_FEEL - 2, T_TEMPT, 4.0)
    draw_mesh(F, MESH, P, 1.0 - 0.35 * focus, 1.0, sal=sal)
    # the belief's confidence: a large soft halo, its size the feeling, not the fact
    ca = conf * window(t, 1, T_TEMPT + 6, 3)
    F.dots(P[BEL], 0.9 * min(ca, 1.5), 2.6)
    for q in range(3):
        F.ring(P[BEL], (16 + 26 * ca) * (1 + 0.45 * q), 0.22 * min(ca, 1.6) / (1 + q), 0.55)

    # the evaluator: a ring around the belief whose size should follow the real error
    ev = window(t, T_GEN - 1, T_PROTECT, 2.5)
    if ev > 1e-3:
        err = abs(P[BEL] - E[BEL])
        honest = ramp(t, T_REV, 4)
        R = 26 + 0.6 * (err * honest + (1 - honest) * 20 * conf)
        F.ring(P[BEL], R, 0.36 * ev, 0.9)
    # the defending web: arcs wrapped round the belief, growing with sophistication
    web = window(t, T_SOPH - 1, T_REV + 3, 3.0) * (0.5 + 0.5 * ramp(t, T_DEF, 2))
    if web > 1e-3:
        for k in range(N_WEB):
            g = ramp(t, T_SOPH + 0.15 * k, 1.5)
            if g <= 0:
                continue
            a0 = WEB_A[k] + 0.2 * t * (1 if k % 2 else -1) * 0.2
            F.ring(bel, WEB_R[k], 0.2 * web * g, 0.7, n=18, a0=a0, a1=a0 + WEB_S[k] * g)
    # investigate: a single line from the belief to its evidence
    inv = window(t, T_INV - 0.3, T_DEF + 0.5, 1.0) + window(t, T_EXPOSE, T_NOTEV + 4, 2.0)
    if inv > 1e-3:
        F.lines(bel, E[BEL], 0.4 * min(inv, 1.0), -0.9)
    # four probes toward the belief's evidence
    for k, tq in enumerate((T_Q1, T_Q2, T_Q3, T_Q4)):
        a = window(t, tq - 0.3, T_PROTECT + 2, 1.5)
        if a > 1e-3:
            g = ramp(t, tq, 1.6)
            s = E[BEL] + PROBE_D[k] * 360
            F.lines(s, s + (E[BEL] - s) * g * 0.94, 0.42 * a, -0.9)
            F.dots(s + (E[BEL] - s) * g * 0.94, 0.7 * a, 2.0)
    draw_tethers(F, P, E, 0.5 + 0.5 * max(held, circ))
    return F


GET = cached(build)


def dots(t):
    return GET(t).out_dots(), 1.0


def lines(t):
    return GET(t).out_lines()


BEATS = ([(T_CONF, 0.5, 0), (T_DOUBT, 0.4, 1), (T_CONV, 0.5, 2), (T_UNC, 0.4, 3),
          (T_STRANGER, 0.5), (T_RECALL + 2, 0.5), (T_WRONG + 1.5, 0.6), (T_SOPH, 0.5),
          (T_EVERY, 0.5), (T_EXPOSE, 0.6)]
         + [(tq + 1.6, 0.4, k) for k, tq in enumerate((T_Q1, T_Q2, T_Q3, T_Q4))]
         + [(T_FITS, 0.7), (T_RESIST, 0.6)])
