"""Chapter VII, Returning to the World: the opening's problem again (a mesh drifting from
its world); the world constrains it, correction by correction; the mesh imposes a shape and
the world pushes back until it yields; intuition runs ahead; support steadies it quarter by
quarter; an overwhelmed patch is calmed by another mind; minds linked by bridges correct
one another and converge; attention returns to the world itself; it settles on the
opening's composition, fitted and open, and fades.
Pre-defined: W, H, FPS, DUR, T0, CHAPTER, TIMING, VIDEO, PARAMS."""
import numpy as np

from common import (Frame, Mesh, Signals, cached, draw_mesh, draw_tethers, draw_world, kf,
                    pulse, ramp, smooth, window, phrase_time, SCALE, FY, RX, RY, NW, NA, rotate)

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


T_INSTR = pt("The instrument through which", 0.01)
T_TRAP = pt("does not mean you are trapped", 0.03)
T_CONSTR = pt("continually constrained", 0.04)
T_COMPARE = pt("compare observations", 0.05)
T_REPEAT = pt("repeat experiments", 0.055)
T_COMMUN = pt("communicate with other people", 0.06)
T_ADJUST = pt("adjust them accordingly", 0.07)
T_ISOL = pt("not an isolated architect", 0.08)
T_RESIST = pt("materials that resist", 0.085)
T_PUSH = pt("Reality pushes back", 0.09)
T_LEARN = pt("allows learning to occur", 0.1)
T_INTUIT = pt("Intuition can be valuable", 0.12)
T_INFALL = pt("not infallible", 0.14)
T_FLEX = pt("psychological flexibility", 0.2)
T_SLEEP = pt("Sleep matters", 0.22)
T_NOUR = pt("Nourishment matters", 0.23)
T_REL = pt("Relationships matter", 0.235)
T_PHYS = pt("physiological condition of the body", 0.24)
T_OVER = pt("experiences become overwhelming", 0.26)
T_DIGN = pt("dignity in accepting care", 0.29)
T_RECOV = pt("Recovery does not require", 0.31)
T_CONNECT = pt("We need connection", 0.37)
T_BELONG = pt("does not threaten belonging", 0.4)
T_BEAUTY = pt("peculiar beauty", 0.43)
T_DIFFER = pt("Our perspectives differ", 0.45)
T_YET = pt("And yet we can communicate", 0.47)
T_CORRECT = pt("correct one another", 0.48)
T_BUILD = pt("build knowledge", 0.49)
T_ALONE = pt("could have discovered alone", 0.52)
T_LIVING = pt("living, changing system", 0.55)
T_INSIGHT = pt("extraordinary insight", 0.56)
T_ERRORC = pt("profound error", 0.565)
T_SUFFER = pt("Capable of suffering", 0.57)
T_RECOVC = pt("Capable of recovery", 0.575)
T_WISDOM = pt("perhaps wisdom begins", 0.58)
T_CARE = pt("ask them with care", 0.66)
T_CURIO = pt("With curiosity", 0.67)
T_COMPAS = pt("With compassion", 0.68)
T_MYST = pt("itself part of the mystery", 0.72)
T_CHANGE = pt("construction needs to change", 0.76)
T_ORDIN = pt("ordinary world", 0.85)
T_CONV = pt("A conversation", 0.86)
T_TREE = pt("A tree moving", 0.87)
T_HAND = pt("another person's hand", 0.88)
T_MUSIC = pt("hearing music", 0.89)
T_IMPROB = pt("improbable fact", 0.9)
T_LIVEB = pt("live beautifully", 0.98)

MESH = Mesh(seed=1)          # the opening's mesh, the same seed as chapter I
_r = np.random.default_rng(30)
MINDS = [Mesh(seed=31), Mesh(seed=32)]
MIND_ROT = [0.14, -0.11]
MIND_OFF = [70 - 40j, -60 + 50j]             # each mind's own error
SIG = Signals(50, seed=33, period=(5.0, 9.0))
H0 = MESH.home
DRIFT = np.zeros(MESH.K)
DRIFT[_r.choice(MESH.K, 30, replace=False)] = 1.0
DRIFT_V = np.exp(1j * _r.uniform(0, 2 * np.pi, MESH.K)) * 80.0
QUAD = (np.angle(H0) + np.pi) // (np.pi / 2)  # four quarters, for the four supports
BOUND = np.clip((np.abs(H0.real / RX + 1j * H0.imag / RY) - 0.7) / 0.2, 0, 1)
PATCH = np.argsort(np.abs(H0 - (330 + 60j)))[:16]
# imposed shape: a tight horizontal compression the world refuses
IMPOSE = H0.real * 0.78 + 1j * H0.imag * 0.5
# bridges between minds: nearest node pairs
_cor = np.arange(1, NA, 3)                    # corresponding nodes: where two minds disagree
BR = [(_cor, _cor)] * 3

