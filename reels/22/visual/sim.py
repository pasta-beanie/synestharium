"""sim.py: reel 22, Imperfection Creates Structure. See brief.md.

Vocabulary (same look everywhere):
  rods    ~650 short fine lines on a hex grid in a disc: the elongated units, along the director
  defect  the comet (+1/2) / trefoil (-1/2) kink in the rods; born and cancelled in pairs;
          a fine ring marks it from "topological" on
  specks  small dim dots with short trails: the flow; it exists only around a swimming comet
  rim     one thin circle: the particular system (tightens into a lens at the turn)

Director angle: theta(x) = TH0 + sum q_k atan2(x - p_k) + sum c_k a_k g_k(x) + smooth extras.
c_k is a local rotation that steers each active +1/2: it always swims head-first along
h = 2 * theta_rest(p_k) - pi. Everything is integrated once on a fixed grid: a pure function of t.
Disc units: radius 1, y down.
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
XF = TIMING["loop_xfade_s"]
T_LOOP = DUR - XF                      # the end frame at T_LOOP + u dissolves into frame u

CX = 540.0
RPX = 340.0                            # disc radius in px (0.64 scale)


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_ALIGN = word_time("align")
T_ENERGY = word_time("energy")
T_CERTAIN = word_time("certain")
T_CANNOT = word_time("cannot")
T_TOPO = word_time("topological")
T_LUCA = word_time("luca")
T_ACTIVITY = word_time("activity")
T_PAIRS = word_time("pairs")
T_COND = word_time("conditions")
T_DEFECTS2 = word_time("defects", after=25.0)
T_FLOWS = word_time("flows")
T_DISAPP = word_time("disappearing")
T_NARROW = word_time("narrower")
T_SYSTEM = word_time("system")
T_SMOOTH = word_time("smoothing")
T_AWAY = word_time("away")
T_ROLE = word_time("role")

LOOK_PARAMS = {"trail_s": 0.0}
SHUTTER = 0.5


def ss(a, b, x):
    x = np.clip((np.asarray(x, dtype=float) - a) / (b - a), 0.0, 1.0)
    return x * x * (3 - 2 * x)


def wrap(a, period=2 * np.pi):
    return (a + period / 2) % period - period / 2


TH0 = np.pi / 2 + 0.32                 # resting alignment: near vertical, tilted
G_S2 = 0.30 ** 2                       # width^2 of the steering rotation bump
SPEED = 0.36                           # comet speed, disc radii per s

# ---------------------------------------------------------------- pair schedule
# birth: time, point, separation axis; swim: when the +1/2 starts to swim (None = passive);
# death: when partners meet (cancel); dwin: length of the pull together.
PAIRS = [
    dict(name="A", birth=-1.9, b=(0.42, 0.18), axis=2.6,
         swim=-1.6, death=3.6, dwin=1.4, ring=False, wander=0),
    dict(name="B", birth=T_CANNOT, b=(0.0, 0.02), axis=0.4, swim=None,
         death=T_LUCA + 1.45, dwin=1.45, ring=True, wander=1),
    dict(name="C", birth=T_ACTIVITY, b=(-0.12, 0.10), axis=-0.5, swim=T_PAIRS - 0.35,
         death=T_AWAY, dwin=1.2, ring=True, wander=2),
    dict(name="D", birth=T_COND, b=(0.36, -0.30), axis=1.0, swim=T_COND + 0.7,
         death=T_AWAY, dwin=1.2, ring=True, wander=3),
    dict(name="E", birth=T_DEFECTS2, b=(-0.34, -0.36), axis=2.2, swim=T_DEFECTS2 + 0.6,
         death=T_DISAPP, dwin=1.3, ring=True, wander=4),
    dict(name="F", birth=T_DISAPP + 0.1, b=(0.22, 0.44), axis=0.0, swim=T_DISAPP + 0.8,
         death=T_AWAY, dwin=1.2, ring=True, wander=5),
]
SEP = 0.13                              # half-separation reached after birth

DT = 1.0 / 240.0
T0 = -2.0
TG = np.arange(T0, DUR + 2 * DT, DT)
NT = len(TG)


def _scripted_sep(pr, t):
    """+/- positions from the scripted birth split (before swimming)."""
    b = complex(*pr["b"])
    d = SEP * ss(pr["birth"], pr["birth"] + 1.6, t) * np.exp(1j * pr["axis"])
    return b + d, b - d


def _simulate():
    """Integrate every pair once. Returns per-pair arrays on TG: pos+, pos-, c, act, alive."""
    P = len(PAIRS)
    pp = np.zeros((P, NT), complex)
    pm = np.zeros((P, NT), complex)
    cc = np.zeros((P, NT))
    hh = np.zeros((P, NT))
    act = np.zeros((P, NT))
    rng = np.random.default_rng(22)
    wphase = rng.uniform(0, 2 * np.pi, (P, 3))
    cur_p = np.zeros(P, complex)
    cur_m = np.zeros(P, complex)
    cur_c = np.zeros(P)
    for i, t in enumerate(TG):
        alive = [(pr["birth"] <= t <= pr["death"]) for pr in PAIRS]
        for k, pr in enumerate(PAIRS):
            if not alive[k]:
                cur_c[k] = 0.0
                continue
            sp, sm = _scripted_sep(pr, t)
            a = 0.0 if pr["swim"] is None else float(ss(pr["swim"], pr["swim"] + 0.8, t))
            # minus: scripted, with a slow wander
            wd = 0.04 * ss(pr["birth"] + 1.0, pr["birth"] + 3.0, t)
            cur_m[k] = sm + wd * np.exp(1j * (0.31 * t + wphase[k, 0])) * np.sin(0.23 * t + wphase[k, 1])
            if a <= 0.0:
                cur_p[k] = sp
                cur_c[k] = 0.0
                act[k, i] = 0.0
                continue
            # theta_rest at the comet (others + background)
            z = cur_p[k]
            crest = TH0
            for j, pj in enumerate(PAIRS):
                if j == k or not alive[j]:
                    continue
                crest += 0.5 * np.angle(z - cur_p[j]) - 0.5 * np.angle(z - cur_m[j])
                crest += cur_c[j] * act[j, i - 1] * np.exp(-abs(z - cur_p[j]) ** 2 / G_S2)
            crest += 0.5 * (-np.angle(z - cur_m[k]))            # own partner
            h = 2 * (crest + cur_c[k] * a) - np.pi
            # target heading: wander, away from wall, home to partner before death
            r = abs(z)
            tgt = h + 0.5 * np.sin(0.41 * t + wphase[k, 2])
            if r > 1e-6:
                inward = np.angle(-z)
                wall = float(ss(0.32, 0.58, r))
                tgt = h + wrap(tgt - h) * (1 - wall) + wrap(inward - h) * wall
            # keep clear of every other defect
            for j, pj in enumerate(PAIRS):
                if j == k or not alive[j]:
                    continue
                for zo in (cur_p[j], cur_m[j]):
                    dz = z - zo
                    dd = abs(dz)
                    if dd < 0.34:
                        wv = float(ss(0.34, 0.16, dd))
                        tgt = h + wrap(tgt - h) * (1 - wv) + wrap(np.angle(dz) - h) * wv
            # leave the partner first
            away = float(ss(pr["swim"] + 0.8, pr["swim"], t)) if t < pr["swim"] + 0.8 else 0.0
            if away > 0:
                tgt = h + wrap(tgt - h) * (1 - away) + wrap(np.angle(z - cur_m[k]) - h) * away
            home = float(ss(pr["death"] - pr["dwin"] - 1.8, pr["death"] - pr["dwin"], t))
            if home > 0:
                tgt = h + wrap(tgt - h) * (1 - home) + wrap(np.angle(cur_m[k] - z) - h) * home
            dh = wrap(tgt - h)
            rate = 2.5
            cur_c[k] = float(np.clip(cur_c[k] + np.clip(dh / 2 * 4.0, -rate, rate) * DT, -2.0, 2.0))
            h = 2 * (crest + cur_c[k] * a) - np.pi
            calm = 1 - 0.55 * float(ss(T_NARROW - 0.5, T_NARROW + 1.0, t) * (1 - ss(T_SYSTEM + 0.6, T_SMOOTH - 0.6, t)))
            v = SPEED * a * (1 - 0.6 * home) * calm
            zn = z + v * np.exp(1j * h) * DT
            if abs(zn) > 0.74:
                zn = zn * 0.74 / abs(zn)
            for j, pj in enumerate(PAIRS):
                if j == k or not alive[j]:
                    continue
                for zo in (cur_p[j], cur_m[j]):
                    dz = zn - zo
                    if abs(dz) < 0.17:
                        zn = zo + dz / max(abs(dz), 1e-6) * 0.17
            cur_p[k] = zn
            act[k, i] = a
            hh[k, i] = h
        for k in range(P):
            pp[k, i] = cur_p[k]
            pm[k, i] = cur_m[k]
            cc[k, i] = cur_c[k]
    # the pull together before death (display + field positions)
    for k, pr in enumerate(PAIRS):
        w = ss(pr["death"] - pr["dwin"], pr["death"], TG)[None][0]
        mid = 0.5 * (pp[k] + pm[k])
        pp[k] = mid + (pp[k] - mid) * (1 - w)
        pm[k] = mid + (pm[k] - mid) * (1 - w)
        cc[k] *= (1 - w)
        act[k] *= (1 - w)
    return pp, pm, cc, act, hh


PP, PM, CC, ACT, HH = _simulate()


def _smooth_heading(h, act):
    """Unwrap and low-pass (0.25 s) the heading, for the head arc and the flow."""
    hu = np.unwrap(h)
    v = np.exp(1j * hu)
    k = int(0.25 / DT)
    ker = np.hanning(2 * k + 1)
    ker /= ker.sum()
    vs = np.convolve(v, ker, mode="same")
    return np.unwrap(np.angle(vs))


HS = np.array([_smooth_heading(HH[k], ACT[k]) for k in range(len(PAIRS))])


def _at(arr, t):
    i = (t - T0) / DT
    i0 = int(np.clip(np.floor(i), 0, NT - 2))
    f = float(np.clip(i - i0, 0, 1))
    return arr[..., i0] * (1 - f) + arr[..., i0 + 1] * f


def _state(t):
    """Live defects at t: list of (q, z, c*act) plus per-pair comet info. The last stretch
    replays pair A shifted by T_LOOP so the end matches the start."""
    out = []
    comets = []
    for k, pr in enumerate(PAIRS):
        for tt in ((t, t - T_LOOP) if k == 0 else (t,)):
            if not (pr["birth"] <= tt < pr["death"]):
                continue
            zp, zm = _at(PP[k], tt), _at(PM[k], tt)
            ca = float(_at(CC[k] * ACT[k], tt))
            out.append((0.5, zp, ca))
            out.append((-0.5, zm, 0.0))
            ring = 0.0
            if pr["ring"]:
                ring = float(ss(max(T_TOPO, pr["birth"] + 0.3), max(T_TOPO, pr["birth"] + 0.3) + 0.7, tt))
            dw = float(ss(pr["death"] - 0.35, pr["death"], tt))
            comets.append(dict(zp=zp, zm=zm, act=float(_at(ACT[k], tt)), h=float(_at(HS[k], tt)),
                               ring=ring * (1 - dw), k=k, born=float(ss(pr["birth"], pr["birth"] + 0.5, tt))))
    return out, comets


# ---------------------------------------------------------------- extras on the field
_rng = np.random.default_rng(7)
_NK = _rng.normal(0, 3.2, (6, 2))
_NP = _rng.uniform(0, 2 * np.pi, 6)


def _disorder(t, x, y):
    amp = 0.55 * ss(3.4, 5.4, t) * (1 - ss(T_ALIGN - 0.05, T_ALIGN + 0.4, t))
    n = np.zeros_like(x)
    if amp > 1e-4:
        for (kx, ky), ph in zip(_NK, _NP):
            n += np.sin(kx * x + ky * y + ph + 0.9 * t)
        n *= amp / np.sqrt(len(_NP))
    # shimmer on "energy": a wave crossing the disc
    sh = 0.10 * ss(T_ENERGY - 0.2, T_ENERGY + 0.3, t) * (1 - ss(T_ENERGY + 0.6, T_ENERGY + 2.6, t))
    if sh > 1e-4:
        n += sh * np.sin(9.0 * (x * 0.4 + y * 0.9) - 7.0 * (t - T_ENERGY))
    # strain gathering before the pair is born
    bump = 1.6 * ss(T_CERTAIN, T_CANNOT + 0.15, t) * (1 - ss(T_CANNOT, T_CANNOT + 1.4, t))
    if bump > 1e-4:
        n += bump * np.exp(-((x - 0.0) ** 2 + (y - 0.02) ** 2) / 0.06)
    return n


def theta(t, x, y, defects=None):
    if defects is None:
        defects, _ = _state(t)
    z = x + 1j * y
    th = TH0 + _disorder(t, x, y)
    for q, zk, ca in defects:
        th = th + q * np.angle(z - zk)
        if ca != 0.0:
            th = th + ca * np.exp(-np.abs(z - zk) ** 2 / G_S2)
    return th


# ---------------------------------------------------------------- rods (hex grid)
_HS = 0.072
_g = []
for j in range(-16, 17):
    for i in range(-16, 17):
        gx = (i + 0.5 * (j % 2)) * _HS
        gy = j * _HS * np.sqrt(3) / 2
        if gx * gx + gy * gy < 0.955 ** 2:
            _g.append((gx, gy))
GX, GY = np.array(_g).T
ROD_L = 0.027                         # half-length in disc units


def centre_y(t):
    return 900.0 + 40.0 * (1 - ss(3.3, 4.8, t)) + 40.0 * ss(T_LOOP - 1.6, T_LOOP, t)


def to_px(z, t):
    return CX + RPX * np.real(z), centre_y(t) + RPX * np.imag(z)


def lens(t):
    """(weight, centre, radius) of the rim tightening round comet C."""
    l1 = float(ss(T_NARROW - 0.3, T_NARROW + 1.0, t))
    l2 = float(ss(T_SYSTEM - 0.7, T_SYSTEM, t))
    rel = float(ss(T_SYSTEM + 0.9, T_SMOOTH - 0.5, t))
    lw = l1 * (1 - rel)
    zc = complex(np.mean([_at(PP[2], min(max(t + dt, PAIRS[2]["birth"]), PAIRS[2]["death"] - 1.3))
                          for dt in np.linspace(-0.6, 0.6, 7)]))
    rad = 0.55 - 0.25 * l2
    return lw, zc, rad


def _lens_dim(t, z):
    lw, zc, rad = lens(t)
    if lw < 1e-4:
        return 1.0
    return 1 - 0.78 * lw * ss(rad - 0.03, rad + 0.08, np.abs(z - zc))


DEATHS = [(pr["death"], k) for k, pr in enumerate(PAIRS) if 0 <= pr["death"] < DUR]
BIRTHS = [(pr["birth"], k) for k, pr in enumerate(PAIRS) if 0 <= pr["birth"] < DUR] + [(PAIRS[0]["birth"] + T_LOOP, 0)]


def lines(t):
    defects, comets = _state(t)
    th = theta(t, GX, GY, defects)
    z = GX + 1j * GY
    near = np.zeros_like(GX)
    for q, zk, ca in defects:
        near += np.exp(-np.abs(z - zk) ** 2 / 0.014)
    inten = 0.30 + 0.50 * np.clip(near, 0, 1.2)
    # rods spinning fast (right at a moving core) fade instead of smearing
    th_prev = theta(t - 1 / 60, GX, GY)
    spin = np.abs(wrap(th - th_prev, np.pi)) * 60
    inten = inten / (1 + (spin / 2.5) ** 2)
    edge = ss(0.955, 0.90, np.abs(z))
    inten = inten * (0.35 + 0.65 * edge) * _lens_dim(t, z)
    d = ROD_L * np.exp(1j * th)
    x0, y0 = to_px(z - d, t)
    x1, y1 = to_px(z + d, t)
    segs = [np.stack([x0, y0, x1, y1, inten, np.full_like(GX, 1.35)], 1)]

    # rim
    n = 160
    a = np.linspace(0, 2 * np.pi, n + 1)
    lw, zc, rad = lens(t)
    rz = lw * zc + (1 - lw * (1 - rad)) * np.exp(1j * a)
    rx, ry = to_px(rz, t)
    segs.append(np.stack([rx[:-1], ry[:-1], rx[1:], ry[1:], np.full(n, 0.30 + 0.35 * lw), np.full(n, -1.1 - 0.4 * lw)], 1))
    if lw > 1e-3:                                # the old rim stays as a ghost
        gz = 1.0 * np.exp(1j * a)
        gx, gy = to_px(gz, t)
        segs.append(np.stack([gx[:-1], gy[:-1], gx[1:], gy[1:], np.full(n, 0.30 * (1 - 0.6 * lw)), np.full(n, -1.1)], 1))

    # a fine ring expands where a pair cancels, a small one where a pair is born
    for td, k in DEATHS + [(tb, -1 - k) for tb, k in BIRTHS]:
        p = (t - td) / 1.4
        if not (0 <= p <= 1):
            continue
        kk = k if k >= 0 else -1 - k
        if k >= 0:
            zd = _at(PP[kk], td - 1e-3)
            r0, r1, i0 = 0.03, 0.32, 0.95
        else:
            tb = td if kk != 0 or td < T_LOOP else td - T_LOOP
            zd = complex(*PAIRS[kk]["b"])
            r0, r1, i0 = 0.02, 0.16, 0.6
        rr = r0 + (r1 - r0) * (1 - (1 - p) ** 1.6)
        m = 64
        aa = np.linspace(0, 2 * np.pi, m + 1)
        cz = zd + rr * np.exp(1j * aa)
        cx_, cy_ = to_px(cz, t)
        segs.append(np.stack([cx_[:-1], cy_[:-1], cx_[1:], cy_[1:], np.full(m, i0 * (1 - p) ** 2), np.full(m, -1.2)], 1))

    # rings on defects (from "topological"); a swimming comet's ring opens into a head arc
    for cm in comets:
        rg, ac = cm["ring"], cm["act"]
        if ac > 0.01 or rg > 0.01:
            m = 40
            if rg > 0.01:
                half = np.pi * rg * (1 - 0.62 * ac) if ac > 0.01 else np.pi * rg
                ip = 0.80
            else:
                half, ip = 0.38 * np.pi, 0.85 * min(1.0, 1.5 * ac)
            centre = cm["h"] if ac > 0.01 else -np.pi / 2
            aa = centre + np.linspace(-half, half, m + 1)
            cz = cm["zp"] + 0.085 * np.exp(1j * aa)
            cx_, cy_ = to_px(cz, t)
            segs.append(np.stack([cx_[:-1], cy_[:-1], cx_[1:], cy_[1:], np.full(m, ip), np.full(m, -1.5)], 1))
        if rg > 0.01:
            m = 48
            aa = -np.pi / 2 + np.linspace(-np.pi * rg, np.pi * rg, m + 1)
            cz = cm["zm"] + 0.085 * np.exp(1j * aa)
            cx_, cy_ = to_px(cz, t)
            segs.append(np.stack([cx_[:-1], cy_[:-1], cx_[1:], cy_[1:], np.full(m, 0.80), np.full(m, -1.5)], 1))
    return np.concatenate(segs, 0)


# ---------------------------------------------------------------- flow + specks
SIG2 = 0.28 ** 2


def flow(t, z, comets=None):
    """Divergence-free jet + two side vortices around each swimming comet (along its head)."""
    if comets is None:
        _, comets = _state(t)
    u = np.zeros_like(z)
    for cm in comets:
        a = SPEED * 1.5 * cm["act"]
        if a < 1e-4:
            continue
        vh = np.exp(1j * cm["h"])
        n = 1j * vh                                   # v rotated 90 deg
        r = z - cm["zp"]
        e = np.exp(-np.abs(r) ** 2 / SIG2)
        nr = (n.real * r.real + n.imag * r.imag)
        dpx = a * e * (n.real - 2 * r.real * nr / SIG2)
        dpy = a * e * (n.imag - 2 * r.imag * nr / SIG2)
        u = u + (dpy - 1j * dpx)
    return u


N_SPECK = 260
SDT = 1.0 / 120.0
STG = np.arange(T0, DUR + 2 * SDT, SDT)


def _specks():
    rng = np.random.default_rng(5)
    r = np.sqrt(rng.uniform(0, 0.9 ** 2, N_SPECK))
    z = r * np.exp(1j * rng.uniform(0, 2 * np.pi, N_SPECK))
    out = np.zeros((len(STG), N_SPECK), complex)
    sp = np.zeros((len(STG), N_SPECK))
    for i, t in enumerate(STG):
        u1 = flow(t, z)
        zm = z + u1 * SDT / 2
        u2 = flow(t + SDT / 2, zm)
        z = z + u2 * SDT
        rr = np.abs(z)
        z = np.where(rr > 0.93, z * 0.93 / np.maximum(rr, 1e-9), z)
        out[i] = z
        sp[i] = np.abs(u2)
    return out, sp


SPK, SPK_V = _specks()


def dots(t):
    i = (t - T0) / SDT
    i0 = int(np.clip(np.floor(i), 0, len(STG) - 2))
    f = float(np.clip(i - i0, 0, 1))
    z = SPK[i0] * (1 - f) + SPK[i0 + 1] * f
    v = SPK_V[i0] * (1 - f) + SPK_V[i0 + 1] * f
    x, y = to_px(z, t)
    inten = 0.10 + 0.75 * np.clip(v / 0.30, 0, 1)
    inten = inten * ss(0.93, 0.85, np.abs(z)) * _lens_dim(t, z)
    return np.stack([x, y, inten, np.full(N_SPECK, 3.0)], 1), 1.0


BEATS = [
    (PAIRS[0]["death"], 0.6, 0),
    (T_ALIGN, 0.8, 2),
    (T_CANNOT, 0.7, 1),
    (T_TOPO, 0.6, 3),
    (PAIRS[1]["death"], 0.6, 0),
    (T_PAIRS, 1.0, 2),
    (T_COND, 0.6, 1),
    (T_DISAPP, 0.7, 0),
    (T_SYSTEM, 0.8, 3),
    (T_AWAY, 1.0, 0),
    (T_ROLE + 0.05, 0.8, 2),
]
CONTACT_T = [0, 2, 3.8, 6, 7.5, 11.2, 13, 16.8, 19.8, 21, 23.8, 27, 29.5, 31, 35, 40.5, 44.6, 47.2, 48.5, 50.8, 52.4]
