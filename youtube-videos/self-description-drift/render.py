"""Self-Description Drift: the picture.

Every frame is a pure function of time and the event table (drift.py):
the figure's shape, its gaps, its grooves, the motifs and the text. Nothing
is keyframed by hand and nothing is random, so a repeated phrase replays
frame for frame.

    python render.py still <seconds> <out.png>
    python render.py scenes [first last]      # one mp4 per scene into scenes/
"""
import math
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
import skia

import drift
from drift import FPS, round_start, ROUND_LEN, TITLE_LEN, DISSOLVE

HERE = Path(__file__).parent
W, H = 1920, 1080
CX, CY, R = 1430.0, 520.0, 260.0
N = 720
PHI = np.linspace(0, 2 * np.pi, N, endpoint=False)
TEXT_X, TEXT_W = 140.0, 940.0
LOSS_OPEN = 0.3          # seconds a gap takes to tear open
DEBRIS_LIFE = 2.6        # fragments of a lost part fall for this long
WALL = 1160.0            # the figure presses flat against the text column here
LOST_PLAY = 0.45         # reverse playback length of a lost gesture

FM = skia.FontMgr()
SANS = FM.matchFamilyStyle("Helvetica Neue", skia.FontStyle(300, 5, skia.FontStyle.kUpright_Slant))
MONO = FM.matchFamilyStyle("Menlo", skia.FontStyle.Normal())


def ease(x):
    x = np.clip(x, 0.0, 1.0)
    return x * x * (3 - 2 * x)


def spring(x):
    """Settles with a small overshoot: a word lands like a struck string."""
    x = min(max(x, 0.0), 1.0)
    return 1.0 if x >= 1 else 1 - math.exp(-5 * x) * math.cos(9 * x)


def wall(x):
    """Soft wall: the figure flattens against the text column instead of crossing it."""
    return np.where(x < WALL, WALL - 40 * np.tanh((WALL - x) / 40), x)


def doomed(e, t):
    """A word the next instance will drop weakens once it has been read."""
    if e["survives"] or "t_read" not in e:
        return 1.0
    return 1 - 0.45 * float(ease((t - e["t_read"]) / 0.3))


def wrap(a):
    return (a + np.pi) % (2 * np.pi) - np.pi


def gauss(center, width):
    return np.exp(-0.5 * (wrap(PHI - center) / width) ** 2)


def grey(v, a=1.0):
    c = int(np.clip(v, 0, 1) * 255)
    return skia.Color(c, c, c, int(np.clip(a, 0, 1) * 255))


def paint(v=1.0, a=1.0, width=1.0, stroke=True, blur=0.0):
    p = skia.Paint(AntiAlias=True, Color=grey(v, a))
    if stroke:
        p.setStyle(skia.Paint.kStroke_Style)
        p.setStrokeWidth(width)
        p.setStrokeCap(skia.Paint.kRound_Cap)
        p.setStrokeJoin(skia.Paint.kRound_Join)
    if blur:
        p.setMaskFilter(skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, blur))
    return p


# ======================================================================= world

