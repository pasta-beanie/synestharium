"""
typeset.py: kerning and tabular figures for the pipeline's Pillow text.

Pillow here has no libraqm, so it neither kerns nor applies OpenType features. skia-python
(HarfBuzz shaping) supplies what's missing: for each letter pair, the kerning adjustment the
font asks for (shaped width of the pair minus its two letters set apart). Pillow still
rasterises every glyph with its own metrics, so with kerning off (or without skia) text comes
out exactly as before.

    positions(font, text, track_px)  -> x offset of each character (kerned + tracked)
    width(font, text, track_px)      -> total advance width
    draw(d, xy, text, font, fill, track_px=0, anchor="la"|"ma")   draw at kerned positions
    tabular(font)                    -> the widest digit's advance (a tabular figure cell)
    draw_tabular(d, xy, text, font, fill, track_px=0)  digits in fixed cells: numbers that
                                        change frame to frame never jitter sideways

enabled (module flag): assemble.py / youtube.py set it from [typography] kerning.
"""
from __future__ import annotations

import functools

try:
    import skia
    HAVE_SKIA = hasattr(skia, "textlayout")
except Exception:                                   # pragma: no cover - optional dependency
    skia = None
    HAVE_SKIA = False

enabled = True
DIGITS = "0123456789"


@functools.lru_cache(maxsize=32)
def _collection(path):
    tf = skia.Typeface.MakeFromFile(str(path))
    if tf is None:
        return None
    prov = skia.textlayout.TypefaceFontProvider()
    prov.registerTypeface(tf, "F")
    fc = skia.textlayout.FontCollection()
    fc.setDefaultFontManager(prov)
    return fc, prov                                 # keep the provider alive


@functools.lru_cache(maxsize=200_000)
def _shaped(path, size, s):
    fc = _collection(path)
    if fc is None:
        return None
    ts = skia.textlayout.TextStyle()
    ts.setFontFamilies(["F"])
    ts.setFontSize(float(size))
    ps = skia.textlayout.ParagraphStyle()
    ps.setTextStyle(ts)
    b = skia.textlayout.ParagraphBuilder(ps, fc[0], skia.Unicode())
    b.pushStyle(ts)
    b.addText(s)
    p = b.Build()
    p.layout(1e6)
    return p.MaxIntrinsicWidth


@functools.lru_cache(maxsize=200_000)
def kern(path, size, a, b):
    """The font's kerning between characters a and b, px (0 if none)."""
    if not (enabled and HAVE_SKIA) or a.isspace() or b.isspace():
        return 0.0
    ab, wa, wb = _shaped(path, size, a + b), _shaped(path, size, a), _shaped(path, size, b)
    if ab is None:
        return 0.0
    k = ab - wa - wb
    return round(k, 2) if abs(k) >= 0.05 else 0.0


def _key(font):
    return getattr(font, "path", None), getattr(font, "size", None)


def positions(font, text, track_px=0.0):
    path, size = _key(font)
    xs, x = [], 0.0
    for i, ch in enumerate(text):
        xs.append(x)
        x += font.getlength(ch) + track_px
        if path and i + 1 < len(text):
            x += kern(path, size, ch, text[i + 1])
    return xs


def width(font, text, track_px=0.0):
    if not text:
        return 0.0
    xs = positions(font, text, track_px)
    return xs[-1] + font.getlength(text[-1])


def kerns_anything(font, text):
    path, size = _key(font)
    return bool(path) and any(kern(path, size, a, b) for a, b in zip(text, text[1:]))


def draw(d, xy, text, font, fill, track_px=0.0, anchor="la"):
    """Draw text at kerned, tracked positions. anchor "la" (left, ascender) or "ma"."""
    x, y = xy
    if not track_px and not kerns_anything(font, text):
        d.text((x, y), text, font=font, fill=fill, anchor=anchor)    # identical to before
        return
    if anchor == "ma":
        x -= width(font, text, track_px) / 2
    for ch, dx in zip(text, positions(font, text, track_px)):
        d.text((x + dx, y), ch, font=font, fill=fill, anchor="la")


def tabular(font):
    return max(font.getlength(c) for c in DIGITS)


def tabular_width(font, text, track_px=0.0):
    cell = tabular(font)
    w = sum(cell if c in DIGITS else font.getlength(c) for c in text)
    return w + track_px * max(0, len(text) - 1)


def draw_tabular(d, xy, text, font, fill, track_px=0.0, anchor="la"):
    """Digits centred in fixed cells (the widest digit), other characters as usual."""
    x, y = xy
    if anchor == "ra":
        x -= tabular_width(font, text, track_px)
    cell = tabular(font)
    for ch in text:
        w = font.getlength(ch)
        if ch in DIGITS:
            d.text((x + (cell - w) / 2, y), ch, font=font, fill=fill, anchor="la")
            x += cell
        else:
            d.text((x, y), ch, font=font, fill=fill, anchor="la")
            x += w
        x += track_px
