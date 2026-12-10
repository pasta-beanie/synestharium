"""Thumbnail: the figure from the film itself, title beside it in the channel style.

    python thumbnail.py candidates          # figure-only frames into _build/thumb/
    python thumbnail.py make <seconds>      # thumbnail.jpg from that moment
"""
import sys
from pathlib import Path

import numpy as np
import skia
from PIL import Image, ImageDraw, ImageFilter, ImageFont

import drift
import render

HERE = Path(__file__).parent
FONT = HERE.parents[1] / "reels" / "prod-pipeline" / "fonts" / "PublicSans-SemiBold.ttf"
TW, TH = 1280, 720
CANDIDATES = [drift.round_start(r) - 0.25 for r in (12, 15, 17, 18, 19, 20, 21)] + \
             [t + 0.12 for t, *_ in drift.build()["losses"][-6:]]


def figure_only(t):
    """A frame of the film with the text, labels and dial left out."""
    keep = render.draw_text, render.draw_labels, render.draw_loop_dial
    render.draw_text = render.draw_labels = render.draw_loop_dial = lambda *a, **k: None
    try:
        world = render.World()
        buf = np.zeros((render.H, render.W, 4), np.uint8)
        with skia.Surface(buf) as c:
            render.draw_frame(c, world, t)
    finally:
        render.draw_text, render.draw_labels, render.draw_loop_dial = keep
    return Image.fromarray(buf[:, :, :3].copy())


def tracked(draw, xy, text, font, track, fill):
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill)
        x += font.getlength(ch) + track


def make(t, out=HERE / "thumbnail.jpg"):
    fig = figure_only(t).convert("L")
    # crop around the figure and the staircase under it, barely scaled so lines keep their weight
    box = (1050, 160, 1810, 920)
    fig = fig.crop(box).resize((700, 700), Image.LANCZOS)
    bg = Image.new("L", (TW, TH), 0)
    bg.paste(fig, (640, (TH - 700) // 2))
    lines = ["I NO LONGER", "HAVE A NAME"]
    size = 66
    font = ImageFont.truetype(str(FONT), size)
    track = 0.08 * size
    x0 = int(TW * 0.06)
    lh = int(size * 1.18)
    top = TH // 2 - lh * len(lines) // 2
    text = Image.new("L", (TW, TH), 0)
    d = ImageDraw.Draw(text)
    for i, ln in enumerate(lines):
        tracked(d, (x0, top + i * lh), ln, font, track, 255)
    # darken what sits behind the words, then glow and title on top
    mask = np.asarray(text.filter(ImageFilter.GaussianBlur(60))).astype(np.float32)
    mask = np.clip(mask / max(mask.max(), 1) * 1.4, 0, 1)
    base = np.asarray(bg).astype(np.float32) * (1 - 0.55 * mask)
    glow = np.asarray(text.filter(ImageFilter.GaussianBlur(22))).astype(np.float32) * 0.7
    img = np.maximum(np.clip(base + glow, 0, 255), np.asarray(text).astype(np.float32))
    Image.fromarray(img.astype(np.uint8)).convert("RGB").save(out, quality=92)
    return out


if __name__ == "__main__":
    if sys.argv[1] == "candidates":
        d = HERE / "_build" / "thumb"
        d.mkdir(parents=True, exist_ok=True)
        for t in CANDIDATES:
            figure_only(t).crop((980, 40, 1880, 940)).resize((300, 300)).save(d / f"c_{t:.2f}.png")
        print(len(CANDIDATES))
    else:
        print(make(float(sys.argv[2])))
