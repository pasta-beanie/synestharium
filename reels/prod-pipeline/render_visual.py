#!/usr/bin/env python3
"""
Shared GPU renderer + encoder for code-built reel visuals (reel 21's renderer, made shared).

A reel's visual is just its own reels/<N>/visual/sim.py; this file draws it:

    python3 reels/prod-pipeline/render_visual.py reels/<N> --contact            contact sheet
    python3 reels/prod-pipeline/render_visual.py reels/<N> --contact --times 0,4.5,9
    python3 reels/prod-pipeline/render_visual.py reels/<N> --stills 18,30       stills (540x960; --full-res for 1080x1920)
    python3 reels/prod-pipeline/render_visual.py reels/<N> --preview            540x960@30 silent preview + contact sheet
    python3 reels/prod-pipeline/render_visual.py reels/<N> --contact-sheet      0/25/50/75/100% keyframes at full
                                                                                res -> reels/<N>/debug_frames/ + inspection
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
    AUDIO       (provided, not defined) per-frame envelopes of the narration and music:
                AUDIO.voice(t), AUDIO.low(t), AUDIO.hit(t), all 0..1 (see audio.py). Set
                before sim.py runs, so module-level code can use it too. Modulate gently:
                the visual must still read with the sound off.
    READOUTS(t) -> [(label, value), ...]: live numbers for the HUD ([hud] in defaults.toml,
                off by default), e.g. [("coupling", k), ("phase", "locked")].
    BEATS       visual beats for sound: a list of t, or (t, strength), or (t, strength, pitch
                index into [tones] pitches_hz). Mark the moments the eye should feel: a
                shape closing, a split, a snap into symmetry.
    CONTACT_T   list of times for the contact sheet (default: about every 2.5 s)
    GLOW, PAD, GAIN   look overrides (defaults below)
    BLOOM       strength of the wide soft bloom (default 0.35; 0 = off, the v1 look)
    BLOOM_RADIUS  bloom spread in full-res px (default 28)
    MOTION_BLUR subframes per frame in the full render (default 4; 1 = off, the v1 look)
    SHUTTER     fraction of a frame the shutter is open for motion blur (default 0.5;
                1.0 in v3 with trails, so the streaks of consecutive frames join up)
    LOOK        "v3" (default: the HDR monochrome core described below) or "v2": the
                previous look (8-bit additive light, Gaussian bloom, pure black).
    LOOK_PARAMS dict of v3 knobs, overriding V3_DEFAULTS (see there). v3 only.

The v3 look (default; LOOK = "v2" or --look v2 for the old one)
    Sim intensities map to linear light as exposure x I^intensity_gamma (1.5 x I^1.8 by
    default, so sims written for v2 land on the value budget): I ~0.1-0.2 substrate
    (light 0.02-0.08), 0.3-0.5 secondary structure (0.17-0.44), 0.7-0.9 hero geometry
    (0.8-1.25), 1.0-2.0+ energy peaks (1.5-5). Light accumulates in an
    R16F buffer; light above BLOOM threshold feeds a 5-level dual-Kawase bloom (tight core +
    wide haze); then a soft vignette, a filmic shoulder (highlights roll into silver-white,
    never a hard clip), a neutral obsidian floor (never pure black), sRGB encoding, and
    animated blue-noise grain everywhere (it dithers the dark gradients against banding).

Depth (any look): dots(t) may return a 5th column z, and lines(t) a 7th (z for both ends)
    or 7th and 8th (z0, z1), in scene px from the focal plane, + further away. With
    LOOK_PARAMS fog / size_fog, light falls off as exp(-fog*z) and size and glow as
    exp(-size_fog*z) (clamped to depth_max in front), so near geometry is bright and full,
    far geometry recedes into charcoal.

Phosphor trails (v3): LOOK_PARAMS trail_s > 0 keeps an afterimage of moving light that
    halves every trail_s seconds (fast particles, Lissajous heads, waveforms leave decaying
    streaks; still geometry is unchanged). Frames rendered out of order are warmed up from
    the frames before them, so contact sheets and stills match the video. v3 does it per pixel (along a line too); v2 folds
    it into intensity and radius on the CPU.

Motion: motion.py (next to this file, importable from any sim) has the easing curves, smooth
keyframe Tracks (no dead stop at every key), pre-integrated critically damped Springs, drift,
and spring-driven Camera2D / Camera3D (Camera3D.project gives the depth column above).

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

import audio  # noqa: E402  (AUDIO envelopes for sims)
import contact_sheet as CS  # noqa: E402  (keyframe sheets + self-inspection)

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

# ----------------------------------------------------------------------------- v3 look

V3_DEFAULTS = {
    "exposure": 1.5,         # scene light multiplier (after the sim's own gain)
    "halo": 0.5,             # per-dot halo strength (the bloom carries the wide glow)
    "intensity_gamma": 1.8,  # sim intensity -> linear light as I^gamma: 1.8 keeps dim
                             # substrate dark and lets heroes and peaks reach the bloom
    "bloom": 0.6,            # bloom strength
    "bloom_threshold": 0.95, # light above this (linear) blooms
    "bloom_knee": 0.5,       # soft knee around the threshold
    "bloom_levels": 5,       # mip levels: more = wider haze
    "shoulder": 0.6,         # linear value where highlights start rolling off
    "floor": 0.003,          # linear black floor (neutral #0A0A0A)
    "haze": 0.0,             # linear brightness of a radial substrate glow at the focal point
    "haze_radius": 0.45,     # its falloff radius, in frame heights
    "focal": None,           # (x, y) full-res px for the haze; default: frame centre
    "fog": 0.0,              # depth fog: light x exp(-fog * z), z in scene px (+ = further)
    "size_fog": 0.0,         # size and glow x exp(-size_fog * z)
    "depth_max": 3.0,        # most a point in front of the focal plane (z < 0) can grow by
    "vignette": 0.15,        # how much the corners darken
    "grain": 0.008,          # +- grain amplitude, display units
    "trail_s": 0.0,          # phosphor persistence: half-life of an afterimage in s (0 = off)
    "trail_strength": 1.0,   # how bright trails are next to the live image (0..1)
}

V3_PROFILE = """
uniform float uHalo;
uniform float uIGamma;
float shade(float d, float w, float px, float glow, float inten){
  float core = 1.0 - smoothstep(w - px, w + px, d);
  float halo = exp(-d/glow)*0.10 + exp(-d/(glow*0.35))*0.16;
  return pow(max(inten, 0.0), uIGamma) * (core*0.55 + halo*uHalo);
}
"""

# Depth cues: a dot or line end at depth z (scene px, + is further away, 0 = focal plane)
# has its light scaled by exp(-uFogK*z) and its size and glow by exp(-uSizeK*z), each
# clamped to uDepthMax for things in front of the focal plane.
V3_DEPTH = """
uniform float uFogK;
uniform float uSizeK;
uniform float uDepthMax;
float fogf(float z){ return clamp(exp(-uFogK*z), 0.0, uDepthMax); }
float sizef(float z){ return clamp(exp(-uSizeK*z), 0.0, uDepthMax); }
"""

V3_DOT_VERT = """
#version 330
in vec2 corner;
in vec4 dot;                    // x y intensity radius (scene px)
in float dz;                    // depth (scene px)
uniform vec2 uRes;
uniform float uScale;
uniform float uPad;
uniform float uGlow;
out vec2 vOff; flat out vec4 vIRGF;
""" + V3_DEPTH + """
void main(){
  float fs = sizef(dz);
  float r = dot.w * fs, g = uGlow * fs;
  float pad = max(uPad * fs, r + 4.0*g);
  vec2 p = dot.xy + corner * pad;
  vOff = corner * pad; vIRGF = vec4(dot.z, r, g, fogf(dz));
  vec2 o = p * uScale / uRes;
  gl_Position = vec4(o.x*2.0-1.0, 1.0-o.y*2.0, 0.0, 1.0);
}
"""

V3_DOT_FRAG = """
#version 330
in vec2 vOff; flat in vec4 vIRGF;
uniform float uScale;
uniform float uWeight;
out vec4 frag;
""" + V3_PROFILE + """
void main(){
  float px = 1.0/uScale;
  float w = max(vIRGF.y, 0.7*px);
  frag = vec4(vec3(uWeight * vIRGF.w * shade(length(vOff), w, px, max(vIRGF.z, 0.25*px), vIRGF.x)), 1.0);
}
"""

V3_LINE_VERT = """
#version 330
in vec2 corner;
in vec4 seg;                    // x0 y0 x1 y1 (scene px)
in vec2 iw;                     // intensity, half-width (scene px)
in vec2 zz;                     // depth at each end (scene px)
uniform vec2 uRes;
uniform float uScale;
uniform float uPad;
uniform float uGlow;
out vec2 vP; flat out vec4 vSeg; flat out vec2 vIW; flat out vec4 vF;
""" + V3_DEPTH + """
void main(){
  vec2 a = seg.xy, b = seg.zw;
  vec2 d = b - a; float len = length(d);
  vec2 u = len > 1e-4 ? d/len : vec2(1.0, 0.0);
  vec2 n = vec2(-u.y, u.x);
  float s0 = sizef(zz.x), s1 = sizef(zz.y), sm = max(s0, s1);
  float pad = max(uPad * sm, abs(iw.y) * sm + 4.0*uGlow*sm);
  vec2 mid = (a + b) * 0.5;
  vec2 p = mid + u * corner.x * (len*0.5 + pad) + n * corner.y * pad;
  vP = p; vSeg = seg; vIW = iw; vF = vec4(fogf(zz.x), fogf(zz.y), s0, s1);
  vec2 o = p * uScale / uRes;
  gl_Position = vec4(o.x*2.0-1.0, 1.0-o.y*2.0, 0.0, 1.0);
}
"""

V3_LINE_FRAG = """
#version 330
in vec2 vP; flat in vec4 vSeg; flat in vec2 vIW; flat in vec4 vF;
uniform float uScale;
uniform float uGlow;
uniform float uWeight;
out vec4 frag;
""" + V3_PROFILE + """
void main(){
  vec2 a = vSeg.xy, b = vSeg.zw;
  vec2 ab = b - a, ap = vP - a;
  float hr = dot(ap, ab) / max(dot(ab, ab), 1e-6);
  float px = 1.0/uScale;
  float h = clamp(hr, 0.0, 1.0);
  float wgt = 1.0;
  if (vIW.y < 0.0) {
    // flat ends (as in v2): each end fades over ~1.5 px, so consecutive segments of a
    // polyline sum to exactly 1 along the line (no beads, no gaps)
    float L = length(ab), x = hr * L, r = 1.5 * px;
    wgt = clamp(x / r + 0.5, 0.0, 1.0) - clamp((x - L) / r + 0.5, 0.0, 1.0);
    if (wgt <= 0.0) discard;
    h = hr;
  }
  float d = length(ap - ab*h);
  float hz = clamp(hr, 0.0, 1.0);
  float fl = mix(vF.x, vF.y, hz), fs = mix(vF.z, vF.w, hz);
  float w = max(abs(vIW.y) * fs, 0.6*px);
  frag = vec4(vec3(uWeight * wgt * fl * shade(d, w, px, max(uGlow * fs, 0.25*px), vIW.x)), 1.0);
}
"""

V3_PREFILTER_FRAG = """
#version 330
in vec2 uv;
uniform sampler2D uSrc;
uniform vec2 uTexel;            // source texel, in uv
uniform float uExpo;
uniform float uThresh;
uniform float uKnee;
out float frag;
float pf(float L){
  L *= uExpo;
  float s = clamp(L - uThresh + uKnee, 0.0, 2.0*uKnee);
  s = s*s / (4.0*uKnee + 1e-5);
  return max(s, L - uThresh);
}
void main(){
  vec2 o = uTexel;
  float c = pf(texture(uSrc, uv).r) * 4.0;
  c += pf(texture(uSrc, uv + vec2(-o.x, -o.y)).r) + pf(texture(uSrc, uv + vec2(o.x, -o.y)).r);
  c += pf(texture(uSrc, uv + vec2(-o.x,  o.y)).r) + pf(texture(uSrc, uv + vec2(o.x,  o.y)).r);
  frag = c / 8.0;
}
"""

V3_DOWN_FRAG = """
#version 330
in vec2 uv;
uniform sampler2D uSrc;
uniform vec2 uTexel;
out float frag;
void main(){
  vec2 o = uTexel;
  float c = texture(uSrc, uv).r * 4.0;
  c += texture(uSrc, uv + vec2(-o.x, -o.y)).r + texture(uSrc, uv + vec2(o.x, -o.y)).r;
  c += texture(uSrc, uv + vec2(-o.x,  o.y)).r + texture(uSrc, uv + vec2(o.x,  o.y)).r;
  frag = c / 8.0;
}
"""

V3_UP_FRAG = """
#version 330
in vec2 uv;
uniform sampler2D uSrc;         // the coarser level, being upsampled
uniform sampler2D uAdd;         // this level's downsample
uniform vec2 uTexel;            // coarser texel, in uv
out float frag;
void main(){
  vec2 o = uTexel;
  float c = texture(uSrc, uv + vec2(-2.0*o.x, 0.0)).r + texture(uSrc, uv + vec2(2.0*o.x, 0.0)).r;
  c += texture(uSrc, uv + vec2(0.0, -2.0*o.y)).r + texture(uSrc, uv + vec2(0.0, 2.0*o.y)).r;
  c += 2.0*(texture(uSrc, uv + vec2(-o.x, -o.y)).r + texture(uSrc, uv + vec2(o.x, -o.y)).r);
  c += 2.0*(texture(uSrc, uv + vec2(-o.x,  o.y)).r + texture(uSrc, uv + vec2(o.x,  o.y)).r);
  frag = c / 12.0 + texture(uAdd, uv).r;
}
"""

V3_TRAIL_FRAG = """
#version 330
in vec2 uv;
uniform sampler2D uCur;         // this frame's light
uniform sampler2D uPrev;        // the persistence history
uniform float uDecay;           // per frame
uniform float uStrength;
layout(location = 0) out float hist;
layout(location = 1) out float scene;
void main(){
  ivec2 p = ivec2(gl_FragCoord.xy);
  float c = texelFetch(uCur, p, 0).r;
  float h = max(c, texelFetch(uPrev, p, 0).r * uDecay);   // phosphor: holds the peak, decays
  hist = h;
  scene = c + uStrength * (h - c);
}
"""

V3_POST_FRAG = """
#version 330
in vec2 uv;
uniform sampler2D uAcc;
uniform sampler2D uBloom;
uniform float uBloomK;          // already divided by the number of levels
uniform float uExpo;
uniform float uShoulder;
uniform float uFloor;
uniform float uHaze;
uniform float uHazeR;           // frame heights
uniform vec2 uFocal;            // output px, y down
uniform float uVig;
uniform float uGrain;
uniform uint uFrame;
uniform vec2 uRes;
out float frag;
uint pcg(uint v){
  uint s = v * 747796405u + 2891336453u;
  uint w = ((s >> ((s >> 28u) + 4u)) ^ s) * 277803737u;
  return (w >> 22u) ^ w;
}
float ign(vec2 p){ return fract(52.9829189 * fract(dot(p, vec2(0.06711056, 0.00583715)))); }
void main(){
  vec2 px = vec2(uv.x, 1.0 - uv.y) * uRes;                 // y down, like the sims
  float L = texture(uAcc, uv).r * uExpo + uBloomK * texture(uBloom, uv).r;
  L += uHaze * (1.0 - smoothstep(0.0, uHazeR * uRes.y, distance(px, uFocal)));
  vec2 q = (uv - 0.5) * vec2(uRes.x / uRes.y, 1.0) * 2.0;
  L *= 1.0 - uVig * smoothstep(0.35, 1.25, length(q));
  float k = uShoulder;                                      // filmic shoulder: C1, asymptote 1
  float y = L < k ? L : k + (1.0 - k) * (1.0 - exp(-(L - k) / (1.0 - k)));
  y = uFloor + (1.0 - uFloor) * max(y, 0.0);
  y = y <= 0.0031308 ? 12.92 * y : 1.055 * pow(y, 1.0/2.4) - 0.055;   // sRGB
  vec2 off = vec2(float(pcg(uFrame) & 4095u), float(pcg(uFrame + 7919u) & 4095u));
  float n = ign(gl_FragCoord.xy + off) + ign(gl_FragCoord.xy + off.yx + vec2(37.0, 113.0)) - 1.0;
  frag = clamp(y + n * uGrain, 0.0, 1.0);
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
    sim.AUDIO = audio.for_reel(reel)
    sys.modules["sim"] = sim
    spec.loader.exec_module(sim)
    for name in ("W", "H", "DUR", "TIMING", "dots"):
        if not hasattr(sim, name):
            sys.exit(f"{path} must define {name} (see render_visual.py's docstring)")
    return sim


def look_of(sim, look=None):
    """The look to draw sim with: an explicit override, else sim.LOOK, else "v3"."""
    lk = (look or getattr(sim, "LOOK", "v3") or "v3").lower()
    if lk not in ("v2", "v3"):
        sys.exit(f"Unknown LOOK {lk!r} (v2 or v3)")
    return lk


def v3_params(sim, extra=None):
    p = dict(V3_DEFAULTS)
    for src in (getattr(sim, "LOOK_PARAMS", None) or {}, extra or {}):
        for k, v in src.items():
            if k not in V3_DEFAULTS:
                sys.exit(f"Unknown v3 look parameter {k!r} (known: {', '.join(V3_DEFAULTS)})")
            p[k] = v
    return p


class Renderer:
    def __init__(self, sim, w, h, subframes=1, look=None, look_params=None, deep=False):
        """deep (v3 only): frames come back as uint16 (0-65535) from a 16-bit output
        target, for the 10-bit intermediate; otherwise uint8."""
        self.sim = sim
        self.w, self.h = w, h
        self.scale = w / sim.W
        self.gain = getattr(sim, "GAIN", GAIN)
        self.sub = max(1, int(subframes))
        self.shutter = float(getattr(sim, "SHUTTER", SHUTTER))
        self.look = look_of(sim, look)
        self.deep = bool(deep) and self.look == "v3"
        if (self.look == "v3" and not hasattr(sim, "SHUTTER")
                and float(v3_params(sim, look_params)["trail_s"]) > 0):
            self.shutter = 1.0     # trails: an open shutter makes consecutive frames' streaks join
        ctx = self.ctx = moderngl.create_standalone_context()
        if self.look == "v3":
            self.p = v3_params(sim, look_params)
            self.dot = ctx.program(vertex_shader=V3_DOT_VERT, fragment_shader=V3_DOT_FRAG)
            self.line = ctx.program(vertex_shader=V3_LINE_VERT, fragment_shader=V3_LINE_FRAG)
        else:
            self.dot = ctx.program(vertex_shader=DOT_VERT, fragment_shader=DOT_FRAG)
            self.line = ctx.program(vertex_shader=LINE_VERT, fragment_shader=LINE_FRAG)
        corners = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype="f4"))
        v3 = self.look == "v3"
        self.dcols, self.lcols = (5, 8) if v3 else (4, 6)          # v3 carries depth
        self.ibuf = ctx.buffer(reserve=4 * self.dcols * 100000, dynamic=True)
        self.lbuf = ctx.buffer(reserve=4 * self.lcols * 50000, dynamic=True)
        if v3:
            self.vao = ctx.vertex_array(self.dot, [(corners, "2f", "corner"),
                                                   (self.ibuf, "4f 1f/i", "dot", "dz")])
            self.lvao = ctx.vertex_array(self.line, [(corners, "2f", "corner"),
                                                     (self.lbuf, "4f 2f 2f/i", "seg", "iw", "zz")])
        else:
            self.vao = ctx.vertex_array(self.dot, [(corners, "2f", "corner"), (self.ibuf, "4f/i", "dot")])
            self.lvao = ctx.vertex_array(self.line, [(corners, "2f", "corner"),
                                                     (self.lbuf, "4f 2f/i", "seg", "iw")])
        self.quad = ctx.buffer(np.array([-1, -1, 1, -1, -1, 1, 1, 1], dtype="f4"))
        # grey output, read back as one channel: 8-bit, or 16-bit for the 10-bit intermediate
        self.otex = ctx.texture((w, h), 1, dtype="nu2") if self.deep else ctx.texture((w, h), 1)
        self.ofbo = ctx.framebuffer(color_attachments=[self.otex])
        for prog in (self.dot, self.line):
            prog["uRes"].value = (w, h)
            prog["uScale"].value = self.scale
            prog["uPad"].value = getattr(sim, "PAD", PAD)
            prog["uGlow"].value = getattr(sim, "GLOW", GLOW)
            prog["uWeight"].value = 1.0 / self.sub
        if self.look == "v3":
            self._init_v3()
        else:
            self._init_v2()

    # ---- v2: the look reels 17-42 were made with (unchanged)
    def _init_v2(self):
        ctx, w, h, sim = self.ctx, self.w, self.h, self.sim
        self.bloom_k = float(getattr(sim, "BLOOM", BLOOM))
        self.post = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=POST_FRAG)
        self.blur = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=BLUR_FRAG)
        self.pvao = ctx.simple_vertex_array(self.post, self.quad, "pos")
        self.bvao = ctx.simple_vertex_array(self.blur, self.quad, "pos")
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
        self.post["uRes"].value = (w, h)
        self.post["uAcc"].value = 0
        self.post["uBloom"].value = 1
        self.blur["uSrc"].value = 0

    # ---- v3: HDR monochrome core
    def _init_v3(self):
        ctx, w, h, p = self.ctx, self.w, self.h, self.p
        lin = (moderngl.LINEAR, moderngl.LINEAR)
        for prog in (self.dot, self.line):
            prog["uHalo"].value = float(p["halo"])
            prog["uIGamma"].value = float(p["intensity_gamma"])
            prog["uFogK"].value = float(p["fog"])
            prog["uSizeK"].value = float(p["size_fog"])
            prog["uDepthMax"].value = float(p["depth_max"])
        self.acc = ctx.texture((w, h), 1, dtype="f2")
        self.acc.filter = lin
        self.acc.repeat_x = self.acc.repeat_y = False
        self.afbo = ctx.framebuffer(color_attachments=[self.acc])
        self.scene_tex = self.acc
        self.trail_s = max(0.0, float(p["trail_s"]))
        if self.trail_s > 0:
            # ping-pong history + the composited scene, written together (two attachments)
            self.trail = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=V3_TRAIL_FRAG)
            self.tvao = ctx.simple_vertex_array(self.trail, self.quad, "pos")
            self.trail["uCur"].value = 0
            self.trail["uPrev"].value = 1
            self.trail["uStrength"].value = float(p["trail_strength"])
            self.hist = [ctx.texture((w, h), 1, dtype="f2") for _ in range(2)]
            self.scene_tex = ctx.texture((w, h), 1, dtype="f2")
            for t in self.hist + [self.scene_tex]:
                t.filter = lin
                t.repeat_x = t.repeat_y = False
            self.tfbo = [ctx.framebuffer(color_attachments=[hh, self.scene_tex]) for hh in self.hist]
            self.hi = 0                      # index of the current history
            self.hist_t = self.hist_fps = None
        self.pre = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=V3_PREFILTER_FRAG)
        self.down = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=V3_DOWN_FRAG)
        self.up = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=V3_UP_FRAG)
        self.post = ctx.program(vertex_shader=QUAD_VERT, fragment_shader=V3_POST_FRAG)
        self.prevao = ctx.simple_vertex_array(self.pre, self.quad, "pos")
        self.dvao = ctx.simple_vertex_array(self.down, self.quad, "pos")
        self.uvao = ctx.simple_vertex_array(self.up, self.quad, "pos")
        self.pvao = ctx.simple_vertex_array(self.post, self.quad, "pos")
        # mip chain: level k is (w, h) / 2^(k+1); d = downsamples, u = upsample sums
        self.levels = max(1, int(p["bloom_levels"]))
        self.d, self.u = [], []
        for k in range(self.levels):
            sz = (max(1, w >> (k + 1)), max(1, h >> (k + 1)))
            for lst in (self.d, self.u):
                t = ctx.texture(sz, 1, dtype="f2"); t.filter = lin
                t.repeat_x = t.repeat_y = False
                lst.append((t, ctx.framebuffer(color_attachments=[t])))
        self.pre["uSrc"].value = 0
        self.down["uSrc"].value = 0
        self.up["uSrc"].value = 0
        self.up["uAdd"].value = 1
        self.pre["uThresh"].value = float(p["bloom_threshold"])
        self.pre["uKnee"].value = max(1e-3, float(p["bloom_knee"]))
        po = self.post
        po["uAcc"].value = 0
        po["uBloom"].value = 1
        po["uRes"].value = (w, h)
        po["uBloomK"].value = float(p["bloom"]) / self.levels
        po["uShoulder"].value = min(0.95, max(0.05, float(p["shoulder"])))
        po["uFloor"].value = float(p["floor"])
        po["uHaze"].value = float(p["haze"])
        po["uHazeR"].value = max(1e-3, float(p["haze_radius"]))
        fx, fy = p["focal"] or (self.sim.W / 2, self.sim.H / 2)
        po["uFocal"].value = (fx * self.scale, fy * self.scale)
        po["uVig"].value = float(p["vignette"])
        po["uGrain"].value = float(p["grain"])

    def _draw(self, t):
        data, gain = self.sim.dots(t)
        data = self._cols(data, 4, self.dcols, "dots")
        if len(data):
            if data.nbytes > self.ibuf.size:
                self.ibuf.orphan(data.nbytes)
            self.ibuf.write(data.tobytes())
            self.vao.render(moderngl.TRIANGLE_STRIP, instances=len(data))
        if hasattr(self.sim, "lines"):
            ln = self._cols(self.sim.lines(t), 6, self.lcols, "lines")
            if len(ln):
                if ln.nbytes > self.lbuf.size:
                    self.lbuf.orphan(ln.nbytes)
                self.lbuf.write(ln.tobytes())
                self.lvao.render(moderngl.TRIANGLE_STRIP, instances=len(ln))
        return gain

    def _cols(self, a, base, want, what):
        """Instance data with or without depth, in the layout this look's shaders take.

        dots: x y I r [z]; lines: x0 y0 x1 y1 I hw [z | z0 z1]. v3 gets depth (0 when
        absent); v2 drops it, after applying the v3 fog defaults on the CPU (light and size
        only), so a sim written with depth still draws there.
        """
        a = np.asarray(a, dtype="f4")
        a = a.reshape(-1, base) if a.ndim < 2 else a
        n = a.shape[1]
        if n not in ((4, 5) if base == 4 else (6, 7, 8)):
            sys.exit(f"{what}(t) must return {base} columns, or {base} plus depth (got {n})")
        if n == want:
            return np.ascontiguousarray(a)
        if want > base:                                      # v3: add or widen depth
            z = np.zeros((len(a), want - base), "f4")
            if n > base:
                z[:] = a[:, base:base + 1] if n == base + 1 else a[:, base:]
            return np.ascontiguousarray(np.hstack([a[:, :base], z]))
        z = a[:, base:].mean(axis=1) if n > base else 0.0    # v2: fold depth in on the CPU
        p = v3_params(self.sim)
        out = a[:, :base].copy()
        k = 2 if base == 4 else 4
        out[:, k] *= np.clip(np.exp(-float(p["fog"]) * z), 0, float(p["depth_max"]))
        out[:, k + 1] *= np.clip(np.exp(-float(p["size_fog"]) * z), 0, float(p["depth_max"]))
        return out

    def _accumulate(self, t, fps):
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
        return gain

    def frame(self, t, fidx=0, fps=60):
        """The frame at time t as an (h, w) uint8 grey array."""
        # Make this renderer's context current: with several renderers alive (youtube.py's
        # chapter crossfades), GL calls otherwise go to whichever context was created last.
        with self.ctx:
            if self.look == "v3" and self.trail_s > 0:
                gain = self._trail_frame(t, fps)
            else:
                gain = self._accumulate(t, fps)
            if self.look == "v3":
                self._post_v3(gain * self.gain * float(self.p["exposure"]), fidx)
            else:
                self._post_v2(gain, fidx)
            return self._read()

    def _read(self):
        if self.deep:
            buf = np.frombuffer(self.ofbo.read(components=1, alignment=1, dtype="nu2"), dtype=np.uint16)
        else:
            buf = np.frombuffer(self.ofbo.read(components=1, alignment=1), dtype=np.uint8)
        return np.ascontiguousarray(buf.reshape(self.h, self.w)[::-1])

    # ---- linear light in and out (v3): for blending scenes before tone mapping
    def light(self, t, fidx=0, fps=60):
        """Frame t's exposed linear light (trails included, before bloom and tone mapping)
        as an (h, w) float32 array, top row first. v3 only."""
        if self.look != "v3":
            raise RuntimeError("Renderer.light() needs the v3 look")
        with self.ctx:
            gain = self._trail_frame(t, fps) if self.trail_s > 0 else self._accumulate(t, fps)
            raw = np.frombuffer(self.scene_tex.read(alignment=1), dtype=np.float16)
        expo = gain * self.gain * float(self.p["exposure"])
        return raw.reshape(self.h, self.w)[::-1].astype(np.float32) * np.float32(expo)

    def frame_from_light(self, L, fidx=0):
        """Bloom, tone-map and grade a linear light image (as from light(), e.g. a blend of
        two scenes) with this renderer's look; returns the (h, w) uint8 frame. v3 only."""
        if self.look != "v3":
            raise RuntimeError("Renderer.frame_from_light() needs the v3 look")
        L = np.ascontiguousarray(np.asarray(L, dtype=np.float16)[::-1])
        with self.ctx:
            if getattr(self, "mix_tex", None) is None:
                self.mix_tex = self.ctx.texture((self.w, self.h), 1, dtype="f2")
                self.mix_tex.filter = (moderngl.LINEAR, moderngl.LINEAR)
                self.mix_tex.repeat_x = self.mix_tex.repeat_y = False
            self.mix_tex.write(L.tobytes(), alignment=1)
            self._post_v3(1.0, fidx, src=self.mix_tex)
            return self._read()

    # ---- phosphor trails (v3): stateful, so frames out of order are warmed up
    def _trail_step(self, t, fps):
        gain = self._accumulate(t, fps)
        nxt = 1 - self.hi
        self.tfbo[nxt].use()
        self.acc.use(0)
        self.hist[self.hi].use(1)
        self.trail["uDecay"].value = 0.5 ** (1.0 / (self.trail_s * fps))
        self.tvao.render(moderngl.TRIANGLE_STRIP)
        self.hi = nxt
        return gain

    def _trail_frame(self, t, fps):
        """Draw frame t with its trail. Consecutive frames (t = previous + 1/fps) carry the
        history on; any other t (contact sheets, stills, a segment starting mid-video)
        clears it and replays the frames before t until older light is under 1/1024, so a
        frame looks the same however it was reached."""
        step = 1.0 / fps
        if not (self.hist_t is not None and self.hist_fps == fps
                and abs(t - self.hist_t - step) < 1e-6):
            for fbo in self.tfbo:
                fbo.clear(0, 0, 0, 0)
            n = math.ceil(10 * self.trail_s * fps)          # 10 half-lives
            n = min(n, int(4 * fps))                         # at most 4 s of replay
            if t >= 0:
                n = min(n, int(math.floor(t * fps + 1e-6)))  # nothing before the start
            for k in range(n, 0, -1):
                self._trail_step(t - k * step, fps)
        gain = self._trail_step(t, fps)
        self.hist_t, self.hist_fps = t, fps
        return gain

    def _post_v2(self, gain, fidx):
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

    def _post_v3(self, expo, fidx, src=None):
        scene = src if src is not None else self.scene_tex
        bloom = float(self.p["bloom"]) > 0
        if bloom:
            src = scene
            for k, (tex, fbo) in enumerate(self.d):          # threshold + dual-Kawase down
                fbo.use(); src.use(0)
                prog, vao = (self.pre, self.prevao) if k == 0 else (self.down, self.dvao)
                prog["uTexel"].value = (1.0 / src.width, 1.0 / src.height)
                if k == 0:
                    prog["uExpo"].value = expo
                vao.render(moderngl.TRIANGLE_STRIP)
                src = tex
            src = self.d[-1][0]                              # up: u_k = up(u_k+1) + d_k
            for k in range(self.levels - 2, -1, -1):
                tex, fbo = self.u[k]
                fbo.use(); src.use(0); self.d[k][0].use(1)
                self.up["uTexel"].value = (1.0 / src.width, 1.0 / src.height)
                self.uvao.render(moderngl.TRIANGLE_STRIP)
                src = tex
            self.bloom_tex = src
        self.ofbo.use()
        scene.use(0)
        (self.bloom_tex if bloom else scene).use(1)
        self.post["uBloomK"].value = (float(self.p["bloom"]) / self.levels) if bloom else 0.0
        self.post["uExpo"].value = expo
        self.post["uFrame"].value = int(fidx) & 0xFFFFFFFF
        self.pvao.render(moderngl.TRIANGLE_STRIP)

    def release(self):
        """Free every GL object with the context (textures, FBOs, buffers, programs)."""
        if self.ctx is not None:
            self.ctx.release()
            self.ctx = None