# the ending: back to the opening's framing (between title band and captions)
TB = TIMING["title_band_px"]  # noqa: F821
CB = TIMING["caption_band_px"]  # noqa: F821
END_CY = 0.5 * ((TB[1] + 45) + CB[0]) - FY
END_ZOOM = ((CB[0] - (TB[1] + 45)) / 2 - 42) / (RY * SCALE)


def camera(t):
    z = kf(t, [(0, 1.0), (T_PUSH, 1.0), (T_PUSH + 4, 1.1), (T_LEARN + 6, 1.0),
               (T_OVER, 1.0), (T_OVER + 4, 1.25), (T_RECOV + 4, 1.0), (T_CONNECT, 0.92),
               (T_ALONE + 4, 0.92), (T_WISDOM, 1.0), (T_MYST - 4, 1.0), (T_MYST + 4, 0.8),
               (T_CHANGE + 16, 0.85), (T_ORDIN, 1.0), (T_IMPROB, 1.2), (T_LIVEB, END_ZOOM),
               (DUR, END_ZOOM * 0.97)])  # noqa: F821
    cy = kf(t, [(0, 0.0), (T_LIVEB - 6, 0.0), (T_LIVEB + 2, END_CY), (DUR, END_CY)])  # noqa: F821
    ov = window(t, T_OVER, T_RECOV + 4, 3.0)
    return complex(0, cy) - 0.64 * 1.25 * 330 * ov * 0.5, z


