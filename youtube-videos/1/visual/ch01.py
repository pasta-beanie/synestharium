"""Chapter I, The Invisible Architect: signal arrives, the mesh constructs itself over the
world, wavers between readings (unconscious inference), lags and corrects (prediction), and
settles as a good map, with the first few nodes drifting off: the possibility of error.
Pre-defined: W, H, FPS, DUR, T0, CHAPTER, TIMING, VIDEO, PARAMS."""
import numpy as np

from common import (Frame, Mesh, Signals, cached, draw_mesh, draw_tethers, draw_world,
                    kf, pulse, ramp, smooth, window, word_time, phrase_time, NW, WORLD_HOME,
                    SCALE, FY, RY)

C = CHAPTER  # noqa: F821
TIT = float(TIMING.get("title_until_s", 6.0)) - T0  # noqa: F821


def wt(w, after=0.0, nth=0):
    try:
        return word_time(C, w, after, nth)
    except KeyError:
        return None


def pt(p, after=0.0):
    try:
        return phrase_time(C, p, after)
    except KeyError:
        return None


END = C["words"][-1]["e"]
T_LIGHT = pt("Light enters") or 25.0
T_NOIMG = pt("There is no image") or T_LIGHT + 20
T_HELM = wt("Helmholtz") or T_NOIMG + 30
T_SHADOW = pt("A shadow could") or T_HELM + 10
T_EXPER = pt("Experience supplies") or T_SHADOW + 12
T_PRED = pt("predictive processing") or T_EXPER + 5
T_MAP = pt("A map is not") or T_PRED + 40
T_WORKS = pt("works remarkably well") or T_MAP + 12
T_ERROR = pt("no system that makes inferences") or T_WORKS + 25
T_ARCH = pt("The architecture of madness begins") or T_ERROR + 12

MESH = Mesh(seed=1)
SIG = Signals(70, seed=5, period=(4.0, 8.0), targets=MESH.idx[np.random.default_rng(6).integers(0, 150, 70)])
# ambiguity: each node's second reading, a displaced copy
_r = np.random.default_rng(7)
ROT_B, SHIFT_B = 0.07, 46 + 30j          # the second reading: the whole map swung and shifted
# the drifters at the end: a few nodes whose expectation walks away from the world
DRIFT = np.zeros(MESH.K)
DRIFT[_r.choice(MESH.K, 9, replace=False)] = 1.0
DRIFT_V = np.exp(1j * _r.uniform(0, 2 * np.pi, MESH.K)) * 70.0

# opening: camera pushed into the band between title and captions
TB = TIMING.get("title_band_px", [250, 350])  # noqa: F821
CB = TIMING.get("caption_band_px", [890, 1010])  # noqa: F821
OPEN_CY = 0.5 * ((TB[1] + 45) + CB[0]) - FY
OPEN_ZOOM = ((CB[0] - (TB[1] + 45)) / 2 - 30) / (RY * SCALE)


def camera(t):
    cy = kf(t, [(0, OPEN_CY), (TIT, OPEN_CY), (TIT + 10, 0.0)])
    z = kf(t, [(0, OPEN_ZOOM * 1.05), (TIT, OPEN_ZOOM), (TIT + 10, 1.0),
               (T_HELM, 1.0), (T_SHADOW + 4, 1.35), (T_EXPER + 6, 1.35), (T_PRED + 8, 1.0),
               (T_ERROR, 1.0), (T_ERROR + 12, 1.15), (DUR - 2, 1.05)])  # noqa: F821
    return complex(0, cy), z


def clip_top(t):
    """Nothing above the title band + 45 px until title_until_s, then the limit lifts."""
    ta = t + T0 + 0.0  # noqa: F821
    y = (TB[1] + 45) - max(0.0, ta - (TIMING["title_until_s"] + 0.3)) * 110.0  # noqa: F821
    return y if y > -60 else None


def build(t):
    cam, zoom = camera(t)
    F = Frame(cam, zoom, ymin=clip_top(t), tv=t + T0)  # noqa: F821
    E = MESH.evidence(t)

    # signals: strong from frame one, swell on "Light enters", ease later
    sig_a = kf(t, [(0, 0.9), (T_LIGHT - 2, 0.7), (T_LIGHT + 2, 1.2), (T_NOIMG + 15, 0.6),
                   (T_PRED, 0.45), (DUR, 0.35)])  # noqa: F821
    bright = SIG.draw(F, t, sig_a)
    draw_world(F, t, ramp(t, -1, 2.5) * 1.0 + 0.3 * pulse(t, T_LIGHT + 1, 3), bright)

    # growth: half built at frame one, completes around "There is no image"
    grow = kf(t, [(0, 0.86), (T_LIGHT, 0.9), (T_NOIMG, 0.92), (T_NOIMG + 18, 1.0)])

    # expected positions
    amb = window(t, T_SHADOW - 1, T_EXPER + 2, 2.5)
    flip = smooth(0.5 + 0.7 * np.sin(2 * np.pi * (t - T_SHADOW) / 3.4))
    lag_a = window(t, T_PRED, T_MAP, 4.0)
    E_lag = MESH.evidence(t - 3.0 * lag_a)
    corr = np.clip(np.sin(2 * np.pi * (t - T_PRED) / 7.0 + MESH.nph[:, 1]), 0, 1) ** 4
    X = E_lag + amb * flip * (E_lag * (np.exp(1j * ROT_B) - 1) + SHIFT_B)
    # the map offset: pulled whole, then settling ("map is not the territory")
    off = 26 * window(t, T_MAP - 1, T_WORKS + 4, 3.0) * np.exp(1j * 0.6)
    X = X + off
    drift = ramp(t, T_ERROR, 6.0) * (1 - 0.6 * ramp(t, DUR - 6, 5))  # noqa: F821
    X = X + DRIFT * DRIFT_V * drift
    # where evidence wins: corrections snap nodes back during the prediction movement
    P = X + (E - X) * (lag_a * corr)

    sal = 0.7 * DRIFT * drift
    draw_mesh(F, MESH, P, 1.0 + 0.6 * (1 - ramp(t, TIT, 8)), grow, sal=sal)
    teth_a = 0.35 + 0.65 * max(amb, lag_a, ramp(t, T_ERROR - 1, 3))
    draw_tethers(F, P, E, teth_a * ramp(t, 1.0, 3.0))
    return F


GET = cached(build)


def dots(t):
    return GET(t).out_dots(), 1.0


def lines(t):
    return GET(t).out_lines()


BEATS = [(T_NOIMG + 18, 0.6), (T_SHADOW, 0.5), (T_PRED, 0.5), (T_MAP, 0.6), (T_ERROR, 0.7)]
