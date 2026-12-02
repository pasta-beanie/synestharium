"""render.py: GPU renderer + encoder for reel 19.

  python3 reels/19/visual/render.py --contact          contact sheet (visual/out/contact_sheet.png)
  python3 reels/19/visual/render.py --stills 14,35     stills at preview res (--full-res for 1080x1920)
  python3 reels/19/visual/render.py --preview          540x960@30 silent preview (visual/out/)
  python3 reels/19/visual/render.py                    full: reels/19/visual.mp4

Deterministic: frame i is rendered at t = i / fps. Output is pure grey (chroma 128).
Strokes are drawn as instanced segment quads with an analytic distance falloff, summed
additively in a float buffer, then tonemapped with a filmic shoulder and a little grain.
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
GLOW = 7.0      # scene px, falloff of the soft halo
PAD = 30.0      # quad padding, scene px

SEG_VERT = """
#version 330
in vec2 corner;                 // (0..1, -1..1)
in vec4 seg;                    // ax ay bx by (scene px)
in vec2 iw;                     // intensity, half-width
in vec4 nb;                     // prev dir, next dir (zero at a polyline end = round cap)
uniform vec2 uRes;
uniform float uScale;
uniform float uPad;
out vec2 vP; flat out vec4 vSeg; flat out vec2 vIW; flat out vec4 vNb;
void main(){
  vec2 a = seg.xy, b = seg.zw;
  vec2 d = b - a; float L = length(d);
  vec2 t = L > 1e-4 ? d / L : vec2(1.0, 0.0);
  vec2 n = vec2(-t.y, t.x);
  vec2 p = mix(a - t*uPad, b + t*uPad, corner.x) + n * corner.y * uPad;
  vP = p; vSeg = seg; vIW = iw; vNb = nb;
  vec2 o = p * uScale / uRes;
  gl_Position = vec4(o.x*2.0-1.0, 1.0-o.y*2.0, 0.0, 1.0);
}
"""

SEG_FRAG = """
#version 330
in vec2 vP; flat in vec4 vSeg; flat in vec2 vIW; flat in vec4 vNb;
uniform float uScale;
uniform float uGlow;
out vec4 frag;
void main(){
  vec2 pa = vP - vSeg.xy, ba = vSeg.zw - vSeg.xy;
  float hr = dot(pa,ba)/max(dot(ba,ba),1e-6);
  // joints are split along the bisector, so each pixel is drawn by exactly one segment
  vec2 t1 = normalize(ba + vec2(1e-6, 0.0));
  if(dot(vNb.xy, vNb.xy) > 0.0){ vec2 n = normalize(vNb.xy + t1); if(dot(vP - vSeg.xy, n) < 0.0) discard; }
  if(dot(vNb.zw, vNb.zw) > 0.0){ vec2 n = normalize(t1 + vNb.zw); if(dot(vP - vSeg.zw, n) >= 0.0) discard; }
  float h = clamp(hr, 0.0, 1.0);
  float d = length(pa - ba*h);
  float px = 1.0/uScale;
  float w = vIW.y;
  float core = 1.0 - smoothstep(w - px, w + px, d);
  float glow = exp(-d/uGlow)*0.16 + exp(-d/(uGlow*0.3))*0.18;
  frag = vec4(vec3(vIW.x * (core*0.45 + glow)), 1.0);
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
        self.seg = ctx.program(vertex_shader=SEG_VERT, fragment_shader=SEG_FRAG)
        self.post = ctx.program(vertex_shader=POST_VERT, fragment_shader=POST_FRAG)
        corners = np.array([0, -1, 1, -1, 0, 1, 1, 1], dtype="f4")
        self.cbuf = ctx.buffer(corners)
        self.ibuf = ctx.buffer(reserve=4 * 10 * 200000, dynamic=True)
        self.svao = ctx.vertex_array(self.seg, [(self.cbuf, "2f", "corner"),
                                                (self.ibuf, "4f 2f 4f/i", "seg", "iw", "nb")])
        quad = np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype="f4")
        self.pvao = ctx.simple_vertex_array(self.post, ctx.buffer(quad), "pos")
        self.acc = ctx.texture((w, h), 4, dtype="f4")
        self.afbo = ctx.framebuffer(color_attachments=[self.acc])
        self.ofbo = ctx.simple_framebuffer((w, h), components=4)
        self.seg["uRes"].value = (w, h)
        self.seg["uScale"].value = self.scale
        self.seg["uPad"].value = PAD
        self.seg["uGlow"].value = GLOW
        self.post["uRes"].value = (w, h)
        self.post["uAcc"].value = 0

    def frame(self, t, fidx=0):
        strokes, gain = sim.strokes(t)
        rows = []
        for pts, inten, hw in strokes:
            a, b = pts[:-1], pts[1:]
            i = 0.5 * (inten[:-1] + inten[1:])
            # thin lines: never thinner than ~0.7 output px so preview res stays honest
            hwv = np.full(len(a), max(hw, 0.7 / self.scale))
            d = b - a
            d = d / np.maximum(np.linalg.norm(d, axis=1, keepdims=True), 1e-6)
            prv = np.zeros_like(d)
            nxt = np.zeros_like(d)
            prv[1:] = d[:-1]
            nxt[:-1] = d[1:]
            rows.append(np.column_stack([a, b, i, hwv, prv, nxt]))
        data = np.concatenate(rows).astype("f4") if rows else np.zeros((0, 10), "f4")
        if data.nbytes > self.ibuf.size:
            self.ibuf.orphan(data.nbytes)
        self.ibuf.write(data.tobytes())
        self.afbo.use()
        self.afbo.clear(0, 0, 0, 0)
        self.ctx.enable(moderngl.BLEND)
        self.ctx.blend_func = moderngl.ONE, moderngl.ONE
        self.svao.render(moderngl.TRIANGLE_STRIP, instances=len(data))
        self.ctx.disable(moderngl.BLEND)
        self.ofbo.use()
        self.acc.use(0)
        self.post["uGain"].value = gain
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


CONTACT_T = [1.5, 4.0, 9.0, 14.0, 17.8, 19.5, 24.0, 30.5, 34.0, 38.4, 43.0, 45.4,
             46.3, 48.0, 52.2, 56.0, 60.0, 63.0, 66.0, 67.4]


def contact(times=CONTACT_T, path=OUT / "contact_sheet.png"):
    w, h = 270, 480
    r = Renderer(w, h)
    cols = 10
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
    a = ap.parse_args()
    if a.contact:
        contact()
    elif a.stills:
        stills([float(x) for x in a.stills.split(",")], a.full_res)
    elif a.preview:
        render_video(540, 960, 30, OUT / "preview_540x960.mp4", 22)
        contact()
    else:
        T = sim.TIMING
        render_video(T["width"], T["height"], T["fps"], sim.REEL / "visual.mp4", 14)