def build(t):
    cam, zoom = camera(t)
    F = Frame(cam, zoom, tv=t + T0)  # noqa: F821
    E = MESH.evidence(t)
    X = MESH.evidence(t - 1.0)
    sal = np.zeros(MESH.K)

    # the problem restated: drifting nodes, corrected wave by wave
    drift = ramp(t, -2, 4) * (1 - ramp(t, T_CONSTR, 6))
    corr = np.zeros(MESH.K)
    for tc in (T_COMPARE, T_REPEAT, T_COMMUN, T_ADJUST):
        corr = np.maximum(corr, np.exp(-((MESH.node_order - (t - tc) / 2.5) / 0.1) ** 2) * (t > tc - 1))
    resid = 1 - ramp(t, T_CONSTR - 1, 2) * 0.25 - sum(0.19 * ramp(t, tc, 3) for tc in (T_COMPARE, T_REPEAT, T_COMMUN, T_ADJUST))
    X = X + DRIFT * DRIFT_V * max(drift, 0) * max(resid, 0) * (1 if t < T_ISOL else 0) * 1.0
    sal += 0.8 * corr

    # imposed shape; the world pushes back; the mesh yields
    imp = window(t, T_ISOL, T_LEARN + 3, 3.0)
    yield_ = ramp(t, T_PUSH + 1.5, 5.0)
    X = X + (IMPOSE - X) * imp * (1 - yield_) * 0.85
    push = imp * pulse(t, T_PUSH + 1.0, 1.6)

    # intuition: running ahead of the world, mostly right
    intu = window(t, T_INTUIT - 1, T_FLEX, 3.0)
    X = X + (MESH.evidence(t + 2.5) - X) * intu
    wrong = window(t, T_INFALL, T_INFALL + 6, 1.5)
    X[PATCH[:6]] = X[PATCH[:6]] + wrong * 60j

    # an overwhelmed patch; another mind comes close; it calms
    ov = window(t, T_OVER, T_RECOV + 6, 3.0)
    calm = ramp(t, T_DIGN - 2, 6)
    X[PATCH] = X[PATCH] + ov * (1 - calm) * 30 * (np.sin(6.1 * t + 9 * MESH.nph[PATCH, 0]) + 1j * np.sin(5.3 * t + 9 * MESH.nph[PATCH, 1]))
    sal[PATCH] += 1.3 * ov * (1 - 0.7 * calm)

    P = X + (E - X) * (0.15 + 0.85 * (corr * (t < T_ISOL)) + 0.4 * push)

    # support: each quarter steadies
    steady = np.zeros(MESH.K)
    for q, ts in enumerate((T_SLEEP, T_NOUR, T_REL, T_PHYS)):
        steady += (QUAD == q) * ramp(t, ts, 1.5) * (1 - ramp(t, T_OVER, 3))
        sal += (QUAD == q) * 0.9 * pulse(t, ts + 0.6, 0.8)

    # attention returns to the world: it brightens, the mesh quiets
    ordin = ramp(t, T_ORDIN, 6)
    sig_a = 0.5 + 0.4 * ordin
    bright = SIG.draw(F, t, sig_a)
    for k, tw in enumerate((T_CONV, T_TREE, T_HAND, T_MUSIC, T_IMPROB)):
        q = np.arange(NW) % 5 == k
        bright = bright + 2.2 * q * window(t, tw, tw + 6, 1.5)
    draw_world(F, t, 1.0 + 1.3 * ordin, bright)

    # other minds: arrive with "help", linked from "connection", converge on "correct"
    om = window(t, T_OVER + 4, T_ORDIN + 8, 4.0)
    conv = ramp(t, T_CORRECT, 10)
    if om > 1e-3:
        Ps = [P]
        for k, M in enumerate(MINDS):
            Em = M.evidence(t)
            Xm = rotate(M.evidence(t - 1.2), MIND_ROT[k] * (1 - conv)) + MIND_OFF[k] * (1 - conv)
            Pm = Xm + (Em - Xm) * 0.12
            Ps.append(Pm)
            a = om * (1.0 if k == 0 else ramp(t, T_CONNECT, 4))
            draw_mesh(F, M, Pm, 0.42 * a, 1.0, node_I=0.4, edge_I=0.12)
            draw_tethers(F, Pm, Em, 0.5 * a * (1 - conv))
        br = window(t, T_CONNECT, T_ORDIN + 6, 3.0) * (1 + 1.2 * pulse(t, T_CORRECT + 1, 2))
        for (ia, ib), (ma, mb) in zip(BR, ((0, 1), (0, 2), (1, 2))):
            F.lines(Ps[ma][ia], Ps[mb][ib], 0.10 * br * om, -0.6)

    # four capacities on the living system
    for k, tc in enumerate((T_INSIGHT, T_ERRORC, T_SUFFER, T_RECOVC)):
        sal += (QUAD == k) * 0.8 * window(t, tc, tc + 2.5, 0.8)

    mesh_a = 1.0 - 0.45 * ordin * (1 - ramp(t, T_LIVEB - 4, 8))
    # supported quarters: firmer edges; later the boundary opens and the mesh rebuilds itself
    ea = 1 + 0.7 * np.maximum(steady[MESH.ei], steady[MESH.ej])
    opn = ramp(t, T_WISDOM + 4, 25.0)
    ea = ea * (1 - 0.75 * opn * np.minimum(BOUND[MESH.ei], BOUND[MESH.ej]))
    for k, tc in enumerate((T_CARE, T_CURIO, T_COMPAS)):
        sal += 0.7 * np.exp(-((MESH.node_order - (t - tc) / 2.5) / 0.1) ** 2) * (t > tc - 1)
    grow = 1 - 0.55 * smooth(window(t, T_CHANGE - 1, T_CHANGE + 16, 7.0))
    draw_mesh(F, MESH, P, mesh_a, grow, sal=sal * (1 - 0.5 * ordin), edge_alpha=ea)
    draw_tethers(F, P, E, 0.5 + 0.5 * max(drift * (t < T_CONSTR + 6), imp), k=0.55 + 0.4 * push)
    return F


GET = cached(build)


def dots(t):
    return GET(t).out_dots(), 1.0


def lines(t):
    return GET(t).out_lines()


BEATS = ([(tc, 0.45, k) for k, tc in enumerate((T_COMPARE, T_REPEAT, T_COMMUN, T_ADJUST))]
         + [(T_PUSH + 1.0, 0.8), (T_LEARN, 0.5)]
         + [(ts + 0.6, 0.4, k) for k, ts in enumerate((T_SLEEP, T_NOUR, T_REL, T_PHYS))]
         + [(T_DIGN, 0.5), (T_CONNECT, 0.5), (T_CORRECT + 1, 0.6)]
         + [(tc, 0.4, k) for k, tc in enumerate((T_INSIGHT, T_ERRORC, T_SUFFER, T_RECOVC))]
         + [(tw, 0.35, k % 4) for k, tw in enumerate((T_CONV, T_TREE, T_HAND, T_MUSIC))]
         + [(T_LIVEB + 1, 0.6)])
