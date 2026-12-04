"""
hud.py: a minimal instrument layer over the visual ([hud] in defaults.toml; off by default).

    corner hairlines   four L-brackets, 1 px at [hud] opacity
    bottom band        timecode (tabular digits: they never jitter), the current chapter, and
                       a hairline progress bar with a tick at each chapter start
    readouts           live values from the visual: a sim's optional READOUTS(t) -> list of
                       (label, value) (value a string, or a number formatted with [hud]
                       number_format), sampled at [hud] fps into visual/readouts.json by
                       render_visual.py / youtube.py render

overlay(...) returns the ffmpeg inputs and filter lines for assemble.py and youtube.py. The
moving parts are small band-sized images written only when their content changes, joined
with the concat demuxer like the captions.
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

import typeset as TS

HERE = Path(__file__).resolve().parent
ROMAN = ["I", "II", "III", "IV", "V", "VI", "VII", "VIII", "IX", "X", "XI", "XII", "XIII", "XIV", "XV"]


def sample_readouts(fn, t0, t1, fps, t_offset=0.0):
    """[[t, [[label, value], ...]], ...] from READOUTS(t) at fps over [t0, t1)."""
    out = []
    n = int((t1 - t0) * fps)
    for k in range(max(0, n)):
        t = t0 + k / fps
        rows = fn(t) or []
        out.append([round(t + t_offset, 4), [[str(a), b if isinstance(b, str) else float(b)] for a, b in rows]])
    return out


def write_readouts(path, samples, fps):
    path.write_text(json.dumps({"fps": fps, "samples": samples}))


def _font(hc, key="font"):
    p = Path(hc.get(key, "fonts/PublicSans-Regular.ttf"))
    p = p if p.is_absolute() else HERE / p
    return ImageFont.truetype(str(p), int(hc.get("size", 18)))


def _clock(t):
    t = max(0, int(t))
    return f"{t // 60:02d}:{t % 60:02d}"


def _fmt(v, hc):
    return v if isinstance(v, str) else hc.get("number_format", "{:+.3f}").format(v)


def _concat(states, total, d, name, size):
    """states: [(t_start, key, draw_fn)] -> ffconcat path (one PNG per distinct key)."""
    d.mkdir(parents=True, exist_ok=True)
    for old in d.glob(f"{name}_*.png"):
        old.unlink()
    files, lines = {}, ["ffconcat version 1.0"]
    runs = []
    for t, key, fn in states:
        if runs and runs[-1][1] == key:
            continue
        runs.append([t, key, fn])
    for i, (t, key, fn) in enumerate(runs):
        h = hashlib.sha1(repr(key).encode()).hexdigest()[:12]
        if h not in files:
            p = d / f"{name}_{h}.png"
            im = Image.new("RGBA", size, (0, 0, 0, 0))
            fn(ImageDraw.Draw(im))
            im.save(p)
            files[h] = p
        t_end = runs[i + 1][0] if i + 1 < len(runs) else total
        if t_end - t > 1e-4:
            lines += [f"file '{files[h]}'", f"duration {t_end - t:.4f}"]
    if runs:
        lines.append(f"file '{files[hashlib.sha1(repr(runs[-1][1]).encode()).hexdigest()[:12]]}'")
    lst = d / f"{name}.ffconcat"
    lst.write_text("\n".join(lines) + "\n")
    return lst


def overlay(cfg, W, H, FPS, total, build, nxt, last, readouts_path=None, chapters=None,
            hide_until=0.0):
    """(extra ffmpeg input args, filter lines, new last label, new nxt). chapters: list of
    (start_s, title) on the video clock, or None for a reel. The changing parts (band,
    readouts) stay hidden until hide_until (the title's last moment) so they never meet it."""
    hc = dict(cfg.get("hud", {}))
    if not hc.get("enabled", False):
        return [], [], last, nxt
    if W > H:                                            # 16:9: corners, not the reel's UI-safe band
        hc.update(hc.get("landscape", {}))
    a = float(hc.get("opacity", 0.25))
    la, va = float(hc.get("label_alpha", 0.45)), float(hc.get("value_alpha", 0.8))
    mx, top, bot = int(hc.get("margin_x", 72)), int(hc.get("top", 300)), int(hc.get("bottom", 430))
    br = int(hc.get("bracket", 28))
    y_bot = H - bot
    font = _font(hc)
    track = float(hc.get("tracking", 0.16)) * font.size
    hfps = float(hc.get("fps", 4))
    d = build / "hud"
    d.mkdir(parents=True, exist_ok=True)
    white = lambda k: (255, 255, 255, int(255 * k))
    inputs, g = [], []

    # corner hairlines (static)
    st = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    dd = ImageDraw.Draw(st)
    for x0, sx in ((mx, 1), (W - mx - 1, -1)):
        for y0, sy in ((top, 1), (y_bot, -1)):
            dd.line([(x0, y0), (x0 + sx * br, y0)], fill=white(a), width=1)
            dd.line([(x0, y0), (x0, y0 + sy * br)], fill=white(a), width=1)
    sp = d / "static.png"
    st.save(sp)
    inputs += ["-loop", "1", "-framerate", str(FPS), "-t", f"{total:.3f}", "-i", str(sp)]
    g.append(f"[{nxt}:v]format=rgba[hud_s]")
    g.append(f"[{last}][hud_s]overlay=0:0:format=auto:eof_action=pass[hud0]")
    last, nxt = "hud0", nxt + 1

    # bottom band: timecode, chapter, progress
    asc, desc = font.getmetrics()
    band_h = asc + desc + 22
    at_top = hc.get("band", "bottom") == "top"
    band_y = top + br + 6 if at_top else y_bot - band_h - 10
    x0, x1 = mx + br + 14, W - mx - br - 14
    ticks = [s for s, _ in (chapters or [])[1:]]
    states = []
    steps = int(total * hfps) + 1
    for k in range(steps):
        t = min(k / hfps, total)
        ci = max([i for i, (s, _) in enumerate(chapters or []) if s <= t], default=-1)
        label = f"{ROMAN[ci] if ci < len(ROMAN) else ci + 1}   {chapters[ci][1].upper()}" if ci >= 0 else ""
        prog = int(round((x1 - x0) * t / max(total, 1e-6)))
        tc = f"{_clock(t)} / {_clock(total)}" if hc.get("timecode", True) else ""
        key = (tc, label, prog if hc.get("progress", True) else 0)
        if t < hide_until:
            states.append((t, "hidden", lambda dr: None))
            continue

        def draw(dr, tc=tc, label=label, prog=prog):
            if tc:
                TS.draw_tabular(dr, (x0, 0), tc, font, white(va), track * 0.5)
            if label:
                TS.draw(dr, (x1 - TS.width(font, label, track), 0), label, font, white(la), track)
            if hc.get("progress", True):
                yb = band_h - 3
                dr.line([(x0, yb), (x1, yb)], fill=white(a * 0.6), width=1)
                if prog > 0:
                    dr.line([(x0, yb), (x0 + prog, yb)], fill=white(min(1.0, a * 2.6)), width=1)
                for s in ticks:
                    xt = x0 + (x1 - x0) * s / max(total, 1e-6)
                    dr.line([(xt, yb - 3), (xt, yb + 2)], fill=white(a * 1.6), width=1)
        states.append((t, key, draw))
    lst = _concat(states, total, d, "band", (W, band_h))
    inputs += ["-f", "concat", "-safe", "0", "-i", str(lst)]
    g.append(f"[{nxt}:v]fps={FPS},format=rgba[hud_b]")
    g.append(f"[{last}][hud_b]overlay=0:{band_y}:format=auto:eof_action=pass[hud1]")
    last, nxt = "hud1", nxt + 1

    # readouts (top right, under the bracket)
    if hc.get("readouts", True) and readouts_path and Path(readouts_path).exists():
        data = json.loads(Path(readouts_path).read_text())
        samples = data.get("samples", [])
        if samples:
            nrows = max(len(r) for _, r in samples)
            lh = int((asc + desc) * 1.55)
            pw, ph = int(W * 0.3), lh * nrows + 8
            px = W - mx - br - 14 - pw
            py = band_y + band_h + 14 if at_top else top + br + 10
            states = [(0.0, "hidden", lambda dr: None)]
            for t, rows in samples:
                if t < hide_until:
                    continue
                vals = tuple((lab, _fmt(v, hc)) for lab, v in rows)

                def draw(dr, vals=vals):
                    for i, (lab, v) in enumerate(vals):
                        y = 4 + i * lh
                        vw = TS.tabular_width(font, v, track * 0.3)
                        TS.draw_tabular(dr, (pw - vw, y), v, font, white(va), track * 0.3)
                        lw = TS.width(font, lab.upper(), track)
                        TS.draw(dr, (pw - vw - 26 - lw, y), lab.upper(), font, white(la), track)
                states.append((t, vals, draw))
            lst = _concat(states, total, d, "readouts", (pw, ph))
            inputs += ["-f", "concat", "-safe", "0", "-i", str(lst)]
            g.append(f"[{nxt}:v]fps={FPS},format=rgba[hud_r]")
            g.append(f"[{last}][hud_r]overlay={px}:{py}:format=auto:eof_action=pass[hud2]")
            last, nxt = "hud2", nxt + 1
    return inputs, g, last, nxt
