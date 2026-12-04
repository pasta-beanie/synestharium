"""sim.py: reel 43, What If Meaning Is a Feedback Loop? See brief.md for scenes and beats.

Vocabulary (same look everywhere):
  cue       small line glyph (ring / cross / triangle), fixed in place, sways like grass
  organism  bright silver dot (tick on the left, human lower right)
  aperture  dotted circle around an organism: lights the cue types it is tuned to
  track     thin line the organism leaves behind as it moves
  wall      short thick bar, fixed from frame one; stops movement

Layout coordinates are drawn at 0.8x around the focus (540, 760), times camera zoom.
Pure function of t and fixed seeds.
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
FX, FY = 540.0, 760.0
SCALE = 0.8


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_TICK1 = word_time("tick")
T_JAKOB = word_time("jakob")
T_UMWELT = word_time("umvelt")
T_CUES1 = word_time("cues")
T_EVERY = word_time("everything")
T_NOTICES = word_time("notices")
T_FUNC = word_time("functional")
T_PERC = word_time("perception")
T_CUE = word_time("cue")
T_MOVE2 = word_time("movement", after=28.0)
T_TOGETHER = word_time("together")
T_WORLD = word_time("world", after=39.0)
T_PERHAPS = word_time("perhaps")
T_NOTICE = word_time("notice", after=43.0)
T_DO = word_time("do", after=44.5)
T_RETURN = word_time("return")
T_RESIST = word_time("resist")
T_WHAT = word_time("what", after=52.0)
T_EASIER = word_time("easier")
T_HARDER = word_time("harder")
T_FADE = DUR - 2.6

# tick hops round the loop: (ray, move, arrive); vertex i -> vertex i+1
TICK_HOPS = [(T_PERC, 25.0, 26.3), (T_CUE, 27.3, T_MOVE2), (29.9, 30.4, 31.6),
             (32.4, 32.8, 34.1), (35.0, 35.4, T_TOGETHER)]


# ---------------------------------------------------------------- helpers
def sstep(a, b, x):
    u = np.clip((np.asarray(x, float) - a) / (b - a), 0.0, 1.0)
    return u * u * (3 - 2 * u)


def ease(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def pulse(t, t0, rise=0.08, decay=0.7):
    if t < t0:
        return 0.0
    d = t - t0
    return min(d / rise, 1.0) * np.exp(-max(d - rise, 0) / decay)


# ---------------------------------------------------------------- world
GLYPH_R = 18.0
TICK_C = np.array([380.0, 640.0])
LOOP_R = 150.0
LOOP = np.array([TICK_C + LOOP_R * np.array([np.cos(a), np.sin(a)])
                 for a in np.deg2rad(90 + 72 * np.arange(5))])   # start at the bottom vertex
TICK_AP = 200.0
HUMAN_AP = 300.0
H0 = np.array([700.0, 1060.0])
WALL = np.array([[690.0, 800.0], [900.0, 800.0]])
HC1 = np.array([620.0, 920.0])     # triangle
HC2 = np.array([845.0, 700.0])     # cross, behind the wall
HC3 = np.array([930.0, 905.0])     # ring
HUMAN_AP = 330.0


def _seg_dist(p, a, b):
    ab = b - a
    u = np.clip(((p - a) @ ab) / (ab @ ab), 0, 1)
    return np.linalg.norm(p - (a + u[..., None] * ab), axis=-1)


def _build_field():
    rng = np.random.default_rng(43)
    xs = np.arange(100, 981, 80.0)
    ys = np.arange(260, 1261, 80.0)
    gx, gy = np.meshgrid(xs, ys)
    pts = np.stack([gx.ravel(), gy.ravel()], 1)
    pts[:, 0] += (gy.ravel() // 80 % 2) * 40
    pts += rng.uniform(-22, 22, pts.shape)
    keep = (pts[:, 0] > 90) & (pts[:, 0] < 990)
    pts = pts[keep]
    # clear room around placed cues, the tick's start and the wall
    placed = list(LOOP) + [H0, HC1, HC2, HC3]
    d = np.min(np.linalg.norm(pts[:, None] - np.array(placed)[None], axis=2), 1)
    pts = pts[(d > 62) & (_seg_dist(pts, WALL[0], WALL[1]) > 52)]
    types = rng.integers(0, 3, len(pts))
    # no stray rings near the tick's loop: its world there is exactly the five
    near = np.linalg.norm(pts - TICK_C, axis=1) < LOOP_R + TICK_AP + 30
    types[near & (types == 0)] = rng.integers(1, 3, (near & (types == 0)).sum())
    pos = np.concatenate([pts, [HC1, HC2, HC3], LOOP])
    typ = np.concatenate([types, [2, 1, 0], np.zeros(5, int)])
    phase = rng.uniform(0, 2 * np.pi, len(pos))
    return pos, typ, phase


FIELD, FTYPE, FPHASE = _build_field()
NF = len(FIELD)
LOOP_IDX = list(range(NF - 5, NF))   # field index of each loop vertex (vertex 0 = start)
_CEN = np.array([540.0, 760.0])
# soft edge so the field reads as a patch, not a block
EDGE = sstep(1.0, 0.72, np.sqrt(((FIELD[:, 0] - _CEN[0]) / 470) ** 2 + ((FIELD[:, 1] - _CEN[1]) / 540) ** 2))
EDGE = 0.35 + 0.65 * EDGE


def field_pos(t):
    s = 0.6 * t + FPHASE + FIELD[:, 0] * 0.004
    return FIELD + np.stack([5 * np.sin(s), 2.5 * np.sin(1.3 * s + 1.0)], 1)


# ---------------------------------------------------------------- camera
ZOOM_KEYS = [(0.0, 1.25), (3.3, 1.0), (52.5, 1.0), (55.5, 0.93), (DUR - 2.6, 0.93), (DUR, 1.25)]


def zoom(t):
    for (t0, z0), (t1, z1) in zip(ZOOM_KEYS, ZOOM_KEYS[1:]):
        if t <= t1:
            u = ease((t - t0) / (t1 - t0))
            return float(np.exp(np.log(z0) + (np.log(z1) - np.log(z0)) * u))
    return ZOOM_KEYS[-1][1]


def scr(p, t):
    k = SCALE * zoom(t)
    p = np.asarray(p, float)
    return np.stack([FX + (p[..., 0] - FX) * k, FY + (p[..., 1] - FY) * k], -1)


# ---------------------------------------------------------------- organisms
def _hop_pos(t, start, hops, targets):
    p = np.array(start, float)
    for (tr, tm, ta), q in zip(hops, targets):
        if t <= tm:
            return p
        u = min(max((t - tm) / (ta - tm), 0.0), 1.0)
        u = u * u if ta == T_RESIST else ease(u)
        if t < ta:
            return p + (q - p) * u
        p = np.array(q, float)
    return p


def _hop_track(t, start, hops, targets):
    """Polyline of where the organism has been."""
    pts = [np.array(start, float)]
    for (tr, tm, ta), q in zip(hops, targets):
        if t <= tm:
            break
        if t < ta:
            u = min(max((t - tm) / (ta - tm), 0.0), 1.0)
            pts.append(pts[-1] + (q - pts[-1]) * (u * u if ta == T_RESIST else ease(u)))
            break
        pts.append(np.array(q, float))
    return pts


def _reread(t, hops):
    """Aperture reach factor: shrinks while moving, re-expands after arriving."""
    f = 1.0
    for tr, tm, ta in hops:
        if tm - 0.1 <= t < ta:
            f = min(f, 1 - 0.65 * sstep(tm - 0.1, tm + 0.3, t))
        elif ta <= t < ta + 0.8:
            f = min(f, 0.35 + 0.65 * sstep(ta, ta + 0.7, t))
    return f


TICK_TARGETS = [LOOP[(i + 1) % 5] for i in range(5)]

# human: notice -> do -> encounter; then the wall resists; then another cue answers
_ab = HC2 - HC1
_s_hit = (WALL[0, 1] + 14 - HC1[1]) / _ab[1]
HIT = HC1 + _ab * _s_hit
HUMAN_HOPS = [(T_NOTICE, T_DO, 45.9), (47.0, 47.6, T_RESIST), (50.0, 50.4, 51.7)]
HUMAN_TARGETS = [HC1, HIT, HC3]
HUMAN_RAY_CUES = [HC1, HC2, HC3]
HUMAN_CUE_IDX = [NF - 8, NF - 7, NF - 6]


def tick_pos(t):
    return _hop_pos(t, LOOP[0], TICK_HOPS, TICK_TARGETS)


def human_pos(t):
    p = _hop_pos(t, H0, HUMAN_HOPS, HUMAN_TARGETS)
    # the wall: abrupt stop, small recoil
    if t > T_RESIST:
        r = 14 * np.sin(np.pi * min((t - T_RESIST) / 0.45, 1.0)) * np.exp(-(t - T_RESIST) * 2)
        if t < HUMAN_HOPS[2][1]:
            p = p + np.array([0.0, r])
    return p


def tick_alpha(t):
    return float(sstep(T_JAKOB, T_JAKOB + 0.6, t)) * fade_out(t)


def tick_ap_draw(t):                       # fraction of the aperture drawn
    return float(sstep(T_JAKOB + 0.3, T_UMWELT, t))


def human_alpha(t):
    a = float(sstep(T_EVERY - 0.2, T_EVERY + 0.4, t)) * (1 - 0.8 * float(sstep(T_FUNC - 0.2, T_FUNC + 0.8, t)))
    a = max(a, float(sstep(T_PERHAPS - 0.3, T_PERHAPS + 0.6, t)))
    return a * fade_out(t)


def fade_out(t):
    return 1 - float(sstep(T_FADE, DUR - 0.4, t))


def human_ap_draw(t):
    return float(sstep(T_EVERY, T_NOTICES + 0.1, t))


# ---------------------------------------------------------------- cue brightness
def cue_brightness(t, fp):
    full = 0.85
    dim = 0.17
    # scene 1: whole field bright, then the tick's world (rings only), then all dim
    base_ring = full + (dim - full) * sstep(T_JAKOB - 0.2, T_JAKOB + 0.8, t)
    base_other = full + (dim - full) * sstep(T_TICK1 - 0.1, T_TICK1 + 0.5, t)
    b = np.where(FTYPE == 0, base_ring, base_other)

    # tick aperture: rings inside it
    dt = np.linalg.norm(fp - tick_pos(t), axis=1)
    reach = TICK_AP * tick_ap_draw(t) * _reread(t, TICK_HOPS)
    sel_t = (FTYPE == 0) * sstep(reach + 10, reach - 30, dt) * tick_alpha(t)
    # human aperture: everything inside it
    dh = np.linalg.norm(fp - human_pos(t), axis=1)
    reach_h = HUMAN_AP * human_ap_draw(t) * _reread(t, HUMAN_HOPS)
    sel_h = sstep(reach_h + 10, reach_h - 30, dh) * human_alpha(t)
    sel = np.maximum(sel_t, sel_h)
    b = np.maximum(b, dim + (0.95 - dim) * sel)
    b = b + 0.5 * sel_t * pulse(t, T_CUES1, 0.1, 0.6)
    # the targeted cue flares when it is perceived
    for (tr, tm, ta), i in zip(TICK_HOPS, LOOP_IDX[1:] + LOOP_IDX[:1]):
        b[i] += 0.8 * pulse(t, tr, 0.08, 0.9)
    for (tr, tm, ta), i in zip(HUMAN_HOPS, HUMAN_CUE_IDX):
        b[i] += 0.8 * pulse(t, tr, 0.08, 0.9)
    b[HUMAN_CUE_IDX[0]] += 0.9 * pulse(t, T_RETURN, 0.1, 0.8)   # the world answers
    # the world was there all along: a wave rolls across the whole field
    d = np.linalg.norm(fp - tick_pos(t), axis=1)
    if t > T_WORLD - 0.2:
        front = (t - T_WORLD + 0.2) * 650
        b = b + 0.6 * np.exp(-((d - front) / 90) ** 2) * float(sstep(T_WORLD - 0.2, T_WORLD + 0.1, t))
    # settle back to frame one
    b = b + (0.85 - b) * float(sstep(T_FADE, DUR, t))
    return b * EDGE


# ---------------------------------------------------------------- drawing
def _glyph_lines(c, typ, inten, k, hw=1.3):
    r = GLYPH_R * k
    out = []
    for (x, y), ty, it in zip(c, typ, inten):
        if it < 0.01:
            continue
        if ty == 0:
            a = np.linspace(0, 2 * np.pi, 13)
            px, py = x + r * 0.8 * np.cos(a), y + r * 0.8 * np.sin(a)
            for i in range(12):
                out.append((px[i], py[i], px[i + 1], py[i + 1], it, hw))
        elif ty == 1:
            out.append((x - r, y, x + r, y, it, hw))
            out.append((x, y - r, x, y + r, it, hw))
        else:
            a = np.deg2rad([-90, 30, 150, -90])
            px, py = x + r * np.cos(a), y + r * np.sin(a)
            for i in range(3):
                out.append((px[i], py[i], px[i + 1], py[i + 1], it, hw))
    return out


def _aperture_dots(c, r, frac, alpha, k, n=56, spin=0.0):
    if frac <= 0 or alpha <= 0:
        return []
    m = int(np.ceil(n * frac))
    a = -np.pi / 2 + spin + 2 * np.pi * np.arange(m) / n
    return [(c[0] + r * k * np.cos(q), c[1] + r * k * np.sin(q), 0.55 * alpha, 2.4) for q in a]


def lines(t):
    k = SCALE * zoom(t)
    fp = field_pos(t)
    # opening (and the matching end): bolder strokes to stop the scroll
    bold = max(1 - float(sstep(0.0, 3.3, t)), float(sstep(T_FADE, DUR, t)))
    out = _glyph_lines(scr(fp, t), FTYPE, cue_brightness(t, fp) * (1 + 0.25 * bold), k, 1.3 + 0.7 * bold)
    # tick track
    tr = scr(np.array(_hop_track(t, LOOP[0], TICK_HOPS, TICK_TARGETS)), t)
    ta_ = tick_alpha(t)
    for a, b2 in zip(tr[:-1], tr[1:]):
        out.append((a[0], a[1], b2[0], b2[1], 0.42 * ta_, 1.2))
    # perception rays: cue -> organism, grow then fade by arrival
    for (r0, tm, ta), q in zip(TICK_HOPS, TICK_TARGETS):
        if r0 <= t < ta:
            g = ease((t - r0) / 0.4)
            fade = 1 - sstep(tm + 0.2, ta, t)
            c = scr(q, t)
            o = scr(tick_pos(t), t)
            e = c + (o - c) * g
            out.append((c[0], c[1], e[0], e[1], 0.6 * fade, 0.9))
    ha_ = human_alpha(t) if t > T_PERHAPS else 0.0
    trh = scr(np.array(_hop_track(t, H0, HUMAN_HOPS, HUMAN_TARGETS)), t)
    for a, b2 in zip(trh[:-1], trh[1:]):
        out.append((a[0], a[1], b2[0], b2[1], 0.42 * ha_, 1.2))
    for (r0, tm, ta), q in zip(HUMAN_HOPS, HUMAN_RAY_CUES):
        if r0 <= t < ta:
            g = ease((t - r0) / 0.4)
            fade = 1 - sstep(tm + 0.2, ta, t)
            c = scr(q, t)
            o = scr(human_pos(t), t)
            e = c + (o - c) * g
            out.append((c[0], c[1], e[0], e[1], 0.6 * fade, 0.9))
    # the tick's track glows on "easier", the human's and the wall on "harder"
    ge = pulse(t, T_EASIER, 0.15, 0.9)
    gh = pulse(t, T_HARDER, 0.15, 0.9)
    if ge > 0.01:
        for a, b2 in zip(tr[:-1], tr[1:]):
            out.append((a[0], a[1], b2[0], b2[1], 0.5 * ge * ta_, 1.4))
    if gh > 0.01:
        for a, b2 in zip(trh[:-1], trh[1:]):
            out.append((a[0], a[1], b2[0], b2[1], 0.5 * gh * ha_, 1.4))
    w = scr(WALL, t)
    wi = 0.55 + 0.7 * pulse(t, T_RESIST, 0.03, 0.6) + 0.4 * gh
    out.append((w[0, 0], w[0, 1], w[1, 0], w[1, 1], wi, 3.2))
    return np.array(out, dtype=np.float32).reshape(-1, 6)


def dots(t):
    k = SCALE * zoom(t)
    out = []
    # tick: its starting ring is the organism's spot
    ta = tick_alpha(t)
    if ta > 0:
        p = scr(tick_pos(t), t)
        out.append((p[0], p[1], 1.4 * ta, 8.0))
        out += _aperture_dots(p, TICK_AP, tick_ap_draw(t), ta, k, spin=0.12 * t)
        for tr, tm, tarr in TICK_HOPS:          # arrival pulse: the aperture re-reads
            if tarr <= t < tarr + 1.0:
                u = (t - tarr) / 1.0
                out += _aperture_dots(p, TICK_AP * (0.3 + 0.8 * u), 1.0, ta * (1 - u) * 1.3, k)
    ha = human_alpha(t)
    if ha > 0:
        p = scr(human_pos(t), t)
        out.append((p[0], p[1], 1.4 * ha, 9.5))
        out += _aperture_dots(p, HUMAN_AP, human_ap_draw(t), ha, k, n=80, spin=-0.08 * t)
        for tr, tm, tarr in HUMAN_HOPS:
            if tarr <= t < tarr + 1.0:
                u = (t - tarr) / 1.0
                out += _aperture_dots(p, HUMAN_AP * (0.3 + 0.8 * u), 1.0, ha * (1 - u) * 1.3, k, n=80)
    if T_RETURN <= t < T_RETURN + 1.2:        # the cue answers: a ring rolls back from it
        u = (t - T_RETURN) / 1.2
        c = scr(HC1, t)
        out += _aperture_dots(c, 20 + 120 * u, 1.0, 1.1 * (1 - u), k, n=36)
    if not out:
        out.append((0, 0, 0, 1))
    return np.array(out, dtype=np.float32), 1.0


BEATS = [
    (T_TICK1, 0.6),
    (T_UMWELT, 0.8),
    (T_NOTICES, 0.7),
    (TICK_HOPS[0][2], 0.6),
    (TICK_HOPS[1][2], 0.6),
    (T_TOGETHER, 1.0),
    (T_WORLD, 0.7),
    (T_RETURN, 0.6),
    (T_RESIST, 0.9),
    (HUMAN_HOPS[2][2], 0.6),
]

CONTACT_T = [0, 2.5, 5.5, 9, 11.5, 21, 24.6, 27.6, 33.5, 37.0, 39.6, 43, 45.4, 46.6,
             48.8, 51.0, 52.5, 54.8, 56.0, 58.5, 59.88]
