#!/usr/bin/env python3
"""
Synestharium assembler: the CapCut edit, as one command.

Takes an episode folder containing
    a TouchDesigner render  (.mov / .mp4 / .mkv)
    the narration           (.wav)
    the script              (.txt, optional but gives perfect caption spelling)
    edit.toml               (optional per-episode overrides of defaults.toml)

and builds the finished reel:
    visual trimmed to narration + 2 s tail
    Ethereal-style voice filter on the narration
    music bed from [music] in defaults.toml (waves.mp3 at -12.5 dB), constant level with 2 s fades
    phrase-by-phrase Public Sans captions, mid-bottom, no animation
    blink transition into the Seed of Life logo (57% scale, Y 268)

Usage
    python3 assemble.py path/to/episode              # full quality
    python3 assemble.py path/to/episode --preview    # quick 540x960 check
    python3 assemble.py path/to/episode --captions   # only (re)write captions.srt
    python3 assemble.py path/to/episode --recaption  # ignore an existing captions.srt

Captions are written to captions.srt in the episode folder the first time.
Edit that file to fix a word, a line break or a timing, then re-run: your edits
are used as they are. Delete it (or pass --recaption) to regenerate.

Needs Python 3.11+, numpy, Pillow, faster-whisper, and ffmpeg/ffprobe on PATH.
"""

import _venv  # noqa: F401  (re-runs inside the pinned venv)
import argparse
import copy
import difflib
import json
import re
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
SR = 48000
VIDEO_EXT = {".mov", ".mp4", ".mkv", ".m4v", ".avi"}


# ----------------------------------------------------------------------------- config

def deep_merge(base, over):
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = v
    return out


def load_config(episode):
    with open(HERE / "defaults.toml", "rb") as f:
        cfg = tomllib.load(f)
    edit = episode / "edit.toml"
    if edit.exists():
        with open(edit, "rb") as f:
            cfg = deep_merge(cfg, tomllib.load(f))
    return cfg


def resolve(path_str, cfg, base):
    """Resolve a path from config. {assets} expands; relative paths are relative to base."""
    assets = (HERE / cfg["paths"]["assets"]).resolve()
    p = Path(str(path_str).replace("{assets}", str(assets))).expanduser()
    return p if p.is_absolute() else (base / p).resolve()


# ----------------------------------------------------------------------------- helpers

def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)
    if r.returncode != 0:
        sys.exit(f"\nCommand failed:\n  {' '.join(map(str, cmd))[:400]}\n\n{r.stderr[-3000:]}")
    return r


def probe_duration(path):
    r = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=nw=1:nk=1", str(path)])
    return float(r.stdout.strip())


def has_audio(path):
    r = run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries",
             "stream=index", "-of", "csv=p=0", str(path)])
    return bool(r.stdout.strip())


def read_audio(path, channels=1):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le",
                        "-ac", str(channels), "-ar", str(SR), "-"], capture_output=True)
    if r.returncode != 0:
        sys.exit(r.stderr.decode()[-2000:])
    a = np.frombuffer(r.stdout, dtype=np.float32)
    return a.reshape(-1, channels)


def write_audio(path, data):
    data = np.ascontiguousarray(data, dtype=np.float32)
    p = subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR),
                        "-ac", str(data.shape[1]), "-i", "-", "-c:a", "pcm_f32le", str(path)],
                       input=data.tobytes(), capture_output=True)
    if p.returncode != 0:
        sys.exit(p.stderr.decode()[-2000:])


def find_inputs(episode, cfg, need_visual=True):
    files = cfg.get("files", {})

    def pick(key, exts, label, required=True):
        if key in files:
            p = resolve(files[key], cfg, episode)
            if not p.exists():
                sys.exit(f"{label} not found: {p}")
            return p
        cands = sorted(p for p in episode.iterdir()
                       if p.is_file() and p.suffix.lower() in exts
                       and not p.name.startswith(".")
                       and "preview" not in p.stem.lower())
        if len(cands) == 1:
            return cands[0]
        preferred = [c for c in cands if c.stem.lower() == {"visual": "visual", "narration": "narration",
                                                             "script": "script"}[key]]
        if len(preferred) == 1:
            return preferred[0]
        if not cands and not required:
            return None
        if not cands:
            sys.exit(f"No {label} found in {episode}")
        names = ", ".join(c.name for c in cands)
        sys.exit(f"Several {label} files in {episode} ({names}).\n"
                 f'Name the one to use in edit.toml:  [files] {key} = "{cands[0].name}"')

    return (pick("visual", VIDEO_EXT, "visual", required=need_visual),
            pick("narration", {".wav", ".mp3", ".m4a", ".flac", ".aiff"}, "narration"),
            pick("script", {".txt"}, "script", required=False))


