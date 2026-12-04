"""Chapter V, The Social Construction of Normality: inherited frameworks are lattices under
the mesh, and the mesh snaps toward whichever it was born into; a node that does not fit is
enclosed (the failures), a node with a real disturbance recovers with care; consensus moves
every mind's mesh together away from the world, a dissenter moves elsewhere; tested against
each other and the world, they converge. Discernment: between lattice and world.
Pre-defined: W, H, FPS, DUR, T0, CHAPTER, TIMING, VIDEO, PARAMS."""
import numpy as np

from common import (Frame, Mesh, Signals, cached, draw_mesh, draw_tethers, draw_world, kf,
                    pulse, ramp, smooth, window, phrase_time, RX, RY, rotate)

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


T_LANG = pt("language available", 0.02)
T_EXPL = pt("explanations offered", 0.04)
T_UNDER = pt("Your understanding of illness", 0.06)
T_ISOL = pt("in isolation", 0.09)
T_INHER = pt("inherit conceptual frameworks", 0.1)
T_RELIG = pt("Religion provides", 0.11)
T_SCI = pt("Science provides", 0.12)
T_FAM = pt("Families, institutions", 0.13)
T_EVEN = pt("Even the language", 0.15)
T_HIST = pt("history of psychiatry", 0.17)
T_FAIL = pt("profound failures", 0.21)
T_MEDIC = pt("medicalised", 0.22)
T_HARM = pt("harmful treatment", 0.24)
T_ACK = pt("deserve acknowledgement", 0.26)
T_DENY = pt("denying the existence", 0.27)
T_PSY = pt("Psychosis can profoundly", 0.3)
T_TREAT = pt("Effective treatment", 0.33)
T_FOUC = pt("philosopher Mitchell", 0.36)        # Whisper: "Mitchell Faucult"
T_AUTH = pt("who possesses the authority", 0.38)
T_MERELY = pt("merely an exercise", 0.41)
T_BOTH = pt("both realities", 0.44)
T_NOTME = pt("not mutually exclusive", 0.5)
T_CONS = pt("Social consensus is not", 0.53)
T_FALSE = pt("subsequently demonstrated", 0.55)
T_PROG = pt("Scientific progress", 0.57)
T_EVERY = pt("every alternative", 0.6)
T_EVID = pt("must still provide evidence", 0.62)
T_WITHS = pt("withstand investigation", 0.66)
T_METH = pt("scientific method", 0.68)
T_TESTED = pt("tested, criticized", 0.73)
T_NOIND = pt("no individual mind", 0.8)
T_DISAG = pt("disagreement can produce", 0.84)
T_INDEP = pt("independence of thought", 0.9)
T_DISC = pt("Discernment", 0.98)

MESH = Mesh(seed=5)
_r = np.random.default_rng(20)
OTHERS = [Mesh(seed=21 + k) for k in range(3)]
OROT = [0.10, -0.08, 0.16]                      # each mind's own angle on the same world
SIG = Signals(36, seed=17, period=(5.0, 9.0))
H0 = MESH.home
DEV = int(np.argmin(np.abs(H0 - (470 - 60j))))       # does not fit: enclosed
DIS = int(np.argmin(np.abs(H0 - (-430 + 90j))))      # a real disturbance: recovers

# frameworks: (spacing, rotation) per era / source
FW = [(150, 0.0), (120, 0.35), (175, -0.2), (135, 0.6), (160, 0.15), (110, -0.45), (145, 0.25)]
FW_T = [0.0, T_LANG, T_EXPL, T_UNDER, T_RELIG, T_SCI, T_FAM]


def framework(t):
    """Current lattice (spacing, rotation): eased between eras."""
    keys_s = [(a, b[0]) for a, b in zip(FW_T, FW)]
    keys_r = [(a, b[1]) for a, b in zip(FW_T, FW)]
    return kf(t, [(a + 0.3, v) for a, v in keys_s]), kf(t, [(a + 0.3, v) for a, v in keys_r])


