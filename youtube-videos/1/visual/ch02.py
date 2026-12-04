"""Chapter II, The Machinery of Meaning: something moves and the mesh turns to it; it draws a
face out of noise (pareidolia); salience lights a fraction of nodes and travels along edges;
too little / too much selectivity; then Powers, Mathys & Corlett 2017: a cue paired with a
tone until the mesh rings on the cue alone.
Pre-defined: W, H, FPS, DUR, T0, CHAPTER, TIMING, VIDEO, PARAMS."""
import numpy as np

from common import (Frame, Mesh, Signals, Figure, cached, draw_mesh, draw_tethers,
                    draw_world, edge_mask_for, face_curves, RingFace, kf, pulse, ramp, smooth, window,
                    phrase_time, world_pos)

C = CHAPTER  # noqa: F821
END = C["words"][-1]["e"]
_last = [C["first_word_s"]]


def pt(p, frac):
    """Phrase start, or a fallback fraction through the chapter; never before the last one."""
    try:
        v = phrase_time(C, p, _last[0])
    except KeyError:
        v = max(_last[0] + 2.0, frac * END)
    _last[0] = v
    return v


T_MOVES = pt("Something moves", 0.01)
T_WIND = pt("Was it the wind", 0.03)
T_ANIMAL = pt("And animals", 0.035)
T_PERSON = pt("Another person", 0.04)
T_ANTIC = pt("we anticipate", 0.07)
T_RECOG = pt("We recognize", 0.075)
T_ASSOC = pt("We associate", 0.08)
T_SEARCH = pt("We search for structure", 0.085)
T_CLOUD = pt("face in a cloud", 0.09)
T_PAREI = pt("pareidolia", 0.11)
T_VOICES = pt("Voices", 0.165)
T_FACES = T_VOICES - 2.0          # Whisper dropped "Faces." (caption 6:16.4)
T_MOVE = pt("Movement", 0.17)
T_THREAT = pt("Threats", 0.175)
T_SIGNS = pt("Signs of social", 0.18)
T_SAL = pt("salience", 0.22)
T_FRACT = pt("only a fraction", 0.25)
T_NAME = pt("Your name spoken", 0.27)
T_DOPA = pt("Dopamine participates", 0.33)
T_LUX = pt("meaning is not a luxury", 0.42)
T_NEGOT = pt("sensitivity and selectivity", 0.55)
T_LOSENS = pt("Too little sensitivity", 0.57)
T_LOSEL = pt("Too little selectivity", 0.6)
T_ADAPT = pt("The brain must adapt", 0.63)
T_2017 = pt("In 2017", 0.66)
T_PART = pt("Participants learned", 0.72)
T_SUBSQ = pt("Subsequently", 0.76)
T_FOUND = pt("The researchers found", 0.8)

MESH = Mesh(seed=2)
SIG = Signals(40, seed=8, period=(5.0, 9.0), targets=MESH.idx[np.random.default_rng(9).integers(0, 150, 40)])
H0 = MESH.home
MOVER = int(np.argmin(np.abs(H0 - (430 - 120j))))
FACE = RingFace(MESH, 0j, 1.0)
_r = np.random.default_rng(10)


def near(c, k):
    return np.argsort(np.abs(H0 - c))[:k]


GROUPS = [near(c, 5) for c in (-300 - 190j, -90 + 270j, 250 + 30j, 300 + 230j, -330 + 150j)]
FEW = _r.choice(MESH.K, 8, replace=False)
NAME = int(np.argmin(np.abs(H0 - (-650 - 160j))))
CUE = int(np.argmin(np.abs(H0 - (-300 + 20j))))
TONE = int(np.argmin(np.abs(H0 - (260 + 20j))))
# trials: paired (cue + tone) while learning; then cue alone, mostly; tone now and then
PAIRED = list(np.arange(T_PART + 1.0, T_SUBSQ - 0.5, 3.4))
LATER = list(np.arange(T_SUBSQ + 0.5, END - 5.0, 6.5))
TRIALS = [(c, True) for c in PAIRED] + [(c, i % 3 == 2) for i, c in enumerate(LATER)]
RING_S, RING_R = 2.0, 190.0


def camera(t):
    z = kf(t, [(0, 1.0), (T_MOVES, 1.0), (T_MOVES + 3, 1.12), (T_ANTIC, 1.12), (T_CLOUD, 1.0),
               (T_PAREI + 2, 1.25), (T_FACES - 1, 1.25), (T_FACES + 3, 1.0), (T_DOPA, 1.0),
               (T_LUX, 1.08), (T_2017, 1.0), (T_PART, 1.2), (DUR, 1.15)])  # noqa: F821
    cx = kf(t, [(0, 0.0), (T_MOVES, 0.0), (T_MOVES + 3, -60.0), (T_ANTIC + 2, 0.0),
                (T_PART - 2, 0.0), (T_PART + 2, 15.0)])
    return complex(cx, 0), z