# ----------------------------------------------------------------------------- ethereal

def ethereal(narration, out_path, ec):
    """Dry voice + long, bright, stereo reverb tail. Output is stereo, same loudness."""
    dry = read_audio(narration, 1)[:, 0]
    if not ec.get("enabled", True):
        write_audio(out_path, np.stack([dry, dry], axis=1))
        return

    rng = np.random.default_rng(7)
    rt60 = float(ec["decay_s"])
    n_ir = int(SR * min(rt60 * 1.2, 6.0))
    t = np.arange(n_ir) / SR
    env = 10 ** (-3 * t / rt60)                          # -60 dB at rt60
    pre = np.zeros(int(SR * ec["predelay_ms"] / 1000))

    def tail():
        noise = rng.standard_normal(n_ir)
        return np.concatenate([pre, noise * env])

    width = float(ec.get("width", 0.8))
    common = tail()
    irs = [common * (1 - width) + tail() * width for _ in range(2)]

    # band-limit the wet signal (one-pole filters in the frequency domain)
    n = len(dry) + len(irs[0]) - 1
    nfft = 1 << (n - 1).bit_length()
    f = np.fft.rfftfreq(nfft, 1 / SR)
    hp = float(ec["wet_highpass_hz"]); lp = float(ec["wet_lowpass_hz"])
    band = (1j * f / hp / (1 + 1j * f / hp)) * (1 / (1 + 1j * f / lp))

    D = np.fft.rfft(dry, nfft)
    wet = []
    for ir in irs:
        ir = ir / np.sqrt(np.sum(ir ** 2))               # unit energy
        w = np.fft.irfft(D * np.fft.rfft(ir, nfft) * band, nfft)[:len(dry) + int(SR * 0.5)]
        wet.append(w)
    wet = np.stack(wet, axis=1)
    dry_st = np.zeros_like(wet)
    dry_st[:len(dry), 0] = dry
    dry_st[:len(dry), 1] = dry

    mix = ec["dry"] * dry_st + ec["wet"] * wet
    # keep the voice at the loudness it came in at
    rms_in = np.sqrt(np.mean(dry ** 2)) + 1e-12
    rms_out = np.sqrt(np.mean(mix[:len(dry)] ** 2)) + 1e-12
    mix *= rms_in / rms_out
    peak = np.max(np.abs(mix))
    if peak > 0.98:
        mix *= 0.98 / peak
    write_audio(out_path, mix)


# ----------------------------------------------------------------------------- captions

def norm(w):
    return re.sub(r"[^a-z0-9]", "", w.lower().replace("’", "'"))


def transcribe(narration, build, wc):
    cache = build / "words.json"
    key = {"file": str(narration), "mtime": narration.stat().st_mtime, "model": wc["model"]}
    if cache.exists():
        data = json.loads(cache.read_text())
        if data.get("key") == key:
            return data["words"]
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("faster-whisper isn't installed for this Python.\n"
                 "  python3 -m pip install faster-whisper\n"
                 "(or write captions.srt by hand and re-run)")
    print(f"  transcribing with Whisper ({wc['model']})...")
    model = WhisperModel(wc["model"], device="auto", compute_type=wc["compute_type"])
    # Decode with ffmpeg ourselves (16 kHz mono float32): faster-whisper's own PyAV
    # decoder breaks on newer PyAV (open() lost its metadata_errors argument).
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(narration), "-f", "f32le",
                          "-ac", "1", "-ar", "16000", "-"], capture_output=True, check=True).stdout
    audio = np.frombuffer(pcm, dtype=np.float32)
    segs, _ = model.transcribe(audio, word_timestamps=True, language="en",
                               vad_filter=False, beam_size=5)
    words = [{"w": w.word.strip(), "s": round(w.start, 3), "e": round(w.end, 3)}
             for s in segs for w in s.words]
    cache.write_text(json.dumps({"key": key, "words": words}, indent=1))
    return words


