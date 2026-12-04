#!/usr/bin/env python3
"""
Shared GPU renderer + encoder for code-built reel visuals (reel 21's renderer, made shared).

A reel's visual is just its own reels/<N>/visual/sim.py; this file draws it:

    python3 reels/prod-pipeline/render_visual.py reels/<N> --contact            contact sheet
    python3 reels/prod-pipeline/render_visual.py reels/<N> --contact --times 0,4.5,9
    python3 reels/prod-pipeline/render_visual.py reels/<N> --stills 18,30       stills (540x960; --full-res for 1080x1920)
    python3 reels/prod-pipeline/render_visual.py reels/<N> --preview            540x960@30 silent preview + contact sheet
    python3 reels/prod-pipeline/render_visual.py reels/<N>                      full render: reels/<N>/visual.mp4

Previews, stills and contact sheets go to reels/<N>/visual/out/. Every run also writes
reels/<N>/visual/beats.json from sim.BEATS, which the assembler turns into soft tones.

What sim.py must provide
    W, H        full-res frame size in px (usually TIMING["width"], TIMING["height"])
    DUR         visual length in s (TIMING["visual_s"])
    TIMING      the parsed _build/timing.json
    REEL        the reel folder (Path)
    dots(t)  -> (array[N, 4] of x, y, intensity, radius in full-res px; gain)

Optional in sim.py
    lines(t) -> array[M, 6] of x0, y0, x1, y1, intensity, half-width in full-res px.
                Drawn as soft capsules with the same core + halo as dots, in the same light
                buffer: use them for strokes, filaments and connections instead of
                chains of dots. A negative half-width draws the segment with soft flat
                ends instead of round caps, so consecutive segments of a polyline tile
                without bright beads where they join (round caps overlap at every joint).
    BEATS       visual beats for sound: a list of t, or (t, strength), or (t, strength, pitch
                index into [tones] pitches_hz). Mark the moments the eye should feel: a
                shape closing, a split, a snap into symmetry.
    CONTACT_T   list of times for the contact sheet (default: about every 2.5 s)
    GLOW, PAD, GAIN   look overrides (defaults below)
    BLOOM       strength of the wide soft bloom (default 0.35; 0 = off, the v1 look)
    BLOOM_RADIUS  bloom spread in full-res px (default 28)
    MOTION_BLUR subframes per frame in the full render (default 4; 1 = off, the v1 look)
    SHUTTER     fraction of a frame the shutter is open for motion blur (default 0.5)

Deterministic: frame i is rendered at t = i / fps (motion blur samples fixed offsets around
it). Output is pure grey (chroma 128). Dots and lines are instanced quads with an analytic
core + soft halo, summed additively in a float buffer, plus a separable-Gaussian bloom,
then tonemapped with a filmic shoulder and a little grain.
"""
from __future__ import annotations

import _venv  # noqa: F401  (re-runs inside the pinned venv)
import argparse
import importlib.util
import json
import math
import subprocess
import sys
from pathlib import Path

import moderngl
import numpy as np
from PIL import Image, ImageDraw, ImageFont

GLOW = 4.0          # scene px
PAD = 14.0          # minimum quad half-size, scene px (grows with a dot's radius)
GAIN = 1.0
BLOOM = 0.35
BLOOM_RADIUS = 28.0
MOTION_BLUR = 4
SHUTTER = 0.5