def snap(z, s, rot):
    """Nearest point of a hex lattice (spacing s, rotation rot)."""
    q = z * np.exp(-1j * rot) / s
    b = q.imag / (np.sqrt(3) / 2)
    a = q.real - 0.5 * b
    best = None
    for da in (0, 1):
        for db in (0, 1):
            A = np.floor(a) + da
            B = np.floor(b) + db
            p = (A + 0.5 * B) + 1j * (np.sqrt(3) / 2) * B
            d = np.abs(p - q)
            if best is None:
                best, bd = p, d
            else:
                m = d < bd
                best = np.where(m, p, best)
                bd = np.where(m, d, bd)
    return best * s * np.exp(1j * rot)


def lattice_lines(s, rot):
    """Segments of a hex lattice inside the world ellipse (three directions)."""
    n = int(1.1 * RX / s) + 2
    out0, out1 = [], []
    for ang in (0.0, np.pi / 3, 2 * np.pi / 3):
        d = np.exp(1j * (rot + ang))
        nrm = 1j * d
        for k in range(-n, n + 1):
            off = nrm * k * s * np.sqrt(3) / 2
            u = np.linspace(-1.2 * RX, 1.2 * RX, 2)
            out0.append(off + u[0] * d)
            out1.append(off + u[1] * d)
    return np.array(out0), np.array(out1)


def clip_ellipse(a, b, sx=1.08):
    """Clip segments to the world ellipse (scaled by sx). Returns clipped a, b, mask."""
    d = b - a
    ax, ay = RX * sx, RY * sx
    A = (d.real / ax) ** 2 + (d.imag / ay) ** 2
    B = 2 * (a.real * d.real / ax ** 2 + a.imag * d.imag / ay ** 2)
    Cc = (a.real / ax) ** 2 + (a.imag / ay) ** 2 - 1
    disc = B * B - 4 * A * Cc
    ok = disc > 0
    sq = np.sqrt(np.maximum(disc, 0))
    t0 = np.clip((-B - sq) / (2 * A), 0, 1)
    t1 = np.clip((-B + sq) / (2 * A), 0, 1)
    return a + d * t0, a + d * t1, ok & (t1 > t0)


def camera(t):
    z = kf(t, [(0, 1.0), (T_HIST, 1.0), (T_FAIL + 3, 1.25), (T_TREAT + 6, 1.25), (T_FOUC, 1.0),
               (T_CONS, 1.0), (T_TESTED, 0.95), (T_DISC, 1.05), (DUR, 1.05)])  # noqa: F821
    f = window(t, T_FAIL, T_TREAT + 8, 4.0)
    return -0.64 * 1.25 * 0.5 * (H0[DEV] + H0[DIS]) * f * 0.0 + 0j, z


