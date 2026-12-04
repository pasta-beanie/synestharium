#!/usr/bin/env python3
"""
Synestharium assembler: the CapCut edit, as one command.

Takes an episode folder containing
    a TouchDesigner render  (.mov / .mp4 / .mkv)
    the narration           (.wav)
    the script              (.txt, optional but gives perfect caption spelling)
    edit.toml               (optional per-episode overrides of defaults.toml)

and builds the finished reel (pipeline v2):
    the hook title on screen from frame one, fading after a few seconds
    Ethereal-style voice filter on the narration
    music bed (waves.mp3 by default) ducked under the voice, plus soft tones on the
    visual's beats (visual/beats.json), the whole mix set to [mix] target_lufs
    word-by-word Public Sans captions, mid-bottom
    a seamless loop ending: the visual dissolves back into its first frame, with a small
    logo watermark ([ending] mode = "logo" restores v1's blink into the logo card)

Usage
    python3 assemble.py path/to/episode              # full quality
    python3 assemble.py path/to/episode --preview    # quick 540x960 check
    python3 assemble.py path/to/episode --captions   # only (re)write captions.srt
    python3 assemble.py path/to/episode --recaption  # ignore an existing captions.srt
    python3 assemble.py path/to/episode --cutdown    # short seamless loop, music only, for reach
    python3 assemble.py path/to/episode --force      # carry on even if inputs look out of date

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
from PIL import Image, ImageColor, ImageDraw, ImageFilter, ImageFont

import typeset as TS      # kerning for the Pillow text ([typography] kerning)
import hud                # optional instrument layer ([hud])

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
    TS.enabled = bool(cfg.get("typography", {}).get("kerning", True))
    return cfg


def tune_args(o):
    """x264 -tune from [output] tune ("grain" keeps the v3 grain from smearing into blocks)."""
    t = str(o.get("tune", "")).strip()
    return ["-tune", t] if t else []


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
    track, upper = cap_style(cc)

    def split(p):
        if len(p) < 2 or len(wrap(" ".join(p), font, cc["max_width"], track, upper)) <= max_lines:
            return [p]
        total = text_width(" ".join(p), font, track, upper)

        def cost(k):
            c = abs(total / 2 - text_width(" ".join(p[:k]), font, track, upper))
            if norm(p[k - 1]) in WEAK:
                c += 0.25 * cc["max_width"]
            return c
        k = min(range(1, len(p)), key=cost)
        return split(p[:k]) + split(p[k:])

    return [q for p in phrases for q in split(p)]


def align_times(tokens, words):
    """Whisper word times for each display token: [(start, end)], narration clock.

    Tokens that Whisper heard differently get times interpolated from their neighbours."""
    a = [norm(w) for w in tokens]
    b = [norm(w["w"]) for w in words]
    sm = difflib.SequenceMatcher(None, a, b, autojunk=False)
    times = [None] * len(tokens)
    for blk in sm.get_matching_blocks():
        for k in range(blk.size):
            ww = words[blk.b + k]
            times[blk.a + k] = (ww["s"], ww["e"])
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
    return times


def build_captions(words, script_text, font, cc):
    """Align script phrases to Whisper word times. Returns [(start, end, text)]."""
    if script_text:
        phrases = split_phrases(script_text, font, cc)
    else:  # no script: use Whisper's own words and punctuation
        phrases = split_phrases(" ".join(w["w"] for w in words), font, cc)

    flat = [(pi, w) for pi, p in enumerate(phrases) for w in p]
    times = align_times([w for _, w in flat], words)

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
        lines += [str(i), f"{fmt_ts(s)} --> {fmt_ts(e)}", "\n".join(wrap(text, font, cc["max_width"], *cap_style(cc))), ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def read_srt(path):
    caps = []
    for block in re.split(r"\n\s*\n", path.read_text(encoding="utf-8-sig").strip()):
        rows = block.strip().splitlines()
        if len(rows) >= 3 and "-->" in rows[1]:
            a, b = rows[1].split("-->")
            caps.append((parse_ts(a), parse_ts(b), "\n".join(rows[2:])))
    return caps


def text_width(txt, font, track=0.0, upper=False):
    """Rendered width of txt: optional capitals and letter spacing (track, in px)."""
    if upper:
        txt = txt.upper()
    if not track and not TS.kerns_anything(font, txt):
        return font.getlength(txt)
    return TS.width(font, txt, track)


def cap_style(cc):
    """(letter spacing in px, capitals?) for captions."""
    return float(cc.get("tracking", 0.0)) * float(cc["size"]), cc.get("case", "as_is") == "upper"


def wrap(text, font, max_w, track=0.0, upper=False):
    """Wrap to max_w. Two-line captions are balanced so no word is left on its own."""
    tw = lambda t: text_width(t, font, track, upper)
    out = []
    for line in text.split("\n"):
        words = line.split()
        greedy, cur = [], ""
        for w in words:
            trial = f"{cur} {w}".strip()
            if cur and tw(trial) > max_w:
                greedy.append(cur); cur = w
            else:
                cur = trial
        if cur:
            greedy.append(cur)
        if len(greedy) == 2:
            best = min(range(1, len(words)), key=lambda k: max(
                tw(" ".join(words[:k])), tw(" ".join(words[k:])))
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


# ----------------------------------------------------------------------------- v2: audio

PIPELINE_VERSION = 2      # v1: reels 17-41 (logo card, phrase captions, flat music)


def reverb(mono, ec, wet, seed=7):
    """Stereo reverb tail of a mono signal (the Ethereal IR), wet only, len + 0.5 s."""
    rng = np.random.default_rng(seed)
    rt60 = float(ec["decay_s"])
    n_ir = int(SR * min(rt60 * 1.2, 6.0))
    t = np.arange(n_ir) / SR
    env = 10 ** (-3 * t / rt60)
    pre = np.zeros(int(SR * ec["predelay_ms"] / 1000))
    width = float(ec.get("width", 0.8))
    common = np.concatenate([pre, rng.standard_normal(n_ir) * env])
    irs = [common * (1 - width) + np.concatenate([pre, rng.standard_normal(n_ir) * env]) * width
           for _ in range(2)]
    n = len(mono) + len(irs[0]) - 1
    nfft = 1 << (n - 1).bit_length()
    f = np.fft.rfftfreq(nfft, 1 / SR)
    hp = float(ec["wet_highpass_hz"]); lp = float(ec["wet_lowpass_hz"])
    band = (1j * f / hp / (1 + 1j * f / hp)) * (1 / (1 + 1j * f / lp))
    D = np.fft.rfft(mono, nfft)
    out = []
    for ir in irs:
        ir = ir / np.sqrt(np.sum(ir ** 2))
        out.append(np.fft.irfft(D * np.fft.rfft(ir, nfft) * band, nfft)[:len(mono) + int(SR * 0.5)])
    return wet * np.stack(out, axis=1)


def load_beats(ep, cfg, vis_in=0.0):
    """[(t, strength, pitch_index or None)] on the reel clock."""
    beats = []
    f = ep / "visual" / "beats.json"
    if f.exists():
        for b in json.loads(f.read_text()):
            b = b if isinstance(b, (list, tuple)) else [b]
            t = float(b[0]) - vis_in
            strength = float(b[1]) if len(b) > 1 else 1.0
            pitch = int(b[2]) if len(b) > 2 and b[2] is not None else None
            beats.append((t, strength, pitch))
    for t in cfg.get("tones", {}).get("times", []):
        beats.append((float(t), 1.0, None))
    return sorted(b for b in beats if b[0] >= 0)


def synth_tones(beats, n, tc):
    """Soft bell tones (mono) for each beat: a sine with two quiet overtones, fast attack."""
    out = np.zeros(n)
    pitches = [float(p) for p in tc["pitches_hz"]]
    dur = int(SR * float(tc["decay_s"]) * 2.5)
    t = np.arange(dur) / SR
    env = np.minimum(t / 0.008, 1.0) * np.exp(-t / float(tc["decay_s"]) * 3.0)
    amp = 10 ** (float(tc["gain_db"]) / 20)
    for i, (bt, strength, pitch) in enumerate(beats):
        f0 = pitches[pitch % len(pitches)] if pitch is not None else pitches[(i * 2) % len(pitches)]
        tone = (np.sin(2 * np.pi * f0 * t) + 0.22 * np.sin(2 * np.pi * 2 * f0 * t) * np.exp(-t * 2.5)
                + 0.07 * np.sin(2 * np.pi * 3.01 * f0 * t) * np.exp(-t * 5)) * env
        k = int(bt * SR)
        if k >= n:
            continue
        m = min(dur, n - k)
        out[k:k + m] += amp * max(0.0, min(strength, 1.5)) * tone[:m]
    return out


def duck_curve(dry, off_samples, n, mc):
    """Music gain (0..1) that dips while the voice speaks, with attack and release."""
    duck = float(mc.get("duck_db", 0))
    if duck <= 0:
        return np.ones(n)
    hop = SR // 100                                         # 10 ms
    v = np.zeros(n)
    v[off_samples:off_samples + len(dry)] = dry[:max(0, n - off_samples)]
    frames = len(v) // hop
    rms = np.sqrt(np.mean(v[:frames * hop].reshape(frames, hop) ** 2, axis=1) + 1e-12)
    active = (rms > 0.12 * np.percentile(rms[rms > 1e-6], 95) if np.any(rms > 1e-6) else rms * 0).astype(float)
    a = np.exp(-1 / max(1, mc.get("duck_attack_ms", 120) / 10))
    r = np.exp(-1 / max(1, mc.get("duck_release_ms", 700) / 10))
    env = np.zeros(frames); e = 0.0
    for i in range(frames):
        k = a if active[i] > e else r
        e = k * e + (1 - k) * active[i]
        env[i] = e
    env = np.interp(np.arange(n), np.arange(frames) * hop + hop / 2, env)
    return 1 - (1 - 10 ** (-duck / 20)) * env


def lufs(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else None


def make_mix(cfg, narration, voice_wav, music, beats, off, total, loop_mode, build):
    """voice + ducked music + beat tones, set to [mix] target_lufs. Writes mix.wav and bed.wav
    (everything but the voice, same gain) and returns their paths."""
    n = int(round(total * SR))
    off_n = int(round(off * SR))
    mc, tc = cfg["music"], cfg.get("tones", {})
    voice = read_audio(voice_wav, 2)
    vox = np.zeros((n, 2))
    m = max(0, min(len(voice), n - off_n))
    vox[off_n:off_n + m] = voice[:m]
    bed = np.zeros((n, 2))
    if music is not None:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{mc['start_s']:.3f}", "-i", str(music),
                            "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True)
        mus = np.frombuffer(r.stdout, dtype=np.float32).reshape(-1, 2)
        if len(mus) < n:                                    # loop a short bed
            mus = np.tile(mus, (n // max(1, len(mus)) + 1, 1))
        mus = mus[:n] * 10 ** (float(mc["gain_db"]) / 20)
        dry = read_audio(narration, 1)[:, 0]
        mus = mus * duck_curve(dry, off_n, n, mc)[:, None]
        t = np.arange(n) / SR
        fade = np.minimum(1, t / max(1e-3, mc["fade_in_s"]))
        fade *= np.minimum(1, (total - t) / max(1e-3, mc["fade_out_s"]))
        bed += mus * np.clip(fade, 0, 1)[:, None]
    if tc.get("enabled", True) and beats:
        tones = synth_tones(beats, n, tc)
        wet = reverb(tones, cfg["ethereal"], float(tc.get("reverb_wet", 0.45)), seed=11)[:n]
        bed[:len(wet)] += wet
        bed += tones[:, None] * (1 - float(tc.get("reverb_wet", 0.45)) * 0.5)
    mix = vox + bed
    tmp = build / "mix_raw.wav"
    write_audio(tmp, mix)
    level = lufs(tmp)
    gain = 10 ** ((float(cfg["mix"]["target_lufs"]) - level) / 20) if level is not None else 1.0
    write_audio(build / "mix.wav", mix * gain)
    write_audio(build / "bed.wav", bed * gain)
    tmp.unlink()
    return build / "mix.wav", build / "bed.wav"


# ----------------------------------------------------------------------------- v2: picture

def caption_word_times(caps, words, off):
    """For each caption: (display lines, [start time of each word]) on the reel clock."""
    toks, owner = [], []
    for ci, (_, _, text) in enumerate(caps):
        for w in text.split():
            toks.append(w); owner.append(ci)
    times = align_times(toks, words) if toks else []
    out = [[] for _ in caps]
    for (s, _), ci in zip(times, owner):
        out[ci].append(s + off)
    res = []
    for (s, e, _), ws in zip(caps, out):
        prev = s
        fixed = []
        for t in ws:                                        # inside the caption, never backwards
            t = min(max(t, prev), e)
            fixed.append(t); prev = t
        if fixed:
            fixed[0] = s
        res.append(fixed)
    return res


def caption_band(cc):
    pad = 4 * max(cc.get("shadow", 0), cc.get("glow", 0))
    if float(cc.get("backdrop", 0)) > 0:
        pad = max(pad, int(cc["size"] * 1.6 + 3 * float(cc.get("backdrop_blur", 0) or cc["size"] * 0.6)))
    h = int(cc["size"] * 3.2 * float(cc.get("line_spacing", 1.25)) + 2 * cc["size"] + pad) // 2 * 2
    top = int(cc["centre_y"] - h / 2)
    return top, h


def render_caption_state(text, lit, font, cc, W, band_top, band_h, path):
    """One caption image (band only): the first `lit` words full, the rest at upcoming_alpha.
    Optional capitals ([captions] case), letter spacing (tracking, em) and glow."""
    track, upper = cap_style(cc)
    lines = wrap(text, font, cc["max_width"], track, upper)
    asc, desc = font.getmetrics()
    lh = int((asc + desc) * cc["line_spacing"])
    block_h = lh * (len(lines) - 1) + asc + desc
    top = int(cc["centre_y"] - block_h / 2) - band_top
    placed = []                                            # (x, y, word)
    space = text_width(" ", font) + 2 * track
    for li, ln in enumerate(lines):
        ws = [w.upper() if upper else w for w in ln.split()]
        x = W / 2 - text_width(" ".join(ws), font, track) / 2
        for w in ws:
            placed.append((x, top + li * lh, w))
            x += text_width(w, font, track) + space

    def layer(fill_for, dy=0, into=None):
        im = into if into is not None else Image.new("RGBA", (W, band_h), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for k, (x, y, w) in enumerate(placed):
            TS.draw(d, (x, y + dy), w, font, fill_for(k), track, "la")
        return im

    col = ImageColor.getrgb(cc["colour"])
    dim_k = float(cc.get("upcoming_alpha", 0.34))
    img = Image.new("RGBA", (W, band_h), (0, 0, 0, 0))
    if float(cc.get("backdrop", 0)) > 0:
        boxes = [(W / 2 - text_width(" ".join(w.upper() if upper else w for w in ln.split()), font, track) / 2,
                  top + li * lh, text_width(" ".join(w.upper() if upper else w for w in ln.split()), font, track))
                 for li, ln in enumerate(lines)]
        img = Image.alpha_composite(img, backdrop_layer((W, band_h), boxes, asc + desc, cc))
    if cc.get("shadow", 0):
        sh = layer(lambda k: (0, 0, 0, 210), dy=2)
        img = Image.alpha_composite(img, sh.filter(ImageFilter.GaussianBlur(cc["shadow"])))
    if cc.get("glow", 0):
        gk = float(cc.get("glow_strength", 0.45))
        g = layer(lambda k: (*col, int(255 * gk * (1 if k < lit else dim_k))))
        img = Image.alpha_composite(img, g.filter(ImageFilter.GaussianBlur(cc["glow"])))
    # the words are drawn straight onto the shadow and glow (as v1 did), not blended over them
    layer(lambda k: (*col, 255 if k < lit else int(255 * dim_k)), into=img)
    img.save(path)


def caption_track(caps, word_times, font, cc, W, total, build):
    """Captions as one concat-demuxer image track (band-sized PNGs with durations).
    Returns (concat list path, overlay y)."""
    band_top, band_h = caption_band(cc)
    d = build / "captions"; d.mkdir(exist_ok=True)
    for old in d.glob("*.png"):
        old.unlink()
    blank = d / "blank.png"
    Image.new("RGBA", (W, band_h), (0, 0, 0, 0)).save(blank)
    segs = []                                              # (path, start, end)
    for ci, ((s, e, text), wts) in enumerate(zip(caps, word_times)):
        if cc.get("reveal", "word") == "word" and wts:
            for k, t in enumerate(wts):
                t_end = wts[k + 1] if k + 1 < len(wts) else e
                if t_end - t < 1e-3:
                    continue
                p = d / f"c{ci:03}_{k:02}.png"
                render_caption_state(text, k + 1, font, cc, W, band_top, band_h, p)
                segs.append((p, t, t_end))
        else:
            p = d / f"c{ci:03}.png"
            render_caption_state(text, 10 ** 6, font, cc, W, band_top, band_h, p)
            segs.append((p, s, e))
    lines, t = ["ffconcat version 1.0"], 0.0
    for p, s, e in sorted(segs, key=lambda x: x[1]):
        s = max(s, t)
        if e <= s:
            continue
        if s - t > 1e-3:
            lines += [f"file '{blank}'", f"duration {s - t:.4f}"]
        lines += [f"file '{p}'", f"duration {e - s:.4f}"]
        t = e
    lines += [f"file '{blank}'", f"duration {max(0.05, total - t):.4f}", f"file '{blank}'"]
    lst = build / "captions.ffconcat"
    lst.write_text("\n".join(lines) + "\n")
    return lst, band_top


def title_text(ep, cfg):
    t = str(cfg.get("title", {}).get("text", "")).strip()
    if t:
        return t
    post = ep / "post.txt"
    if post.exists():
        first = post.read_text(encoding="utf-8").strip().splitlines()
        if first and first[0].strip():
            return first[0].strip()
    edit = ep / "edit.toml"
    if edit.exists():
        m = re.match(r"#\s*Reel\s+\d+:\s*(.+)", edit.read_text(encoding="utf-8").splitlines()[0])
        if m:
            return m.group(1).strip()
    return ""


def _line_style(tc, i, n):
    """Style for title line i of n: per-line lists in [title] override the single values."""
    def pick(key, default):
        v = tc.get(key, default)
        return v[min(i, len(v) - 1)] if isinstance(v, list) else v
    return {"font": pick("font", "fonts/PublicSans-SemiBold.ttf"), "size": int(pick("size", 68)),
            "case": pick("case", "as_is"), "tracking": float(pick("tracking", 0.0))}


def _text_w(txt, font, track_px):
    return TS.width(font, txt, track_px)


def _draw_tracked(d, x_centre, y, txt, font, track_px, fill):
    TS.draw(d, (x_centre, y), txt, font, fill, track_px, "ma")


def backdrop_layer(size, boxes, line_h, sc):
    """A soft obsidian pill behind each line of text (x, y_top, width), so white type stays
    sharp when bright bloom passes under it. [captions] / [title] backdrop = opacity
    (0 = off), backdrop_blur = softness in px (default: half the line height)."""
    a = float(sc.get("backdrop", 0))
    blur = float(sc.get("backdrop_blur", 0) or line_h * 0.5)
    pad_x, pad_y = line_h * 0.55, line_h * 0.22
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x, y, w in boxes:
        d.rounded_rectangle([x - pad_x, y - pad_y, x + w + pad_x, y + line_h + pad_y],
                            radius=line_h * 0.6, fill=(6, 7, 9, int(255 * min(a, 1.0))))
    return im.filter(ImageFilter.GaussianBlur(blur))


def render_title(text, tc, W, H, path):
    """The hook title. '|' in the text forces a line break, and font, size, case and
    tracking (in em) can be lists, one value per line, for a two-tier title. Optional
    glow (a soft halo) and rule (a hairline under the title, px wide)."""
    parts = [x.strip() for x in text.split("|")] if "|" in text else None
    if parts is None:
        st = _line_style(tc, 0, 1)
        f0 = ImageFont.truetype(str(resolve_font(st["font"])), st["size"])
        t0 = text.upper() if st["case"] == "upper" else text
        parts = wrap(t0, f0, tc["max_width"]) if st["tracking"] == 0 else [t0]
        if st["tracking"] and _text_w(t0, f0, st["tracking"] * st["size"]) > tc["max_width"]:
            ws = t0.split()
            tr = st["tracking"] * st["size"]
            k = min(range(1, len(ws)), key=lambda k: max(_text_w(" ".join(ws[:k]), f0, tr),
                                                        _text_w(" ".join(ws[k:]), f0, tr)))
            parts = [" ".join(ws[:k]), " ".join(ws[k:])]
    rows = []
    for i, ln in enumerate(parts):
        st = _line_style(tc, i, len(parts))
        font = ImageFont.truetype(str(resolve_font(st["font"])), st["size"])
        txt = ln.upper() if st["case"] == "upper" else ln
        asc, desc = font.getmetrics()
        rows.append((txt, font, st["tracking"] * st["size"], asc + desc))
    gap = float(tc.get("line_gap", 0.18))
    block_h = sum(h for *_, h in rows) + sum(int(h * gap) for *_, h in rows[:-1])
    top = int(tc["centre_y"] - block_h / 2)
    ys, y = [], top
    for *_, h in rows:
        ys.append(y); y += h + int(h * gap)

    def layer(fill):
        im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        d = ImageDraw.Draw(im)
        for (txt, font, tr, _), yy in zip(rows, ys):
            _draw_tracked(d, W / 2, yy, txt, font, tr, fill)
        rule = int(tc.get("rule", 0))
        if rule:
            ry = top + block_h + int(tc.get("rule_gap", 22))
            d.line([(W / 2 - rule / 2, ry), (W / 2 + rule / 2, ry)], fill=fill, width=2)
        return im

    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    if float(tc.get("backdrop", 0)) > 0:
        boxes = [(W / 2 - _text_w(txt, font, tr) / 2, yy, _text_w(txt, font, tr))
                 for (txt, font, tr, _), yy in zip(rows, ys)]
        img = Image.alpha_composite(img, backdrop_layer((W, H), boxes, max(h for *_, h in rows), tc))
    if tc.get("shadow", 0):
        sh = layer((0, 0, 0, 230)).filter(ImageFilter.GaussianBlur(tc["shadow"]))
        img = Image.alpha_composite(img, sh)
    if tc.get("glow", 0):
        g = layer((255, 255, 255, int(255 * float(tc.get("glow_strength", 0.6)))))
        g = g.filter(ImageFilter.GaussianBlur(tc["glow"]))
        img = Image.alpha_composite(img, g)
    img = Image.alpha_composite(img, layer((255, 255, 255, 255)))
    img.save(path)


def resolve_font(rel):
    p = Path(rel)
    return p if p.is_absolute() else (HERE / p)


def render_watermark(logo, wc, path):
    """The logo at its brightest frame as a small white-on-transparent mark."""
    dur = probe_duration(logo)
    best = None
    for k in range(1, 8):                                   # the logo animates: take its peak
        t = dur * k / 8
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{t:.3f}", "-i", str(logo), "-frames:v", "1",
                            "-vf", f"scale={int(wc['width_px']) * 3}:-2:flags=area",
                            "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
        if r.returncode or not r.stdout:
            continue
        w3 = int(wc["width_px"]) * 3
        a = np.frombuffer(r.stdout, np.uint8).reshape(-1, w3).astype(np.float32)
        if best is None or a.mean() > best.mean():
            best = a
    if best is None:
        return None
    a = np.clip((best - 16) / 219, 0, 1)                    # video black is 16, white 235
    im = Image.fromarray((a * 255).astype(np.uint8)).resize(
        (int(wc["width_px"]), max(2, round(a.shape[0] / 3))), Image.LANCZOS)
    a = np.asarray(im).astype(np.float32)
    a = a / max(1.0, a.max()) * 255 * float(wc["opacity"])  # thin lines stay visible when small
    out = Image.new("RGBA", im.size, (255, 255, 255, 0))
    out.putalpha(Image.fromarray(a.astype(np.uint8)))
    out.save(path)
    return path


def pick_cutdown_start(visual, vis_in, length, main_dur, tail):
    """Start of the brightest, busiest `length` s of the visual (skipping its first second
    and the settle at the end)."""
    fps, w, h = 6, 135, 240
    r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{vis_in:.3f}", "-i", str(visual),
                        "-t", f"{main_dur:.3f}", "-vf", f"fps={fps},scale={w}:{h}",
                        "-f", "rawvideo", "-pix_fmt", "gray", "-"], capture_output=True)
    fr = np.frombuffer(r.stdout, np.uint8).reshape(-1, h, w).astype(np.float32)
    if len(fr) < 3:
        return 0.0
    bright = fr.mean(axis=(1, 2))
    motion = np.concatenate([[0], np.abs(np.diff(fr, axis=0)).mean(axis=(1, 2))])
    score = bright / (bright.max() + 1e-6) + motion / (motion.max() + 1e-6)
    win = int(length * fps)
    lo, hi = fps, len(fr) - win - int(tail * fps)
    if hi <= lo:
        return max(0.0, (main_dur - length) / 2)
    sums = np.convolve(score, np.ones(win), "valid")
    k = lo + int(np.argmax(sums[lo:hi]))
    return k / fps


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
    ap.add_argument("--cutdown", action="store_true",
                    help="short seamless loop of the visual with music and tones, for a separate post")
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

    if args.cutdown and (args.preview or args.captions):
        sys.exit("--cutdown can't be combined with --preview or --captions")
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
    ending = cfg.get("ending", {})
    loop_mode = ending.get("mode", "loop") == "loop"
    nar_dur = probe_duration(narration)
    off = float(tm["narration_offset_s"])
    main_dur = off + nar_dur + float(tm["tail_s"])
    logo_dur = 0.0 if loop_mode else probe_duration(logo)
    total = main_dur + logo_dur
    print(f"  narration {nar_dur:.2f}s -> visual {main_dur:.2f}s"
          + (f" + logo {logo_dur:.2f}s" if logo_dur else ", loops back to frame one") + f" = {total:.2f}s")
    # timing facts for anything that builds a visual to fit this reel
    band_top, band_h = caption_band(cc)
    (build / "timing.json").write_text(json.dumps({
        "narration_s": round(nar_dur, 3), "narration_offset_s": off,
        "visual_s": round(main_dur, 3), "logo_s": round(logo_dur, 3), "total_s": round(total, 3),
        "width": W, "height": H, "fps": FPS,
        "ending": "loop" if loop_mode else "logo",
        "loop_xfade_s": float(ending.get("loop_xfade_s", 1.4)) if loop_mode else 0.0,
        "caption_band_px": [int(cc["centre_y"] - cc["size"] * 1.6), int(cc["centre_y"] + cc["size"] * 1.6)],
        "title_band_px": [int(cfg["title"]["centre_y"] - cfg["title"]["size"] * 1.4),
                          int(cfg["title"]["centre_y"] + cfg["title"]["size"] * 1.4)]
                         if cfg.get("title", {}).get("enabled", True) else None,
        "title_until_s": float(cfg["title"]["hold_s"]) + float(cfg["title"]["fade_s"])
                         if cfg.get("title", {}).get("enabled", True) else 0.0,
        "pipeline_version": PIPELINE_VERSION,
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

    # ---- audio: voice + ducked music + beat tones, at the target loudness
    print("  voice     applying Ethereal filter")
    voice = build / "narration_ethereal.wav"
    ethereal(narration, voice, cfg["ethereal"])
    beats = load_beats(ep, cfg, vis_in)
    print(f"  mix       music{' (ducked)' if music and cfg['music'].get('duck_db', 0) else ''}"
          f"{f', {len(beats)} beat tones' if beats and cfg.get('tones', {}).get('enabled', True) else ''}"
          f", {cfg['mix']['target_lufs']} LUFS")
    mix_wav, bed_wav = make_mix(cfg, narration, voice, music, beats, off, total, loop_mode, build)

    if args.cutdown:
        return render_cutdown(ep, cfg, visual, vis_in, bed_wav, main_dur, logo, build, outdir, args, narration, srt)

    # ---- captions as one image track
    end_cap = main_dur - (float(ending.get("loop_xfade_s", 1.4)) if loop_mode else lc["blink_s"] / 2)
    caps = [(s, min(e, end_cap), t) for s, e, t in caps if s < end_cap]
    words = transcribe(narration, build, cfg["whisper"])
    wts = caption_word_times(caps, words, off)
    cap_list, cap_y = caption_track(caps, wts, font, cc, W, total, build)

    # ---- ffmpeg graph
    cmd = ["ffmpeg", "-y", "-v", "error", "-stats"]
    if loop:
        cmd += ["-stream_loop", "-1"]
    cmd += ["-ss", f"{vis_in:.3f}", "-i", str(visual)]                         # 0 visual
    cmd += ["-i", str(mix_wav)]                                                # 1 audio
    cmd += ["-f", "concat", "-safe", "0", "-i", str(cap_list)]                 # 2 captions
    nxt = 3
    g = []
    # out_range=tv: TouchDesigner MJPEG renders are full-range (yuvj420p); convert them so the
    # final is ordinary limited-range yuv420p rather than full-range flagged output
    g.append(f"[0:v]fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:out_range=tv,"
             f"crop={W}:{H},setsar=1,trim=duration={main_dur:.3f},setpts=PTS-STARTPTS,format=yuv420p,settb=1/{FPS}[vb]")
    if loop_mode:
        x = float(ending.get("loop_xfade_s", 1.4))
        g.append("[vb]split[va][vs]")
        g.append(f"[vs]trim=end_frame=1,loop=loop=-1:size=1,setpts=N/{FPS}/TB,trim=duration={x:.3f},settb=1/{FPS}[vfz]")
        g.append(f"[va][vfz]xfade=transition=fade:duration={x:.3f}:offset={main_dur - x:.3f}[v0]")
    else:
        g.append("[vb]null[v0]")
    g.append(f"[2:v]fps={FPS},format=rgba[capv]")
    g.append(f"[v0][capv]overlay=0:{cap_y}:format=auto:eof_action=pass[v1]")
    last = "v1"

    tcfg = cfg.get("title", {})
    ttext = title_text(ep, cfg) if tcfg.get("enabled", True) else ""
    if ttext:
        tpng = build / "title.png"
        render_title(ttext, tcfg, W, H, tpng)
        hold, fade = float(tcfg["hold_s"]), float(tcfg["fade_s"])
        cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{hold + fade:.3f}", "-i", str(tpng)]
        g.append(f"[{nxt}:v]format=rgba,fade=t=out:st={hold:.3f}:d={fade:.3f}:alpha=1[ti]")
        g.append(f"[{last}][ti]overlay=0:0:format=auto:eof_action=pass[v2]")
        last = "v2"; nxt += 1
        print(f"  title     \"{ttext}\" for {hold + fade:.1f}s")

    wc = cfg.get("watermark", {})
    if loop_mode and wc.get("enabled", True):
        wpng = render_watermark(logo, wc, build / "watermark.png")
        if wpng:
            cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{total:.3f}", "-i", str(wpng)]
            g.append(f"[{nxt}:v]format=rgba[wm]")
            g.append(f"[{last}][wm]overlay=(W-w)/2:{int(wc['centre_y'])}-h/2:format=auto:eof_action=pass[v3]")
            last = "v3"; nxt += 1

    t_until = (float(tcfg["hold_s"]) + float(tcfg["fade_s"])) if ttext else 0.0
    hin, hg, last, nxt = hud.overlay(cfg, W, H, FPS, total, build, nxt, last,
                                     readouts_path=ep / "visual" / "readouts.json",
                                     hide_until=t_until)
    if hg:
        cmd += hin; g += hg
        print("  hud       on")

    if loop_mode:
        g.append(f"[{last}]format=yuv420p[vcat]")
    else:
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
        cmd += ["-i", str(logo)]
        g.append(f"[{last}]fade=t=out:st={main_dur - half:.3f}:d={half:.3f}:color={bc},format=yuv420p[vmain]")
        g.append(f"[{nxt}:v]fps={FPS},scale={lw}:{lh}:out_range=tv,pad={W}:{H}:{lx}:{ly}:black,setsar=1,"
                 f"trim=duration={logo_dur:.3f},setpts=PTS-STARTPTS,"
                 f"fade=t=in:st=0:d={half:.3f}:color={bc},format=yuv420p[vlogo]")
        g.append("[vmain][vlogo]concat=n=2:v=1:a=0[vcat]")
        nxt += 1
    if args.preview:
        p = cfg["preview"]
        g.append(f"[vcat]scale={p['width']}:{p['height']},fps={p['fps']}[vout]")
    else:
        g.append("[vcat]null[vout]")
    g.append(f"[1:a]alimiter=limit=0.95:level=0,atrim=duration={total:.3f}[aout]")

    graph = ";".join(g)
    (build / "graph.txt").write_text(";\n".join(g))   # for debugging
    tag = "preview" if args.preview else f"{W}x{H}"
    out = outdir / f"{o.get('name', ep.name)}_{tag}.mp4"
    crf = cfg["preview"]["crf"] if args.preview else o["crf"]
    cmd += ["-filter_complex", graph, "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", "veryfast" if args.preview else o["preset"], "-crf", str(crf),
            *([] if args.preview else tune_args(o)), "-pix_fmt", "yuv420p", "-color_range", "tv", "-c:a", "aac", "-b:a", o["audio_bitrate"],
            "-movflags", "+faststart", "-t", f"{total:.3f}", str(out)]
    print(f"  rendering {out.name}")
    r = subprocess.run(cmd)
    if r.returncode != 0:
        sys.exit("ffmpeg failed (see above)")
    # what this render was made from, so `reel.py status/check` can tell when it's out of date
    (build / f"render_{'preview' if args.preview else 'final'}.json").write_text(json.dumps(
        render_manifest(cfg, visual, narration, srt), indent=1))
    print(f"Done: {out}")


def render_cutdown(ep, cfg, visual, vis_in, bed_wav, main_dur, logo, build, outdir, args, narration, srt):
    """A short seamless loop of the visual with the music and tones (no voice, captions or title)."""
    o, cut, wc = cfg["output"], cfg["cutdown"], cfg.get("watermark", {})
    W, H, FPS = o["width"], o["height"], o["fps"]
    L = float(cut["length_s"]); X = float(cut["xfade_s"])
    L = min(L, main_dur - 0.5)
    a = float(cut.get("start_s", -1))
    if a < 0:
        a = pick_cutdown_start(visual, vis_in, L, main_dur, float(cfg["timing"]["tail_s"]))
    a = max(0.0, min(a, main_dur - L))
    print(f"  cutdown   {L - X:.1f}s seamless loop from {a:.1f}s-{a + L:.1f}s of the visual")

    # audio: the bed (music + tones) over the same stretch, end crossfaded into its start
    bed = read_audio(bed_wav, 2)
    i0, n, xn = int(a * SR), int(L * SR), int(X * SR)
    seg = bed[i0:i0 + n]
    if len(seg) < n:
        seg = np.concatenate([seg, np.zeros((n - len(seg), 2))])
    outa = seg[xn:].copy()
    ramp = np.linspace(0, 1, xn)[:, None]
    outa[-xn:] = seg[n - xn:] * np.sqrt(1 - ramp) + seg[:xn] * np.sqrt(ramp)
    tmp = build / "cutdown_raw.wav"
    write_audio(tmp, outa)
    level = lufs(tmp)
    target = float(cfg["mix"]["target_lufs"]) - 1.0
    gain = 10 ** ((target - level) / 20) if level is not None and level > -70 else 1.0
    cut_wav = build / "cutdown.wav"
    write_audio(cut_wav, outa * gain)
    tmp.unlink()

    cmd = ["ffmpeg", "-y", "-v", "error", "-stats", "-ss", f"{vis_in + a:.3f}", "-t", f"{L + 0.2:.3f}",
           "-i", str(visual), "-i", str(cut_wav)]
    g = [f"[0:v]fps={FPS},scale={W}:{H}:force_original_aspect_ratio=increase:out_range=tv,crop={W}:{H},"
         f"setsar=1,trim=duration={L:.3f},setpts=PTS-STARTPTS,format=yuv420p,settb=1/{FPS},split[s1][s2]",
         f"[s1]trim=start={X:.3f},setpts=PTS-STARTPTS[b1]",
         f"[s2]trim=end={X:.3f},setpts=PTS-STARTPTS[b2]",
         f"[b1][b2]xfade=transition=fade:duration={X:.3f}:offset={L - 2 * X:.3f}[v0]"]
    last = "v0"
    if wc.get("enabled", True):
        wpng = render_watermark(logo, wc, build / "watermark.png")
        if wpng:
            cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{L:.3f}", "-i", str(wpng)]
            g.append(f"[2:v]format=rgba[wm]")
            g.append(f"[v0][wm]overlay=(W-w)/2:{int(wc['centre_y'])}-h/2:format=auto:eof_action=pass[v1]")
            last = "v1"
    g.append(f"[{last}]format=yuv420p[vout]")
    out = outdir / f"{o.get('name', ep.name)}_loop.mp4"
    cmd += ["-filter_complex", ";".join(g), "-map", "[vout]", "-map", "1:a",
            "-c:v", "libx264", "-preset", o["preset"], "-crf", str(o["crf"]), *tune_args(o), "-pix_fmt", "yuv420p",
            "-color_range", "tv", "-c:a", "aac", "-b:a", o["audio_bitrate"], "-movflags", "+faststart",
            "-t", f"{L - X:.3f}", str(out)]
    print(f"  rendering {out.name}")
    r = subprocess.run(cmd)
    if r.returncode != 0:
        sys.exit("ffmpeg failed (see above)")
    m = render_manifest(cfg, visual, narration, srt)
    m["cutdown"] = {"start_s": round(a, 3), "length_s": round(L - X, 3)}
    (build / "render_loop.json").write_text(json.dumps(m, indent=1))
    print(f"Done: {out}")

if __name__ == "__main__":
    main()
