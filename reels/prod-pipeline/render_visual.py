#!/usr/bin/env python3
"""
Shared GPU renderer + encoder for code-built reel visuals (reel 21's renderer, made shared).

A reel's visual is just its own reels/<N>/visual/sim.py; this file draws it:

    python3 reels/prod-pipeline/render_visual.py reels/<N> --contact            contact sheet
    python3 reels/prod-pipeline/render_visual.py reels/<N> --contact --times 0,4.5,9
    python3 reels/prod-pipeline/render_visual.py reels/<N> --stills 18,30       stills (540x960; --full-res for 1080x1920)
    python3 reels/prod-pipeline/render_visual.py reels/<N> --preview            540x960@30 silent preview + contact sheet
    python3 reels/prod-pipeline/render_visual.py reels/<N>                      full render: reels/<N>/visual.mp4

Previews, stills and contact sheets go to reels/<N>/visual/out/.

What sim.py must provide
    W, H        full-res frame size in px (usually TIMING["width"], TIMING["height"])
    DUR         visual length in s (TIMING["visual_s"])
    TIMING      the parsed _build/timing.json
    REEL        the reel folder (Path)
    dots(t)  -> (array[N, 4] of x, y, intensity, radius in full-res px; gain)

Optional in sim.py
    CONTACT_T   list of times for the contact sheet (default: about every 2.5 s)
    GLOW, PAD, GAIN   renderer look overrides (defaults below)

Deterministic: frame i is rendered at t = i / fps. Output is pure grey (chroma 128).
Particles are instanced quads with an analytic core + soft halo, summed additively in a
float buffer, then tonemapped with a filmic shoulder and a little grain.
"""
from __future__ import annotations

import _venv  # noqa: F401  (re-runs inside the pinned venv)
import argparse
import importlib.util
import math
import subprocess
import sys
from pathlib import Path

import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

GLOW = 4.0      # scene px
PAD = 14.0      # minimum quad half-size, scene px (grows with a dot's radius)
GAIN = 1.0

DOT_VERT = """
#version 330
in vec2 corner;
in vec4 dot;                    // x y intensity radius (scene px)
uniform vec2 uRes;
uniform float uScale;
uniform float uPad;
uniform float uGlow;
out vec2 vOff; flat out vec2 vIR;
void main(){
  float pad = max(uPad, dot.w + 4.0*uGlow);   // large dots keep their whole halo
  vec2 p = dot.xy + corner * pad;
  vOff = corner * pad; vIR = dot.zw;
  vec2 o = p * uScale / uRes;
  gl_Position = vec4(o.x*2.0-1.0, 1.0-o.y*2.0, 0.0, 1.0);
}
"""

DOT_FRAG = """
#version 330
in vec2 vOff; flat in vec2 vIR;
uniform float uScale;
uniform float uGlow;
out vec4 frag;
void main(){
  float d = length(vOff);
  float px = 1.0/uScale;
  float w = max(vIR.y, 0.7*px);
  float core = 1.0 - smoothstep(w - px, w + px, d);
  float glow = exp(-d/uGlow)*0.10 + exp(-d/(uGlow*0.35))*0.16;
  frag = vec4(vec3(vIR.x * (core*0.55 + glow)), 1.0);
}
"""

POST_VERT = """
#version 330
in vec2 pos; out vec2 uv;
void main(){ uv = pos*0.5+0.5; gl_Position = vec4(pos,0.0,1.0); }
"""

POST_FRAG = """
#version 330
in vec2 uv;
uniform sampler2D uAcc;
uniform float uGain;
uniform float uFrame;
uniform vec2 uRes;
out vec4 frag;
float hash(vec3 p){ p = fract(p*0.3183099 + .1); p *= 17.0;
  return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
void main(){
  float L = texture(uAcc, uv).r * uGain;
  L = 1.0 - exp(-L * 1.35);
  float g = hash(vec3(uv*uRes, uFrame)) - 0.5;
  L += g * 0.02 * smoothstep(0.01, 0.12, L);
  frag = vec4(vec3(clamp(L,0.0,1.0)), 1.0);
}
"""


def load_sim(reel: Path):
    vis = reel / "visual"
    path = vis / "sim.py"
    if not path.exists():
        sys.exit(f"No sim.py in {vis}")
    sys.path.insert(0, str(vis))          # lets sim.py import its own helper modules
    spec = importlib.util.spec_from_file_location("sim", path)
    sim = importlib.util.module_from_spec(spec)
    sys.modules["sim"] = sim
    spec.loader.exec_module(sim)
    for name in ("W", "H", "DUR", "TIMING", "dots"):
        if not hasattr(sim, name):
            sys.exit(f"{path} must define {name} (see render_visual.py's docstring)")
    return sim


