"""render.py: GPU renderer + encoder (copied from reel 21, used by reel 28).

  python3 reels/28/visual/render.py --contact          contact sheet (visual/out/contact_sheet.png)
  python3 reels/28/visual/render.py --stills 18,30     stills at preview res (--full-res for 1080x1920)
  python3 reels/28/visual/render.py --preview          540x960@30 silent preview (visual/out/)
  python3 reels/28/visual/render.py                    full: reels/28/visual.mp4

Deterministic: frame i is rendered at t = i / fps. Output is pure grey (chroma 128).
Particles are instanced quads with an analytic core + soft halo, summed additively in a
float buffer, then tonemapped with a filmic shoulder and a little grain.
"""
from __future__ import annotations

import argparse
import math
import subprocess
import sys
from pathlib import Path

import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).resolve().parent))
import sim  # noqa: E402

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
GLOW = 4.0      # scene px
PAD = 14.0      # quad half-size, scene px
GAIN = 1.0

DOT_VERT = """
#version 330
in vec2 corner;
in vec4 dot;                    // x y intensity radius (scene px)
uniform vec2 uRes;
uniform float uScale;
uniform float uPad;
out vec2 vOff; flat out vec2 vIR;
void main(){
  vec2 p = dot.xy + corner * uPad;
  vOff = corner * uPad; vIR = dot.zw;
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


class Renderer:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.scale = w / sim.W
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
        self.dot["uPad"].value = PAD
        self.dot["uGlow"].value = GLOW
        self.post["uRes"].value = (w, h)
        self.post["uAcc"].value = 0

    def frame(self, t, fidx=0):
        data, gain = sim.dots(t)
        data = data.astype("f4")
        if data.nbytes > self.ibuf.size:
            self.ibuf.orphan(data.nbytes)
        self.ibuf.write(data.tobytes())
        self.afbo.use()
        self.afbo.clear(0, 0, 0, 0)
        self.ctx.enable(moderngl.BLEND)
        self.ctx.blend_func = moderngl.ONE, moderngl.ONE
        self.vao.render(moderngl.TRIANGLE_STRIP, instances=len(data))
        self.ctx.disable(moderngl.BLEND)
        self.ofbo.use()
        self.acc.use(0)
        self.post["uGain"].value = gain * GAIN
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


def render_video(w, h, fps, out, crf):
    n = round(sim.DUR * fps)
    r = Renderer(w, h)
    enc = encode(w, h, fps, n, out, crf)
    for i in range(n):
        enc.stdin.write(r.frame(i / fps, i).tobytes())
        if i % (fps * 5) == 0:
            print(f"  {i / fps:6.1f}s / {sim.DUR:.1f}s", flush=True)
    enc.stdin.close()
    enc.wait()
    print(f"wrote {out}  ({n} frames, {n / fps:.3f}s)")


CONTACT_T = [0.0, 0.9, 2.2, 5.0, 7.0, 9.0, 11.0, 12.8, 15.0, 18.5,
             21.8, 25.5, 30.0, 35.0, 38.0, 40.5, 44.3, 48.0, 52.0, 53.0,
             55.0, 57.5, 60.0, 62.5, 64.5, 67.4]


CONTACT_T = getattr(sim, "CONTACT_T", CONTACT_T)


def contact(times=None, path=OUT / "contact_sheet.png"):
    times = times or CONTACT_T
    w, h = 270, 480
    r = Renderer(w, h)
    cols = 13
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
        for yy in (250, band[0], band[1], sim.H - 400):
            d.line([(x, y + yy * s), (x + 10, y + yy * s)], fill=140)
        d.text((x + 4, y + h + 6), f"{t:.1f}s", fill=200, font=font)
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    print(f"wrote {path}")


def stills(times, full):
    w, h = (sim.W, sim.H) if full else (540, 960)
    r = Renderer(w, h)
    OUT.mkdir(parents=True, exist_ok=True)
    for t in times:
        p = OUT / f"still_{t:05.1f}{'_full' if full else ''}.png"
        Image.fromarray(r.frame(t)).save(p)
        print(f"wrote {p}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--contact", action="store_true")
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--stills")
    ap.add_argument("--full-res", action="store_true")
    ap.add_argument("--times")
    a = ap.parse_args()
    if a.contact:
        contact([float(x) for x in a.times.split(",")] if a.times else None)
    elif a.stills:
        stills([float(x) for x in a.stills.split(",")], a.full_res)
    elif a.preview:
        render_video(540, 960, 30, OUT / "preview_540x960.mp4", 22)
        contact()
    else:
        T = sim.TIMING
        render_video(T["width"], T["height"], T["fps"], sim.REEL / "visual.mp4", 14)