WEAK = {"a", "an", "the", "is", "are", "was", "of", "to", "in", "on", "and", "or",
        "but", "your", "my", "our", "their", "its", "his", "her", "that", "this",
        "with", "for", "at", "by", "from", "as", "be", "we", "it", "so"}


def split_phrases(text, font, cc):
    """Script text -> list of phrases (lists of display words).

    Breaks after punctuation. A phrase that won't fit on max_lines lines is split
    again at the most natural point (balanced, never ending on "the", "is"...)."""
    phrases = []
    for para in re.split(r"\n\s*\n", text.strip()):
        cur = []
        for w in para.split():
            cur.append(w)
            if re.search(r"[,.;:?!…—–]['\"”’)]*$", w):
                phrases.append(cur); cur = []
        if cur:
            phrases.append(cur)

    max_lines = int(cc.get("max_lines", 2))

    def split(p):
        if len(p) < 2 or len(wrap(" ".join(p), font, cc["max_width"])) <= max_lines:
            return [p]
        total = font.getlength(" ".join(p))

        def cost(k):
            c = abs(total / 2 - font.getlength(" ".join(p[:k])))
            if norm(p[k - 1]) in WEAK:
                c += 0.25 * cc["max_width"]
            return c
        k = min(range(1, len(p)), key=cost)
        return split(p[:k]) + split(p[k:])

    return [q for p in phrases for q in split(p)]


def build_captions(words, script_text, font, cc):
    """Align script phrases to Whisper word times. Returns [(start, end, text)]."""
    if script_text:
        phrases = split_phrases(script_text, font, cc)
    else:  # no script: use Whisper's own words and punctuation
        phrases = split_phrases(" ".join(w["w"] for w in words), font, cc)

    flat = [(pi, w) for pi, p in enumerate(phrases) for w in p]
    a = [norm(w) for _, w in flat]
    b = [norm(w["w"]) for w in words]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    times = [None] * len(flat)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            ww = words[blk.b + k]
            times[blk.a + k] = (ww["s"], ww["e"])
    # fill unmatched words by interpolating between neighbours
    known = [i for i, t in enumerate(times) if t]
    if not known:
        sys.exit("Couldn't line the script up with the narration. Is it the right script?")
    for i in range(len(times)):
        if times[i] is None:
            prev = max((k for k in known if k < i), default=None)
            nxt = min((k for k in known if k > i), default=None)
            if prev is None:
                times[i] = (times[nxt][0], times[nxt][0])
            elif nxt is None:
                times[i] = (times[prev][1], times[prev][1])
            else:
                frac = (i - prev) / (nxt - prev)
                tt = times[prev][1] + frac * (times[nxt][0] - times[prev][1])
                times[i] = (tt, tt)

    caps = []
    for pi, p in enumerate(phrases):
        idx = [i for i, (q, _) in enumerate(flat) if q == pi]
        caps.append([times[idx[0]][0], times[idx[-1]][1], " ".join(p)])
    for i, c in enumerate(caps):
        end = c[1] + cc["hold_s"]
        if i + 1 < len(caps):
            nxt = caps[i + 1][0]
            end = nxt if nxt - c[1] < cc["bridge_gap_s"] else min(end, nxt)
        c[1] = max(end, c[0] + 0.3)
    return [tuple(c) for c in caps]


def fmt_ts(t):
    ms = int(round(t * 1000))
    h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def parse_ts(s):
    h, m, rest = s.strip().split(":")
    sec, ms = rest.replace(".", ",").split(",")
    return int(h) * 3600 + int(m) * 60 + int(sec) + int(ms) / 1000