class Renderer:
    def __init__(self, sim, w, h):
        self.sim = sim
        self.w, self.h = w, h
        self.scale = w / sim.W
        self.gain = getattr(sim, "GAIN", GAIN)
        ctx = self.ctx = moderngl.create_standalone_context()
        self.dot = ctx.program(vertex_shader=DOT_VERT, fragment_shader=DOT_FRAG)
        self.post = ctx.program(vertex_shader=POST_VERT, fragment_shader=POST_FRAG)
        corners = np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype="f4")
        self.cbuf = ctx.buffer(corners)
        self.ibuf = ctx.buffer(reserve=16 * 100000, dynamic=True)
        self.vao = ctx.vertex_array(self.dot, [(self.cbuf, "2f", "corner"),
                                               (self.ibuf, "4f/i", "dot")])
        quad = np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype="f4")
        self.pvao = ctx.simple_vertex_array(self.post, ctx.buffer(quad), "pos")
        self.acc = ctx.texture((w, h), 4, dtype="f4")
        self.afbo = ctx.framebuffer(color_attachments=[self.acc])
        self.ofbo = ctx.simple_framebuffer((w, h), components=4)
        self.dot["uRes"].value = (w, h)
        self.dot["uScale"].value = self.scale
        self.dot["uPad"].value = getattr(sim, "PAD", PAD)
        self.dot["uGlow"].value = getattr(sim, "GLOW", GLOW)
        self.post["uRes"].value = (w, h)
        self.post["uAcc"].value = 0

    def frame(self, t, fidx=0):
        data, gain = self.sim.dots(t)
        data = np.asarray(data, dtype="f4")
        self.afbo.use()
        self.afbo.clear(0, 0, 0, 0)
        if len(data):
            if data.nbytes > self.ibuf.size:
                self.ibuf.orphan(data.nbytes)
            self.ibuf.write(data.tobytes())
            self.ctx.enable(moderngl.BLEND)
            self.ctx.blend_func = moderngl.ONE, moderngl.ONE
            self.vao.render(moderngl.TRIANGLE_STRIP, instances=len(data))
            self.ctx.disable(moderngl.BLEND)
        self.ofbo.use()
        self.acc.use(0)
        self.post["uGain"].value = gain * self.gain
        self.post["uFrame"].value = float(fidx % 997)
        self.pvao.render(moderngl.TRIANGLE_STRIP)
        buf = np.frombuffer(self.ofbo.read(components=4), dtype=np.uint8).reshape(self.h, self.w, 4)
        return np.ascontiguousarray(buf[::-1, :, 0])


def encode(w, h, fps, frames, out, crf):
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray", "-s", f"{w}x{h}",
           "-r", str(fps), "-i", "-", "-frames:v", str(frames), "-c:v", "libx264", "-preset", "slow",
           "-crf", str(crf), "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", str(out)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def render_video(sim, w, h, fps, out, crf):
    n = round(sim.DUR * fps)
    r = Renderer(sim, w, h)
    enc = encode(w, h, fps, n, out, crf)
    for i in range(n):
        enc.stdin.write(r.frame(i / fps, i).tobytes())
        if i % (fps * 5) == 0:
            print(f"  {i / fps:6.1f}s / {sim.DUR:.1f}s", flush=True)
    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit("ffmpeg failed while encoding")
    print(f"wrote {out}  ({n} frames, {n / fps:.3f}s)")


def default_times(sim):
    if hasattr(sim, "CONTACT_T"):
        return list(sim.CONTACT_T)
    n = max(8, math.ceil(sim.DUR / 2.5))
    return [round(k * (sim.DUR - 0.05) / (n - 1), 2) for k in range(n)]


def contact(sim, out_dir, times=None):
    times = times or default_times(sim)
    w, h = 270, 480
    r = Renderer(sim, w, h)
    cols = min(14, len(times))
    rows = math.ceil(len(times) / cols)
    sheet = Image.new("L", (cols * (w + 6), rows * (h + 26)), 30)
    d = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    band = sim.TIMING["caption_band_px"]
    for k, t in enumerate(times):
        im = Image.fromarray(r.frame(t))
        x, y = (k % cols) * (w + 6), (k // cols) * (h + 26)
        sheet.paste(im, (x, y))
        s = h / sim.H
        # tick marks: top UI edge, caption band, bottom UI edge
        for yy in (250, band[0], band[1], sim.H - 400):
            d.line([(x, y + yy * s), (x + 10, y + yy * s)], fill=140)
        d.text((x + 4, y + h + 6), f"{t:.1f}s", fill=200, font=font)
    path = out_dir / "contact_sheet.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    print(f"wrote {path}")


def stills(sim, out_dir, times, full):
    w, h = (sim.W, sim.H) if full else (540, 960)
    r = Renderer(sim, w, h)
    out_dir.mkdir(parents=True, exist_ok=True)
    for t in times:
        p = out_dir / f"still_{t:05.1f}{'_full' if full else ''}.png"
        Image.fromarray(r.frame(t)).save(p)
        print(f"wrote {p}")


def floats(s):
    return [float(x) for x in s.split(",") if x.strip()]


def main():
    ap = argparse.ArgumentParser(description="Render a reel's code-built visual (visual/sim.py).")
    ap.add_argument("reel", type=Path)
    ap.add_argument("--contact", action="store_true", help="contact sheet only")
    ap.add_argument("--times", help="comma-separated times for --contact")
    ap.add_argument("--preview", action="store_true", help="540x960@30 preview + contact sheet")
    ap.add_argument("--stills", help="comma-separated times")
    ap.add_argument("--full-res", action="store_true", help="stills at full resolution")
    a = ap.parse_args()

    reel = a.reel.expanduser().resolve()
    sim = load_sim(reel)
    out_dir = reel / "visual" / "out"
    if a.contact:
        contact(sim, out_dir, floats(a.times) if a.times else None)
    elif a.stills:
        stills(sim, out_dir, floats(a.stills), a.full_res)
    elif a.preview:
        render_video(sim, 540, 960, 30, out_dir / "preview_540x960.mp4", 22)
        contact(sim, out_dir)
    else:
        T = sim.TIMING
        render_video(sim, T["width"], T["height"], T["fps"], reel / "visual.mp4", 14)


if __name__ == "__main__":
    main()
