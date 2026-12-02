"""render.py: GPU renderer + encoder for reel 17.

  python3 reels/17/visual/render.py --contact          contact sheet (visual/out/contact_sheet.png)
  python3 reels/17/visual/render.py --stills 14,35     stills at preview res
  python3 reels/17/visual/render.py --preview          540x960@30 silent preview (visual/out/)
  python3 reels/17/visual/render.py                    full: reels/17/visual.mp4

Deterministic: frame i is rendered at t = i / fps. Output is pure grey (chroma 128).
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
MAX_EDGES = 64   # threads (one per transition; the walk makes ~40)
TRAIL_N = 96

VERT = """
#version 330
in vec2 pos;
void main(){ gl_Position = vec4(pos, 0.0, 1.0); }
"""

FRAG = """
#version 330
uniform vec2  uRes;        // output pixels
uniform float uScale;      // output px per scene px
uniform float uTime;
uniform vec4  uNodes[8];   // x, y, brightness, alive
uniform vec3  uPoint;      // x, y, gain
uniform int   uNE;
uniform sampler2D uEdges;  // MAX_EDGES x 2: (ax ay cx cy) (bx by weight progress)
uniform sampler2D uTrail;  // TRAIL_N x 1: (x y intensity 0)
uniform vec4  uG;          // fade_in, settle, map_gain, point_gain
uniform vec4  uHabit;      // edge index of most worn, pulse, 0, 0
uniform vec2  uCentre;
out vec4 frag;

float hash(vec3 p){ p = fract(p*0.3183099 + .1); p *= 17.0;
  return fract(p.x*p.y*p.z*(p.x+p.y+p.z)); }
float noise(vec3 x){ vec3 i=floor(x), f=fract(x); f=f*f*(3.0-2.0*f);
  return mix(mix(mix(hash(i+vec3(0,0,0)),hash(i+vec3(1,0,0)),f.x),
                 mix(hash(i+vec3(0,1,0)),hash(i+vec3(1,1,0)),f.x),f.y),
             mix(mix(hash(i+vec3(0,0,1)),hash(i+vec3(1,0,1)),f.x),
                 mix(hash(i+vec3(0,1,1)),hash(i+vec3(1,1,1)),f.x),f.y),f.z); }
float fbm(vec3 p){ float a=0.5, s=0.0; for(int i=0;i<4;i++){ s+=a*noise(p); p*=2.03; a*=0.5;} return s; }

float segd(vec2 p, vec2 a, vec2 b, out float h){
  vec2 pa=p-a, ba=b-a; h=clamp(dot(pa,ba)/max(dot(ba,ba),1e-6),0.0,1.0);
  return length(pa-ba*h);
}
vec2 bez(vec2 a, vec2 c, vec2 b, float u){ return (1.0-u)*(1.0-u)*a + 2.0*(1.0-u)*u*c + u*u*b; }