def build(t):
    cam, zoom = camera(t)
    F = Frame(cam, zoom, tv=t + T0)  # noqa: F821
    E = MESH.evidence(t)
    X = MESH.evidence(t - 1.0)
    s, rot = framework(t)
    # how strongly the inherited framework shapes the mesh
    pw = kf(t, [(0, 0.38), (T_LANG, 0.55), (T_FAM + 4, 0.6), (T_HIST, 0.4), (T_FOUC, 0.45),
                (T_AUTH + 3, 0.75), (T_MERELY + 2, 0.35), (T_CONS, 0.25), (T_INDEP, 0.3),
                (T_DISC + 2, 0.22), (DUR, 0.2)])  # noqa: F821
    S = snap(X, s, rot)
    X = X + (S - X) * pw
    grid_a = kf(t, [(0, 0.8), (T_LANG, 0.8), (T_FAM + 4, 0.8), (T_HIST, 0.45), (T_FOUC, 0.5),
                    (T_AUTH + 2, 1.3), (T_MERELY + 2, 0.5), (T_CONS, 0.35), (T_DISC, 0.45), (DUR, 0.4)])  # noqa: F821

    # the outlier does not fit the lattice and is held apart (its world tether stays short)
    enc = window(t, T_MEDIC, T_DENY + 4, 3.0)
    ack = ramp(t, T_ACK, 3)
    X[DEV] = E[DEV]
    # the real disturbance: its expectation pulls away from the world, then care brings it back
    dis = window(t, T_PSY, T_TREAT + 3, 3.0) * (1 - 0.2 * ramp(t, T_BOTH, 2)) + 0.8 * window(t, T_BOTH, T_NOTME + 2, 2.0)
    X[DIS] = X[DIS] + dis * (90 * np.exp(1j * 1.6 * t) + 40)

    # consensus: every mind moves together, off the world; one dissents, elsewhere
    cons = window(t, T_CONS, T_TESTED + 4, 4.0)
    test = ramp(t, T_TESTED, 10.0)
    shear = 75 * cons * (1 - test) * np.exp(1j * 0.4)
    dissent = window(t, T_EVERY - 2, T_TESTED + 6, 3.0) * (1 - test)
    X = X + shear * (0.4 + 0.6 * np.abs(X) / RX)
    P = X + (E - X) * 0.12

    sal = np.zeros(MESH.K)
    sal[DEV] += 0.9 * enc
    sal[DIS] += 1.2 * dis

    bright = SIG.draw(F, t, 0.5)
    draw_world(F, t, 1.0, bright)
    # the lattice
    a, b = lattice_lines(s, rot)
    a, b, ok = clip_ellipse(a, b)
    F.lines(a[ok], b[ok], 0.075 * grid_a, -0.7)
    # other minds
    om = window(t, T_ISOL - 1, T_INHER + 6, 2.5) * 0.6 + window(t, T_CONS - 1, T_DISAG + 8, 3.0)
    if om > 1e-3:
        for k, O in enumerate(OTHERS):
            Eo = O.evidence(t)
            Xo = rotate(O.evidence(t - 1.0 - 0.3 * k), OROT[k] * (1 - test))
            Xo = Xo + (snap(Xo, s, rot) - Xo) * pw
            if k == 2:
                Xo = Xo + dissent * 95 * np.exp(1j * (0.4 + 2.4))
                Xo = Xo + shear * (0.4 + 0.6 * np.abs(Xo) / RX) * (1 - dissent)
            else:
                Xo = Xo + shear * (0.4 + 0.6 * np.abs(Xo) / RX)
            # tested against each other and the world: residual shrinks
            Po = Xo + (Eo - Xo) * (0.12 + 0.7 * test)
            draw_mesh(F, O, Po, 0.38 * om, 1.0, node_I=0.4, edge_I=0.13)
            draw_tethers(F, Po, Eo, 0.45 * om * cons, k=0.25)
    P = P + (E - P) * 0.7 * test
    draw_mesh(F, MESH, P, 1.0, 1.0, sal=sal)
    if enc > 1e-3:
        R = 95 - 50 * ramp(t, T_MEDIC, 4) + 20 * ack
        F.ring(P[DEV], R, (0.30 - 0.15 * ack) * enc, 0.9)
    draw_tethers(F, P, E, 0.4 + 0.5 * max(cons, dis))
    return F


GET = cached(build)

# A clean cut, not a dissolve: the argument breaks here ("Imagine being born into a different
# century"), a new frame of reference. Chapter IV holds until this chapter's first word, then
# the lattice is simply there, already shaping the mesh.
MORPH = True
CUT = C["first_word_s"]


def dots(t):
    if t < CUT:
        return PREV_DOTS(t)  # noqa: F821
    return GET(t).out_dots(), 1.0


def lines(t):
    if t < CUT:
        return PREV_LINES(t)  # noqa: F821
    return GET(t).out_lines()


BEATS = [(CUT, 0.55), (T_LANG + 0.3, 0.45), (T_EXPL + 0.3, 0.45), (T_UNDER + 0.3, 0.45),
         (T_RELIG + 0.3, 0.4, 1), (T_SCI + 0.3, 0.4, 2), (T_FAM + 0.3, 0.4, 3),
         (T_MEDIC, 0.6), (T_TREAT, 0.5), (T_AUTH, 0.6), (T_CONS, 0.6), (T_TESTED, 0.6),
         (T_DISC, 0.7)]