def build(t):
    cam, zoom = camera(t)
    F = Frame(cam, zoom, tv=t + T0)  # noqa: F821
    PW = world_pos(t)
    # something moves: the world itself darts (the mind only answers)
    dart = ramp(t, T_MOVES + 0.2, 0.6) * (1 - ramp(t, T_ANTIC, 4.0))
    PW[MOVER] = PW[MOVER] + dart * (-70 + 40j) + 6 * dart * np.sin(9 * t)
    E = PW[MESH.idx]
    bright = SIG.draw(F, t, kf(t, [(0, 0.6), (T_FRACT, 0.6), (T_FRACT + 3, 0.3), (T_LUX, 0.6), (DUR, 0.5)]))  # noqa: F821
    bright[MOVER] += 3.0 * dart

    att = window(t, T_MOVES + 0.3, T_ANTIC + 1, 1.5)
    X = MESH.evidence(t - 1.2)
    X = X + 0.10 * att * (E[MOVER] - X)                                   # leans toward it
    face = window(t, T_CLOUD + 0.5, T_FACES - 0.5, 2.5)
    X = FACE.apply(X, smooth(face * 1.0), t + T0)  # noqa: F821
    P = X + (E - X) * 0.15 * (1 - face * FACE.mask)

    # salience
    sal = np.zeros(MESH.K)
    sal[MOVER] += 1.2 * att
    for k, tw in enumerate((T_WIND, T_ANIMAL, T_PERSON)):
        sal[MOVER] += 0.8 * pulse(t, tw + 0.4, 0.6)
    for k, tw in enumerate((T_FACES, T_VOICES, T_MOVE, T_THREAT, T_SIGNS)):
        sal[GROUPS[k]] += 1.1 * window(t, tw - 0.1, tw + 3.0, 0.6)
    few = window(t, T_FRACT, T_DOPA + 2, 1.5)
    sal[FEW] += 0.9 * few
    sal[NAME] += 1.6 * window(t, T_NAME, T_NAME + 4, 0.5)
    # dopamine: significance travelling along the graph, outward from the centre, repeating
    dop = window(t, T_DOPA, T_NEGOT, 3.0)
    if dop > 0:
        ph = ((t - T_DOPA) / 9.0) % 1.0
        sal += 1.2 * dop * np.exp(-((MESH.node_order - ph * 1.2 + 0.1) / 0.06) ** 2)
    # sensitivity / selectivity
    insens = window(t, T_LOSENS, T_LOSEL, 1.2)
    unsel = window(t, T_LOSEL, T_ADAPT + 1, 1.2)
    sal += 1.0 * unsel * (0.6 + 0.4 * np.sin(2.3 * t + MESH.nph[:, 0]))

    # wave pulses on anticipate / recognise / associate / search
    for tw in (T_ANTIC, T_RECOG, T_ASSOC, T_SEARCH):
        sal += 0.6 * np.exp(-((MESH.node_order - (t - tw) / 2.2) / 0.08) ** 2) * (t > tw - 0.5)

    # trials: cue flash, tone ring (a real world signal) or a phantom (drawn by the mesh)
    for c, real in TRIALS:
        if c - 1.0 < t < c + 1.0 + RING_S + 1.0:
            cue = pulse(t, c, 0.25)
            sal[CUE] += 2.0 * cue
            F.dots(P[CUE], 0.9 * cue, 3.2)
            u = (t - (c + 0.9)) / RING_S
            if 0 < u < 1:
                R = RING_R * smooth(u) + 8
                fade = (1 - u) ** 1.5
                ctr = P[TONE]
                d = np.abs(P - ctr)
                band = np.exp(-((d - R) / 26) ** 2) * fade
                learn = 1.0 if real else 0.85
                P = P + 10 * learn * band * (P - ctr) / np.maximum(d, 1)
                sal += 0.6 * learn * band
                if real:
                    th = np.exp(1j * np.linspace(0, 2 * np.pi, 72, endpoint=False))
                    F.dots(ctr + R * th, 0.5 * fade, 1.5)
                else:
                    F.ring(ctr, R, 0.10 * fade, 0.8)
    trial_on = ramp(t, T_PART, 2)
    sal[CUE] += 0.25 * trial_on
    sal[TONE] += 0.25 * trial_on

    base = 0.72 + 0.28 * max(face, att, unsel)          # meaning lives in the foreground
    alpha = base - 0.5 * insens - 0.4 * few * (1 - unsel)
    em = edge_mask_for(MESH, FACE.mask * smooth(face * 1.4))
    draw_world(F, t, 1.0 - 0.5 * insens, bright, P=PW)
    draw_mesh(F, MESH, P, alpha, 1.0, sal=sal * (1 - 0.7 * insens), edge_alpha=em)
    FACE.draw(F, P, smooth(face * 1.3))
    draw_tethers(F, P, E, 0.45 + 0.55 * att - 0.25 * face)
    return F


GET = cached(build)


def dots(t):
    return GET(t).out_dots(), 1.0


def lines(t):
    return GET(t).out_lines()


BEATS = ([(T_MOVES + 0.3, 0.7), (T_PAREI, 0.8), (T_NAME, 0.5), (T_LOSEL, 0.5)]
         + [(c + 0.9, 0.45) for c, real in TRIALS if real])   # the tone sounds only when real
