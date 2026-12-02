#!/usr/bin/env python3
"""
Episode-specific assembler for reel 23: a seamless 177 s loop with no logo (Ben, 2026-11-30).

The standard assembler (reels/prod-pipeline/assemble.py) ends every reel with a blink into
the logo and fades the music in and out, which would break the loop. This script reuses
its pieces unchanged (config, Ethereal voice filter, caption rendering) and builds:

    visual (exactly 177.0 s, frame N == frame 0)
  + Ethereal narration at its offset, with its full reverb tail (no truncation)
  + captions, no logo, no fades, no blink
  (no music: Ben adds it in post. --with-bed mixes in the synthesised loop sound/bed.wav)

    python3 reels/23/edit/assemble_loop.py            # final 1080x1920 @ 60 fps
    python3 reels/23/edit/assemble_loop.py --preview  # 540x960 @ 30 fps (uses visual/out/preview_540x960.mp4)
"""
import argparse
import subprocess
import sys
from pathlib import Path

import numpy as np

REEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REEL.parents[1] / "reels" / "prod-pipeline"))
import assemble as A  # noqa: E402
from PIL import ImageFont  # noqa: E402

SR = A.SR


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview", action="store_true")
    ap.add_argument("--visual", type=Path)
    ap.add_argument("--with-bed", action="store_true", help="mix in sound/bed.wav (off: narration only)")
    args = ap.parse_args()

    cfg = A.load_config(REEL)
    o, tm, cc = cfg["output"], cfg["timing"], cfg["captions"]
    W, H, FPS = o["width"], o["height"], o["fps"]
    build = REEL / "_build"
    outdir = REEL / "out"
    build.mkdir(exist_ok=True)
    outdir.mkdir(exist_ok=True)
    timing = __import__("json").loads((build / "timing.json").read_text())
    T = float(timing["visual_s"])
    N = int(round(T * SR))
    off = float(tm["narration_offset_s"])

    visual = args.visual or (REEL / "visual" / "out" / "preview_540x960.mp4" if args.preview else REEL / "visual.mp4")
    if not visual.exists():
        sys.exit(f"visual not found: {visual}")
    vdur = A.probe_duration(visual)
    if abs(vdur - T) > 0.05:
        sys.exit(f"visual is {vdur:.3f} s, loop is {T:.3f} s")

    # ---- voice: Ethereal filter over the narration padded with silence, so the tail rings out
    nar = A.read_audio(REEL / "narration.wav", 1)[:, 0]
    padded = build / "narration_padded.wav"
    A.write_audio(padded, np.concatenate([nar, np.zeros(int(3.0 * SR), np.float32)])[:, None])
    voice_path = build / "narration_ethereal_loop.wav"
    A.ethereal(padded, voice_path, cfg["ethereal"])
    voice = A.read_audio(voice_path, 2).astype(np.float64)
    o_s = int(round(off * SR))
    vbuf = np.zeros((N, 2))
    n = min(len(voice), N - o_s)
    vbuf[o_s:o_s + n] = voice[:n]
    tail = np.abs(voice[n:]).max() if len(voice) > n else 0.0
    if tail > 1e-4:
        sys.exit(f"voice tail runs past the loop end (peak {tail:.2e})")

    # ---- bed (sample-exact loop): off by default, Ben adds music in post (2026-11-30)
    mix = vbuf
    if args.with_bed:
        bed = A.read_audio(REEL / "sound" / "bed.wav", 2).astype(np.float64)
        if len(bed) != N:
            sys.exit(f"bed.wav has {len(bed)} samples, expected {N}")
        mix = vbuf + bed
    peak = np.abs(mix).max()
    if peak > 0.89:                                   # keep -1 dBFS headroom without a limiter
        mix *= 0.89 / peak
    mix_path = build / "mix_loop.wav"
    A.write_audio(mix_path, mix.astype(np.float32))
    print(f"  audio  {N} samples ({N / SR:.3f} s), peak {np.abs(mix).max():.3f}, "
          f"seam step {np.abs(mix[0] - mix[-1]).max():.2e}")

    # ---- captions
    font = ImageFont.truetype(str(A.resolve(cc["font"], cfg, A.HERE)), int(cc["size"]))
    caps = A.read_srt(REEL / "captions.srt")
    pngs = []
    for i, (s, e, text) in enumerate(caps):
        p = build / f"cap_{i:03}.png"
        A.render_caption(text, font, cc, W, H, p)
        pngs.append((p, s, min(e, T)))

    # ---- video graph
    cmd = ["ffmpeg", "-y", "-v", "error", "-stats", "-i", str(visual), "-i", str(mix_path)]
    for p, _, _ in pngs:
        cmd += ["-i", str(p)]
    g = [f"[0:v]fps={FPS},scale={W}:{H}:flags=lanczos,setsar=1,trim=duration={T:.3f},"
         f"setpts=PTS-STARTPTS,format=yuv420p[v0]"]
    last = "v0"
    for i, (_, s, e) in enumerate(pngs):
        g.append(f"[{last}][{2 + i}:v]overlay=0:0:enable='between(t,{s:.3f},{e:.3f})':format=auto[c{i}]")
        last = f"c{i}"
    if args.preview:
        p = cfg["preview"]
        g.append(f"[{last}]scale={p['width']}:{p['height']}:flags=area,fps={p['fps']}[vout]")
        frames = int(round(T * p["fps"]))
        crf = p["crf"]
    else:
        g.append(f"[{last}]null[vout]")
        frames = int(round(T * FPS))
        crf = 14
    (build / "graph_loop.txt").write_text(";\n".join(g))
    tag = "preview" if args.preview else f"{W}x{H}"
    out = outdir / f"{o.get('name', REEL.name)}_{tag}.mp4"
    cmd += ["-filter_complex", ";".join(g), "-map", "[vout]", "-map", "1:a",
            "-c:v", "libx264", "-preset", "slow", "-crf", str(crf), "-pix_fmt", "yuv420p",
            "-frames:v", str(frames), "-c:a", "aac", "-b:a", o["audio_bitrate"], "-ar", str(SR),
            "-movflags", "+faststart", "-t", f"{T:.3f}", str(out)]
    print(f"  render {out.name}")
    if subprocess.run(cmd).returncode != 0:
        sys.exit("ffmpeg failed")
    print(f"Done: {out}  ({A.probe_duration(out):.3f} s)")


if __name__ == "__main__":
    main()
