"""sim.py: reel 33, "Is Ego Dissolution Always Desirable?". See brief.md.

Vocabulary (same look everywhere):
  ring   a circle of fine dots: the edge of the self. Opens by dots drifting outward.
  swarm  dim dots with short trails orbiting the core: the self's contents.
         Released, they either stream along a coherent spiral (flow) or jitter (scatter).
  core   the one near-white point: the one acting.
  gauge  a row of 12 ticks + a bright marker under a cell: the score. Marker = ring opening.

Two cells (L, R) driven by keyframed tracks. Pure function of t and fixed seeds.
dots(t) -> (array[N,4] x, y, intensity, radius in full-res px, gain).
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
# Pipeline default: the whole composition is drawn at 0.8x around the focal point
# (positions only; dot radii keep their line weight).
SCALE, PIVOT = 0.8, (540.0, 740.0)


def _norm(w):
    return "".join(c for c in w.lower() if c.isalnum())


def word_time(word, after=0.0):
    for x in WORDS:
        if x["s"] >= after - 1e-6 and _norm(x["w"]) == word:
            return x["s"]
    raise KeyError(word)


T_LOST = word_time("lost")
T_FREE1 = word_time("freedom")
T_TERROR = word_time("terror")
T_2016 = word_time("2016")
T_EGO = word_time("ego")
T_RECALL = word_time("recall")
T_REPORT = word_time("report")
T_CANNOT = word_time("cannot")
T_GOOD = word_time("good")
T_DETACH = word_time("detached")
T_YEARS = word_time("years")
T_LOOSER = word_time("looser")
T_STEADY = word_time("steady")
T_ACTING = word_time("acting")
T_DISS = word_time("dissolving")
T_WELCOME = word_time("welcome")
T_LEAVES = word_time("leaves")
T_WHAT = word_time("what", after=61.0)
T_END = WORDS[-1]["e"]

CONTACT_T = [0.0, 1.5, 3.2, 5.5, 8.5, 11.0, 14.3, 20.0, 25.6, 29.5, 33.0, 37.5, 42.0,
             45.5, 48.5, 50.5, 53.5, 55.5, 57.5, 59.0, 61.0, 63.0, 65.5]


def smooth(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


class Track:
    """Value that eases from the previous value to v over [a, b] for each key (a, b, v)."""

    def __init__(self, base, keys=()):
        self.base = base
        self.keys = sorted(keys)

    def __call__(self, t):
        v = self.base
        for a, b, nv in self.keys:
            if t <= a:
                break
            v = v + (nv - v) * float(smooth((t - a) / max(b - a, 1e-6)))
        return v

    def integral(self):
        """Cumulative integral, sampled at 1 ms, for phase-safe speed changes."""
        ts = np.arange(-2.0, DUR + 1.0, 0.001)
        vs = np.array([self(t) for t in ts])
        cum = np.concatenate([[0.0], np.cumsum(vs[:-1]) * 0.001]) - 2.0 * vs[0]
        return lambda t: float(np.interp(t, ts, cum))


# ---------------------------------------------------------------- cell definition

N_RING, N_SWARM, N_TRAIL = 240, 380, 6


class Cell:
    def __init__(self, seed, **tracks):
        rng = np.random.default_rng(seed)
        self.r0 = np.sqrt(rng.uniform(0.04, 0.72, N_SWARM))
        self.ph = rng.uniform(0, 2 * np.pi, N_SWARM)
        self.om = 0.75 / np.sqrt(self.r0 + 0.15) * rng.uniform(0.85, 1.15, N_SWARM)
        self.k = rng.uniform(0.5, 1.6, N_SWARM)
        self.u = rng.uniform(0, 1, N_SWARM)
        self.arm = (rng.integers(0, 5, N_SWARM) * 2 * np.pi / 5
                    + rng.normal(0, 0.09, N_SWARM))
        self.fq = rng.uniform(1.2, 3.8, (N_SWARM, 3, 2))
        self.fp = rng.uniform(0, 2 * np.pi, (N_SWARM, 3, 2))
        self.ra = np.linspace(0, 2 * np.pi, N_RING, endpoint=False)
        self.q1 = rng.uniform(0, 1, N_RING)
        self.q2 = rng.uniform(-1, 1, N_RING)
        self.q3 = rng.uniform(0, 2 * np.pi, N_RING)
        d = dict(cx=540.0, cy=740.0, R=165.0, vis=1.0, open=0.0, wf=0.0, ws=0.0,
                 cdx=0.0, cdy=0.0, cI=1.0, orbit=1.0, trail=1.0, jit=1.0, porous=0.0,
                 draw=1.0, rvis=1.0, pulse=0.0, rscale=1.0, oscale=1.0, gauge=0.0, gdraw=0.0, gap=0.0)
        self.tr = {}
        for name, base in d.items():
            v = tracks.get(name, ())
            if isinstance(v, dict):
                base, v = v["base"], v.get("keys", ())
            self.tr[name] = Track(base, v)
        self.orb_int = self.tr["orbit"].integral()
        self.jit_int = self.tr["jit"].integral()
        self.flow_int = Track(1.0).integral()

    def p(self, name, t):
        return self.tr[name](t)

    # swarm positions in cell-local units (ring radius 1) at time t
    def swarm(self, t):
        g = self.p
        s = g("open", t - 0.35)
        wf, ws = g("wf", t), g("ws", t)
        cdx, cdy = g("cdx", t), g("cdy", t)
        osc = g("oscale", t)
        th = self.ph + self.om * self.orb_int(t)
        r = self.r0 * osc
        # neutral: radial spill
        rn = r * (1 + s * self.k * 0.9)
        xn, yn = rn * np.cos(th), rn * np.sin(th)
        inten = np.ones(N_SWARM)
        # flow: continuous outward stream along one shared spiral
        fr = (self.u + 0.18 * self.flow_int(t)) % 1.0
        dist = s * 1.25 * fr * (0.75 + 0.25 * self.k)
        rf = r * 0.5 + 0.12 + dist
        tf = self.arm + 0.35 * self.orb_int(t) + rf * 2.1 + 0.05 * np.sin(4.0 * rf + self.ph)
        xf, yf = rf * np.cos(tf), rf * np.sin(tf)
        fade_f = 1 - s * (1 - np.sin(np.pi * fr) ** 0.6)
        # scatter: jitter around a mild spill
        tj = self.jit_int(t)
        nx = np.sum(np.sin(self.fq[:, :, 0] * tj * 2.2 + self.fp[:, :, 0]), axis=1) / 3
        ny = np.sum(np.sin(self.fq[:, :, 1] * tj * 2.2 + self.fp[:, :, 1]), axis=1) / 3
        rs = r * (1 + s * self.k * 0.75)
        xs = rs * np.cos(th) + s * 0.42 * nx
        ys = rs * np.sin(th) + s * 0.42 * ny
        x = xn + wf * (xf - xn) + ws * (xs - xn)
        y = yn + wf * (yf - yn) + ws * (ys - yn)
        inten = inten * (1 + wf * (fade_f - 1))
        # swarm is centred on the core's home, offset a little toward the core
        return x + 0.15 * cdx, y + 0.15 * cdy, inten

    def ring(self, t):
        g = self.p
        o, por, dr, rsc, gap = g("open", t), g("porous", t), g("draw", t), g("rscale", t), g("gap", t)
        a = self.ra + 0.04 * t
        wob = 0.012 * np.sin(3 * self.ra + 0.9 * t) + 0.006 * np.sin(5 * self.ra - 1.3 * t)
        rr = rsc * (1 + wob + o * (0.15 + 0.9 * self.q1) + por * 0.05 * np.sin(7 * self.ra + 0.8 * t + self.q3 * 0.3))
        aa = a + o * 0.35 * self.q2
        inten = 0.55 * (1 - 0.72 * min(o, 1.0)) * np.ones(N_RING)
        holes = smooth((np.cos(7 * self.ra - 0.5 * t) - 0.35) / 0.5)
        inten *= 1 - por * 0.9 * holes
        sweep = smooth((dr * 2 * np.pi * 1.08 - self.ra) / 0.25)
        inten *= sweep
        gw = smooth((np.abs(((self.ra - 1.2) + np.pi) % (2 * np.pi) - np.pi) - 0.12) / 0.15)
        inten *= 1 - gap * (1 - gw)
        return rr * np.cos(aa), rr * np.sin(aa), inten

    def dots(self, t):
        g = self.p
        vis = g("vis", t)
        if vis < 1e-3:
            return np.zeros((0, 4))
        cx, cy, R = g("cx", t), g("cy", t), g("R", t)
        out = []
        # ring
        x, y, I = self.ring(t)
        out.append(np.stack([cx + R * x, cy + R * y, I * vis * g("rvis", t), np.full(N_RING, 1.3)], 1))
        # swarm with trails
        tl = 0.05 * g("trail", t)
        for k in range(N_TRAIL):
            x, y, I = self.swarm(t - k * tl)
            fall = (1 - k / N_TRAIL) ** 1.6
            out.append(np.stack([cx + R * x, cy + R * y, I * 0.34 * fall * vis,
                                 np.full(N_SWARM, 1.5 - 0.12 * k)], 1))
        # core: bright point + halo rings of dots
        ccx, ccy = cx + R * g("cdx", t), cy + R * g("cdy", t)
        cI = g("cI", t) * vis
        pt = g("pulse", t)
        if pt > 0:
            cI *= 1 + 0.9 * np.exp(-((t - pt) / 0.3) ** 2)
        out.append(np.array([[ccx, ccy, 1.6 * cI, 4.5]]))
        tk = np.arange(1, 16) * 0.07
        tx = np.array([cx + R * g("cdx", t - d) for d in tk])
        ty = np.array([cy + R * g("cdy", t - d) for d in tk])
        mv = np.hypot(tx - ccx, ty - ccy) > 0.5
        out.append(np.stack([tx, ty, 0.35 * cI * (1 - tk / tk[-1]) * mv, np.full(15, 2.2)], 1))
        ang = np.linspace(0, 2 * np.pi, 24, endpoint=False)
        out.append(np.stack([ccx + 9 * np.cos(ang), ccy + 9 * np.sin(ang),
                             np.full(24, 0.10 * cI), np.full(24, 3.0)], 1))
        # gauge
        gv = g("gauge", t) * vis
        if gv > 1e-3:
            gd = g("gdraw", t)
            gy = cy + R + 80
            xs = np.linspace(-110, 110, 12)
            for i, xx in enumerate(xs):
                a = float(smooth(gd * 13 - i)) * gv
                if a <= 0:
                    continue
                hh = 16 if i in (0, 11) else 10
                yy = np.linspace(-hh / 2, hh / 2, 6)
                out.append(np.stack([np.full(6, cx + xx), gy + yy, np.full(6, 0.30 * a),
                                     np.full(6, 1.1)], 1))
            m = min(g("open", t) / 0.9, 1.0)
            mx = cx - 110 + 220 * m
            flash = 1 + 1.2 * np.exp(-((t - T_REPORT) / 0.25) ** 2)
            yy = np.linspace(-14, 14, 12)
            ma = float(smooth(gd * 1.3 - 0.3)) * gv
            out.append(np.stack([np.full(12, mx), gy + yy, np.full(12, 0.85 * ma * flash),
                                 np.full(12, 1.5)], 1))
            out.append(np.array([[mx, gy - 24, 0.9 * ma * flash, 2.8]]))
        return np.concatenate(out, 0)


# ---------------------------------------------------------------- scene tracks

Lc, Rc = (285.0, 760.0), (795.0, 760.0)

# scene 1: same words (both open at "lost"), two outcomes (flow at "freedom", scatter at "terror")
S1_OPEN = [(T_LOST - 0.1, T_LOST + 1.6, 1.0), (T_2016 - 0.4, T_2016 + 1.4, 0.0)]

L = Cell(11, cx=dict(base=Lc[0]), cy=dict(base=Lc[1]),
         open=S1_OPEN,
         wf=[(T_FREE1 - 0.3, T_FREE1 + 1.2, 1.0), (T_2016 - 0.4, T_2016 + 1.4, 0.0)])
R = Cell(23, cx=dict(base=Rc[0]), cy=dict(base=Rc[1]), open=S1_OPEN,
         ws=[(T_TERROR - 0.3, T_TERROR + 0.9, 1.0), (T_2016 - 0.4, T_2016 + 1.4, 0.0)],
         cI=[(T_TERROR, T_TERROR + 0.6, 0.55), (T_2016, T_2016 + 1.4, 1.0)])


def add(cell, name, keys):
    tr = cell.tr[name]
    tr.keys = sorted(tr.keys + list(keys))
    if name == "orbit":
        cell.orb_int = tr.integral()
    if name == "jit":
        cell.jit_int = tr.integral()


# scene 2: the gauge reads only how far the ring opened; both land on the same tick
for c in (L, R):
    add(c, "gauge", [(T_EGO - 0.4, T_EGO + 0.6, 1.0), (T_GOOD + 0.8, T_GOOD + 2.0, 0.0)])
    add(c, "gdraw", [(T_EGO - 0.2, T_EGO + 1.8, 1.0)])
    add(c, "open", [(T_RECALL, T_REPORT, 0.62)])
add(L, "wf", [(T_CANNOT - 0.2, T_CANNOT + 1.4, 1.0)])
add(R, "ws", [(T_CANNOT - 0.2, T_CANNOT + 1.0, 1.0)])
add(R, "cI", [(T_CANNOT, T_CANNOT + 1.0, 0.6)])

# scene 3: depersonalisation. R comes to centre; its core slides out; the swarm loses its orbit
add(L, "vis", [(T_GOOD + 0.4, T_GOOD + 2.2, 0.0)])
add(R, "cx", [(T_GOOD + 0.6, T_GOOD + 3.4, 540.0)])
add(R, "cy", [(T_GOOD + 0.6, T_GOOD + 3.4, 720.0)])
add(R, "R", [(T_GOOD + 0.6, T_GOOD + 3.4, 215.0)])
add(R, "cI", [(T_DETACH - 0.5, T_DETACH + 0.5, 0.95)])
add(R, "cdx", [(T_DETACH, T_DETACH + 3.2, 0.35)])
add(R, "cdy", [(T_DETACH, T_DETACH + 3.2, -1.75)])
add(R, "open", [(T_DETACH - 1.5, T_DETACH + 0.5, 0.38)])
add(R, "orbit", [(T_DETACH + 0.6, T_DETACH + 3.6, 0.12)])
add(R, "jit", [(T_DETACH + 0.6, T_YEARS, 0.35)])
add(R, "trail", [(T_YEARS - 0.3, T_YEARS + 1.4, 3.5)])

# scene 4: a looser edge with a steady centre. Reset, then the ring turns porous
T4 = T_YEARS + 0.9
for name, v in (("ws", 0.0), ("cdx", 0.0), ("cdy", 0.0), ("orbit", 1.0), ("trail", 1.0),
                ("jit", 1.0), ("open", 0.0), ("cI", 1.0)):
    add(R, name, [(T4, T4 + 2.2, v)])
add(R, "porous", [(T_LOOSER, T_LOOSER + 1.8, 1.0)])
add(R, "rscale", [(T_LOOSER, T_LOOSER + 1.8, 1.15)])
add(R, "open", [(T_LOOSER + 0.4, T_LOOSER + 2.2, 0.24)])
add(R, "wf", [(T_LOOSER + 0.4, T_LOOSER + 2.0, 0.55)])
add(R, "cI", [(T_STEADY - 0.2, T_STEADY + 1.0, 1.25)])
add(R, "pulse", [(T_ACTING - 0.01, T_ACTING, T_ACTING + 0.2)])
add(R, "open", [(T_ACTING, T_ACTING + 1.6, 0.0)])
add(R, "wf", [(T_ACTING, T_ACTING + 1.6, 0.0)])
add(R, "oscale", [(T_ACTING, T_ACTING + 1.6, 0.85)])

# scene 5: full dissolve into one wide flow, the flow turns back, a new larger ring draws itself
add(R, "open", [(T_DISS - 0.9, T_DISS + 1.5, 1.1)])
add(R, "wf", [(T_DISS - 0.9, T_DISS + 0.6, 1.0)])
add(R, "oscale", [(T_DISS - 0.9, T_DISS + 0.6, 1.0), (T_WELCOME, T_WELCOME + 3.0, 1.2)])
add(R, "rvis", [(T_DISS, T_WELCOME, 0.0), (T_LEAVES - 0.05, T_LEAVES, 1.0)])
add(R, "open", [(T_WELCOME, T_WELCOME + 2.6, 0.0)])
add(R, "porous", [(T_LEAVES - 0.2, T_LEAVES - 0.1, 0.0)])
add(R, "rscale", [(T_LEAVES - 0.2, T_LEAVES - 0.1, 1.32)])
add(R, "draw", [(T_LEAVES - 0.2, T_LEAVES - 0.1, 0.0), (T_LEAVES, T_LEAVES + 2.2, 1.0)])
add(R, "wf", [(T_LEAVES, T_LEAVES + 2.5, 0.0)])
add(R, "gap", [(T_WHAT - 0.4, T_WHAT + 1.6, 1.0)])

CELLS = [L, R]


def dots(t):
    parts = [c.dots(t) for c in CELLS]
    d = np.concatenate(parts, 0)
    d[:, 0] = PIVOT[0] + SCALE * (d[:, 0] - PIVOT[0])
    d[:, 1] = PIVOT[1] + SCALE * (d[:, 1] - PIVOT[1])
    parts = [d]
    gain = 1.0 - 0.18 * float(smooth((t - T_END - 0.8) / 2.0))
    return np.concatenate(parts, 0), gain
