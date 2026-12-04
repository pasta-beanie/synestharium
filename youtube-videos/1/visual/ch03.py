"""Chapter III, When the World Becomes Personal: significance reshapes the mesh (love, grief);
then halos appear on ordinary nodes with no signal behind them (aberrant salience), and the
mesh builds an explanation: a web that links them, pulled away from the world (long tethers).
Outside vs within; then another mind comes close, and the web loosens.
Pre-defined: W, H, FPS, DUR, T0, CHAPTER, TIMING, VIDEO, PARAMS."""
import numpy as np

from common import (Frame, Mesh, Signals, cached, draw_mesh, draw_tethers, draw_world, kf,
                    pulse, ramp, smooth, window, phrase_time, rotate, draw_halos)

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


T_ABER = pt("aberrant salience", 0.04)
T_CONS = pt("Consider what happens", 0.07)
T_LOVE = pt("fallen in love", 0.09)
T_ORG = pt("organized differently", 0.12)
T_SONGS = pt("Certain songs", 0.13)
T_PLACES = pt("Ordinary places", 0.15)
T_DETAIL = pt("Details that", 0.17)
T_PSY = pt("In psychosis", 0.22)
T_WHY = pt("struggle to understand why", 0.26)
T_INSIGHT = pt("central insight", 0.28)
T_SENSE = pt("make sense", 0.33)
T_DISC = pt("disconnected from external evidence", 0.36)
T_NOTCOMP = pt("not a complete account", 0.38)
T_REASON = pt("Reasoning depends", 0.5)
T_MATTERS = pt("This distinction matters", 0.55)
T_OUT = pt("from outside", 0.57)
T_WITHIN = pt("from within", 0.59)
T_COMP = pt("Compassion does not require", 0.66)
T_DEFECT = pt("defect of character", 0.7)
T_BODY = pt("living body does", 0.8)
T_KIND = pt("not a fundamentally different", 0.88)
T_CLOSER = pt("closer to them", 0.95)

MESH = Mesh(seed=3)
OTHER = Mesh(seed=13)
SIG = Signals(40, seed=11, period=(5.0, 9.0), targets=MESH.idx[np.random.default_rng(12).integers(0, 150, 40)])
H0 = MESH.home
_r = np.random.default_rng(14)
LOVED = [int(np.argmin(np.abs(H0 - c))) for c in (-320 + 60j, 120 - 150j, 420 + 120j)]
ABER = _r.choice(np.setdiff1d(np.arange(MESH.K), LOVED), 14, replace=False)
ABER_T = np.sort(_r.uniform(0, 1, 14))                  # order they light up
HUB = int(np.argmin(np.abs(H0 - (60 + 10j))))
HUB2 = int(np.argmin(np.abs(H0 - (-260 - 90j))))
CHAIN = ABER[np.argsort(np.angle(H0[ABER] - H0[HUB]))]  # links between them, around the hub


def camera(t):
    z = kf(t, [(0, 1.0), (T_LOVE, 1.0), (T_ORG + 2, 1.1), (T_PSY, 1.0), (T_SENSE, 1.0),
               (T_DISC + 3, 1.15), (T_REASON, 1.1), (T_OUT, 0.88), (T_WITHIN - 0.5, 0.88),
               (T_WITHIN + 2.5, 1.9), (T_COMP - 1, 1.9), (T_COMP + 6, 1.0), (DUR, 0.95)])  # noqa: F821
    # inside: centre on the hub (layout -> screen offset)
    inside = window(t, T_WITHIN - 0.5, T_COMP + 6, 3.0)
    return -0.64 * z * H0[HUB] * inside, z


