"""
Keyframe contact sheets with a numeric self-inspection (render_visual.py --contact-sheet,
youtube.py contact-sheet --scene chNN).

Five keyframes per scene at 0 / 25 / 50 / 75 / 100 % of its length, drawn at full
resolution with the full render's motion blur (trails warmed up), saved as PNGs in the
episode's debug_frames/ folder, plus a labelled grid (contact_sheet*.png) and inspect.json.

Each frame gets measured on what the monochrome look lives or dies by:

    floor     1st-percentile grey (0-255): the obsidian floor; 0 means crushed blacks
    clip      share of pixels at 254-255: highlights should roll off, not clip
    tiers     share of pixels per value tier (sRGB grey): substrate 8-30%, secondary
              30-60%, hero 60-90%, peak 90%+; a readable frame has a little hero/peak
              light on a mostly dark field
    bloom     mean grey in a 6-24 px ring around the peaks, as a share of peak grey:
              ~0.1-0.45 is a glow; above that the bloom muddies the shapes, below it the
              peaks look cut out
    title     near-brightest grey (99.8th percentile, so lone specks don't count) inside
              the title band while the title shows (the visual must stay clear of it);
              caption: the same for the caption band

Flags (printed, in inspect.json and under each frame) mark what is out of range.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

PCTS = (0, 25, 50, 75, 100)
FONT = Path(__file__).resolve().parent / "fonts" / "PublicSans-Regular.ttf"

# value tiers on the encoded grey, 0-1
TIERS = (("dark", 0.0, 0.08), ("substrate", 0.08, 0.30), ("secondary", 0.30, 0.60),
         ("hero", 0.60, 0.90), ("peak", 0.90, 1.01))
LIMITS = {"floor_min": 1, "clip_max": 0.002, "bright_min": 0.0005, "bright_max": 0.12,
          "bloom_min": 0.08, "bloom_max": 0.5, "band_max": 90}


def keyframe_times(t0, t1, fps):
    """0/25/50/75/100 % of [t0, t1]; 100 % is the last frame."""
    last = t1 - 1.0 / fps
    return [round(t0 + (last - t0) * p / 100, 4) for p in PCTS]


def _ring_mean(img, peak):
    """Mean grey in a 6-24 px ring around peak pixels (measured at quarter resolution)."""
    small = Image.fromarray(img).reduce(4)
    pk = Image.fromarray((peak[::4, ::4][: small.size[1], : small.size[0]] * 255).astype(np.uint8))
    inner = np.asarray(pk.filter(ImageFilter.MaxFilter(3))) > 0
    outer = np.asarray(pk.filter(ImageFilter.MaxFilter(13))) > 0
    ring = outer & ~inner
    a = np.asarray(small)
    return float(a[ring].mean()) if ring.any() else None


def inspect(img, timing, t, scale=1.0, look="v3"):
    """Measurements and flags for one uint8 (or uint16) grey frame. scale: frame px per
    timing px (bands are in the timing's full-res px). The floor is only flagged in v3
    (v2's black is pure black by design)."""
    if img.dtype == np.uint16:
        img = (img.astype(np.float32) / 257 + 0.5).astype(np.uint8)
    g = img.astype(np.float32) / 255
    n = g.size
    m = {"t": round(float(t), 3),
         "floor": int(np.percentile(img, 1)),
         "clip": round(float((img >= 254).sum()) / n, 5),
         "tiers": {name: round(float(((g >= lo) & (g < hi)).sum()) / n, 4) for name, lo, hi in TIERS}}
    bright = m["tiers"]["hero"] + m["tiers"]["peak"]
    peak = g >= max(0.6, float(np.percentile(g, 99.9)) * 0.9)
    pk_grey = float(img[peak].mean()) if peak.any() else 0.0
    ring = _ring_mean(img, peak) if peak.any() else None
    m["bloom"] = round(ring / pk_grey, 3) if ring is not None and pk_grey > 0 else None
    flags = []
    if look == "v3" and m["floor"] < LIMITS["floor_min"]:
        flags.append("crushed floor")
    if m["clip"] > LIMITS["clip_max"]:
        flags.append(f"clipping {m['clip']:.2%}")
    if bright < LIMITS["bright_min"]:
        flags.append("no hero light")
    elif bright > LIMITS["bright_max"]:
        flags.append(f"washed out ({bright:.0%} bright)")
    if m["bloom"] is not None and bright >= LIMITS["bright_min"]:
        if m["bloom"] > LIMITS["bloom_max"]:
            flags.append(f"muddy bloom {m['bloom']:.2f}")
        elif m["bloom"] < LIMITS["bloom_min"]:
            flags.append(f"no glow {m['bloom']:.2f}")
    h = img.shape[0]

    def band_max(band):
        y0, y1 = max(0, int(band[0] * scale)), min(h, int(band[1] * scale) + 1)
        return int(np.percentile(img[y0:y1], 99.8)) if y1 > y0 else 0   # lone specks don't count
    tb = timing.get("title_band_px")
    if tb and t < float(timing.get("title_until_s", 0.0)):
        m["title"] = band_max(tb)
        if m["title"] > LIMITS["band_max"]:
            flags.append(f"visual under title ({m['title']})")
    cb = timing.get("caption_band_px")
    if cb:
        m["caption"] = band_max(cb)
        if m["caption"] > LIMITS["band_max"]:
            flags.append(f"visual under captions ({m['caption']})")
    m["flags"] = flags
    return m


def grid(rows, timing, out, scale_to=360):
    """rows: [(label, [(pct, t, img, metrics), ...])]. A labelled grid, frames scaled to
    scale_to px wide, with the title / caption bands ticked and each frame's flags."""
    first = rows[0][1][0][2]
    fh, fw = first.shape[:2]
    tw = scale_to
    th = round(fh * tw / fw)
    pad, lab, foot = 10, 26, 64
    cols = max(len(fr) for _, fr in rows)
    W = pad + cols * (tw + pad)
    H = sum(lab + th + foot for _ in rows) + pad
    sheet = Image.new("L", (W, H), 18)
    d = ImageDraw.Draw(sheet)
    try:
        f = ImageFont.truetype(str(FONT), 13)
        fb = ImageFont.truetype(str(FONT), 15)
    except OSError:
        f = fb = ImageFont.load_default()
    s = th / timing["height"]
    y = pad
    for label, frames in rows:
        d.text((pad, y + 4), label, fill=225, font=fb)
        y += lab
        for c, (pct, t, img, m) in enumerate(frames):
            x = pad + c * (tw + pad)
            im = img if img.dtype == np.uint8 else (img.astype(np.float32) / 257 + 0.5).astype(np.uint8)
            sheet.paste(Image.fromarray(im).resize((tw, th), Image.LANCZOS), (x, y))
            for band, on, col in ((timing.get("caption_band_px"), True, 110),
                                  (timing.get("title_band_px"), t < timing.get("title_until_s", 0), 200)):
                if band and on:
                    for yy in band:
                        d.line([(x, y + yy * s), (x + 12, y + yy * s)], fill=col)
                        d.line([(x + tw - 12, y + yy * s), (x + tw, y + yy * s)], fill=col)
            tiers = m["tiers"]
            bands = "".join(f"  {k} {m[k]}" for k in ("title", "caption") if k in m)
            line1 = (f"{pct}%  {t:.2f}s   floor {m['floor']}  bloom "
                     f"{m['bloom'] if m['bloom'] is not None else '-'}{bands}")
            line2 = (f"sub {tiers['substrate']:.1%}  sec {tiers['secondary']:.1%}  "
                     f"hero {tiers['hero']:.2%}  peak {tiers['peak']:.2%}")
            d.text((x, y + th + 5), line1, fill=200, font=f)
            d.text((x, y + th + 21), line2, fill=150, font=f)
            d.text((x, y + th + 37), "; ".join(m["flags"]) or "ok", fill=255 if m["flags"] else 120, font=f)
        y += th + foot
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    return out


def save(debug_dir, rows, timing, sheet_name="contact_sheet.png"):
    """Write each keyframe PNG, the grid and inspect.json; print the flags. Returns the
    grid path."""
    debug_dir.mkdir(parents=True, exist_ok=True)
    suffix = Path(sheet_name).stem.removeprefix("contact_sheet")      # e.g. "_v3", "_ch03"
    report = {}
    for label, frames in rows:
        tag = label.split()[0].lower()
        for pct, t, img, m in frames:
            Image.fromarray(img).save(debug_dir / f"{tag}{suffix if not tag.startswith('ch') else ''}_{pct:03}.png")
            report.setdefault(label, []).append({"pct": pct, **m})
            note = "; ".join(m["flags"]) or "ok"
            print(f"  {label[:28]:28} {pct:3}%  {t:8.2f}s  floor {m['floor']:3}  "
                  f"hero+peak {m['tiers']['hero'] + m['tiers']['peak']:6.2%}  bloom "
                  f"{m['bloom'] if m['bloom'] is not None else '  -  '}  {note}")
    (debug_dir / f"inspect{suffix}.json").write_text(json.dumps(report, indent=1))
    path = grid(rows, timing, debug_dir / sheet_name)
    print(f"wrote {path}")
    return path