CRF_10BIT = 10        # near-lossless 10-bit intermediate (v3 full renders)


def encode(w, h, fps, frames, out, crf, deep=False):
    """An ffmpeg encoder reading grey frames on stdin: uint8 -> 8-bit yuv420p, or (deep)
    uint16 -> 10-bit yuv420p10le, so v3's gradients and grain survive to the assembler."""
    out.parent.mkdir(parents=True, exist_ok=True)
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "gray16le" if deep else "gray",
           "-s", f"{w}x{h}", "-r", str(fps), "-i", "-", "-frames:v", str(frames), "-c:v", "libx264",
           "-preset", "slow", "-crf", str(crf)] + (["-tune", "grain"] if deep else []) + \
          ["-pix_fmt", "yuv420p10le" if deep else "yuv420p", "-an", "-movflags", "+faststart", str(out)]
    return subprocess.Popen(cmd, stdin=subprocess.PIPE)


def render_video(sim, w, h, fps, out, crf, subframes, deep=False):
    n = round(sim.DUR * fps)
    r = Renderer(sim, w, h, subframes, deep=deep)
    enc = encode(w, h, fps, n, out, crf, r.deep)
    try:
        for i in range(n):
            enc.stdin.write(r.frame(i / fps, i, fps).tobytes())
            if i % (fps * 5) == 0:
                print(f"  {i / fps:6.1f}s / {sim.DUR:.1f}s", flush=True)
    finally:
        r.release()
    enc.stdin.close()
    if enc.wait() != 0:
        sys.exit("ffmpeg failed while encoding")
    print(f"wrote {out}  ({n} frames, {n / fps:.3f}s, motion blur x{subframes}"
          f"{', 10-bit' if r.deep else ''})")