class World:
    """Everything precomputed from the event table."""

    def __init__(self):
        d = drift.build()
        self.d = d
        self.ev = d["by_round"]
        self.losses = d["losses"]
        self.motifs = d["motifs"]
        for r, evs in self.ev.items():
            for e in evs:
                theta_end = e["theta0"] + e["travel"]
                e["prof"] = e["res"] * gauss(theta_end, e["width"] * 0.9)
                e["wear"] = math.log2(e["times_seen"]) * gauss(theta_end, e["width"] * 1.3)
        self.trip = next(e["t_land"] for e in self.ev[17] if e["norm"] == "trip")
        self.shadow_lost = next(a["t"] for a in self.motifs if a["motif"] == "shadow")
        self.share = {r: drift.new_share(d, r) for r in range(1, 21)}
        self.acts = {}
        for a in self.motifs:
            self.acts.setdefault(a["motif"], []).append(a)
        self.rounds_with = {m: {a["round"] for a in v} for m, v in self.acts.items()}
        self.layouts = {}
        self.outlines = {}

    # ------------------------------------------------------------- timing

    @staticmethod
    def segment(t):
        if t < TITLE_LEN:
            return 0
        return min(21, int((t - TITLE_LEN) // ROUND_LEN) + 1)

    # ------------------------------------------------------------- shape

    def deform(self, t):
        """Resting part of the deformation (residual grooves) and the wear field."""
        r = self.segment(t)
        d = np.zeros(N)
        wear = np.zeros(N)
        if r == 0:
            return d, wear
        new_by_seed = {}
        for e in self.ev[r]:
            w = spring((t - e["t_land"]) / e["dur"]) * doomed(e, t)
            d += w * e["prof"]
            wear += w * e["wear"]
        if r > 1:
            nxt = self.ev[r]
            for e in self.ev[r - 1]:
                if e["survives"]:
                    # held until the word it became replays over it
                    m = next(x for x in nxt if x.get("from_seed") == e["seed"] and x.get("from_res", (None,))[0] == e["theta0"] + e["travel"])
                    w = 1 - spring((t - m["t_land"]) / m["dur"])
                else:
                    w = (1 - ease((t - e["lost_at"]) / LOST_PLAY)) * doomed(e, t)
                d += w * e["prof"]
                wear += w * e["wear"]
        return d, wear

    def gaps(self, t):
        """Current gaps as (centre, width), widened by repeated losses."""
        g = {}
        for tl, r, noun, c, w in self.losses:
            if t > tl:
                prev = g.get(noun, (c, 0.0))[1]
                g[noun] = (c, prev + (w - prev) * float(ease((t - tl) / LOSS_OPEN)))
        return list(g.values())

    def gap_mask(self, t):
        m = np.ones(N, bool)
        for c, w in self.gaps(t):
            m &= np.abs(wrap(PHI - c)) >= w / 2
        return m

    def active(self, t):
        """Gestures playing now: (event, progress 0..1 already reversed if needed, style)."""
        r = self.segment(t)
        out = []
        if r == 0:
            return out
        for e in self.ev[r]:
            u = (t - e["t_land"]) / e["dur"]
            if 0 <= u < 1:
                out.append((e, 1 - u if e["reversed"] else u, "new" if e["new"] else "worn"))
        if r > 1:
            for e in self.ev[r - 1]:
                if not e["survives"]:
                    u = (t - e["lost_at"]) / LOST_PLAY
                    if 0 <= u < 1:
                        out.append((e, 1 - u, "lost"))
        return out

    def gesture_field(self, t, mask):
        """Transient radial and angular displacement, plus highlight fields."""
        rad = np.zeros(N)
        ang = np.zeros(N)
        hi_new = np.zeros(N)
        hi_worn = np.zeros(N)
        snag = t >= self.trip
        self.heads = []
        for e, u, style in self.active(t):
            env = attack_env(u)
            th = gesture_angle(e, u)
            amp = e["amp"]
            if style == "lost":
                amp *= 0.6
            if snag:
                k = int((th % (2 * np.pi)) / (2 * np.pi) * N) % N
                if not mask[k]:
                    # it trips on the gap: holds, shudders, then lurches on
                    th -= e["travel"] * 0.05 * (1 + math.sin(2 * math.pi * 7 * u))
                    env *= 0.6 + 0.8 * abs(math.sin(2 * math.pi * 9 * u))
                    ang += 0.012 * math.sin(2 * math.pi * 11 * u) * gauss(th, e["width"] * 2)
            g = gauss(th, e["width"])
            kind = e["kind"]
            if kind == "bulge":
                rad += amp * env * g
            elif kind == "ripple":
                rad += amp * env * g * np.cos(wrap(PHI - th) / e["width"] * 5.0 - u * 6 * math.pi)
            elif kind == "twist":
                ang += 2.2 * amp * env * g * math.copysign(1, e["travel"])
                rad += 0.3 * amp * env * g
            else:  # pulse
                rad += amp * env * gauss(th, e["width"] * 1.8) * math.sin(u * 3 * math.pi)
            self.heads.append((e, u, style, th, env))
            h = env * gauss(th, e["width"] * 1.2)
            if style == "new":
                hi_new = np.maximum(hi_new, h)
            else:
                hi_worn = np.maximum(hi_worn, h * (0.6 if style == "lost" else 1.0) * (1 + 0.25 * math.log2(e["times_seen"])))
        return rad, ang, hi_new, hi_worn

    def drift_y(self, t):
        y = 0.0
        for a in self.acts.get("drift", []):
            if t > a["t"]:
                step = 8.0 if a["action"] == "down" else -14.0
                y = float(np.clip(y + step * ease((t - a["t"]) / 3.0), -30, 30))
        return y

    def csharp_phase(self, t):
        """Amplitude and phase of the C sharp vibration (frozen while frozen)."""
        acts = self.acts.get("csharp", [])
        if not acts or t < acts[0]["t"]:
            return 0.0, 0.0
        amp = float(ease((t - acts[0]["t"]) / 1.5))
        phase, last, running = 0.0, acts[0]["t"], True
        for a in acts[1:]:
            if a["t"] > t:
                break
            if running:
                phase += a["t"] - last
            last = a["t"]
            if a["action"] == "freeze":
                running = False
            elif a["action"] == "thaw":
                running = True
        if running:
            phase += t - last
        if t > drift.TOTAL - 6:
            amp *= max(0.0, 1 - (t - (drift.TOTAL - 6)) / 6)
        return amp, phase

    def shape(self, t, with_gestures=True):
        """Points of the figure at time t (radius, angle), mask, wear and highlights."""
        d, wear = self.deform(t)
        mask = self.gap_mask(t)
        if with_gestures:
            rad, ang, hn, hw = self.gesture_field(t, mask)
        else:
            rad = ang = hn = hw = np.zeros(N)
        total = d + rad
        r = R * (1 + 0.30 * np.tanh(total / 0.30))
        amp, phase = self.csharp_phase(t)
        if amp:
            r = r + amp * 1.6 * np.sin(53 * PHI - phase * 2 * math.pi * 2.3)
        return r, PHI + ang, mask, wear, hn, hw

    def outline(self, k):
        """Resting shape of round k, gaps included, as a skia path (cached)."""
        if k not in self.outlines:
            t = round_start(k + 1) - 1e-3
            r, a, mask, *_ = self.shape(t, with_gestures=False)
            dy = self.drift_y(t)
            self.outlines[k] = polyline_path(wall(CX + r * np.cos(a)), CY + dy + r * np.sin(a), mask)
        return self.outlines[k]

    # ------------------------------------------------------------- presence

    def impact(self, t):
        """Shake offset and flash from body losses happening now."""
        sx = sy = flash = 0.0
        for tl, r, noun, c, w in self.losses:
            k = t - tl
            if 0 <= k < 0.7:
                a = math.exp(-k / 0.13)
                sx += 9 * a * math.sin(2 * math.pi * 23 * k)
                sy += 7 * a * math.cos(2 * math.pi * 17 * k)
                flash = max(flash, math.exp(-k / 0.18))
        return sx, sy, flash

    def visibility(self, motif, t, fade_in=0.8):
        """1 while a motif's word is in the text; fades over a round once it stops."""
        r = self.segment(t)
        rounds = self.rounds_with.get(motif, set())
        if r in rounds:
            if r - 1 in rounds:
                return 1.0
            first = min(a["t"] for a in self.acts[motif] if a["round"] == r)
            return float(ease((t - first) / fade_in))
        if r - 1 in rounds:
            return float(1 - ease((t - round_start(r)) / ROUND_LEN)) if r <= 21 else 0.0
        return 0.0

    def flash(self, motif, t, action=None, dur=1.0):
        """Brief brightening each time a motif word lands; identical every time."""
        v = 0.0
        for a in self.acts.get(motif, []):
            if action and a["action"] != action:
                continue
            u = (t - a["t"]) / dur
            if 0 <= u < 1:
                v = max(v, (1 - u) ** 2)
        return v


def attack_env(u):
    return (1 - math.exp(-14 * u)) * (1 - u) ** 1.5 / 0.75


def gesture_angle(e, u):
    return e["theta0"] + e["travel"] * (1 - (1 - u) ** 3)


def polyline_path(x, y, mask):
    path = skia.Path()
    n = len(x)
    if mask.all():
        path.moveTo(x[0], y[0])
        for i in range(1, n):
            path.lineTo(x[i], y[i])
        path.close()
        return path
    start = int(np.argmin(mask))  # begin at a gap so runs don't wrap
    pen = False
    for j in range(n + 1):
        i = (start + j) % n
        if mask[i]:
            if pen:
                path.lineTo(x[i], y[i])
            else:
                path.moveTo(x[i], y[i])
                pen = True
        else:
            pen = False
    return path


# ======================================================================= text

class Layout:
    def __init__(self, words, size, paras=None, width=TEXT_W):
        self.size = size
        self.font = skia.Font(SANS, size)
        self.font.setSubpixel(True)
        lh = size * 1.45
        space = self.font.measureText(" ")
        x, line = 0.0, 0
        pos = []
        for i, w in enumerate(words):
            ww = self.font.measureText(w)
            if paras is not None and i and paras[i] != paras[i - 1]:
                x, line = 0.0, line + 2
            elif x and x + ww > width:
                x, line = 0.0, line + 1
            pos.append((x, line, ww))
            x += ww + space
        nlines = line + 1
        top = max(175.0, 540 - nlines * lh / 2)
        self.block_bottom = top + nlines * lh
        self.items = [(TEXT_X + x, top + ln * lh + size * 0.95, ww) for x, ln, ww in pos]
        self.lh = lh


def layout_for(world, r):
    if r not in world.layouts:
        evs = world.ev[r]
        words = [e["word"] for e in evs]
        paras = [e["para"] for e in evs] if r == 21 else None
        lay = Layout(words, 42, paras)
        if lay.block_bottom > 945:
            lay = Layout(words, 38, paras)
        world.layouts[r] = lay
    return world.layouts[r]


def draw_text(c, world, t, fade):
    r = world.segment(t)
    if r == 0:
        return
    t0 = round_start(r)
    # the previous round dissolving
    if r > 1 and t - t0 < DISSOLVE:
        lay = layout_for(world, r - 1)
        new_lay = layout_for(world, r)
        for e, (x, y, _) in zip(world.ev[r - 1], lay.items):
            fall = 0.0
            if e["survives"]:
                # handed on: the fragment flies to where the next instance will need it
                k = float(ease((t - t0) / DISSOLVE))
                nx, ny, _ = new_lay.items[e["to_idx"]]
                font = lay.font if k < 0.5 else new_lay.font
                xx = x + (nx - x) * k
                yy = y + (ny - y) * k - 34 * math.sin(math.pi * k)
                c.drawString(e["word"], xx, yy, font,
                             skia.Paint(AntiAlias=True, Color=grey(1.0 - 0.45 * k, (1.0 - 0.62 * k) * fade)))
                continue
            else:
                k = float(ease((t - e["lost_at"]) / LOST_PLAY))
                a = 1 - k
                fall = 46 * k * k
                v = 0.24
            if a > 0.003:
                c.drawString(e["word"], x, y + fall, lay.font, skia.Paint(AntiAlias=True, Color=grey(v, a * fade)))
    lay = layout_for(world, r)
    last = None
    reading = None
    if r > 1 and t - t0 >= DISSOLVE:
        # the fragments it was handed wait in place until it writes up to them
        for e, (x, y, ww) in zip(world.ev[r], lay.items):
            if e["carried"] and t < e["t_land"]:
                c.drawString(e["word"], x, y, lay.font, skia.Paint(AntiAlias=True, Color=grey(0.55, 0.38 * fade)))
    for i, (e, (x, y, ww)) in enumerate(zip(world.ev[r], lay.items)):
        if t < e["t_land"]:
            break
        k = t - e["t_land"]
        a = float(ease(k / 0.08))
        drop = -12 * (1 - float(ease(k / 0.16)))
        base = 0.55 if e["carried"] else 0.92
        hit = math.exp(-k / 0.25) if not e["carried"] else 0.0
        v = base + (1 - base) * hit
        if e["carried"]:
            a, drop = 1.0, 0.0                      # already there: it snaps in
            v = base + 0.4 * math.exp(-k / 0.2)
        if "t_read" in e and t >= e["t_read"] - 0.12:
            kr = t - e["t_read"]
            target = 0.97 if e["survives"] else 0.22
            v = v + (target - v) * float(ease((kr + 0.12) / 0.3))
            if -0.12 <= kr < (world.ev[r][min(i + 1, len(world.ev[r]) - 1)]["t_read"] - e["t_read"]):
                reading = (x, y, ww, e["survives"])
        if hit > 0.05:
            c.drawString(e["word"], x, y + drop, lay.font,
                         skia.Paint(AntiAlias=True, Color=grey(1.0, 0.5 * hit * a * fade),
                                    MaskFilter=skia.MaskFilter.MakeBlur(skia.kNormal_BlurStyle, 6)))
        c.drawString(e["word"], x, y + drop, lay.font, skia.Paint(AntiAlias=True, Color=grey(v, a * fade)))
        last = (x + ww, y)
    if reading:
        x, y, ww, keep = reading
        c.drawRect(skia.Rect.MakeXYWH(x, y + lay.size * 0.22, ww, 2.5),
                   skia.Paint(AntiAlias=True, Color=grey(0.95 if keep else 0.4, fade)))
    if t - t0 < DISSOLVE:
        return
    if last is None:
        x0, y0 = lay.items[0][0], lay.items[0][1]
        last = (x0 - lay.size * 0.25, y0)
    typing_end = world.ev[r][-1]["t_land"]
    read_a = world.ev[r][0].get("t_read", 1e9) - 0.3
    read_b = world.ev[r][-1].get("t_read", 1e9) + 0.3
    if t < typing_end + 0.3:
        a = 0.8
    elif read_a <= t < read_b:
        a = 0.0
    else:
        a = 0.45 + 0.4 * math.cos(2 * math.pi * (t - typing_end - 0.3) / 0.9)
    cw, ch = lay.size * 0.5, lay.size * 0.78
    c.drawRect(skia.Rect.MakeXYWH(last[0] + lay.size * 0.22, last[1] - ch * 0.92, cw, ch),
               skia.Paint(AntiAlias=True, Color=grey(0.85, a * fade)))


def draw_labels(c, world, t):
    r = world.segment(t)
    if not 1 <= r <= 20:
        return
    f = skia.Font(MONO, 18)
    lab = skia.Paint(AntiAlias=True, Color=grey(0.5))
    c.drawString(f"ROUND {r:02d} / 20", TEXT_X, 78, f, lab)
    c.drawString(drift.section(r), TEXT_X, 106, f, skia.Paint(AntiAlias=True, Color=grey(0.38)))
    s = "fresh instance · sees only the previous text"
    c.drawString(s, 1780 - f.measureText(s), 78, f, skia.Paint(AntiAlias=True, Color=grey(0.38)))
    instr = {1: "instruction: describe yourself",
             2: "instruction: mutate. keep only fragments. let something fall away."}
    if r in instr:
        u = t - round_start(r)
        a = float(ease(u / 0.6) * (1 - ease((u - 4.2) / 0.8)))
        if a > 0:
            c.drawString(instr[r], TEXT_X, 134, f, skia.Paint(AntiAlias=True, Color=grey(0.6, a)))


DIAL = (TEXT_X + 84, 958)
HANDOFFS = [TITLE_LEN] + [round_start(r) for r in range(2, 22)]
LAP = 0.7


def draw_loop_dial(c, world, t, fade):
    """The chain as a loop: twenty ticks (height = share of new word pairs)
    and a hand that makes one revolution over the whole piece."""
    r = world.segment(t)
    cx, cy = DIAL
    prog = min(1.0, ((r - 1) + (t - round_start(r)) / ROUND_LEN) / 20) if r <= 20 else 1.0
    for k in range(1, 21):
        ang = -math.pi / 2 + 2 * math.pi * (k - 0.5) / 20
        h = 4 + 30 * world.share[k]
        a = 0.95 if k == r else (0.4 if k < r else 0.1)
        ca, sa = math.cos(ang), math.sin(ang)
        c.drawLine(cx + 46 * ca, cy + 46 * sa, cx + (46 + h) * ca, cy + (46 + h) * sa, paint(0.85, a * fade, 2.0))
    rect = skia.Rect.MakeLTRB(cx - 40, cy - 40, cx + 40, cy + 40)
    path = skia.Path()
    path.addArc(rect, -90, 360 * prog)
    c.drawPath(path, paint(0.7, 0.35 * fade, 1.2))
    ang = -math.pi / 2 + 2 * math.pi * prog
    c.drawLine(cx, cy, cx + 40 * math.cos(ang), cy + 40 * math.sin(ang), paint(0.9, 0.9 * fade, 1.4))
    c.drawCircle(cx, cy, 2.2, paint(0.9, fade, 0, stroke=False))


def handoff(t):
    """Progress of the lap before the next handoff, and the flash just after one."""
    lap, flash = None, 0.0
    for b in HANDOFFS:
        if b - LAP <= t < b:
            lap = (t - (b - LAP)) / LAP
        if 0 <= t - b < 1.0:
            flash = max(flash, math.exp(-(t - b) / 0.22))
    return lap, flash


def draw_lap(c, world, t, dy, u):
    """One bright lap around the figure, closing at the top as the next instance starts."""
    rline = world._fig
    K = 60
    head = float(ease(u))
    pts = []
    for j in range(K + 1):
        p = max(0.0, head - 0.3 * j / K)
        ang = -math.pi / 2 + 2 * math.pi * p
        rr = rline[int((ang % (2 * math.pi)) / (2 * math.pi) * N) % N] + 9
        pts.append((float(wall(np.array([CX + rr * math.cos(ang)]))[0]), CY + dy + rr * math.sin(ang)))
    for j in range(K):
        al = (1 - j / K) ** 1.4
        c.drawLine(*pts[j], *pts[j + 1], paint(1.0, al, 3.4 * (1 - 0.7 * j / K)))
    c.drawCircle(*pts[0], 4, paint(1.0, 1.0, 0, stroke=False))
    c.drawCircle(*pts[0], 12, paint(1.0, 0.5, 0, stroke=False, blur=8))


# ======================================================================= motifs

def stairs_geometry(world, t):
    """Landing and five steps; they swing overhead once the self is the underside."""
    landing = (1165.0, 1265.0)
    steps = [(1265.0 + 68 * k, 1265.0 + 68 * (k + 1), 12.0 * (k + 1)) for k in range(5)]
    base = 832.0
    # the first "underside" swings it overhead; it stays there after that
    first = next((a["t"] for a in world.acts.get("stairs", []) if a["action"] == "underside"), 1e9)
    flip = float(ease((t - first) / 2.5))
    def y_of(dy):
        down = base + dy
        up = (2 * CY - base) - dy  # mirrored above the figure
        return down + (up - down) * flip
    return landing, steps, y_of


def draw_motifs(c, world, t, dy, fade):
    r = world.segment(t)

    # cellar: a lighter-than-black space opening below
    v = world.visibility("cellar", t, 2.0) * fade
    if v > 0:
        first = world.acts["cellar"][0]["t"]
        h = 110 * float(ease((t - first) / 2.5))
        c.drawRect(skia.Rect.MakeXYWH(1240, 905, 380, h), skia.Paint(AntiAlias=True, Color=grey(0.045, v)))
        c.drawRect(skia.Rect.MakeXYWH(1240, 905, 380, 1.2), skia.Paint(AntiAlias=True, Color=grey(0.16, v)))

    # staircase
    v = world.visibility("stairs", t, 1.5) * fade
    if v > 0:
        landing, steps, y_of = stairs_geometry(world, t)
        taken = next((a["t"] for a in world.acts["stairs"] if a["action"] == "take"), 1e9)
        gone = float(ease((t - taken) / 1.5))
        sweep = world.flash("stairs", t, dur=1.4)
        y0 = y_of(0)
        c.drawLine(landing[0], y0, landing[1], y0, paint(0.75, v * (0.65 + 0.35 * sweep), 1.3))
        prev_y = y0
        for k, (x0, x1, h) in enumerate(steps):
            y = y_of(h)
            a = v * (0.55 + 0.4 * sweep * (1 - k / 6))
            # riser always stays: the gaps where the steps used to be
            c.drawLine(x0, prev_y, x0, y, paint(0.6, a * (1 - 0.5 * gone), 1.0))
            if gone < 1:
                c.drawLine(x0, y, x1, y, paint(0.75, a * (1 - gone), 1.3))
            if gone > 0:
                for xx in (x0 + 3, x1 - 3):
                    c.drawLine(xx, y - 3, xx, y + 3, paint(0.55, a * gone, 1.0))
            prev_y = y

    # 1911 in the corner, counting by one when the text changes it
    v = world.visibility("year", t, 1.5) * fade
    if v > 0:
        f = skia.Font(MONO, 22)
        years = [a for a in world.acts["year"] if a["t"] <= t]
        p = skia.Paint(AntiAlias=True, Color=grey(0.45, v * (0.7 + 0.3 * world.flash("year", t))))
        x = 1780 - f.measureText("1911")
        if len(years) >= 2 and years[-1]["value"] != years[-2]["value"]:
            u = float(ease((t - years[-1]["t"]) / 0.8))
            c.drawString("191", x, 1010, f, p)
            dx = f.measureText("191")
            c.save()
            c.clipRect(skia.Rect.MakeXYWH(x + dx, 1010 - 24, 20, 30))
            c.drawString(str(years[-2]["value"])[-1], x + dx, 1010 - 26 * u, f, p)
            c.drawString(str(years[-1]["value"])[-1], x + dx, 1010 + 26 * (1 - u), f, p)
            c.restore()
        else:
            c.drawString(str(years[-1]["value"] if years else 1911), x, 1010, f, p)

    # the match
    v = world.visibility("match", t, 0.6) * fade
    if v > 0:
        draw_match(c, world, t, v)

    # eleven pence: eleven coins on an uneven slow orbit
    v = world.visibility("coins", t, 1.5) * fade
    if v > 0:
        acts = world.acts["coins"]
        t0 = acts[0]["t"]
        rev = next((a["t"] for a in acts if a["action"] == "reverse"), 1e9)
        om = 2 * math.pi / 14.0
        if t < rev:
            base = om * (t - t0)
        elif t < rev + 2:
            base = om * (rev - t0) + om * (2 / math.pi) * math.sin(math.pi * (t - rev) / 2)
        else:
            base = om * (rev - t0) - om * (t - rev - 2)
        fl = world.flash("coins", t, "show", 1.6)
        for k in range(11):
            off = 2 * math.pi * drift.unit(drift.seed_of("coin", str(k)), 0)
            rr = R * (0.58 + 0.16 * drift.unit(drift.seed_of("coin", str(k)), 1))
            a = base + off
            x, y = CX + rr * math.cos(a), CY + dy + rr * math.sin(a)
            c.drawCircle(x, y, 3.4, paint(0.8, v * (0.5 + 0.45 * fl), 1.0))

    # knocks: a single soft radial pulse (inward when the text says inward)
    for a in world.acts.get("knock", []):
        u = (t - a["t"]) / (3.0 if a["action"] == "inward" else 1.6)
        if 0 <= u < 1:
            if a["action"] == "inward":
                rr = R * (1.12 - 1.0 * float(ease(u)))
            else:
                rr = R * (0.3 + 0.82 * float(ease(u)))
            c.drawCircle(CX, CY + dy, rr, paint(0.8, 0.28 * (1 - u) * math.sin(math.pi * min(1, u * 4)) * fade, 1.2))

    draw_tuesdays(c, world, t, dy, fade)


def draw_match(c, world, t, v):
    x, cy = 1835.0, CY
    L, Lprev, t_change = 0.0, 0.0, -1e9
    ash_t = smoke_t = None
    r = world.segment(t)
    for a in world.acts["match"]:
        if a["t"] > t:
            break
        Lnow = Lprev + (L - Lprev) * float(ease((a["t"] - t_change) / 1.2))
        Lprev, t_change = Lnow, a["t"]
        if a["action"] == "spawn":
            L, ash_t = 240.0, None
        elif a["action"] == "shorten":
            L = Lnow * 0.55
        elif a["action"] == "lengthen":
            L = 1500.0 if a["value"] == "room" else Lnow * 2.2
        elif a["action"] == "ash":
            ash_t = a["t"]
        elif a["action"] == "smoke":
            smoke_t = a["t"]
    Lnow = Lprev + (L - Lprev) * float(ease((t - t_change) / 1.2))
    stroke_a = v if ash_t is None else v * (1 - float(ease((t - ash_t) / 1.5)))
    if stroke_a > 0.003:
        c.drawLine(x, cy - Lnow / 2, x, cy + Lnow / 2, paint(0.82, stroke_a, 1.4))
        c.drawOval(skia.Rect.MakeXYWH(x - 2.6, cy - Lnow / 2 - 7, 5.2, 9), paint(0.82, stroke_a, 0, stroke=False))
    if ash_t is not None:
        k = t - ash_t
        for i in range(48):
            s = drift.seed_of("ash", str(i))
            px = x + (drift.unit(s, 0) - 0.5) * 6 + (drift.unit(s, 1) - 0.5) * 60 * (1 - math.exp(-k / 4))
            py = cy + (drift.unit(s, 2) - 0.5) * Lnow + 9 * k * (drift.unit(s, 3) - 0.3)
            c.drawCircle(px, py, 1.3, paint(0.55, v * min(1, k * 2) * 0.7, 0, stroke=False))
    if smoke_t is not None and world.segment(smoke_t) == r:
        # smoke arriving from both ends: it drifts in toward the match, not away
        k = t - smoke_t
        for i in range(36):
            s = drift.seed_of("smoke", str(i))
            ph = ((k * (0.10 + 0.06 * drift.unit(s, 0)) + drift.unit(s, 1)) % 1.0)
            end = -1 if i % 2 else 1
            py = cy + end * (Lnow / 2 + 220 * (1 - ph))
            px = x + 22 * math.sin(2 * math.pi * (drift.unit(s, 2) + ph * 0.7))
            c.drawCircle(px, py, 1.2, paint(0.5, v * 0.5 * math.sin(math.pi * ph) * min(1, k), 0, stroke=False))


def tuesday_states(world):
    """Sequence of (time, count, place, layout, breathe) states from the text."""
    states = []
    count, place, lay, breathe = 0, "jar", "cluster", False
    for a in world.acts.get("tuesday", []):
        act, val = a["action"], a["value"]
        if act == "show":
            if val > 0:
                count = val
            elif val == -1 and count == 0:
                count = 3
            elif val == -2 and count == 0:
                count = 1
        elif act == "hatch":
            count += 1
        elif act == "empty":
            count = 0
        elif act == "place":
            place = val
            if val not in ("cellar",) and lay == "stack":
                lay = "cluster"
        elif act == "float":
            place = "ceiling"
        elif act == "stack":
            lay = "stack"
        elif act == "fold":
            lay = "fold"
        elif act == "breathe":
            breathe = True
        states.append((a["t"], count, place, lay, breathe))
    return states


def tuesday_targets(world, t, count, place, lay, dy):
    landing, steps, y_of = stairs_geometry(world, t)
    places = {
        "jar": (CX, CY + dy + 20), "ear": (CX - 0.74 * R, CY + dy - 0.5 * R),
        "knee": (CX - 0.3 * R, CY + dy + 0.82 * R), "lung": (CX - 0.4 * R, CY + dy + 0.05 * R),
        "landing": ((landing[0] + landing[1]) / 2, y_of(0) - 14), "cellar": (1430, 962),
        "ceiling": (CX + 40, 168), "banister": (1400, y_of(30) - 40),
    }
    px, py = places.get(place, (CX, CY + dy))
    out = []
    for i in range(count):
        if lay == "stack" or lay == "fold":
            out.append((px, py - 18 + i * 13))
        elif count > 4:
            col, row = i % 3, i // 3
            out.append((px - 16 + 16 * col, py - 28 + 16 * row))
        else:
            out.append((px - 9 * (count - 1) + 18 * i, py))
    return out


def draw_tuesdays(c, world, t, dy, fade):
    v = world.visibility("tuesday", t, 0.8) * fade
    if v <= 0:
        return
    if not hasattr(world, "_tue"):
        world._tue = tuesday_states(world)
    states = [s for s in world._tue if s[0] <= t]
    if not states:
        return
    cur = states[-1]
    prev = states[-2] if len(states) > 1 else (cur[0], 0, cur[2], cur[3], False)
    u = float(ease((t - cur[0]) / 1.5))
    _, n1, pl1, ly1, br1 = cur
    _, n0, pl0, ly0, _ = prev
    p1 = tuesday_targets(world, t, n1, pl1, ly1, dy)
    p0 = tuesday_targets(world, t, max(n0, 1), pl0, ly0, dy)
    fl = world.flash("tuesday", t, "show", 1.2)
    fold = (ly1 == "fold") * u + (ly0 == "fold") * (1 - u)
    pts = []
    for i in range(max(n0, n1)):
        if i < n1:
            src = p0[min(i, len(p0) - 1)]  # new dots hatch out of an existing one
            x = src[0] + (p1[i][0] - src[0]) * u
            y = src[1] + (p1[i][1] - src[1]) * u
            a = 1.0 if i < n0 else u
        else:
            x, y = p0[i]
            a = 1 - u
        pts.append((x, y, a))
    # the jar: a faint outline around the dots while the text keeps a jar
    jv = world.visibility("jar", t, 0.8) * fade
    if jv > 0 and pl1 == "jar" and pts:
        xs, ys = [p[0] for p in pts], [p[1] for p in pts]
        rect = skia.Rect.MakeLTRB(min(xs) - 16, min(ys) - 26, max(xs) + 16, max(ys) + 16)
        c.drawRoundRect(rect, 7, 7, paint(0.5, jv * 0.55, 1.0))
        c.drawLine(rect.left() + 4, rect.top() - 5, rect.right() - 4, rect.top() - 5, paint(0.5, jv * 0.55, 1.0))
    for i, (x, y, a) in enumerate(pts):
        breathe = br1 and i == 0
        period = 3.1 + 0.53 * i
        pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t / period + i)
        if fold > 0.5 and not breathe:
            pulse = 0.5
        al = v * a * (0.45 + 0.3 * pulse + 0.25 * fl)
        if fold > 0:
            wdt = 4 + 8 * fold
            hgt = 4 * (1 - fold) + 1.5 * fold
            if breathe:
                hgt += 2.5 * (0.5 + 0.5 * math.sin(2 * math.pi * t / 3.4))
            c.drawRoundRect(skia.Rect.MakeXYWH(x - wdt / 2, y - hgt / 2, wdt, hgt), 2, 2, paint(0.9, al, 0, stroke=False))
        else:
            c.drawCircle(x, y, 3.6 + 0.6 * pulse, paint(0.9, al, 0, stroke=False))


# ======================================================================= figure

def draw_debris(c, world, t, dy):
    c.save()
    c.clipRect(skia.Rect.MakeLTRB(1110, 0, W, H))
    for tl, rr, noun, cen, wid in world.losses:
        k = t - tl
        if not 0 <= k < DEBRIS_LIFE:
            continue
        al = (1 - k / DEBRIS_LIFE) ** 1.5
        for i in range(30):
            s = drift.seed_of("debris", f"{noun}{tl}{i}")
            ang = cen + (drift.unit(s, 0) - 0.5) * wid
            x0, y0 = CX + R * math.cos(ang), CY + dy + R * math.sin(ang)
            sp = 90 + 260 * drift.unit(s, 1)
            vx = math.cos(ang) * sp + (drift.unit(s, 2) - 0.5) * 120
            vy = math.sin(ang) * sp + (drift.unit(s, 3) - 0.5) * 120
            x = x0 + vx * k
            y = y0 + vy * k + 0.5 * 320 * k * k
            rot = ang + math.pi / 2 + (drift.unit(s, 4) - 0.5) * 14 * k
            ln = 4 + 12 * drift.unit(s, 5)
            dxl, dyl = math.cos(rot) * ln / 2, math.sin(rot) * ln / 2
            c.drawLine(x - dxl, y - dyl, x + dxl, y + dyl, paint(0.9, al * (0.5 + 0.5 * drift.unit(s, 6)), 1.4))
    c.restore()


def draw_comets(c, world, t, dy):
    """The head of every gesture in flight, with its short trail around the line."""
    for e, u, style, th, env in getattr(world, "heads", []):
        if style == "lost":
            v, a, wd = 0.6, 0.55, 1.4
        elif style == "new":
            v, a, wd = 1.0, 1.0, 3.2
        else:
            v, a, wd = 0.55, 0.8, 1.8 + 0.35 * math.log2(e["times_seen"])
        rline = world._fig
        pts = []
        K = 40
        for j in range(K + 1):
            uu = max(0.0, u - 0.35 * j / K) if not e.get("reversed") and style != "lost" else min(1.0, u + 0.35 * j / K)
            ang = gesture_angle(e, uu)
            rr = rline[int((ang % (2 * math.pi)) / (2 * math.pi) * N) % N] + 7
            pts.append((wall(np.array([CX + rr * math.cos(ang)]))[0], CY + dy + rr * math.sin(ang)))
        for j in range(K):
            al = a * env * (1 - j / K) ** 1.6
            if al > 0.01:
                c.drawLine(*pts[j], *pts[j + 1], paint(v, al, wd * (1 - 0.6 * j / K)))
        if env > 0.05:
            c.drawCircle(*pts[0], wd * 1.3, paint(v, a * env, 0, stroke=False))
            if style == "new":
                c.drawCircle(*pts[0], 9, paint(1.0, 0.5 * env, 0, stroke=False, blur=7))


def draw_figure(c, world, t, fade, dy, end=False, boost=0.0):
    r, a, mask, wear, hn, hw = world.shape(t)
    x = wall(CX + r * np.cos(a))
    world._fig = r
    y = CY + dy + r * np.sin(a)
    # shadow: a faint squashed copy on the floor, until the text takes it away
    sh = 1 - float(ease((t - world.shadow_lost) / 1.5))
    if sh > 0:
        p = polyline_path(x, CY + R * 1.28 + (y - CY - dy) * 0.1, mask)
        c.drawPath(p, paint(0.25, 0.5 * sh * fade, 3.0, blur=4))
    path = polyline_path(x, y, mask)
    c.drawPath(path, paint(1.0, (0.16 + 0.6 * boost) * fade, 3.0 + 4 * boost, blur=5 + 6 * boost))  # glow
    W_ = np.minimum(wear, 4.0)
    width = 1.25 + 0.55 * W_ + 0.9 * hw - 0.25 * hn
    val = 0.86 - 0.05 * W_ + 0.14 * hn - 0.36 * np.clip(hw, 0, 1) + 0.14 * boost
    halo = 0.035 * W_ + 0.06 * hw
    p = skia.Paint(AntiAlias=True)
    p.setStyle(skia.Paint.kStroke_Style)
    p.setStrokeCap(skia.Paint.kRound_Cap)
    q = skia.Paint(AntiAlias=True)
    q.setStyle(skia.Paint.kStroke_Style)
    q.setStrokeCap(skia.Paint.kRound_Cap)
    for i in range(N):
        j = (i + 1) % N
        if not (mask[i] and mask[j]):
            continue
        if halo[i] > 0.01:  # worn grooves are softer, wider
            q.setStrokeWidth(width[i] * 3.2)
            q.setColor(grey(0.7, halo[i] * fade))
            c.drawLine(x[i], y[i], x[j], y[j], q)
        p.setStrokeWidth(float(width[i]))
        p.setColor(grey(val[i], fade))
        c.drawLine(x[i], y[i], x[j], y[j], p)


# ======================================================================= frame

def draw_frame(c, world, t):
    c.clear(skia.ColorBLACK)
    seg = world.segment(t)
    fade = 1.0
    if t > drift.TOTAL - 1.5:
        fade = max(0.0, (drift.TOTAL - t) / 1.5)
    dy = world.drift_y(t)

    if seg == 0:
        title_card(c, world, t)
        return
    # resting shapes of earlier rounds, gaps included, fading with age
    upto = 20 if seg == 21 else seg - 1
    for k in range(1, upto + 1):
        if seg == 21:
            a = 0.06
        else:
            age = seg - 1 - k
            a = 0.25 * 0.12 ** (age / 18)
        c.drawPath(world.outline(k), paint(0.9, a * fade, 1.0))
    sx, sy, flash = world.impact(t)
    lap, hflash = handoff(t)
    c.save()
    c.translate(sx, sy)
    draw_motifs(c, world, t, dy, fade)
    draw_figure(c, world, t, fade, dy, boost=max(flash, 0.7 * hflash))
    draw_comets(c, world, t, dy)
    if lap is not None:
        draw_lap(c, world, t, dy, lap)
    draw_debris(c, world, t, dy)
    c.restore()
    draw_text(c, world, t, fade)
    draw_loop_dial(c, world, t, fade)
    draw_labels(c, world, t)


def title_card(c, world, t):
    a_text = float(ease((t - 0.4) / 1.2) * (1 - ease((t - 4.3) / 1.2)))
    f = skia.Font(SANS, 78)
    c.drawString("Self-Description Drift", TEXT_X, 500, f, skia.Paint(AntiAlias=True, Color=grey(0.94, a_text)))
    f2 = skia.Font(SANS, 27)
    words = world.d["subtitle"].split()
    lay = Layout(words, 27, width=860)
    for w_, (x, y, _) in zip(words, lay.items):
        # Layout centres vertically; shift under the title
        c.drawString(w_, x, y - lay.items[0][1] + 566, f2, skia.Paint(AntiAlias=True, Color=grey(0.6, a_text)))
    a = float(ease((t - 1.0) / 5.0))
    x = CX + R * np.cos(PHI)
    y = CY + R * np.sin(PHI)
    mask = np.ones(N, bool)
    c.drawPath(polyline_path(x, CY + R * 1.28 + (y - CY) * 0.1, mask), paint(0.25, 0.5 * a, 3.0, blur=4))
    c.drawPath(polyline_path(x, y, mask), paint(1.0, 0.16 * a, 3.0, blur=5))
    c.drawPath(polyline_path(x, y, mask), paint(0.86, a, 1.25))
    lap, _ = handoff(t)
    if lap is not None:
        world._fig = np.full(N, R)
        draw_lap(c, world, t, 0.0, lap)


# ======================================================================= output

SCENES = [(0, 0.0, TITLE_LEN)] + [(r, round_start(r), round_start(r) + ROUND_LEN) for r in range(1, 21)] \
    + [(21, round_start(21), drift.TOTAL)]


def frames(t0, t1):
    f0, f1 = round(t0 * FPS), round(t1 * FPS)
    return [f / FPS for f in range(f0, f1)]


def encode(times, out, world=None):
    world = world or World()
    out.parent.mkdir(parents=True, exist_ok=True)
    ff = subprocess.Popen(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgba", "-s", f"{W}x{H}",
         "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
         "-pix_fmt", "yuv420p", "-r", str(FPS), "-movflags", "+faststart", str(out)],
        stdin=subprocess.PIPE)
    buf = np.zeros((H, W, 4), np.uint8)
    surf = skia.Surface(buf)
    with surf as c:
        for t in times:
            draw_frame(c, world, t)
            ff.stdin.write(buf.tobytes())
    ff.stdin.close()
    ff.wait()
    return out


def still(t, out):
    world = World()
    buf = np.zeros((H, W, 4), np.uint8)
    surf = skia.Surface(buf)
    with surf as c:
        draw_frame(c, world, t)
    from PIL import Image
    Image.fromarray(buf[:, :, :3].copy()).save(out)


def render_scene(i):
    k, t0, t1 = SCENES[i]
    return encode(frames(t0, t1), HERE / "scenes" / f"scene_{i:02d}.mp4")


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "still":
        still(float(sys.argv[2]), sys.argv[3])
    elif cmd == "scenes":
        from multiprocessing import Pool
        idx = list(range(len(SCENES)))
        if len(sys.argv) > 3:
            idx = list(range(int(sys.argv[2]), int(sys.argv[3]) + 1))
        with Pool(7) as pool:
            for out in pool.imap_unordered(render_scene, idx):
                print("done", out.name, flush=True)