void main(){
  // scene coordinates (full-res pixels, y down)
  vec2 frag_px = vec2(gl_FragCoord.x, uRes.y - gl_FragCoord.y);
  vec2 p = frag_px / uScale;
  float px = 1.0 / uScale;              // one output pixel in scene units
  float L = 0.0;

  // faint haze: a slow field around the ring
  float r = length(p - uCentre);
  vec3 q = vec3(p * 0.0042, uTime * 0.035);
  float hz = fbm(q + vec3(fbm(q*1.7 + 3.1), fbm(q*1.7 - 2.3), 0.0) * 1.3);
  float ringmask = exp(-pow((r - 335.0) / 260.0, 2.0));
  L += 0.045 * pow(hz, 2.2) * ringmask * uG.x;

  // the log: edges
  for(int i=0;i<64;i++){
    if(i >= uNE) break;
    vec4 e0 = texelFetch(uEdges, ivec2(i,0), 0);
    vec4 e1 = texelFetch(uEdges, ivec2(i,1), 0);
    vec2 a=e0.xy, c=e0.zw, b=e1.xy; float wt=e1.z, prog=e1.w;
    // bounding reject
    vec2 lo=min(min(a,b),c)-60.0, hi=max(max(a,b),c)+60.0;
    if(any(lessThan(p,lo)) || any(greaterThan(p,hi))) continue;
    float dmin=1e9, umin=0.0;
    vec2 prev=a;
    for(int k=1;k<=20;k++){
      float u = prog*float(k)/20.0;
      vec2 cur = bez(a,c,b,u);
      float h; float d = segd(p, prev, cur, h);
      if(d<dmin){ dmin=d; umin=prog*(float(k-1)+h)/20.0; }
      prev=cur;
    }
    float w = 0.6;                                        // thread half-width, scene px
    float bright = 0.30 * wt;
    float core = 1.0 - smoothstep(w - px, w + px, dmin);
    float glow = exp(-dmin / 4.0) * 0.30;
    // silver: brighter in the middle of the stroke, fading into the nodes
    float along = smoothstep(0.0, 0.12, umin) * smoothstep(1.0, 0.86, umin) * 0.6 + 0.4;
    float hp = (abs(e1.w - 1.0) < 1e-4 && abs(texelFetch(uEdges, ivec2(i,2), 0).x - uHabit.x) < 0.5) ? uHabit.y : 0.0;
    L += (core*0.75 + glow) * bright * along * uG.z * (1.0 + 1.4*hp);
  }

  // trail of the moving thought
  vec4 t0 = texelFetch(uTrail, ivec2(0,0), 0);
  for(int k=1;k<96;k++){
    vec4 t1 = texelFetch(uTrail, ivec2(k,0), 0);
    float h; float d = segd(p, t0.xy, t1.xy, h);
    float inten = mix(t0.z, t1.z, h);
    L += inten * (exp(-d/2.2)*0.30 + exp(-d/10.0)*0.06) * uG.w;
    t0 = t1;
  }

  // nodes
  for(int i=0;i<8;i++){
    vec4 n = uNodes[i];
    if(n.z <= 0.0005) continue;
    float d = length(p - n.xy);
    float b = n.z;
    float core = 1.0 - smoothstep(6.0 - px, 6.0 + px, d);
    float halo = exp(-d/18.0)*0.45 + exp(-d/70.0)*0.12;
    float ring = exp(-pow((d - 24.0)/1.3, 2.0)) * 0.22;
    L += b * (core*0.95 + halo + ring);
  }

  // the point itself
  {
    float d = length(p - uPoint.xy);
    float core = 1.0 - smoothstep(4.5 - px, 4.5 + px, d);
    L += uPoint.z * (core + exp(-d/9.0)*0.55 + exp(-d/40.0)*0.16);
  }

  L *= uG.x * uG.y;
  // filmic shoulder, then a little grain on lit pixels only
  L = 1.0 - exp(-L * 1.25);
  float g = hash(vec3(frag_px, floor(uTime*60.0))) - 0.5;
  L += g * 0.018 * smoothstep(0.01, 0.12, L);
  L = clamp(L, 0.0, 1.0);
  frag = vec4(vec3(L), 1.0);
}
"""


class Renderer:
    def __init__(self, w, h):
        self.w, self.h = w, h
        self.ctx = moderngl.create_standalone_context()
        self.prog = self.ctx.program(vertex_shader=VERT, fragment_shader=FRAG)
        quad = np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype="f4")
        self.vao = self.ctx.simple_vertex_array(self.prog, self.ctx.buffer(quad), "pos")
        self.fbo = self.ctx.simple_framebuffer((w, h), components=4)
        self.etex = self.ctx.texture((MAX_EDGES, 3), 4, dtype="f4")
        self.ttex = self.ctx.texture((TRAIL_N, 1), 4, dtype="f4")
        for t in (self.etex, self.ttex):
            t.filter = (moderngl.NEAREST, moderngl.NEAREST)
        self.prog["uRes"].value = (w, h)
        self.prog["uScale"].value = w / sim.W
        self.prog["uCentre"].value = (sim.CX, sim.CY)
        self.prog["uEdges"].value = 0
        self.prog["uTrail"].value = 1

    def frame(self, t):
        nodes = sim.node_positions(t)
        nb = sim.node_brightness(t)
        fade, settle, map_gain, habit, point_gain = sim.globals_(t)
        edges = sim.edge_log(t, nodes)[:MAX_EDGES]
        E = np.zeros((3, MAX_EDGES, 4), dtype="f4")
        (wa, wb), _ = sim.most_worn(t)
        habit_idx = -1
        for i, (a, c, b, wt, prog, key) in enumerate(edges):
            E[0, i] = (*a, *c)
            E[1, i] = (*b, wt, prog)
            E[2, i, 0] = key[0] * sim.N + key[1]
        habit_idx = wa * sim.N + wb
        self.etex.write(E.tobytes())
        pts, inten = sim.trail(t, TRAIL_N)
        T = np.zeros((1, TRAIL_N, 4), dtype="f4")
        T[0, :, 0:2] = pts
        T[0, :, 2] = inten
        self.ttex.write(T.tobytes())
        self.prog["uNE"].value = len(edges)
        un = [(float(nodes[i, 0]), float(nodes[i, 1]), float(nb[i]), 1.0) for i in range(sim.N)]
        self.prog["uNodes"].value = un
        pp = sim.point_pos(t, nodes)
        pg = point_gain * sim.ramp(t, 0.9, 2.4)
        self.prog["uPoint"].value = (float(pp[0]), float(pp[1]), float(pg))
        self.prog["uG"].value = (fade, settle, map_gain, 1.0)
        self.prog["uHabit"].value = (float(habit_idx), float(habit), 0.0, 0.0)
        self.prog["uTime"].value = t
        self.fbo.use()
        self.etex.use(0)
        self.ttex.use(1)
        self.vao.render(moderngl.TRIANGLE_STRIP)
        buf = np.frombuffer(self.fbo.read(components=4), dtype=np.uint8).reshape(self.h, self.w, 4)
        return np.ascontiguousarray(buf[::-1, :, 0])            # grey, top row first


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
        enc.stdin.write(r.frame(i / fps).tobytes())
        if i % (fps * 5) == 0:
            print(f"  {i / fps:6.1f}s / {sim.DUR:.1f}s", flush=True)
    enc.stdin.close()
    enc.wait()
    print(f"wrote {out}  ({n} frames, {n / fps:.3f}s)")


CONTACT_T = [1.5, 6.0, 11.5, 14.1, 16.2, 19.4, 24.0, 28.2, 34.0, 38.5, 43.6, 48.5,
             54.0, 58.5, 62.3, 65.5]


def contact(times=CONTACT_T, path=OUT / "contact_sheet.png"):
    w, h = 270, 480
    r = Renderer(w, h)
    cols = 8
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
        for yy in (250, band[0], band[1], sim.H - 400):          # safe-zone ticks (sheet only)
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