PROFILE = """
float shade(float d, float w, float px, float glow, float inten){
  float core = 1.0 - smoothstep(w - px, w + px, d);
  float halo = exp(-d/glow)*0.10 + exp(-d/(glow*0.35))*0.16;
  return inten * (core*0.55 + halo);
}
"""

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
uniform float uWeight;          // 1 / motion-blur subframes
out vec4 frag;
""" + PROFILE + """
void main(){
  float px = 1.0/uScale;
  float w = max(vIR.y, 0.7*px);
  frag = vec4(vec3(uWeight * shade(length(vOff), w, px, uGlow, vIR.x)), 1.0);
}
"""

LINE_VERT = """
#version 330
in vec2 corner;                 // x along the segment (-1..1), y across
in vec4 seg;                    // x0 y0 x1 y1 (scene px)
in vec2 iw;                     // intensity, half-width (scene px)
uniform vec2 uRes;
uniform float uScale;
uniform float uPad;
uniform float uGlow;
out vec2 vP; flat out vec4 vSeg; flat out vec2 vIW;
void main(){
  vec2 a = seg.xy, b = seg.zw;
  vec2 d = b - a; float len = length(d);
  vec2 u = len > 1e-4 ? d/len : vec2(1.0, 0.0);
  vec2 n = vec2(-u.y, u.x);
  float pad = max(uPad, abs(iw.y) + 4.0*uGlow);
  vec2 mid = (a + b) * 0.5;
  vec2 p = mid + u * corner.x * (len*0.5 + pad) + n * corner.y * pad;
  vP = p; vSeg = seg; vIW = iw;
  vec2 o = p * uScale / uRes;
  gl_Position = vec4(o.x*2.0-1.0, 1.0-o.y*2.0, 0.0, 1.0);
}
"""

LINE_FRAG = """
#version 330
in vec2 vP; flat in vec4 vSeg; flat in vec2 vIW;
uniform float uScale;
uniform float uGlow;
uniform float uWeight;
out vec4 frag;
""" + PROFILE + """
void main(){
  vec2 a = vSeg.xy, b = vSeg.zw;
  vec2 ab = b - a, ap = vP - a;
  float hr = dot(ap, ab) / max(dot(ab, ab), 1e-6);
  float px = 1.0/uScale;
  float w = max(abs(vIW.y), 0.6*px);
  float wgt = 1.0;
  float h = clamp(hr, 0.0, 1.0);
  if (vIW.y < 0.0) {
    // flat ends: each end fades over ~1.5 px with a linear ramp, so consecutive segments
    // of a polyline sum to exactly 1 along the line (no beads, no gaps)
    float L = length(ab), x = hr * L, r = 1.5 * px;
    wgt = clamp(x / r + 0.5, 0.0, 1.0) - clamp((x - L) / r + 0.5, 0.0, 1.0);
    if (wgt <= 0.0) discard;
    h = hr;
  }
  float d = length(ap - ab*h);
  frag = vec4(vec3(uWeight * wgt * shade(d, w, px, uGlow, vIW.x)), 1.0);
}
"""

QUAD_VERT = """
#version 330
in vec2 pos; out vec2 uv;
void main(){ uv = pos*0.5+0.5; gl_Position = vec4(pos,0.0,1.0); }
"""

BLUR_FRAG = """
#version 330
in vec2 uv;
uniform sampler2D uSrc;
uniform vec2 uStep;             // one tap, in uv
out vec4 frag;
void main(){
  // 13-tap Gaussian, sigma ~ 3 taps
  float w[7] = float[](0.1370, 0.1290, 0.1080, 0.0802, 0.0528, 0.0308, 0.0159);
  float s = texture(uSrc, uv).r * w[0];
  for (int i = 1; i < 7; i++){
    s += texture(uSrc, uv + uStep*float(i)).r * w[i];
    s += texture(uSrc, uv - uStep*float(i)).r * w[i];
  }
  frag = vec4(s, 0.0, 0.0, 1.0);
}
"""

POST_FRAG = """
#version 330
in vec2 uv;
uniform sampler2D uAcc;
uniform sampler2D uBloom;
uniform float uBloomK;
uniform float uGain;
uniform float uFrame;
uniform vec2 uRes;
out vec4 frag;
float hash(vec3 p){ p = fract(p*0.3183099 + .1); p *= 17.0;
  return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
void main(){
  float L = (texture(uAcc, uv).r + uBloomK * texture(uBloom, uv).r) * uGain;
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
    def __init__(self, sim, w, h, subframes=1):
        self.sim = sim
        self.w, self.h = w, h
        self.scale = w / sim.W
        self.gain = getattr(sim, "GAIN", GAIN)
        self.sub = max(1, int(subframes))
        self.shutter = float(getattr(sim, "SHUTTER", SHUTTER))
        self.bloom_k = float(getattr(sim, "BLOOM", BLOOM))
        ctx = self.ctx = moderngl.create_standalone_context()
        self.dot = ctx.program(vertex_shader=DOT_VERT, fragment_shader=DOT_FRAG)
        self.line = ctx.program(vertex_shader=LINE_VERT, fragment_shader=LINE_FRAG)
        self.post = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=POST_FRAG)
        self.blur = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=BLUR_FRAG)
        corners = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype="f4"))
        self.ibuf = ctx.buffer(reserve=16 * 100000, dynamic=True)
        self.vao = ctx.vertex_array(self.dot, [(corners, "2f", "corner"), (self.ibuf, "4f/i", "dot")])
        self.lbuf = ctx.buffer(reserve=24 * 50000, dynamic=True)
        self.lvao = ctx.vertex_array(self.line, [(corners, "2f", "corner"),
                                                 (self.lbuf, "4f 2f/i", "seg", "iw")])
        quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype="f4"))
        self.pvao = ctx.simple_vertex_array(self.post, quad, "pos")
        self.bvao = ctx.simple_vertex_array(self.blur, quad, "pos")
        self.acc = ctx.texture((w, h), 4, dtype="f4")
        self.acc.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.afbo = ctx.framebuffer(color_attachments=[self.acc])
        # bloom at quarter resolution, two separable passes
        bw, bh = max(1, w // 4), max(1, h // 4)
        self.b1 = ctx.texture((bw, bh), 4, dtype="f4"); self.b1.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.b2 = ctx.texture((bw, bh), 4, dtype="f4"); self.b2.filter = (moderngl.LINEAR, moderngl.LINEAR)
        self.b1fbo = ctx.framebuffer(color_attachments=[self.b1])
        self.b2fbo = ctx.framebuffer(color_attachments=[self.b2])
        radius_px = float(getattr(sim, "BLOOM_RADIUS", BLOOM_RADIUS)) * self.scale   # output px
        tap = max(1.0, radius_px / 3.0)                      # sigma ~ 3 taps
        self.step_h = (tap / w, 0.0)
        self.step_v = (0.0, tap / h)
        self.ofbo = ctx.simple_framebuffer((w, h), components=4)
        for prog in (self.dot, self.line):
            prog["uRes"].value = (w, h)
            prog["uScale"].value = self.scale
            prog["uPad"].value = getattr(sim, "PAD", PAD)
            prog["uGlow"].value = getattr(sim, "GLOW", GLOW)
            prog["uWeight"].value = 1.0 / self.sub
        self.post["uRes"].value = (w, h)
        self.post["uAcc"].value = 0
        self.post["uBloom"].value = 1
        self.blur["uSrc"].value = 0

    def _draw(self, t):
        data, gain = self.sim.dots(t)
        data = np.asarray(data, dtype="f4").reshape(-1, 4)
        if len(data):
            if data.nbytes > self.ibuf.size:
                self.ibuf.orphan(data.nbytes)
            self.ibuf.write(data.tobytes())
            self.vao.render(moderngl.TRIANGLE_STRIP, instances=len(data))
        if hasattr(self.sim, "lines"):
            ln = np.asarray(self.sim.lines(t), dtype="f4").reshape(-1, 6)
            if len(ln):
                if ln.nbytes > self.lbuf.size:
                    self.lbuf.orphan(ln.nbytes)
                self.lbuf.write(ln.tobytes())
                self.lvao.render(moderngl.TRIANGLE_STRIP, instances=len(ln))
        return gain

    def frame(self, t, fidx=0, fps=60):
        self.afbo.use()
        self.afbo.clear(0, 0, 0, 0)
        self.ctx.enable(moderngl.BLEND)
        self.ctx.blend_func = moderngl.ONE, moderngl.ONE
        gain = None
        for k in range(self.sub):                            # motion blur: fixed offsets around t
            dt = ((k + 0.5) / self.sub - 0.5) * self.shutter / fps if self.sub > 1 else 0.0
            g = self._draw(t + dt)
            if k == self.sub // 2 or gain is None:
                gain = g
        self.ctx.disable(moderngl.BLEND)
        if self.bloom_k > 0:
            self.b1fbo.use(); self.acc.use(0)
            self.blur["uStep"].value = self.step_h
            self.bvao.render(moderngl.TRIANGLE_STRIP)
            self.b2fbo.use(); self.b1.use(0)
            self.blur["uStep"].value = self.step_v
            self.bvao.render(moderngl.TRIANGLE_STRIP)
        self.ofbo.use()
        self.acc.use(0)
        self.b2.use(1)
        self.post["uBloomK"].value = self.bloom_k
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


def render_video(sim, w, h, fps, out, crf, subframes):
    n = round(sim.DUR * fps)
    r = Renderer(sim, w, h, subframes)
    enc = encode(w, h, fps, n, out, crf)
    for i in range(n):
        enc.stdin.write(r.frame(i / fps, i, fps).tobytes())
        if i % (fps * 5) == 0:
            print(f"  {i / fps:6.1f}s / {sim.DUR:.1f}s", flush=True)
    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit("ffmpeg failed while encoding")
    print(f"wrote {out}  ({n} frames, {n / fps:.3f}s, motion blur x{subframes})")


def write_beats(sim, reel):
    """visual/beats.json from sim.BEATS, for the assembler's tones ([] if none)."""
    beats = []
    for b in getattr(sim, "BEATS", []) or []:
        b = list(b) if isinstance(b, (list, tuple)) else [b]
        beats.append([round(float(b[0]), 3)] + [x if x is None else float(x) for x in b[1:3]])
    (reel / "visual" / "beats.json").write_text(json.dumps(beats))
    return len(beats)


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
    tband = sim.TIMING.get("title_band_px")
    t_until = sim.TIMING.get("title_until_s", 0.0)
    beats = [float(b[0] if isinstance(b, (list, tuple)) else b) for b in getattr(sim, "BEATS", []) or []]
    for k, t in enumerate(times):
        im = Image.fromarray(r.frame(t))
        x, y = (k % cols) * (w + 6), (k // cols) * (h + 26)
        sheet.paste(im, (x, y))
        s = h / sim.H
        # tick marks: top UI edge, caption band, bottom UI edge
        for yy in (250, band[0], band[1], sim.H - 400):
            d.line([(x, y + yy * s), (x + 10, y + yy * s)], fill=140)
        if tband and t < t_until:                       # the title is on screen here
            for yy in tband:
                d.line([(x + w - 10, y + yy * s), (x + w, y + yy * s)], fill=200)
        mark = " *" if any(abs(t - b) < 0.25 for b in beats) else ""
        d.text((x + 4, y + h + 6), f"{t:.1f}s{mark}", fill=200, font=font)
    path = out_dir / "contact_sheet.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    print(f"wrote {path}")


def stills(sim, out_dir, times, full, subframes):
    w, h = (sim.W, sim.H) if full else (540, 960)
    r = Renderer(sim, w, h, subframes)
    out_dir.mkdir(parents=True, exist_ok=True)
    fps = sim.TIMING.get("fps", 60)
    for t in times:
        p = out_dir / f"still_{t:05.1f}{'_full' if full else ''}.png"
        Image.fromarray(r.frame(t, 0, fps)).save(p)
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
    ap.add_argument("--motion-blur", type=int, help="override subframes per frame")
    a = ap.parse_args()

    reel = a.reel.expanduser().resolve()
    sim = load_sim(reel)
    out_dir = reel / "visual" / "out"
    mb = a.motion_blur if a.motion_blur else int(getattr(sim, "MOTION_BLUR", MOTION_BLUR))
    nb = write_beats(sim, reel)
    if nb:
        print(f"  {nb} beats -> visual/beats.json")
    if a.contact:
        contact(sim, out_dir, floats(a.times) if a.times else None)
    elif a.stills:
        stills(sim, out_dir, floats(a.stills), a.full_res, mb)
    elif a.preview:
        render_video(sim, 540, 960, 30, out_dir / "preview_540x960.mp4", 22, min(mb, 2))
        contact(sim, out_dir)
    else:
        T = sim.TIMING
        render_video(sim, T["width"], T["height"], T["fps"], reel / "visual.mp4", 14, mb)


if __name__ == "__main__":
    main()