def write_srt(path, caps, font, cc):
    lines = []
    for i, (s, e, text) in enumerate(caps, 1):
        lines += [str(i), f"{fmt_ts(s)} --> {fmt_ts(e)}", "\n".join(wrap(text, font, cc["max_width"])), ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def read_srt(path):
    caps = []
    for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8-sig").strip()):
        rows = block.strip().splitlines()
        if len(rows) >= 3 and "-->" in rows[1]:
            a, b = rows[1].split("-->")
            caps.append((parse_ts(a), parse_ts(b), "\n".join(rows[2:])))
    return caps


def wrap(text, font, max_w):
    """Wrap to max_w. Two-line captions are balanced so no word is left on its own."""
    out = []
    for line in text.split("\n"):
        words = line.split()
        greedy, cur = [], ""
        for w in words:
            trial = f"{cur} {w}".strip()
            if cur and font.getlength(trial) > max_w:
                greedy.append(cur); cur = w
            else:
                cur = trial
        if cur:
            greedy.append(cur)
        if len(greedy) == 2:
            best = min(range(1, len(words)), key=lambda k: max(
                font.getlength(" ".join(words[:k])), font.getlength(" ".join(words[k:])))
                + (0.25 * max_w if norm(words[k - 1]) in WEAK else 0))
            greedy = [" ".join(words[:best]), " ".join(words[best:])]
        out += greedy
    return out


def render_caption(text, font, cc, W, H, path):
    lines = wrap(text, font, cc["max_width"])
    asc, desc = font.getmetrics()
    lh = int((asc + desc) * cc["line_spacing"])
    block_h = lh * (len(lines) - 1) + asc + desc
    top = int(cc["centre_y"] - block_h / 2)
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if cc.get("shadow", 0):
        sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(sh)
        for i, ln in enumerate(lines):
            d.text((W / 2, top + i * lh + 2), ln, font=font, fill=(0, 0, 0, 200), anchor="mt")
        img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(cc["shadow"])))
    d = ImageDraw.Draw(img)
    for i, ln in enumerate(lines):
        d.text((W / 2, top + i * lh), ln, font=font, fill=cc["colour"], anchor="mt")
    img.save(path)


# ----------------------------------------------------------------------------- guards

def staleness(ep, narration, script, args):
    """Inputs that were made from an older version of something upstream."""
    problems = []
    if script and narration.stat().st_mtime < script.stat().st_mtime - 1:
        problems.append(f"{script.name} changed after {narration.name} was made: re-narrate "
                        f"(reel.py narrate), then run --captions --recaption")
    srt = ep / "captions.srt"
    if srt.exists() and not args.recaption and srt.stat().st_mtime < narration.stat().st_mtime - 1:
        problems.append(f"captions.srt is older than {narration.name}: run with --recaption "
                        f"(it overwrites captions.srt, so redo any hand edits)")
    return problems


def fingerprint(p):
    """Cheap identity for a file: size + mtime for media, content hash for text."""
    import hashlib
    if p is None or not p.exists():
        return None
    if p.suffix.lower() in {".srt", ".txt", ".toml"}:
        return hashlib.sha1(p.read_bytes()).hexdigest()
    st = p.stat()
    return f"{st.st_size}:{int(st.st_mtime)}"


def render_manifest(cfg, visual, narration, srt):
    return {"inputs": {"visual": visual.name, "visual_fp": fingerprint(visual),
                       "narration_fp": fingerprint(narration), "captions_fp": fingerprint(srt)},
            "config": cfg}