def write_readouts(sim, reel, fps=4):
    """visual/readouts.json from sim.READOUTS(t), for the HUD ([hud] in defaults.toml)."""
    p = reel / "visual" / "readouts.json"
    if not hasattr(sim, "READOUTS"):
        p.unlink(missing_ok=True)
        return 0
    import hud
    s = hud.sample_readouts(sim.READOUTS, 0.0, float(sim.DUR), fps)
    hud.write_readouts(p, s, fps)
    return len(s)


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
    path = out_dir / f"contact_sheet{look_tag(sim)}.png"
    path.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(path)
    print(f"wrote {path}")


def keyframe_sheet(sim, reel, subframes):
    """--contact-sheet: five full-res keyframes (0/25/50/75/100 %) with the full render's
    motion blur into reel/debug_frames/, a labelled grid and inspect.json (see
    contact_sheet.py for what is measured)."""
    T = sim.TIMING
    fps = int(T.get("fps", 60))
    r = Renderer(sim, sim.W, sim.H, subframes)
    frames = []
    try:
        for pct, t in zip(CS.PCTS, CS.keyframe_times(0.0, sim.DUR, fps)):
            i = round(t * fps)
            img = r.frame(i / fps, i, fps)
            frames.append((pct, i / fps, img, CS.inspect(img, {**T, "height": sim.H}, i / fps, 1.0, look_of(sim))))
    finally:
        r.release()
    return CS.save(reel / "debug_frames", [(f"{reel.name} ({look_of(sim)})", frames)],
                   {**T, "height": sim.H}, f"contact_sheet{look_tag(sim)}.png")