def build(t):
    cam, zoom = camera(t)
    F = Frame(cam, zoom, tv=t + T0)  # noqa: F821
    E = MESH.evidence(t)
    sig_a = 0.6 * (1 - 0.85 * window(t, T_PSY - 1, T_COMP + 4, 3.0))
    bright = SIG.draw(F, t, sig_a)

    # healthy significance: loved nodes brighten and the mesh bends gently toward them
    love = window(t, T_LOVE, T_PSY + 1, 3.0)
    sal = np.zeros(MESH.K)
    for k, tw in enumerate((T_SONGS, T_PLACES, T_DETAIL)):
        sal[LOVED[k]] += 1.0 * love * ramp(t, tw, 1.5) + 0.8 * pulse(t, tw + 0.5, 0.8)
    X = MESH.evidence(t - 1.0)
    for k in range(3):
        c = X[LOVED[k]]
        g = 0.18 * love * ramp(t, (T_SONGS, T_PLACES, T_DETAIL)[k], 3) * np.exp(-np.abs(X - c) / 220)
        X = X + g * (c - X)

    # aberrant: halos on ordinary nodes with no signal; then the web that explains them
    lit = np.clip((t - T_PSY) / max(T_INSIGHT - T_PSY, 1) - ABER_T * 0.9, 0, 1) / 0.1
    lit = smooth(lit) * (1 - ramp(t, T_CLOSER, 6.0) * 0.85)
    flick = 0.75 + 0.25 * np.sin(3.1 * t + 7 * ABER_T)
    sal[ABER] += 1.4 * lit * flick
    web = ramp(t, T_INSIGHT, 6.0) * (1 - 0.8 * ramp(t, T_COMP, 10.0)) * (1 - ramp(t, T_CLOSER, 6))
    # heterogeneous: the hub wanders between two centres
    hsw = smooth(0.5 + 0.5 * np.sin((t - T_NOTCOMP) / 7.0)) * window(t, T_NOTCOMP, T_REASON + 6, 4)
    hub = X[HUB] * (1 - hsw) + X[HUB2] * hsw
    pull = web * np.exp(-np.abs(X - hub) / 380) * 0.35
    X = X + pull * (hub - X)
    X[ABER] = X[ABER] + (0.55 * web * lit)[:, None].ravel() * (hub - X[ABER])
    P = X + (E - X) * 0.12 * (1 - web)

    # another mind comes close at the end
    oth = ramp(t, T_KIND, 4.0)
    if oth > 0:
        E2 = OTHER.evidence(t)
        P2 = rotate(OTHER.evidence(t - 1.5), 0.26 * (1 - ramp(t, T_CLOSER, 10)))
        draw_mesh(F, OTHER, P2, 0.45 * oth, 1.0, node_I=0.4, edge_I=0.12)
        draw_tethers(F, P2, E2, 0.3 * oth)

    inside = window(t, T_WITHIN, T_COMP + 4, 2.0)
    draw_world(F, t, 1.0 - 0.75 * inside, bright)
    draw_mesh(F, MESH, P, 1.0, 1.0, sal=sal)
    # the explanation web: hub spokes + a chain around the lit nodes
    if web > 1e-3:
        a = web * lit
        F.lines(np.full(len(ABER), hub), P[ABER], 0.20 * a, -0.6)
        F.lines(P[CHAIN], P[np.roll(CHAIN, -1)], 0.16 * web * np.minimum(lit[np.argsort(np.angle(H0[ABER] - H0[HUB]))], 1), -0.8)
        F.dots(hub, 0.8 * web, 2.4)
        draw_halos(F, np.array([hub]), np.array([1.6 * web]), base_r=10.0)
    draw_tethers(F, P, E, (0.4 + 0.6 * web) * (1 - 0.6 * inside), k=0.36)
    return F


GET = cached(build)


def dots(t):
    return GET(t).out_dots(), 1.0


def lines(t):
    return GET(t).out_lines()


BEATS = [(T_ORG, 0.5), (T_PSY + 1, 0.5), (T_INSIGHT + 3, 0.7), (T_DISC, 0.6),
         (T_WITHIN + 1, 0.6), (T_COMP, 0.6), (T_CLOSER, 0.7)]