# ----------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="Assemble a Synestharium reel.")
    ap.add_argument("episode", type=Path)
    ap.add_argument("--preview", action="store_true", help="fast 540x960 render")
    ap.add_argument("--captions", action="store_true", help="only write captions.srt")
    ap.add_argument("--recaption", action="store_true", help="regenerate captions.srt")
    ap.add_argument("--force", action="store_true", help="carry on even if inputs look out of date")
    args = ap.parse_args()

    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found on PATH (brew install ffmpeg)")

    ep = args.episode.expanduser().resolve()
    if not ep.is_dir():
        sys.exit(f"Not a folder: {ep}")
    cfg = load_config(ep)
    o, tm, mc, lc, cc = cfg["output"], cfg["timing"], cfg["music"], cfg["logo"], cfg["captions"]
    W, H, FPS = o["width"], o["height"], o["fps"]
    build = ep / "_build"; build.mkdir(exist_ok=True)
    outdir = ep / "out"; outdir.mkdir(exist_ok=True)

    visual, narration, script = find_inputs(ep, cfg, need_visual=not args.captions)
    problems = staleness(ep, narration, script, args)
    if problems:
        msg = "\n".join(f"  - {p}" for p in problems)
        if args.force:
            print(f"  ! ignoring (--force):\n{msg}")
        else:
            sys.exit(f"Stopped: some inputs look out of date.\n{msg}\n"
                     f"Fix them, or pass --force if this is intended.")
    logo = resolve(lc["file"], cfg, HERE)
    music = resolve(mc["file"], cfg, HERE) if str(mc.get("file", "")).strip() else None
    font_path = resolve(cc["font"], cfg, HERE)
    for p, label in [(logo, "logo"), (music, "music"), (font_path, "font")]:
        if p is not None and not p.exists():
            sys.exit(f"{label} file not found: {p}")
    font = ImageFont.truetype(str(font_path), int(cc["size"]))

    print(f"Episode   {ep.name}")
    print(f"  visual    {visual.name if visual else '(not needed for captions)'}")
    print(f"  narration {narration.name}")
    print(f"  script    {script.name if script else '(none: using Whisper text)'}")

    # ---- timing
    nar_dur = probe_duration(narration)
    off = float(tm["narration_offset_s"])
    main_dur = off + nar_dur + float(tm["tail_s"])
    logo_dur = probe_duration(logo)
    total = main_dur + logo_dur
    print(f"  narration {nar_dur:.2f}s -> main {main_dur:.2f}s + logo {logo_dur:.2f}s = {total:.2f}s")
    # timing facts for anything that builds a visual to fit this reel
    (build / "timing.json").write_text(json.dumps({
        "narration_s": round(nar_dur, 3), "narration_offset_s": off,
        "visual_s": round(main_dur, 3), "logo_s": round(logo_dur, 3), "total_s": round(total, 3),
        "width": W, "height": H, "fps": FPS,
        "caption_band_px": [int(cc["centre_y"] - cc["size"] * 1.6), int(cc["centre_y"] + cc["size"] * 1.6)],
        "words": "words.json (Whisper word times, narration clock)",
    }, indent=1))

    # ---- captions
    srt = ep / "captions.srt"
    if srt.exists() and not args.recaption:
        print("  captions  using your captions.srt")
        caps = read_srt(srt)
    else:
        words = transcribe(narration, build, cfg["whisper"])
        text = script.read_text(encoding="utf-8") if script else None
        caps = build_captions(words, text, font, cc)
        caps = [(s + off, e + off, t) for s, e, t in caps]
        write_srt(srt, caps, font, cc)
        print(f"  captions  wrote captions.srt ({len(caps)} phrases)")
    if args.captions:
        return

    last_cap_start = max((s for s, _, _ in caps), default=0.0)
    if last_cap_start > off + nar_dur + 0.5 and not args.force:
        sys.exit(f"Stopped: captions.srt has a caption at {last_cap_start:.1f}s, after the narration "
                 f"ends ({off + nar_dur:.1f}s). It was made for a different narration.\n"
                 f"Regenerate with --recaption (your edits are lost), or pass --force.")

    vis_in = float(tm["visual_in_s"])
    vis_dur = probe_duration(visual)
    loop = vis_dur - vis_in < main_dur - 0.01
    code_built = visual.stem.lower() == "visual"      # visual.mp4: rendered to fit this narration
    if loop:
        if code_built and not args.force:
            sys.exit(f"Stopped: {visual.name} is {vis_dur:.2f}s but this narration needs {main_dur:.2f}s.\n"
                     f"It was rendered for an older narration: re-render it (timing.json is updated),\n"
                     f"or pass --force to let it loop.")
        print(f"  ! visual is only {vis_dur - vis_in:.2f}s after the in-point: it will loop")
    elif code_built and vis_dur - vis_in > main_dur + 0.25:
        print(f"  ! {visual.name} is {vis_dur - vis_in - main_dur:.2f}s longer than needed: it was probably "
              f"rendered for an older narration, so its beats may be early")
    caps = [(s, min(e, main_dur - lc["blink_s"] / 2), t) for s, e, t in caps if s < main_dur]
    cap_pngs = []
    for i, (s, e, t) in enumerate(caps):
        p = build / f"cap_{i:03}.png"
        render_caption(t, font, cc, W, H, p)
        cap_pngs.append((p, s, e))

    # ---- voice
    print("  voice     applying Ethereal filter")
    voice = build / "narration_ethereal.wav"
    ethereal(narration, voice, cfg["ethereal"])

    # ---- logo geometry (CapCut: fit to canvas, then scale; Y is up from centre)
    r = run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
             "stream=width,height", "-of", "csv=p=0", str(logo)])
    lw0, lh0 = map(int, r.stdout.strip().split(",")[:2])
    fit = min(W / lw0, H / lh0)
    lw = int(round(lw0 * fit * lc["scale"] / 2) * 2)
    lh = int(round(lh0 * fit * lc["scale"] / 2) * 2)
    lx = int(round(W / 2 + lc.get("x", 0) - lw / 2))
    ly = int(round(H / 2 - lc["y"] - lh / 2))
    half = lc["blink_s"] / 2
    bc = lc.get("blink_colour", "black")

    # ---- ffmpeg graph
    cmd = ["ffmpeg", "-y", "-v", "error", "-stats"]
    if loop:
        cmd += ["-stream_loop", "-1"]
    cmd += ["-ss", f"{vis_in:.3f}", "-i", str(visual)]            # 0
    cmd += ["-i", str(logo)]                                      # 1
    cmd += ["-i", str(voice)]                                     # 2
    cap0 = 3
    if music is not None:
        cmd += ["-ss", f"{mc['start_s']:.3f}", "-i", str(music)]  # 3
        cap0 = 4
    for p, _, _ in cap_pngs:                                      # cap0..
        cmd += ["-i", str(p)]

    g = []
    # out_range=tv: TouchDesigner MJPEG renders are full-range (yuvj420p); convert them so the
    # final is ordinary limited-range yuv420p rather than full-range flagged output
    g.append(f"[0:v]fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:out_range=tv,"
             f"crop={W}:{H},setsar=1,trim=duration={main_dur:.3f},setpts=PTS-STARTPTS,format=yuv420p[v0]")
    last = "v0"
    for i, (_, s, e) in enumerate(cap_pngs):
        g.append(f"[{last}][{cap0 + i}:v]overlay=0:0:enable='between(t,{s:.3f},{e:.3f})':format=auto[c{i}]")
        last = f"c{i}"
    g.append(f"[{last}]fade=t=out:st={main_dur - half:.3f}:d={half:.3f}:color={bc},format=yuv420p[vmain]")
    g.append(f"[1:v]fps={FPS},scale={lw}:{lh}:out_range=tv,pad={W}:{H}:{lx}:{ly}:black,setsar=1,"
             f"trim=duration={logo_dur:.3f},setpts=PTS-STARTPTS,"
             f"fade=t=in:st=0:d={half:.3f}:color={bc},format=yuv420p[vlogo]")
    g.append("[vmain][vlogo]concat=n=2:v=1:a=0[vcat]")
    if args.preview:
        p = cfg["preview"]
        g.append(f"[vcat]scale={p['width']}:{p['height']},fps={p['fps']}[vout]")
    else:
        g.append("[vcat]null[vout]")

    off_ms = int(off * 1000)
    g.append(f"[2:a]aresample={SR},adelay={off_ms}:all=1,apad,atrim=duration={total:.3f}[nar]")
    if music is not None:
        g.append(f"[3:a]aresample={SR},aformat=channel_layouts=stereo,apad,atrim=duration={total:.3f},"
                 f"asetpts=PTS-STARTPTS,volume={mc['gain_db']}dB,"
                 f"afade=t=in:st=0:d={mc['fade_in_s']},"
                 f"afade=t=out:st={total - mc['fade_out_s']:.3f}:d={mc['fade_out_s']}[mus]")
        g.append("[nar][mus]amix=inputs=2:normalize=0:duration=longest,"
                 f"alimiter=limit=0.95:level=0,atrim=duration={total:.3f}[aout]")
    else:
        g.append(f"[nar]aformat=channel_layouts=stereo,alimiter=limit=0.95:level=0,"
                 f"atrim=duration={total:.3f}[aout]")

    graph = ";".join(g)
    (build / "graph.txt").write_text(";\n".join(g))   # for debugging
    tag = "preview" if args.preview else f"{W}x{H}"
    out = outdir / f"{o.get('name', ep.name)}_{tag}.mp4"
    crf = cfg["preview"]["crf"] if args.preview else o["crf"]
    cmd += ["-filter_complex", graph, "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", o["preset"], "-crf", str(crf),
            "-pix_fmt", "yuv420p", "-color_range", "tv", "-c:a", "aac", "-b:a", o["audio_bitrate"],
            "-movflags", "+faststart", "-t", f"{total:.3f}", str(out)]
    print(f"  rendering {out.name}")
    r = subprocess.run(cmd)
    if r.returncode != 0:
        sys.exit("ffmpeg failed (see above)")
    # what this render was made from, so `reel.py status/check` can tell when it's out of date
    (build / f"render_{'preview' if args.preview else 'final'}.json").write_text(json.dumps(
        render_manifest(cfg, visual, narration, srt), indent=1))
    print(f"Done: {out}")


if __name__ == "__main__":
    main()