def stills(sim, out_dir, times, full, subframes):
    w, h = (sim.W, sim.H) if full else (540, 960)
    r = Renderer(sim, w, h, subframes)
    out_dir.mkdir(parents=True, exist_ok=True)
    fps = sim.TIMING.get("fps", 60)
    for t in times:
        p = out_dir / f"still_{t:05.1f}{'_full' if full else ''}{look_tag(sim)}.png"
        Image.fromarray(r.frame(t, 0, fps)).save(p)
        print(f"wrote {p}")


def look_tag(sim):
    """File-name suffix for outputs drawn in a non-default look ("" for v3)."""
    lk = look_of(sim)
    return "" if lk == "v3" else f"_{lk}"


def look_param(s):
    k, _, v = s.partition("=")
    try:
        val = json.loads(v)
    except json.JSONDecodeError:
        sys.exit(f"--look-param {s!r}: the value must be a number, list or null")
    return k.strip(), val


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
    ap.add_argument("--look", choices=["v2", "v3"], help="override sim.LOOK (default v3, the HDR monochrome core; v2 the previous look)")
    ap.add_argument("--look-param", action="append", default=[], metavar="KEY=VALUE",
                    help="override one v3 look parameter, e.g. --look-param bloom=1.2 (repeatable)")
    ap.add_argument("--contact-sheet", action="store_true",
                    help="0/25/50/75/100%% keyframes at full res + inspection -> debug_frames/")
    ap.add_argument("--eight-bit", action="store_true",
                    help="v3: encode visual.mp4 8-bit instead of the 10-bit intermediate")
    a = ap.parse_args()

    reel = a.reel.expanduser().resolve()
    sim = load_sim(reel)
    out_dir = reel / "visual" / "out"
    if a.look:
        sim.LOOK = a.look
    if a.look_param:
        sim.LOOK_PARAMS = {**(getattr(sim, "LOOK_PARAMS", None) or {}), **dict(map(look_param, a.look_param))}
    look_of(sim)
    if look_of(sim) == "v3":
        v3_params(sim)                                   # fail early on an unknown key
        print(f"  look v3: {v3_params(sim)}")
    mb = a.motion_blur if a.motion_blur else int(getattr(sim, "MOTION_BLUR", MOTION_BLUR))
    nb = write_beats(sim, reel)
    if nb:
        print(f"  {nb} beats -> visual/beats.json")
    if write_readouts(sim, reel):
        print("  READOUTS -> visual/readouts.json (shown when [hud] enabled)")
    if a.contact_sheet:
        keyframe_sheet(sim, reel, mb)
    elif a.contact:
        contact(sim, out_dir, floats(a.times) if a.times else None)
    elif a.stills:
        stills(sim, out_dir, floats(a.stills), a.full_res, mb)
    elif a.preview:
        render_video(sim, 540, 960, 30, out_dir / f"preview_540x960{look_tag(sim)}.mp4", 22, min(mb, 2))
        contact(sim, out_dir)
    else:
        T = sim.TIMING
        deep = look_of(sim) == "v3" and not a.eight_bit       # v2 stays 8-bit, byte for byte
        render_video(sim, T["width"], T["height"], T["fps"], reel / "visual.mp4",
                     CRF_10BIT if deep else 14, mb, deep)


if __name__ == "__main__":
    main()
