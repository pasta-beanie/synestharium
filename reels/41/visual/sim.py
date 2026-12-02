"""sim.py: reel 41, run and tumble. See brief.md for scenes and the beat sheet.

Vocabulary (same look everywhere):
  agent    bright head + 2.5 s fading trail: one bacterium
  trail    solid while its concentration rose over the last MEM s, dashed while it fell
  tumble   a small ring pulse at the head + a soft kink: the random re-orientation
  field    faint dotted contour rings around a dim core: the sugar

World units = px at zoom 1 before SCALE. The rule never reads the source position, only
the concentration at the agent's own current and past positions.
dots(t) -> (array[N,4] x, y, intensity, radius in full-res px, gain). Pure function of t.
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
CX, CY = 540.0, 760.0
SCALE = 0.8


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_SUGAR = word_time("sugar")
T_TUMBLES = word_time("tumbles")
T_BETTER = word_time("better")
T_WORSE = word_time("worse")
T_MORE = word_time("more")
T_NOMAP = word_time("no", after=21.0)
T_DRIFTS = word_time("drifts")
T_TELEO = word_time("teleonomy")
T_ORG = word_time("organized")
T_PLAN = word_time("planning")
T_PURPOSE = word_time("purpose")
T_NONE = word_time("none")
T_FEELS = word_time("feels")
T_DIRECTION = word_time("direction")
T_STEER = word_time("steer")
T_WANTS = word_time("wants")
T_END = WORDS[-1]["e"]


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def ramp(t, a, d):
    return float(smooth((t - a) / d))


# ---------------------------------------------------------------- world + rule
SEED = 41
FS = 240                    # sim steps per second
T0 = -6.0                   # pre-warm so the crowd is already moving
NSTEP = int(round((DUR + 0.5 - T0) * FS)) + 1
SPEED = 110.0               # world px / s
MEM = 0.35
RATE_UP, RATE_DOWN = 0.5, 10.0
TURN_S = 0.25               # tumble duration (heading eased, speed dips)
RING_R0 = 170.0
R_SPAWN = 1600.0             # contour spacing
NRING = 10


def source_pos(t):
    """Source sits still, then drifts along an arc in scene 4, then stops."""
    s0 = np.array([900.0, -700.0])
    u = smooth((np.asarray(t) - (T_ORG + 0.2)) / (T_PLAN + 0.6 - T_ORG))
    ang = u * 1.1                        # radians along the arc
    c = s0 + np.array([-650.0, 0.0])      # arc centre
    r = 650.0
    x = c[0] + r * np.cos(ang)
    y = c[1] + r * np.sin(ang)
    return np.stack([x, y], -1)


def conc(p, src):
    d = np.linalg.norm(p - src, axis=-1)
    return np.exp(-d / 500.0)


def step_index(t):
    return int(np.clip(round((t - T0) * FS), 0, NSTEP - 1))


# Hero script: (time, heading deg). y points down, so source direction is about -38 deg.
HERO_A = [(T0, 200.0), (T_SUGAR, 120.0), (4.6, 340.0), (5.35, 70.0), (T_TUMBLES, 230.0),
          (10.15, -28.0), (15.35, 105.0), (T_MORE - 0.34, 205.0), (T_MORE + 0.25, -62.0)]
HERO_FREE = T_NOMAP                       # rule-driven from here until HERO_B
# scene 5: (time, offset deg from the direction to the source at that moment, 'rel')
HERO_B = [(T_NONE + 1.4, 150.0, 'rel'), (T_FEELS + 1.1, -20.0, 'rel'), (T_DIRECTION - 0.2, 35.0, 'rel'),
          (53.6, 140.0, 'rel'), (54.6, -30.0, 'rel'), (T_STEER, 70.0, 'rel'), (58.9, -15.0, 'rel'),
          (61.0, 110.0, 'rel'), (T_WANTS, 60.0, 'rel')]


NCROWD = 90
SPEED_CROWD = 220.0
T_SPAWN = T_NOMAP - 2.5   # crowd starts scattered here (invisible until it fades in)


def _hero_script(t):
    return t < HERO_FREE or (HERO_B and t >= HERO_B[0][0] - 1e-9)


def _simulate():
    rng = np.random.default_rng(SEED)
    n = 1 + NCROWD
    ts = T0 + np.arange(NSTEP) / FS
    pos = np.zeros((NSTEP, n, 2))
    cbuf = np.zeros((NSTEP, n))
    tumbles = [[] for _ in range(n)]
    p = np.zeros((n, 2))
    h0 = np.radians(HERO_A[0][1])
    p[0] = -SPEED * (-T0) * np.array([np.cos(h0), np.sin(h0)])
    s0 = source_pos(T0)
    r = np.sqrt(rng.uniform(0.08, 1.0, NCROWD)) * R_SPAWN
    th = rng.uniform(0, 2 * np.pi, NCROWD)
    spawn = s0 + np.stack([r * np.cos(th), r * np.sin(th)], -1)
    p[1:] = spawn
    vel = np.concatenate([[SPEED], np.full(NCROWD, SPEED_CROWD)])
    cur = np.concatenate([[h0], rng.uniform(0, 2 * np.pi, NCROWD)])
    frm, to = cur.copy(), cur.copy()
    tstart = np.full(n, -99.0)
    script = list(HERO_A[1:]) + list(HERO_B)
    lag = int(MEM * FS)
    for i, t in enumerate(ts):
        src = source_pos(t)
        c = conc(p, src)
        cbuf[i] = c
        dc = c - cbuf[i - lag] if i >= lag else np.zeros(n)
        idle = (t - tstart) >= TURN_S
        rate = np.where(dc > 0, RATE_UP, RATE_DOWN)
        fire = idle & (rng.random(n) < rate / FS)
        newh = cur + rng.choice([-1.0, 1.0], n) * np.radians(rng.normal(68.0, 30.0, n))
        if _hero_script(t):
            fire[0] = False
            if script and t >= script[0][0] - 1e-9:
                fire[0] = True
                e = script[0]
                if len(e) == 3:
                    dv = src - p[0]
                    newh[0] = np.arctan2(dv[1], dv[0]) + np.radians(e[1])
                else:
                    newh[0] = np.radians(e[1])
        while script and t >= script[0][0] - 1e-9:
            script.pop(0)
        for k in np.nonzero(fire)[0]:
            tumbles[k].append(t)
        frm = np.where(fire, cur, frm)
        to = np.where(fire, newh, to)
        tstart = np.where(fire, t, tstart)
        u = np.clip((t - tstart) / TURN_S, 0, 1)
        d = (to - frm + np.pi) % (2 * np.pi) - np.pi
        cur = frm + d * smooth(u)
        sp = 1.0 - 0.75 * np.sin(np.pi * u) * (u < 1)
        if t < T_SPAWN:
            p[1:] = spawn
        p = p + vel[:, None] * sp[:, None] / FS * np.stack([np.cos(cur), np.sin(cur)], -1)
        pos[i] = p
    dcs = np.zeros_like(cbuf)
    dcs[lag:] = cbuf[lag:] - cbuf[:-lag]
    worse = (dcs < 0).astype(float)
    a = 1.0 / (0.15 * FS)
    for i in range(1, NSTEP):
        worse[i] = worse[i - 1] + a * (worse[i] - worse[i - 1])
    return ts, pos, worse, tumbles


TS, POS, WORSE, TUMBLES = _simulate()
NAG = POS.shape[1]


# ---------------------------------------------------------------- camera
def _camera():
    hero = POS[:, 0, :]
    ema = np.zeros_like(hero)
    ema[0] = hero[0]
    a = 1.0 / (1.6 * FS)
    for i in range(1, NSTEP):
        ema[i] = ema[i - 1] + a * (hero[i] - ema[i - 1])
    return ema


CAM_EMA = _camera()


Z_NEAR, Z_FAR = 1.15, 0.36


def wide(t):
    """0 = close on the hero, 1 = pulled back on the source."""
    return ramp(t, T_NOMAP, 3.4) * (1 - ramp(t, T_NONE, 3.8))


WIDE_C = 0.5 * (source_pos(0.0) + source_pos(DUR))


def camera(t):
    i = step_index(t)
    w = wide(t)
    c = (1 - w) * CAM_EMA[i] + w * WIDE_C
    zoom = float(np.exp((1 - w) * np.log(Z_NEAR) + w * np.log(Z_FAR)))
    return c, zoom


def crowd_alpha(t):
    return ramp(t, T_NOMAP - 0.3, 2.2) * (1 - ramp(t, T_NONE + 0.6, 3.2))


# ---------------------------------------------------------------- drawing
TRAIL_S = 5.0
DASH = 22          # steps per dash half-period


def _proj(p, c, z):
    k = SCALE * z
    return np.stack([CX + k * (p[..., 0] - c[0]), CY + k * (p[..., 1] - c[1])], -1)


def _agent_dots(t, a, c, z, amp, hero=False, small=1.0):
    out = []
    i1 = step_index(t)
    i0 = max(0, i1 - int((TRAIL_S if hero else 3.0) * FS))
    stride = 2 if hero else max(2, int(round(1.6 / (SPEED / FS * SCALE * z))))
    idx = np.arange(i0 - i0 % stride + stride, i1 + 1, stride)
    if len(idx):
        age = (i1 - idx) / (i1 - i0 + 1)
        inten = 0.75 * (1 - age) ** 2.0
        dash_on = field_alpha(t) > 0
        wv = WORSE[idx, a] * field_alpha(t)
        dash = max(DASH, int(round(DASH * Z_NEAR / z)))
        mask = ((idx // dash) % 2 == 0).astype(float)
        inten = inten * (1 - wv * (1 - 0.08) * (1 - mask))
        xy = _proj(POS[idx, a], c, z)
        out.append(np.column_stack([xy, inten * amp, np.full(len(idx), 1.2)]))
    hp = _proj(POS[i1, a], c, z)
    out.append(np.array([[hp[0], hp[1], 1.0 * amp, 2.6 * small]]))
    # tumble pulses
    for tt in TUMBLES[a]:
        u = (t - tt) / 0.6
        if 0 <= u < 1:
            ip = step_index(tt)
            cp = _proj(POS[ip, a], c, z)
            r = (5 + 20 * smooth(u)) * small
            ang = np.linspace(0, 2 * np.pi, 22, endpoint=False) + tt
            ring = np.column_stack([cp[0] + r * np.cos(ang), cp[1] + r * np.sin(ang),
                                    np.full(22, 0.8 * (1 - u) ** 2 * amp), np.full(22, 1.0)])
            out.append(ring)
    return out


def field_alpha(t):
    return ramp(t, T_BETTER - 0.4, 1.8) * (1 - 0.8 * ramp(t, T_NONE + 0.5, 4.0))


RING_ANG = []
for k in range(1, NRING + 1):
    n = int(2 * np.pi * k * RING_R0 * SCALE * 1.1 / 6.0)
    RING_ANG.append(np.linspace(0, 2 * np.pi, n, endpoint=False))


def _field_dots(t, c, z):
    fa = field_alpha(t)
    if fa <= 0:
        return []
    s = source_pos(t)
    out = []
    dens = min(1.0, 1.0 * z ** 0.7)
    for k in range(1, NRING + 1):
        R = k * RING_R0
        ang = RING_ANG[k - 1]
        pts = s + R * np.stack([np.cos(ang), np.sin(ang)], -1)
        xy = _proj(pts, c, z)
        keep = (xy[:, 0] > -20) & (xy[:, 0] < W + 20) & (xy[:, 1] > -20) & (xy[:, 1] < H + 20)
        xy = xy[keep]
        inten = 0.14 * (1 - k / (NRING + 3)) * fa * dens
        out.append(np.column_stack([xy, np.full(len(xy), inten), np.full(len(xy), 0.9)]))
    sp = _proj(s, c, z)
    br = 0.22 + 0.05 * np.sin(t * 1.3)
    out.append(np.array([[sp[0], sp[1], br * fa, 7.0 * max(z, 0.5)]]))
    return out


def dots(t):
    c, z = camera(t)
    parts = _field_dots(t, c, z)
    ca = crowd_alpha(t)
    if ca > 0:
        for a in range(1, NAG):
            parts += _agent_dots(t, a, c, z, 0.85 * ca, small=0.7)
    w = wide(t)
    hero_amp = 1.0 - 0.15 * w + 0.6 * w * ramp(t, T_NONE - 1.2, 1.2)
    parts += _agent_dots(t, 0, c, z, hero_amp, hero=True, small=1.0 - 0.3 * w)
    data = np.concatenate(parts, 0)
    gain = 1.0 - 0.5 * ramp(t, T_END + 1.0, 2.0)
    return data, gain
