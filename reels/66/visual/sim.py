"""sim.py: reel 66, Can Artificial Life Develop Its Own Beauty? See brief.md.

Vocabulary (same look everywhere):
  voice     closed wavy contour + two inner echoes on one of 10 ring slots; outline = genome
  playhead  a pulse of brightness running round the ring ("sounding")
  mark      a thin plain circle around a voice: it was chosen, only marked voices breed
  cursor    small bright ring outside the big ring: the outside chooser
  listener  one contour at the centre joined to every voice by a faint line: the system's taste

Generations are precomputed with a fixed seed as lifetimes (slot, genome, birth, parent,
death). Pure function of t.
dots(t) -> (array[N,4] x, y, intensity, radius, gain); lines(t) -> array[M,6].
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np

import motion as M

HERE = Path(__file__).resolve().parent
REEL = HERE.parent
TIMING = json.loads((REEL / "_build" / "timing.json").read_text())
WORDS = json.loads((REEL / "_build" / "words.json").read_text())["words"]

W, H = TIMING["width"], TIMING["height"]
DUR = TIMING["visual_s"]
CX, CY = 540.0, 960.0
N = 10                    # slots
R = 240.0                 # ring radius
R0 = 52.0                 # voice radius
RM = 78.0                 # mark radius
RC = 345.0                # cursor orbit radius
RLIS = 62.0               # listener radius
R_IN, R_OUT = 84.0, R - 80.0   # connection line ends
KS = np.arange(2, 9)      # harmonics 2..8
NSEG = 96
LAP = 3.0                 # playhead lap, s


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_VANISH = word_time("vanished")
T_DESC = word_time("descendants")
T_KARL = word_time("carl")
T_SELECTED = word_time("selected")
T_LIKED = word_time("liked")
T_SHAPING = word_time("shaping")
T_ABILITY = word_time("the", after=23.0)
T_LISTEN = word_time("listen")
T_CHANGE = word_time("change")
T_EMERGE = word_time("emerge")
T_WHETHER = word_time("whether")
T_BEAUTY = word_time("beauty")
T_AT = word_time("at", after=38.0)
T_RECOG = word_time("recognize")
T_END = WORDS[-1]["e"]

rng = np.random.default_rng(66)


def G(spec):
    c = np.zeros(len(KS), complex)
    for k, (a, p) in spec.items():
        c[k - 2] = a * np.exp(1j * p)
    return c


def noise(s):
    return s * (rng.normal(size=len(KS)) + 1j * rng.normal(size=len(KS))) / (1 + 0.25 * (KS - 2))


HUMAN = G({3: (0.30, 0.0)})                               # soft trefoil
ALIEN = G({7: (0.26, 0.0), 2: (0.24, 0.5), 5: (0.07, 1.0)})   # stretched 7-spike

# ---- generations -----------------------------------------------------------------
DOM = [3, 5, 2, 3, 4, 6, 3, 5, 2, 4]
lives = []
cur = {}
for i, k in enumerate(DOM):
    spec = {k: (0.30 if k == 3 else 0.26, rng.uniform(0, 6.28))}
    k2 = int(rng.choice([q for q in (2, 4, 5, 6) if q != k]))
    spec[k2] = (0.08, rng.uniform(0, 6.28))
    lives.append(dict(slot=i, c=G(spec), t0=-10.0, parent=None, t1=1e9))
    cur[i] = len(lives) - 1

marks = []     # (slot, t_on, t_off)
outp = []      # outward select pulses (slot, t_start, t_end)


def cdist(a, b):
    d = abs(a - b) % N
    return min(d, N - d)


def generation(chosen, t_cull, t_breed, child, parents=None):
    order = 0
    dead = [s for s in range(N) if s not in chosen]
    for j, s in enumerate(dead):
        lives[cur[s]]["t1"] = t_cull + 0.07 * j
    for s in dead:
        if parents:
            p = parents[s]
        else:
            p = min(chosen, key=lambda q: (cdist(q, s), q))
        lives.append(dict(slot=s, c=child(lives[cur[p]]["c"]), t0=t_breed + 0.09 * order,
                          parent=p, t1=1e9))
        cur[s] = len(lives) - 1
        order += 1


# gen 1: chance
generation([0, 2, 3, 5, 6, 8], T_VANISH, T_DESC, lambda c: c + noise(0.05),
           parents={1: 2, 4: 5, 7: 6, 9: 8})
# gen 2: the visitor's taste
HUM_PICK = [0, 3, 6, 7]
HUM_T = [T_SELECTED, T_SELECTED + 0.42, T_SELECTED + 0.84, T_LIKED + 0.1]
for s, tm in zip(HUM_PICK, HUM_T):
    marks.append((s, tm, T_SHAPING + 1.3))
generation(HUM_PICK, T_LIKED + 0.45, T_SHAPING, lambda c: 0.5 * c + 0.5 * HUMAN + noise(0.035))
# gens 3-5: the listener's own, drifting taste
SELF_T = [T_CHANGE, T_CHANGE + 1.5, T_CHANGE + 3.0]
TASTES = []
for g, tm in enumerate(SELF_T, start=1):
    Tg = HUMAN + (ALIEN - HUMAN) * g / 3
    TASTES.append(Tg)
    ranked = sorted(range(N), key=lambda s: np.abs(lives[cur[s]]["c"] - Tg).sum())
    chosen = sorted(ranked[:4])
    for s in chosen:
        outp.append((s, tm + 0.25, tm + 0.55))
        marks.append((s, tm + 0.5, tm + 1.35))
    generation(chosen, tm + 0.75, tm + 1.0, lambda c, Tg=Tg: 0.35 * c + 0.65 * Tg + noise(0.02))
MEAN_H = np.mean([lives[cur[s]]["c"] for s in range(N)], axis=0) * 0  # placeholder, set below
T_SNAP = T_EMERGE

# listener shape: circle -> what it hears (the trefoil population) -> its own drift -> alien
LIS_STEPS = [(T_LISTEN + 0.4, 1.6, HUMAN * 0.8)] + \
            [(tm, 0.45, Tg) for tm, Tg in zip(SELF_T, TASTES)]


def listener_c(t):
    c = np.zeros(len(KS), complex)
    for a, d, tgt in LIS_STEPS:
        u = M.ramp(t, a, d)
        c = c + (tgt - c) * u
    return c


# cursor: slot-index track (fractional), unwrapped
CUR = M.Track([(T_KARL, -1.6), (T_SELECTED - 0.55, -0.7), (HUM_T[0] - 0.05, 0.0), (HUM_T[0] + 0.12, 0.0),
               (HUM_T[1] - 0.05, 3.0), (HUM_T[1] + 0.12, 3.0), (HUM_T[2] - 0.05, 6.0), (HUM_T[2] + 0.12, 6.0),
               (HUM_T[3] - 0.05, 7.0), (HUM_T[3] + 0.6, 7.0), (21.0, 8.2)], mode="ease")
CUR2 = M.Track([(T_RECOG, 1.2), (DUR, 3.4)], mode="linear")


def slot_ang(idx):
    return -np.pi / 2 + 2 * np.pi * idx / N


def contour(cx, cy, rad, c, rot, I, hw, wave=1.0):
    th = np.linspace(0, 2 * np.pi, NSEG + 1)
    rr = 1 + wave * np.real(np.exp(1j * np.outer(th - rot, KS)) @ c)
    rr = np.maximum(rr, 0.2)
    x = cx + rad * rr * np.cos(th)
    y = cy + rad * rr * np.sin(th)
    n = NSEG
    out = np.empty((n, 6))
    out[:, 0], out[:, 1], out[:, 2], out[:, 3] = x[:-1], y[:-1], x[1:], y[1:]
    out[:, 4], out[:, 5] = I, -hw
    return out


def circle(cx, cy, rad, I, hw, frac=1.0, a0=-np.pi / 2, n=64):
    m = max(2, int(n * frac) + 1)
    th = a0 + np.linspace(0, 2 * np.pi * frac, m)
    x, y = cx + rad * np.cos(th), cy + rad * np.sin(th)
    out = np.empty((m - 1, 6))
    out[:, 0], out[:, 1], out[:, 2], out[:, 3] = x[:-1], y[:-1], x[1:], y[1:]
    out[:, 4], out[:, 5] = I, -hw
    return out


def playhead(t):
    return (t / LAP * N) % N


def voices(t):
    """Per-lifetime state at t: (idx position, radius from centre, scale, alpha, boost, c)."""
    snap = M.ramp(t, T_SNAP, 0.6)
    uni = M.ramp(t, T_AT, 1.2)
    ph = playhead(t)
    out = []
    for L in lives:
        if t < L["t0"] or t > L["t1"] + 0.8:
            continue
        born = M.ramp(t, L["t0"], 0.9) if L["t0"] > -1 else 1.0
        die = 1.0 - M.ramp(t, L["t1"], 0.7, M.cubic_in_out)
        idx = float(L["slot"])
        rad = R
        if L["parent"] is not None and born < 1:
            p = L["parent"]
            d = (L["slot"] - p + N / 2) % N - N / 2
            idx = p + d * born
            dip = 0.10 if abs(d) <= 1 else 0.36
            rad = R * (1 - dip * np.sin(np.pi * born))
        dd = abs(idx - ph) % N
        dd = min(dd, N - dd)
        boost = np.exp(-(dd / 0.9) ** 2)
        boost = boost + (0.5 - 0.5 * np.cos(2 * np.pi * (t - T_AT) / 1.5) - boost) * uni
        c = L["c"] + (ALIEN - L["c"]) * snap
        out.append((idx, rad, born * die, min(1.0, 2 * born) * die, boost, c, L))
    return out


def lines(t):
    segs = []
    dim = 1.0 - 0.6 * M.window(t, T_WHETHER, T_AT + 1.0, 1.0)
    rot = 0.12 * t
    flash = np.exp(-((t - T_SNAP - 0.5) / 0.35) ** 2)
    # slot ring
    segs.append(circle(CX, CY, R, 0.11 * (0.6 + 0.4 * dim), 1.0, n=160))
    vs = voices(t)
    lis_on = M.ramp(t, T_ABILITY, 1.0)
    conn = M.ramp(t, T_LISTEN, 0.7) * (1 - M.ramp(t, T_WHETHER, 1.0))
    for idx, rad, sc, al, b, c, L in vs:
        if sc <= 0.01:
            continue
        a = slot_ang(idx)
        x, y = CX + rad * np.cos(a), CY + rad * np.sin(a)
        r0 = R0 * sc * (1 + 0.08 * b)
        k = al * dim * (1 + 0.3 * flash)
        segs.append(contour(x, y, r0, c, rot, (0.78 + 0.6 * b) * k, 1.7))
        segs.append(contour(x, y, r0 * 0.62, c, rot, (0.40 + 0.35 * b) * k, 1.3))
        segs.append(contour(x, y, r0 * 0.30, c, rot, (0.22 + 0.25 * b) * k, 1.1))
        if conn > 0:
            ca, sa = np.cos(a), np.sin(a)
            ro = rad - 80.0
            ri = ro + (R_IN - ro) * conn
            segs.append(np.array([[CX + ro * ca, CY + ro * sa, CX + ri * ca, CY + ri * sa,
                                   0.17 * al * (1 - M.ramp(t, T_WHETHER, 1.0)) ** 0 * min(1, conn * 3), 0.9]]))
    # marks
    for s, ton, toff in marks:
        if ton <= t < toff + 0.5:
            a = slot_ang(s)
            fr = M.ramp(t, ton, 0.32, M.cubic_out)
            I = 0.55 * (1 - M.ramp(t, toff, 0.5))
            if fr > 0.02 and I > 0:
                segs.append(circle(CX + R * np.cos(a), CY + R * np.sin(a), RM, I, 1.1, frac=fr, a0=a + np.pi))
    # listener
    if lis_on > 0:
        c = listener_c(t)
        c = c + (ALIEN - c) * M.ramp(t, T_SNAP, 0.6)
        fl = np.exp(-((t - T_BEAUTY - 0.25) / 0.4) ** 2)
        empty = M.ramp(t, T_BEAUTY + 0.7, 1.5)
        r = RLIS * lis_on * (1 + 0.12 * fl)
        segs.append(contour(CX, CY, r, c, rot, (1.0 + 1.0 * fl + 0.25 * flash) * lis_on * (1 - 0.5 * empty), 1.9))
        segs.append(contour(CX, CY, r * 0.58, c, rot, (0.5 + 0.9 * fl) * lis_on * (1 - empty), 1.3))
    # cursor
    for a_c, idx in ((M.window(t, T_KARL, 21.0, 0.8), CUR(t)), (M.ramp(t, T_RECOG, 0.8), CUR2(t))):
        if a_c > 0.01:
            a = slot_ang(float(idx))
            segs.append(circle(CX + RC * np.cos(a), CY + RC * np.sin(a), 13.0, 1.15 * a_c, 1.8, n=28))
    return np.concatenate(segs)


def dots(t):
    rows = []
    dim = 1.0 - 0.6 * M.window(t, T_WHETHER, T_AT + 1.0, 1.0)
    ph = playhead(t)
    conn = M.ramp(t, T_LISTEN + 0.4, 0.6) * (1 - M.ramp(t, T_WHETHER - 0.3, 0.8))
    for idx, rad, sc, al, b, c, L in voices(t):
        a = slot_ang(idx)
        ca, sa = np.cos(a), np.sin(a)
        rows.append((CX + rad * ca, CY + rad * sa, (0.45 + 0.6 * b) * al * dim, 2.6))
        if conn > 0 and al > 0.9:
            tau = ((ph - idx) % N) / N * LAP          # time since this voice sounded
            if tau < 0.6:
                u = tau / 0.6
                ue = M.cubic_in_out(u)
                rr = R_OUT + (R_IN - R_OUT) * ue
                rows.append((CX + rr * ca, CY + rr * sa, 1.0 * conn * np.sin(np.pi * u) ** 0.5, 3.4))
    for s, ta, tb in outp:
        if ta <= t <= tb:
            u = (t - ta) / (tb - ta)
            a = slot_ang(s)
            rr = R_IN + (R_OUT - R_IN) * M.cubic_in_out(u)
            rows.append((CX + rr * np.cos(a), CY + rr * np.sin(a), 1.4 * np.sin(np.pi * u) ** 0.5, 3.8))
    for a_c, idx in ((M.window(t, T_KARL, 21.0, 0.8), CUR(t)), (M.ramp(t, T_RECOG, 0.8), CUR2(t))):
        if a_c > 0.01:
            a = slot_ang(float(idx))
            rows.append((CX + RC * np.cos(a), CY + RC * np.sin(a), 1.0 * a_c, 3.0))
    if not rows:
        return np.zeros((0, 4)), 1.0
    return np.array(rows, float), 1.0


CONTACT_T = [0.0, 2.5, 6.9, 9.3, 11.5, 15.0, 16.5, 17.8, 18.6, 20.5, 23.8, 25.5,
             27.1, 27.8, 29.2, 30.8, 31.9, 34.5, 36.0, 38.0, 41.5, 44.0]
BEATS = [(T_VANISH, 0.6), (T_DESC, 0.8), (T_SELECTED, 0.6), (T_SHAPING, 0.8), (T_LISTEN, 0.7),
         (T_CHANGE, 0.8), (SELF_T[2], 0.6), (T_EMERGE + 0.4, 1.0, 0), (T_BEAUTY + 0.25, 0.8),
         (T_RECOG + 0.3, 0.5)]
