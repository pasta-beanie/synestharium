#!/usr/bin/env python3
"""
Synestharium long-form YouTube videos: Ben's title and script in, a finished 16:9 video out.

Every video lives in youtube-videos/<N>/ (never pruned). Run from the synestharium folder:

    python3 reels/prod-pipeline/youtube.py init "<title>"             new folder, prints its path
    python3 reels/prod-pipeline/youtube.py script <N> [<file> | -]    Ben's script, verbatim -> script.txt
                                     (default: the '# <title>' entry in youtube-videos/topics.md,
                                     whose '## ' headings are the chapters)
    python3 reels/prod-pipeline/youtube.py narrate <N>                script.txt -> narration.wav (dry voice)
    python3 reels/prod-pipeline/youtube.py captions <N> [--recaption]  Whisper -> captions.srt, timing, chapters
    python3 reels/prod-pipeline/youtube.py chapters <N>               resolve chapters.toml against the narration
    python3 reels/prod-pipeline/youtube.py contact <N> [--chapter 3] [--per 6] [--times 0,12]
    python3 reels/prod-pipeline/youtube.py contact-sheet <N> [--scene ch03]   full-res 0/25/50/75/100%
                                                       keyframes per chapter -> debug_frames/ + inspection
    python3 reels/prod-pipeline/youtube.py stills <N> --at 95,600 [--full-res]       video-clock times
    python3 reels/prod-pipeline/youtube.py render <N> --preview [--chapter 3]          960x540 visual
    python3 reels/prod-pipeline/youtube.py render <N> [--chapter 3]                    full visual.mp4
    python3 reels/prod-pipeline/youtube.py assemble <N> [--preview]   title, captions, chapter cards, mix
    python3 reels/prod-pipeline/youtube.py thumbnail <N> --at 300 [--text "..."] [--pos center|upper|lower]
                                     [--side left|right --shift 0.2 --zoom 1.3]  title beside the figure
    python3 reels/prod-pipeline/youtube.py describe <N>               about.txt + chapter list -> description.txt
    python3 reels/prod-pipeline/youtube.py status [<N>]
    python3 reels/prod-pipeline/youtube.py check <N>
    python3 reels/prod-pipeline/youtube.py made <N>

Settings: defaults.toml (the reel template) < youtube.toml < youtube-videos/<N>/edit.toml.

Chapters
    chapters.toml in the video folder lists the chapters in order:

        [[chapter]]
        title = "The Clock Inside You"
        starts = "Every cell in your body"    # the chapter's first words, as in script.txt
        visual = "ch02.py"                    # optional; default ch<NN>.py, may be shared
        params = { seed = 4 }                 # optional, given to the visual as PARAMS

    The first chapter starts at 0:00. Each later chapter starts on its first word; its visual
    crossfades in over [chapters] xfade_s, centred on that word.

Chapter visuals: visual/chNN.py
    Each runs with these names already defined (do not redefine them):
        W, H, FPS   full-res frame size and frame rate
        DUR         the chapter's length in s, on its own clock, including the crossfades
        T0          where the chapter's clock starts on the video clock
        CHAPTER     dict: index, title, boundary_s (its first word, video clock), start_s, end_s,
                    first_word_s (its first word, chapter clock), text, words [{w, s, e}] on
                    the chapter clock
        TIMING      _build/timing.json (bands to keep clear, total length, ...)
        VIDEO       the video folder (Path)
        PARAMS      chapters.toml params for this chapter ({} if none)
    and must define dots(t) -> (array[N, 4] of x, y, intensity, radius in px; gain), t on the
    chapter clock (0..DUR). Optional, exactly as for a reel's sim.py (render_visual.py):
    lines(t), BEATS (chapter clock), CONTACT_T, GLOW, PAD, GAIN, BLOOM, BLOOM_RADIUS,
    MOTION_BLUR, SHUTTER, LOOK, LOOK_PARAMS. Other .py files in visual/ are shared helpers
    (import common); motion.py (easing, Tracks, Springs, cameras) is importable too.
    Also defined: XFADE (the crossfade length, s) and PREV_DOTS(t) / PREV_LINES(t), the
    previous chapter's dots(t) / lines(t) evaluated at the same moment on this chapter's
    clock (None in chapter 1).

Transitions between chapters
    By default chapter k crossfades from chapter k-1 over its first XFADE seconds. When both
    are v3 (LOOK = "v3") the dissolve happens in linear light before bloom and tone mapping,
    so it doesn't dip or double-bloom midway. A chapter that sets MORPH = True gets no
    dissolve: it draws its own first XFADE seconds, typically by starting from PREV_DOTS(t)
    and moving those points into its own shapes (motion.match / motion.morph). For a clean
    cut on the chapter's first word, a MORPH chapter returns PREV_DOTS(t) / PREV_LINES(t)
    until CHAPTER["first_word_s"], then its own shapes.

Rendering is chapter by chapter into cached segments (visual/out/full/ or out/preview/): a
segment is only redrawn when its chapter's code, its neighbour's (for the crossfade), a shared
helper, the timing or the renderer changes. The segments join losslessly into visual.mp4.
"""
from __future__ import annotations

import _venv  # noqa: F401  (re-runs inside the pinned venv)
import argparse
import datetime as dt
import gc
import hashlib
import importlib.util
import json
import math
import re
import subprocess
import sys
import time
import tomllib
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import assemble as A          # noqa: E402  (captions, title, watermark, Whisper, loudness)
import render_visual as RV    # noqa: E402  (the shared GPU renderer)
import contact_sheet as A_CS  # noqa: E402  (keyframe sheets + self-inspection)

ROOT = HERE.parent.parent
VIDEOS = ROOT / "youtube-videos"
LAST = VIDEOS / "last_video.txt"
CATALOG = VIDEOS / "catalog.json"
SR = A.SR
WORDS_PER_S = 1.8             # narration rate of the dry voice (video 1: 4271 words in 39.5 min)


# ----------------------------------------------------------------------------- basics

def video_dir(arg):
    d = Path(str(arg)).expanduser()
    if str(arg).isdigit() and not d.is_dir():
        d = VIDEOS / str(arg)
    d = d if d.is_absolute() else (Path.cwd() / d).resolve()
    if not d.is_dir():
        sys.exit(f"Not a video folder: {d}")
    return d


def load_config(d):
    with open(HERE / "defaults.toml", "rb") as f:
        cfg = tomllib.load(f)
    with open(HERE / "youtube.toml", "rb") as f:
        cfg = A.deep_merge(cfg, tomllib.load(f))
    if (d / "edit.toml").exists():
        with open(d / "edit.toml", "rb") as f:
            cfg = A.deep_merge(cfg, tomllib.load(f))
    A.TS.enabled = bool(cfg.get("typography", {}).get("kerning", True))
    return cfg


def title_of(cfg):
    return str(cfg.get("title", {}).get("text", "")).strip()


def sha(*parts):
    h = hashlib.sha1()
    for p in parts:
        h.update(p if isinstance(p, bytes) else str(p).encode())
        h.update(b"\0")
    return h.hexdigest()


def fmt_clock(t):
    t = int(math.floor(t + 1e-6))
    h, m, s = t // 3600, (t // 60) % 60, t % 60
    return f"{h}:{m:02}:{s:02}" if h else f"{m}:{s:02}"


def roman(n):
    out = ""
    for v, r in [(1000, "M"), (900, "CM"), (500, "D"), (400, "CD"), (100, "C"), (90, "XC"),
                 (50, "L"), (40, "XL"), (10, "X"), (9, "IX"), (5, "V"), (4, "IV"), (1, "I")]:
        while n >= v:
            out += r; n -= v
    return out


def smoothstep(x):
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "stream=codec_type,width,height,r_frame_rate,pix_fmt:format=duration",
                        "-of", "json", str(path)], capture_output=True, text=True)
    return json.loads(r.stdout) if r.returncode == 0 else None


def gray_frames(video, times, h=270):
    out = []
    for t in times:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t):.3f}", "-i", str(video),
                            "-frames:v", "1", "-vf", f"scale=-2:{h}", "-f", "rawvideo",
                            "-pix_fmt", "gray", "-"], capture_output=True)
        if r.returncode or not r.stdout:
            out.append(None); continue
        a = np.frombuffer(r.stdout, np.uint8)
        out.append(a.reshape(h, -1).astype(np.float32))
    return out


def files(d, cfg=None):
    cfg = cfg or load_config(d)
    name = cfg["output"].get("name", d.name)
    return {"script": d / "script.txt", "source": d / "script_source.md",
            "narration": d / "narration.wav", "captions": d / "captions.srt",
            "chapters_toml": d / "chapters.toml", "chapters": d / "_build" / "chapters.json",
            "timing": d / "_build" / "timing.json", "words": d / "_build" / "words.json",
            "brief": d / "visual" / "brief.md", "visual": d / "visual.mp4",
            "preview_visual": d / "visual" / "out" / "preview_visual.mp4",
            "preview": d / "out" / f"{name}_preview.mp4", "final": d / "out" / f"{name}_1080p.mp4",
            "thumbnail": d / "thumbnail.jpg", "about": d / "about.txt",
            "description": d / "description.txt", "made": d / "made.txt"}


# ----------------------------------------------------------------------------- init / script

def cmd_init(args):
    VIDEOS.mkdir(exist_ok=True)
    title = args.title.strip()
    if not title:
        sys.exit("Give the title.")
    nums = [int(p.name) for p in VIDEOS.iterdir() if p.is_dir() and p.name.isdigit()]
    last = int(LAST.read_text().strip()) if LAST.exists() else 0
    n = max(nums + [last]) + 1
    d = VIDEOS / str(n)
    d.mkdir()
    (d / "visual").mkdir()
    LAST.write_text(f"{n}\n")
    slug = "_".join(re.sub(r"[^a-z0-9 ]", "", title.lower()).split()[:6])
    (d / "edit.toml").write_text(
        f"# Video {n}: {title}\n"
        f"# Per-video overrides of reels/prod-pipeline/youtube.toml (and defaults.toml) go here.\n\n"
        f"[output]\nname = \"{n}_{slug}\"\n\n"
        f"[title]\ntext = {json.dumps(title, ensure_ascii=False)}\n", encoding="utf-8")
    print(d)


HEADING = re.compile(r"^\s{0,3}(#{1,6})\s+(.+?)\s*#*\s*$")
LINK = re.compile(r"\[([^\]]+)\]\([^)]*\)")


TOPICS = VIDEOS / "topics.md"
MADE_LINE = re.compile(r"^\s*-\s*\*\*Made:\*\*")
NUMBERED = re.compile(r"^(?:[IVXLCDM]+|\d+)[.):]\s+")


def topic_key(s):
    return re.sub(r"[^a-z0-9]+", " ", NUMBERED.sub("", s.strip()).lower()).strip()


def find_topic(title):
    """The entry in youtube-videos/topics.md whose '# ' heading matches the title:
    (first line index, end line index, lines). Case and punctuation don't matter."""
    if not TOPICS.exists():
        sys.exit(f"No {TOPICS}")
    lines = TOPICS.read_text(encoding="utf-8").replace("\r\n", "\n").split("\n")
    tops = [i for i, ln in enumerate(lines) if re.match(r"^#\s+\S", ln)]
    want = topic_key(title)
    for k, i in enumerate(tops):
        if topic_key(lines[i][1:]) == want:
            return i, (tops[k + 1] if k + 1 < len(tops) else len(lines)), lines
    names = ", ".join(f'"{lines[i][1:].strip()}"' for i in tops) or "none"
    sys.exit(f"No '# {title}' heading in {TOPICS.relative_to(ROOT)} (topics there: {names})")


def cmd_script(args):
    d = video_dir(args.video)
    if args.source in (None, ""):
        i0, i1, lines = find_topic(title_of(load_config(d)))
        src = "\n".join(ln for ln in lines[i0:i1] if not MADE_LINE.match(ln))
        print(f"topic     {TOPICS.relative_to(ROOT)}, line {i0 + 1}: {lines[i0].strip()}")
    else:
        src = sys.stdin.read() if args.source == "-" else Path(args.source).expanduser().read_text(encoding="utf-8")
    src = src.replace("\r\n", "\n").strip("\n") + "\n"
    (d / "script_source.md").write_text(src, encoding="utf-8")
    lines = src.split("\n")
    heads = [(i, m.group(1), m.group(2).strip()) for i, ln in enumerate(lines) if (m := HEADING.match(ln))]
    # a lone level-1 heading before any text is the document's title, not a chapter
    if heads and heads[0][1] == "#" and sum(1 for h in heads if h[1] == "#") == 1 and len(heads) > 1 \
            and not any(ln.strip() for ln in lines[:heads[0][0]]):
        heads = heads[1:]
        lines[next(i for i, ln in enumerate(lines) if HEADING.match(ln))] = ""
    head_rows = {i for i, _, _ in heads}
    sections, cur, cur_title = [], [], None
    for i, ln in enumerate(lines):
        if HEADING.match(ln):
            if i in head_rows:
                if any(x.strip() for x in cur):
                    sections.append((cur_title, cur))
                cur, cur_title = [], NUMBERED.sub("", HEADING.match(ln).group(2).strip())
            continue
        ln = LINK.sub(r"\1", ln)
        ln = re.sub(r"^\s*>\s?", "", ln)                               # quote
        ln = re.sub(r"^\s*[-*+]\s+", "", ln)                           # bullet
        ln = re.sub(r"(\*\*|__)(.+?)\1", r"\2", ln)                    # bold
        cur.append(re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", ln))  # *italic*
    if any(x.strip() for x in cur):
        sections.append((cur_title, cur))
    paras = []
    for _, body in sections:
        text = "\n".join(body).strip()
        paras.append(re.sub(r"\n\s*\n+", "\n\n", text))
    script = "\n\n".join(paras).strip() + "\n"
    (d / "script.txt").write_text(script, encoding="utf-8")
    nw = len(script.split())
    print(f"script.txt  {nw} words, about {nw / WORDS_PER_S / 60:.0f} min narrated")

    ct = d / "chapters.toml"
    if ct.exists() and not args.chapters:
        print("chapters.toml already exists: kept (pass --chapters to redraft it from the headings)")
        return
    if len(heads) >= 2:
        out = ["# Chapters, in order. Each starts at the first word of `starts` (matched against",
               "# script.txt). Titles come from the script's headings. See youtube.py's docstring.", ""]
        for k, (title, body) in enumerate(sections):
            first = " ".join(" ".join(body).split()[:7])
            out += ["[[chapter]]", f"title = {json.dumps(title or 'Introduction', ensure_ascii=False)}",
                    f"starts = {json.dumps(first, ensure_ascii=False)}",
                    f"visual = \"ch{k + 1:02}.py\"", ""]
        ct.write_text("\n".join(out), encoding="utf-8")
        untitled = " (the text before the first heading is chapter 1, \"Introduction\")" if sections[0][0] is None else ""
        print(f"chapters.toml  {len(sections)} chapters from the script's headings{untitled}")
    else:
        print("NO HEADINGS: the script has no section headings. Write chapters.toml yourself.")


def cmd_narrate(args):
    d = video_dir(args.video)
    r = subprocess.run([sys.executable, str(HERE / "reel.py"), "narrate", str(d)])
    if r.returncode:
        sys.exit(r.returncode)


# ----------------------------------------------------------------------------- captions / chapters

def write_timing(d, cfg, nar_dur):
    o, tm, cc, tc = cfg["output"], cfg["timing"], cfg["captions"], cfg["title"]
    off = float(tm["narration_offset_s"])
    total = off + nar_dur + float(tm["tail_s"])
    cards = cfg.get("chapter_cards", {})
    timing = {
        "narration_s": round(nar_dur, 3), "narration_offset_s": off,
        "visual_s": round(total, 3), "total_s": round(total, 3),
        "width": o["width"], "height": o["height"], "fps": o["fps"],
        "fade_out_s": float(tm.get("fade_out_s", 3.0)),
        "caption_band_px": [int(cc["centre_y"] - cc["size"] * 1.6), int(cc["centre_y"] + cc["size"] * 1.6)],
        "title_band_px": [int(tc["centre_y"] - tc["size"] * 1.4), int(tc["centre_y"] + tc["size"] * 1.4)]
                         if tc.get("enabled", True) else None,
        "title_until_s": float(tc["hold_s"]) + float(tc["fade_s"]) if tc.get("enabled", True) else 0.0,
        "chapter_card_box_px": [int(cards.get("x", 110)), int(cards.get("y", 96)),
                                int(cards.get("x", 110)) + 760, int(cards.get("y", 96)) + 60]
                               if cards.get("enabled", True) else None,
        "keep_clear": "focal point above caption_band_px; nothing lit in title_band_px "
                      "(+30 px above, +45 px below) until title_until_s",
        "words": "words.json (Whisper word times, narration clock)",
    }
    (d / "_build").mkdir(exist_ok=True)
    (d / "_build" / "timing.json").write_text(json.dumps(timing, indent=1))
    return timing


def cmd_captions(args):
    d = video_dir(args.video)
    cfg = load_config(d)
    f = files(d, cfg)
    for k in ("script", "narration"):
        if not f[k].exists():
            sys.exit(f"No {f[k].name} yet")
    if f["narration"].stat().st_mtime < f["script"].stat().st_mtime - 1 and not args.force:
        sys.exit("script.txt changed after narration.wav: run narrate again (or pass --force)")
    build = d / "_build"; build.mkdir(exist_ok=True)
    nar_dur = A.probe_duration(f["narration"])
    timing = write_timing(d, cfg, nar_dur)
    cc = cfg["captions"]
    font = ImageFont.truetype(str(A.resolve(cc["font"], cfg, HERE)), int(cc["size"]))
    words = A.transcribe(f["narration"], build, cfg["whisper"])
    srt = f["captions"]
    stale = srt.exists() and srt.stat().st_mtime < f["narration"].stat().st_mtime - 1
    if srt.exists() and not args.recaption and not stale:
        print("captions  kept your captions.srt")
    else:
        if stale and not args.recaption:
            print("captions  captions.srt was older than the narration: regenerated")
        caps = A.build_captions(words, f["script"].read_text(encoding="utf-8"), font, cc)
        off = timing["narration_offset_s"]
        A.write_srt(srt, [(s + off, e + off, t) for s, e, t in caps], font, cc)
        print(f"captions  wrote captions.srt ({len(caps)} phrases)")
    print(f"narration {nar_dur / 60:.1f} min -> video {fmt_clock(timing['total_s'])} "
          f"({timing['total_s']:.1f} s at {timing['width']}x{timing['height']}, {timing['fps']} fps)")
    if f["chapters_toml"].exists():
        resolve_chapters(d, cfg, verbose=True)
    else:
        print("chapters  no chapters.toml yet")


def resolve_chapters(d, cfg, verbose=False):
    f = files(d, cfg)
    if not f["chapters_toml"].exists():
        sys.exit("No chapters.toml in the video folder")
    if not f["words"].exists() or not f["timing"].exists():
        sys.exit("Run captions first (it writes the word times)")
    with open(f["chapters_toml"], "rb") as fh:
        spec = tomllib.load(fh).get("chapter", [])
    if not spec:
        sys.exit("chapters.toml has no [[chapter]] entries")
    timing = json.loads(f["timing"].read_text())
    words = json.loads(f["words"].read_text())["words"]
    tokens = f["script"].read_text(encoding="utf-8").split()
    times = A.align_times(tokens, words)
    ntok = [A.norm(t) for t in tokens]
    off, total = timing["narration_offset_s"], timing["total_s"]
    X = float(cfg["chapters"]["xfade_s"])
    idx, pos = [], 0
    for k, ch in enumerate(spec):
        want = [A.norm(w) for w in str(ch.get("starts", "")).split()][:8]
        want = [w for w in want if w]
        if k == 0:
            idx.append(0); continue
        if not want:
            sys.exit(f"chapter {k + 1} ({ch.get('title')}) has no `starts` words")
        hit = None
        for i in range(pos, len(ntok) - len(want) + 1):
            if ntok[i:i + len(want)] == want:
                hit = i; break
        if hit is None:   # fuzzy: best match of the first words, after the previous chapter
            best = (0.0, None)
            for i in range(pos, len(ntok)):
                s = sum(a == b for a, b in zip(ntok[i:i + len(want)], want)) / len(want)
                if s > best[0]:
                    best = (s, i)
            if best[0] < 0.6:
                sys.exit(f"Couldn't find chapter {k + 1}'s first words in script.txt: \"{ch.get('starts')}\"")
            hit = best[1]
        idx.append(hit); pos = hit + 1
    bounds = [0.0] + [off + times[i][0] for i in idx[1:]]
    problems = []
    for k in range(1, len(bounds)):
        if bounds[k] - bounds[k - 1] < max(float(cfg["chapters"]["min_s"]), 2 * X):
            problems.append(f"chapter {k} ({spec[k - 1].get('title')}) is only {bounds[k] - bounds[k - 1]:.1f} s")
    if total - bounds[-1] < float(cfg["chapters"]["min_s"]):
        problems.append(f"the last chapter is only {total - bounds[-1]:.1f} s")
    if problems:
        sys.exit("Chapters too short (YouTube needs 10 s or more each):\n  " + "\n  ".join(problems))
    starts = [0.0] + [b - X / 2 for b in bounds[1:]]
    chapters = []
    for k, ch in enumerate(spec):
        s0 = starts[k]
        end = starts[k + 1] + X if k + 1 < len(spec) else total
        b_next = bounds[k + 1] if k + 1 < len(spec) else total
        tok_end = idx[k + 1] if k + 1 < len(idx) else len(tokens)
        ws = [{"w": w["w"], "s": round(w["s"] + off - s0, 3), "e": round(w["e"] + off - s0, 3)}
              for w in words if bounds[k] - 0.05 <= w["s"] + off < b_next - 0.05]
        chapters.append({"index": k, "title": str(ch.get("title", f"Chapter {k + 1}")),
                         "visual": str(ch.get("visual", f"ch{k + 1:02}.py")), "params": ch.get("params", {}),
                         "boundary_s": round(bounds[k], 3), "start_s": round(s0, 3), "end_s": round(end, 3),
                         "dur_s": round(end - s0, 3), "first_word_s": round(bounds[k] - s0, 3),
                         "text": " ".join(tokens[idx[k]:tok_end]), "words": ws})
    meta = {"xfade_s": X, "total_s": total, "fps": timing["fps"], "width": timing["width"],
            "height": timing["height"], "chapters": chapters}
    f["chapters"].write_text(json.dumps(meta, indent=1))
    if verbose:
        print(f"chapters  {len(chapters)}, crossfade {X:.1f} s")
        for ch in chapters:
            print(f"  {fmt_clock(ch['boundary_s']):>7}  {ch['dur_s']:6.1f} s  {ch['visual']:<10} {ch['title']}")
    return meta


def cmd_chapters(args):
    d = video_dir(args.video)
    resolve_chapters(d, load_config(d), verbose=True)


def chapters_meta(d, cfg):
    f = files(d, cfg)
    if not f["chapters"].exists() or f["chapters"].stat().st_mtime < f["chapters_toml"].stat().st_mtime \
            or f["chapters"].stat().st_mtime < f["words"].stat().st_mtime:
        return resolve_chapters(d, cfg)
    return json.loads(f["chapters"].read_text())


# ----------------------------------------------------------------------------- visual

class Video:
    """Draws the whole video's visual, chapter by chapter, crossfading between chapters."""

    def __init__(self, d, cfg, w, h, sub=1, deep=False):
        """deep: frames come back as uint16 for the 10-bit intermediate (v2 chapters are
        widened exactly, x257)."""
        self.d, self.cfg, self.w, self.h, self.sub, self.deep = d, cfg, w, h, sub, deep
        self.meta = chapters_meta(d, cfg)
        self.timing = json.loads(files(d, cfg)["timing"].read_text())
        self.ch = self.meta["chapters"]
        self.X = self.meta["xfade_s"]
        self.mods, self.rends = {}, {}
        self._audio = None
        vis = str(d / "visual")
        if vis not in sys.path:
            sys.path.insert(0, vis)

    def sim(self, k):
        if k not in self.mods:
            ch = self.ch[k]
            path = self.d / "visual" / ch["visual"]
            if not path.exists():
                sys.exit(f"No visual/{ch['visual']} for chapter {k + 1} ({ch['title']})")
            spec = importlib.util.spec_from_file_location(f"yt_chapter_{k:02}", path)
            mod = importlib.util.module_from_spec(spec)
            T = self.timing
            mod.__dict__.update(W=T["width"], H=T["height"], FPS=T["fps"], DUR=ch["dur_s"],
                                T0=ch["start_s"], CHAPTER=ch, TIMING=T, VIDEO=self.d,
                                PARAMS=dict(ch.get("params") or {}), XFADE=self.X,
                                PREV_DOTS=self._prev_fn(k, "dots"),
                                PREV_LINES=self._prev_fn(k, "lines"),
                                AUDIO=self.audio().shifted(ch["start_s"]))
            spec.loader.exec_module(mod)
            if not hasattr(mod, "dots"):
                sys.exit(f"visual/{ch['visual']} must define dots(t)")
            self.mods[k] = mod
        return self.mods[k]

    def audio(self):
        """AUDIO envelopes on the video clock (each chapter gets them shifted by its T0)."""
        if self._audio is None:
            cfg, T, d = self.cfg, self.timing, self.d
            mc = cfg["music"]
            musics = [A.resolve(p, cfg, HERE) for p in mc.get("files", [])] if mc.get("files") else \
                     ([A.resolve(mc["file"], cfg, HERE)] if str(mc.get("file", "")).strip() else [])
            fps = int(T["fps"])
            self._audio = RV.audio.analyse(files(d, cfg)["narration"], musics, float(T["narration_offset_s"]),
                                           float(T["total_s"]), fps, float(mc.get("start_s", 0.0)),
                                           cache=d / "_build" / f"audio_{fps}.npz")
        return self._audio

    def _prev_fn(self, k, what):
        """The previous chapter's dots(t) / lines(t), called on chapter k's clock (so a
        MORPH chapter can start from the shapes the last one left). None for chapter 1."""
        if k == 0:
            return None
        off = self.ch[k]["start_s"] - self.ch[k - 1]["start_s"]

        def fn(t):
            prev = self.sim(k - 1)
            if what == "dots":
                return prev.dots(t + off)
            return prev.lines(t + off) if hasattr(prev, "lines") else np.zeros((0, 6), "f4")
        return fn

    def renderer(self, k):
        if k not in self.rends:
            self.release_far(k)
            sub = self.sub if self.sub > 0 else int(getattr(self.sim(k), "MOTION_BLUR", RV.MOTION_BLUR))
            self.rends[k] = RV.Renderer(self.sim(k), self.w, self.h, sub, deep=self.deep)
        return self.rends[k]

    def release_far(self, k):
        """Free the GL contexts and the sim modules of chapters more than one away from k
        (a chapter only ever needs itself and the one before, for the crossfade)."""
        far = [j for j in self.rends if abs(j - k) > 1]
        for j in far:
            self.rends.pop(j).release()
        gone = [j for j in self.mods if abs(j - k) > 1]
        for j in gone:
            mod = self.mods.pop(j)
            sys.modules.pop(mod.__name__, None)
            mod.__dict__.clear()                 # break cycles through the sim's own closures
        if far or gone:
            gc.collect()

    def chapter_at(self, t):
        k = 0
        for i, ch in enumerate(self.ch):
            if t >= ch["start_s"]:
                k = i
        return k

    def frame(self, t, fidx=0, fps=30):
        k = self.chapter_at(t)
        rk, tk = self.renderer(k), t - self.ch[k]["start_s"]
        a = tk / self.X if k > 0 else 1.0
        if a >= 1.0 or getattr(self.sim(k), "MORPH", False):
            return self._widen(rk.frame(tk, fidx, fps))   # MORPH: the chapter draws its own way in
        rp, tp = self.renderer(k - 1), t - self.ch[k - 1]["start_s"]
        a = smoothstep(a)
        if rk.look == "v3" and rp.look == "v3":
            # v3: dissolve in linear light, then one bloom + tone map (no mid-fade dip)
            L = rp.light(tp, fidx, fps) * np.float32(1 - a) + rk.light(tk, fidx, fps) * np.float32(a)
            return self._widen(rk.frame_from_light(L, fidx))
        cur = self._widen(rk.frame(tk, fidx, fps))
        prev = self._widen(rp.frame(tp, fidx, fps))
        if self.deep:
            return np.clip(prev * (1 - a) + cur.astype(np.float32) * a + 0.5, 0, 65535).astype(np.uint16)
        return np.clip(prev * (1 - a) + cur.astype(np.float32) * a + 0.5, 0, 255).astype(np.uint8)

    def looks(self):
        """The set of looks the chapters use (loads each sim once, keeping memory flat)."""
        out = set()
        for k in range(len(self.ch)):
            self.release_far(k)
            out.add(RV.look_of(self.sim(k)))
        return out

    def _widen(self, f):
        return f.astype(np.uint16) * np.uint16(257) if self.deep and f.dtype == np.uint8 else f

    def beats(self):
        out = []
        for k, ch in enumerate(self.ch):
            self.release_far(k)
            for b in getattr(self.sim(k), "BEATS", []) or []:
                b = list(b) if isinstance(b, (list, tuple)) else [b]
                t = float(b[0]) + ch["start_s"]
                if ch["start_s"] <= t < ch["end_s"]:
                    out.append([round(t, 3)] + [x if x is None else float(x) for x in b[1:3]])
        out.sort(key=lambda b: b[0])
        (self.d / "visual" / "beats.json").write_text(json.dumps(out))
        self.readouts()
        return out

    def readouts(self, fps=4):
        """visual/readouts.json (video clock) from each chapter's READOUTS(t), for the HUD."""
        samples = []
        for k, ch in enumerate(self.ch):
            self.release_far(k)
            fn = getattr(self.sim(k), "READOUTS", None)
            if fn is None:
                continue
            t0 = ch["start_s"] if k == 0 else ch["start_s"] + self.X / 2
            t1 = self.ch[k + 1]["start_s"] + self.X / 2 if k + 1 < len(self.ch) else ch["end_s"]
            samples += A.hud.sample_readouts(fn, t0 - ch["start_s"], t1 - ch["start_s"], fps,
                                             t_offset=ch["start_s"])
        p = self.d / "visual" / "readouts.json"
        if samples:
            A.hud.write_readouts(p, samples, fps)
        else:
            p.unlink(missing_ok=True)


def code_hash(d, meta):
    """Per-chapter fingerprints: the chapter's own file, and the shared helpers."""
    vis = d / "visual"
    used = {ch["visual"] for ch in meta["chapters"]}
    helpers = sorted(p for p in vis.glob("*.py") if p.name not in used)
    shared = sha(*[p.name + p.read_text(encoding="utf-8") for p in helpers],
                 (HERE / "render_visual.py").read_text(encoding="utf-8"))
    own = {}
    for ch in meta["chapters"]:
        p = vis / ch["visual"]
        own[ch["index"]] = sha(p.read_text(encoding="utf-8") if p.exists() else "missing",
                               json.dumps({k: ch[k] for k in ch}, sort_keys=True))
    return shared, own


def segment_plan(meta, fps):
    ch = meta["chapters"]
    bounds = [0.0] + [c["start_s"] for c in ch[1:]] + [meta["total_s"]]
    return [(k, round(bounds[k] * fps), round(bounds[k + 1] * fps)) for k in range(len(ch))]


def cmd_render(args):
    d = video_dir(args.video)
    cfg = load_config(d)
    o, p = cfg["output"], cfg["preview"]
    if args.preview:
        w, h, fps, sub, crf, sdir = p["width"], p["height"], p["fps"], 1, 22, d / "visual" / "out" / "preview"
    else:
        w, h, fps = o["width"], o["height"], o["fps"]
        sub = int(args.motion_blur or cfg["render"]["motion_blur"])
        crf, sdir = int(cfg["render"]["crf"]), d / "visual" / "out" / "full"
    sdir.mkdir(parents=True, exist_ok=True)
    V = Video(d, cfg, w, h, sub)
    beats = V.beats()
    print(f"  {len(beats)} beats -> visual/beats.json")
    # 10-bit intermediate when any chapter uses the v3 look ([render] ten_bit = "auto"),
    # so its gradients and grain reach the final encode without 8-bit banding
    tb = cfg["render"].get("ten_bit", "auto")
    if not args.preview and (tb is True or (tb == "auto" and "v3" in V.looks())):
        V.deep = True
        crf = int(cfg["render"].get("crf_10bit", RV.CRF_10BIT))
    deep = ["10bit"] if V.deep else []
    shared, own = code_hash(d, V.meta)
    plan = segment_plan(V.meta, fps)
    only = {int(x) - 1 for x in args.chapter.split(",")} if args.chapter else None
    todo = []
    for k, f0, f1 in plan:
        key = sha(shared, own[k], own.get(k - 1, ""), w, h, fps, sub, crf, f0, f1, V.X, *deep)
        seg = sdir / f"seg{k + 1:02}.mp4"
        rec = sdir / f"seg{k + 1:02}.json"
        fresh = seg.exists() and rec.exists() and json.loads(rec.read_text()).get("key") == key
        if not fresh and (only is None or k in only):
            todo.append((k, f0, f1, key, seg, rec))
    nfr = sum(f1 - f0 for _, f0, f1, *_ in todo)
    print(f"{'preview' if args.preview else 'full'} {w}x{h}@{fps}, motion blur x{sub}: "
          f"{len(todo)} of {len(plan)} chapter segments to draw ({nfr / fps / 60:.1f} min of video)")
    t_start = time.time(); done = 0
    for k, f0, f1, key, seg, rec in todo:
        enc = RV.encode(w, h, fps, f1 - f0, seg, crf, V.deep)
        last = time.time()
        for i in range(f0, f1):
            enc.stdin.write(V.frame(i / fps, i, fps).tobytes())
            done += 1
            if time.time() - last > 20:
                last = time.time()
                rate = done / (last - t_start)
                print(f"  chapter {k + 1}: {fmt_clock(i / fps)} of {fmt_clock(f1 / fps)}  "
                      f"({rate:.1f} fps, about {(nfr - done) / rate / 60:.0f} min left)", flush=True)
        enc.stdin.close()
        if enc.wait() != 0:
            sys.exit("ffmpeg failed while encoding")
        rec.write_text(json.dumps({"key": key, "frames": f1 - f0}))
        print(f"  wrote {seg.relative_to(d)}  ({(f1 - f0) / fps:.1f} s)")
    # join, if every segment is there and current
    segs = [sdir / f"seg{k + 1:02}.mp4" for k, *_ in plan]
    keys_ok = all((sdir / f"seg{k + 1:02}.json").exists() and json.loads((sdir / f"seg{k + 1:02}.json").read_text())["key"]
                  == sha(shared, own[k], own.get(k - 1, ""), w, h, fps, sub, crf, f0, f1, V.X, *deep) for k, f0, f1 in plan)
    if not keys_ok or not all(s.exists() for s in segs):
        print("Not joined: some chapters aren't drawn yet (render without --chapter to finish)")
        return
    out = files(d, cfg)["preview_visual"] if args.preview else files(d, cfg)["visual"]
    lst = sdir / "segments.txt"
    lst.write_text("".join(f"file '{s}'\n" for s in segs))
    A.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lst),
           "-c", "copy", "-movflags", "+faststart", str(out)])
    print(f"wrote {out.relative_to(d)}  ({A.probe_duration(out):.1f} s, in {(time.time() - t_start) / 60:.1f} min)")


def cmd_contact(args):
    d = video_dir(args.video)
    cfg = load_config(d)
    tw, th = 320, 180
    V = Video(d, cfg, tw, th, 1)
    T = V.timing
    s = th / T["height"]
    rows = []
    sel = [int(x) - 1 for x in args.chapter.split(",")] if args.chapter else range(len(V.ch))
    for k in sel:
        ch = V.ch[k]
        if args.times:
            ts = [ch["start_s"] + float(x) for x in args.times.split(",")]
        elif hasattr(V.sim(k), "CONTACT_T"):
            ts = [ch["start_s"] + float(x) for x in V.sim(k).CONTACT_T]
        else:
            a, b = ch["boundary_s"], min(ch["end_s"], V.meta["total_s"]) - 0.05
            n = args.per
            ts = [a + (b - a) * i / (n - 1) for i in range(n)]
        rows.append((k, ts))
    cols = max(len(ts) for _, ts in rows)
    sheet = Image.new("L", (cols * (tw + 6) + 6, len(rows) * (th + 30) + 6), 30)
    dr = ImageDraw.Draw(sheet)
    font = ImageFont.load_default()
    band = T["caption_band_px"]
    for r, (k, ts) in enumerate(rows):
        for c, t in enumerate(ts):
            x, y = 6 + c * (tw + 6), 6 + r * (th + 30)
            sheet.paste(Image.fromarray(V.frame(t, 0, T["fps"])), (x, y))
            for yy in band:
                dr.line([(x, y + yy * s), (x + 8, y + yy * s)], fill=140)
            if T.get("title_band_px") and t < T["title_until_s"]:
                for yy in T["title_band_px"]:
                    dr.line([(x + tw - 8, y + yy * s), (x + tw, y + yy * s)], fill=200)
            dr.text((x + 3, y + th + 4), f"ch{k + 1} {fmt_clock(t)} (+{t - V.ch[k]['start_s']:.1f})", fill=200, font=font)
    out = d / "visual" / "out" / (f"contact_ch{'-'.join(str(k + 1) for k, _ in rows)}.png" if args.chapter
                                  else "contact_all.png")
    out.parent.mkdir(parents=True, exist_ok=True)
    sheet.save(out)
    print(f"wrote {out}")


def cmd_contact_sheet(args):
    """Full-res keyframes at 0/25/50/75/100 % of each chapter (or --scene chNN[,chMM]) with
    the full render's motion blur, into <video>/debug_frames/ with a grid and inspect.json."""
    d = video_dir(args.video)
    cfg = load_config(d)
    o = cfg["output"]
    V = Video(d, cfg, o["width"], o["height"], int(cfg["render"]["motion_blur"]))
    T = {**V.timing, "height": o["height"]}
    fps = int(o["fps"])
    sel = range(len(V.ch))
    if args.scene:
        sel = [int(x.strip().lower().removeprefix("ch")) - 1 for x in args.scene.split(",")]
        bad = [k + 1 for k in sel if not 0 <= k < len(V.ch)]
        if bad:
            sys.exit(f"no chapter {bad} (the video has {len(V.ch)})")
    rows = []
    for k in sel:
        ch = V.ch[k]
        frames = []
        for pct, t in zip(A_CS.PCTS, A_CS.keyframe_times(ch["start_s"], ch["end_s"], fps)):
            i = round(t * fps)
            img = V.frame(i / fps, i, fps)
            frames.append((pct, i / fps, img, A_CS.inspect(img, T, i / fps, o["height"] / V.timing["height"],
                                                          RV.look_of(V.sim(k)))))
        rows.append((f"ch{k + 1:02} {ch['title']}", frames))
    name = "contact_sheet.png" if not args.scene else \
        f"contact_sheet_{'-'.join(f'ch{k + 1:02}' for k in sel)}.png"
    A_CS.save(d / "debug_frames", rows, T, name)
    for k in list(V.rends):
        V.rends.pop(k).release()


def cmd_stills(args):
    d = video_dir(args.video)
    cfg = load_config(d)
    o = cfg["output"]
    w, h = (o["width"], o["height"]) if args.full_res else (960, 540)
    V = Video(d, cfg, w, h, int(cfg["render"]["motion_blur"]) if args.full_res else 1)
    out = d / "visual" / "out"; out.mkdir(parents=True, exist_ok=True)
    for t in [float(x) for x in args.at.split(",")]:
        p = out / f"still_{t:07.1f}{'_full' if args.full_res else ''}.png"
        Image.fromarray(V.frame(t, 0, o["fps"])).save(p)
        print(f"wrote {p}")


# ----------------------------------------------------------------------------- audio (streamed)

class OLA:
    """Overlap-add FFT convolution, block by block, so 25 minutes never sit in memory at once."""

    def __init__(self, ir, block):
        self.L = len(ir)
        self.nfft = 1 << (block + self.L - 2).bit_length()
        self.H = np.fft.rfft(ir, self.nfft)
        self.tail = np.zeros(self.L - 1)

    def push(self, x):
        y = np.fft.irfft(np.fft.rfft(x, self.nfft) * self.H, self.nfft)[:len(x) + self.L - 1]
        y[:self.L - 1] += self.tail
        self.tail = y[len(x):].copy()
        return y[:len(x)]


def ethereal_irs(ec, seed):
    """The assembler's Ethereal IR pair (same random draws), band-limited once up front."""
    rng = np.random.default_rng(seed)
    rt60 = float(ec["decay_s"])
    n_ir = int(SR * min(rt60 * 1.2, 6.0))
    t = np.arange(n_ir) / SR
    env = 10 ** (-3 * t / rt60)
    pre = np.zeros(int(SR * ec["predelay_ms"] / 1000))

    def tail():
        return np.concatenate([pre, rng.standard_normal(n_ir) * env])
    width = float(ec.get("width", 0.8))
    common = tail()
    irs = [common * (1 - width) + tail() * width for _ in range(2)]
    hp, lp = float(ec["wet_highpass_hz"]), float(ec["wet_lowpass_hz"])
    out = []
    for ir in irs:
        ir = ir / np.sqrt(np.sum(ir ** 2))
        nfft = 1 << (len(ir) * 2).bit_length()
        f = np.fft.rfftfreq(nfft, 1 / SR)
        band = (1j * f / hp / (1 + 1j * f / hp)) * (1 / (1 + 1j * f / lp))
        out.append(np.fft.irfft(np.fft.rfft(ir, nfft) * band, nfft)[:len(ir) + SR // 20])
    return out


class Music:
    """The bed: files played in order and repeated, each crossfaded into the next."""

    def __init__(self, paths, start_s, xf_s):
        self.paths, self.i = paths, 0
        self.xf = int(xf_s * SR)
        self.buf = self._load(paths[0])[int(start_s * SR):]

    def _load(self, p):
        return A.read_audio(p, 2).astype(np.float64)

    def read(self, m):
        while len(self.buf) < m + self.xf:
            self.i += 1
            nxt = self._load(self.paths[self.i % len(self.paths)])
            x = min(self.xf, len(self.buf), len(nxt))
            r = np.linspace(0, np.pi / 2, x)[:, None]
            head = self.buf[:len(self.buf) - x]
            mid = self.buf[len(self.buf) - x:] * np.cos(r) + nxt[:x] * np.sin(r)
            self.buf = np.concatenate([head, mid, nxt[x:]])
        out, self.buf = self.buf[:m], self.buf[m:]
        return out


def long_mix(d, cfg, narration, beats, off, total):
    """Voice (dry + Ethereal tail) + ducked, crossfaded music + beat tones, block by block.
    Writes _build/mix_raw.wav and returns (path, the gain in dB that reaches target_lufs)."""
    build = d / "_build"
    mc, tc, ec = cfg["music"], cfg.get("tones", {}), cfg["ethereal"]
    musics = [A.resolve(p, cfg, HERE) for p in mc.get("files", [])] if mc.get("files") else \
             ([A.resolve(mc["file"], cfg, HERE)] if str(mc.get("file", "")).strip() else [])
    key = sha(A.fingerprint(narration), json.dumps(beats), off, total,
              json.dumps([mc, tc, ec], sort_keys=True, default=str), *[A.fingerprint(p) for p in musics])
    out = build / "mix_raw.wav"
    rec = build / "mix_raw.json"
    if out.exists() and rec.exists() and json.loads(rec.read_text()).get("key") == key:
        return out, json.loads(rec.read_text())["gain_db"]
    for p in musics:
        if not p.exists():
            sys.exit(f"music file not found: {p}")
    print("  mix       voice + Ethereal tail, music, tones (block by block)")
    n, off_n, B = int(round(total * SR)), int(round(off * SR)), 1 << 19
    dry = A.read_audio(narration, 1)[:, 0]
    nv = len(dry) + SR // 2

    # the voice (dry + Ethereal tail) is computed twice rather than kept on disk: once to match
    # its loudness to the dry voice (as assemble.py does), once for the mix
    def voice_blocks():
        olas = [OLA(ir, B) for ir in ethereal_irs(ec, 7)] if ec.get("enabled", True) else None
        for s0 in range(0, nv, B):
            x = np.zeros(min(B, nv - s0)); seg = dry[s0:s0 + B]; x[:len(seg)] = seg
            st = np.stack([x, x], axis=1) * float(ec.get("dry", 1.0))
            if olas:
                st += float(ec["wet"]) * np.stack([o.push(x) for o in olas], axis=1)
            yield s0, st

    sq_in = float(np.sum(dry.astype(np.float64) ** 2)); sq_out = 0.0
    for s0, st in voice_blocks():
        k = max(0, min(len(st), len(dry) - s0))
        sq_out += float(np.sum(st[:k] ** 2)) / 2
    vscale = math.sqrt(sq_in / max(sq_out, 1e-12)) if ec.get("enabled", True) else 1.0

    class VoiceStream:                       # the voice on the video clock, read in order
        def __init__(self):
            self.gen, self.buf = voice_blocks(), np.zeros((off_n, 2))

        def read(self, m):
            while len(self.buf) < m:
                nxt = next(self.gen, None)
                if nxt is None:
                    self.buf = np.concatenate([self.buf, np.zeros((m - len(self.buf), 2))]); break
                self.buf = np.concatenate([self.buf, nxt[1] * vscale])
            out, self.buf = self.buf[:m], self.buf[m:]
            return out
    voice = VoiceStream()

    # music ducking: the assembler's envelope, computed per 10 ms frame
    hop = SR // 100
    frames = n // hop
    v = np.zeros(frames * hop, dtype=np.float32)
    m = max(0, min(len(dry), len(v) - off_n)); v[off_n:off_n + m] = dry[:m]
    rms = np.sqrt(np.mean(v.reshape(frames, hop).astype(np.float64) ** 2, axis=1) + 1e-12)
    del v
    duck = float(mc.get("duck_db", 0))
    if duck > 0 and np.any(rms > 1e-6):
        active = (rms > 0.12 * np.percentile(rms[rms > 1e-6], 95)).astype(float)
        a = np.exp(-1 / max(1, mc.get("duck_attack_ms", 120) / 10))
        r = np.exp(-1 / max(1, mc.get("duck_release_ms", 700) / 10))
        env = np.zeros(frames); e = 0.0
        for i in range(frames):
            kk = a if active[i] > e else r
            e = kk * e + (1 - kk) * active[i]
            env[i] = e
        duck_g = 1 - (1 - 10 ** (-duck / 20)) * env
    else:
        duck_g = np.ones(max(1, frames))
    centres = np.arange(len(duck_g)) * hop + hop / 2

    music = Music(musics, float(mc.get("start_s", 0)), float(mc.get("crossfade_s", 6))) if musics else None
    mg = 10 ** (float(mc["gain_db"]) / 20)
    tones_on = tc.get("enabled", True) and beats
    if tones_on:
        pitches = [float(p) for p in tc["pitches_hz"]]
        tdur = int(SR * float(tc["decay_s"]) * 2.5)
        tt = np.arange(tdur) / SR
        tenv = np.minimum(tt / 0.008, 1.0) * np.exp(-tt / float(tc["decay_s"]) * 3.0)
        tamp = 10 ** (float(tc["gain_db"]) / 20)
        rw = float(tc.get("reverb_wet", 0.45))
        tolas = [OLA(ir, B) for ir in ethereal_irs(ec, 11)]
        bl = [(int(bt * SR), max(0.0, min(st, 1.5)),
               pitches[p % len(pitches)] if p is not None else pitches[(i * 2) % len(pitches)])
              for i, (bt, st, p) in enumerate(beats)]

    enc = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2",
                            "-i", "-", "-c:a", "pcm_f32le", str(out)], stdin=subprocess.PIPE)
    for s in range(0, n, B):
        mlen = min(B, n - s)
        blk = voice.read(mlen)
        bed = np.zeros((mlen, 2))
        tsec = (s + np.arange(mlen)) / SR
        if music:
            g = np.interp(s + np.arange(mlen), centres, duck_g)
            fade = np.minimum(1, tsec / max(1e-3, mc["fade_in_s"])) * \
                np.minimum(1, (total - tsec) / max(1e-3, mc["fade_out_s"]))
            bed += music.read(mlen) * (mg * g * np.clip(fade, 0, 1))[:, None]
        if tones_on:
            tone = np.zeros(mlen)
            for k0, st, f0 in bl:
                if k0 + tdur <= s or k0 >= s + mlen:
                    continue
                lo, hi = max(k0, s), min(k0 + tdur, s + mlen)
                tk = tt[lo - k0:hi - k0]; ev = tenv[lo - k0:hi - k0]
                tone[lo - s:hi - s] += tamp * st * (np.sin(2 * np.pi * f0 * tk)
                                                   + 0.22 * np.sin(2 * np.pi * 2 * f0 * tk) * np.exp(-tk * 2.5)
                                                   + 0.07 * np.sin(2 * np.pi * 3.01 * f0 * tk) * np.exp(-tk * 5)) * ev
            bed += rw * np.stack([o.push(tone) for o in tolas], axis=1)
            bed += tone[:, None] * (1 - rw * 0.5)
        enc.stdin.write((blk + bed).astype(np.float32).tobytes())
    enc.stdin.close()
    if enc.wait():
        sys.exit("ffmpeg failed writing the mix")
    level = A.lufs(out)
    gain = float(cfg["mix"]["target_lufs"]) - level if level is not None else 0.0
    rec.write_text(json.dumps({"key": key, "lufs": level, "gain_db": round(gain, 2)}))
    print(f"  mix       {level:.1f} LUFS raw, {gain:+.1f} dB to reach {cfg['mix']['target_lufs']}")
    return out, gain


# ----------------------------------------------------------------------------- picture extras

def text_layer(size, rows, fill):
    im = Image.new("RGBA", size, (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    for x, y, txt, font, track in rows:
        for ch in txt:
            d.text((x, y), ch, font=font, fill=fill, anchor="la")
            x += font.getlength(ch) + track
    return im


def chapter_cards(d, cfg, meta, fps, total):
    """Chapter titles, small in the top-left corner, as one image track (ffconcat).
    Returns (list path, x, y) or None."""
    cc = cfg.get("chapter_cards", {})
    if not cc.get("enabled", True) or len(meta["chapters"]) < 2:
        return None
    build = d / "_build" / "cards"; build.mkdir(parents=True, exist_ok=True)
    for p in build.glob("*.png"):
        p.unlink()
    font = ImageFont.truetype(str(A.resolve_font(cc["font"])), int(cc["size"]))
    track = float(cc["tracking"]) * int(cc["size"])
    cw, ch_h = 1100, int(cc["size"] * 2.6)
    blank = build / "blank.png"
    Image.new("RGBA", (cw, ch_h), (0, 0, 0, 0)).save(blank)
    steps, segs = 8, []
    for c in meta["chapters"][1:]:
        title = c["title"].upper() if cc.get("case", "upper") == "upper" else c["title"]
        rows, x = [], 16
        if cc.get("numbered", True):
            num = roman(c["index"] + 1)
            rows.append((x, int(cc["size"] * 0.6), num, font, track))
            x += sum(font.getlength(ch) + track for ch in num) + cc["size"] * 1.4
        rows.append((x, int(cc["size"] * 0.6), title, font, track))
        img = Image.new("RGBA", (cw, ch_h), (0, 0, 0, 0))
        sh = text_layer((cw, ch_h), rows, (0, 0, 0, 200)).filter(ImageFilter.GaussianBlur(6))
        img = Image.alpha_composite(img, sh)
        img = Image.alpha_composite(img, text_layer((cw, ch_h), rows, (255, 255, 255, 255)))
        base = np.asarray(img).astype(np.float32)
        t0, fade, hold = c["boundary_s"], float(cc["fade_s"]), float(cc["hold_s"])
        sched = [(t0 + fade * i / steps, fade / steps, (i + 1) / steps) for i in range(steps)]
        sched += [(t0 + fade, hold, 1.0)]
        sched += [(t0 + fade + hold + fade * i / steps, fade / steps, 1 - (i + 1) / steps) for i in range(steps - 1)]
        for j, (ts, du, al) in enumerate(sched):
            p = build / f"c{c['index']:02}_{j:02}.png"
            a = base.copy(); a[..., 3] *= al * float(cc.get("opacity", 0.85))
            Image.fromarray(a.astype(np.uint8)).save(p)
            segs.append((p, ts, ts + du))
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
    lst = d / "_build" / "cards.ffconcat"
    lst.write_text("\n".join(lines) + "\n")
    return lst, int(cc["x"]) - 16, int(cc["y"]) - int(cc["size"] * 0.6)


def manifest(d, cfg, visual):
    f = files(d, cfg)
    fp = {k: A.fingerprint(f[k]) for k in ("narration", "captions", "chapters_toml", "script")}
    fp["visual"] = A.fingerprint(visual)
    fp["edit"] = A.fingerprint(d / "edit.toml")
    return {"inputs": fp, "visual": visual.name}


def cmd_assemble(args):
    d = video_dir(args.video)
    cfg = load_config(d)
    f = files(d, cfg)
    o, tm, cc = cfg["output"], cfg["timing"], cfg["captions"]
    W, H, FPS = o["width"], o["height"], o["fps"]
    visual = f["preview_visual"] if args.preview else f["visual"]
    if not visual.exists():
        sys.exit(f"No {visual.relative_to(d)} yet: run render{' --preview' if args.preview else ''} first")
    timing = json.loads(f["timing"].read_text())
    meta = chapters_meta(d, cfg)
    total, off = timing["total_s"], timing["narration_offset_s"]
    vdur = A.probe_duration(visual)
    if abs(vdur - total) > 0.2 and not args.force:
        sys.exit(f"Stopped: {visual.name} is {vdur:.2f} s but the video is {total:.2f} s. "
                 f"Render it again (the narration or chapters changed), or pass --force.")
    srt = f["captions"]
    if srt.stat().st_mtime < f["narration"].stat().st_mtime - 1 and not args.force:
        sys.exit("captions.srt is older than the narration: run captions --recaption")
    build = d / "_build"; (d / "out").mkdir(exist_ok=True)
    print(f"Video {d.name}: \"{title_of(cfg)}\"  {fmt_clock(total)}  ({'preview' if args.preview else f'{W}x{H}@{FPS}'})")

    beats_f = d / "visual" / "beats.json"
    beats = [(float(b[0]), float(b[1]) if len(b) > 1 else 1.0, int(b[2]) if len(b) > 2 and b[2] is not None else None)
             for b in (json.loads(beats_f.read_text()) if beats_f.exists() else [])]
    mix, gain = long_mix(d, cfg, f["narration"], beats, off, total)

    font = ImageFont.truetype(str(A.resolve(cc["font"], cfg, HERE)), int(cc["size"]))
    caps = A.read_srt(srt)
    fade_out = float(tm.get("fade_out_s", 3.0))
    caps = [(s, min(e, total - fade_out), t) for s, e, t in caps if s < total - fade_out]
    words = A.transcribe(f["narration"], build, cfg["whisper"])
    wts = A.caption_word_times(caps, words, off)
    print(f"  captions  {len(caps)} phrases")
    cap_list, cap_y = A.caption_track(caps, wts, font, cc, W, total, build)

    cmd = ["ffmpeg", "-y", "-v", "error", "-stats", "-i", str(visual), "-i", str(mix),
           "-f", "concat", "-safe", "0", "-i", str(cap_list)]
    nxt, g = 3, []
    g.append(f"[0:v]fps={FPS},scale={W}:{H},setsar=1,trim=duration={total:.3f},setpts=PTS-STARTPTS,"
             f"format=yuv420p,fade=t=out:st={total - fade_out:.3f}:d={fade_out:.3f}[v0]")
    g.append(f"[2:v]fps={FPS},format=rgba[capv]")
    g.append(f"[v0][capv]overlay=0:{cap_y}:format=auto:eof_action=pass[v1]")
    last = "v1"
    cards = chapter_cards(d, cfg, meta, FPS, total)
    if cards:
        lst, cx, cy = cards
        cmd += ["-f", "concat", "-safe", "0", "-i", str(lst)]
        g.append(f"[{nxt}:v]fps={FPS},format=rgba[cdv]")
        g.append(f"[{last}][cdv]overlay={cx}:{cy}:format=auto:eof_action=pass[v2]")
        last = "v2"; nxt += 1
        print(f"  cards     {len(meta['chapters']) - 1} chapter titles")
    tc = cfg["title"]
    ttext = title_of(cfg) if tc.get("enabled", True) else ""
    if ttext:
        tpng = build / "title.png"
        A.render_title(ttext, tc, W, H, tpng)
        hold, fade = float(tc["hold_s"]), float(tc["fade_s"])
        cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{hold + fade:.3f}", "-i", str(tpng)]
        g.append(f"[{nxt}:v]format=rgba,fade=t=out:st={hold:.3f}:d={fade:.3f}:alpha=1[ti]")
        g.append(f"[{last}][ti]overlay=0:0:format=auto:eof_action=pass[v3]")
        last = "v3"; nxt += 1
    wc = cfg.get("watermark", {})
    if wc.get("enabled", True):
        wpng = A.render_watermark(A.resolve(cfg["logo"]["file"], cfg, HERE), wc, build / "watermark.png")
        if wpng:
            cmd += ["-loop", "1", "-framerate", str(FPS), "-t", f"{total:.3f}", "-i", str(wpng)]
            g.append(f"[{nxt}:v]format=rgba,fade=t=out:st={total - fade_out:.3f}:d={fade_out:.3f}:alpha=1[wm]")
            g.append(f"[{last}][wm]overlay={int(wc.get('x', W - 120))}-w/2:{int(wc['centre_y'])}-h/2:"
                     f"format=auto:eof_action=pass[v4]")
            last = "v4"; nxt += 1
    hin, hg, last, nxt = A.hud.overlay(cfg, W, H, FPS, total, build, nxt, last,
                                       readouts_path=d / "visual" / "readouts.json",
                                       chapters=[(c["boundary_s"] if k else 0.0, c["title"])
                                                 for k, c in enumerate(meta["chapters"])],
                                       hide_until=(float(tc["hold_s"]) + float(tc["fade_s"])) if ttext else 0.0)
    if hg:
        cmd += hin; g += hg
        print("  hud       on")
    if args.preview:
        p = cfg["preview"]
        g.append(f"[{last}]scale={p['width']}:{p['height']},fps={p['fps']},format=yuv420p[vout]")
    else:
        g.append(f"[{last}]format=yuv420p[vout]")
    g.append(f"[1:a]volume={gain:.2f}dB,afade=t=out:st={total - fade_out:.3f}:d={fade_out:.3f},"
             f"alimiter=limit=0.95:level=0,atrim=duration={total:.3f}[aout]")
    (build / "graph.txt").write_text(";\n".join(g))
    out = f["preview"] if args.preview else f["final"]
    crf = cfg["preview"]["crf"] if args.preview else o["crf"]
    preset = "veryfast" if args.preview else o["preset"]
    cmd += ["-filter_complex", ";".join(g), "-map", "[vout]", "-map", "[aout]",
            "-c:v", "libx264", "-preset", preset, "-crf", str(crf),
            *([] if args.preview else A.tune_args(o)), "-pix_fmt", "yuv420p",
            "-color_range", "tv", "-c:a", "aac", "-b:a", o["audio_bitrate"],
            "-movflags", "+faststart", "-t", f"{total:.3f}", str(out)]
    print(f"  rendering {out.name}")
    t0 = time.time()
    if subprocess.run(cmd).returncode:
        sys.exit("ffmpeg failed (see above)")
    (build / f"render_{'preview' if args.preview else 'final'}.json").write_text(
        json.dumps(manifest(d, cfg, visual), indent=1))
    print(f"Done: {out}  ({A.probe_duration(out) / 60:.1f} min, in {(time.time() - t0) / 60:.1f} min)")


def wrap_tracked(text, font, track, max_w, max_lines):
    """The fewest lines (up to max_lines) that fit max_w, split where the longest line is
    shortest. Returns the best try if nothing fits."""
    from itertools import combinations
    words = text.split()
    w = lambda s: sum(font.getlength(c) for c in s) + track * max(0, len(s) - 1)  # noqa: E731
    best = [text]
    for n in range(1, min(max_lines, len(words)) + 1):
        cands = []
        for cuts in combinations(range(1, len(words)), n - 1):
            idx = (0,) + cuts + (len(words),)
            lines = [" ".join(words[a:b]) for a, b in zip(idx, idx[1:])]
            cands.append((max(w(ln) for ln in lines), lines))
        top = min(cands)
        best = top[1]
        if top[0] <= max_w:
            return best
    return best


def cmd_thumbnail(args):
    d = video_dir(args.video)
    cfg = load_config(d)
    f = files(d, cfg)
    th = cfg["thumbnail"]
    TW, TH = int(th["width"]), int(th["height"])
    src = f["visual"] if f["visual"].exists() and not args.render else None
    if src:
        r = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{args.at:.3f}", "-i", str(src), "-frames:v", "1",
                            "-vf", f"scale={TW}:{TH}:flags=lanczos", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                           capture_output=True)
        if r.returncode or not r.stdout:
            sys.exit("couldn't read that frame of visual.mp4")
        bg = np.frombuffer(r.stdout, np.uint8).reshape(TH, TW).astype(np.float32)
        bg = np.clip((bg - 16) * 255 / 219, 0, 255)
    else:
        o = cfg["output"]
        V = Video(d, cfg, o["width"], o["height"], int(cfg["render"]["motion_blur"]))
        im = Image.fromarray(V.frame(args.at, 0, o["fps"])).resize((TW, TH), Image.LANCZOS)
        bg = np.asarray(im).astype(np.float32)
    # --zoom: enlarge the frame about its centre; --shift: move it sideways (share of the
    # width, + = right) so the title can sit beside the figure (--side)
    if args.zoom != 1.0 or args.shift:
        im = Image.fromarray(bg.astype(np.uint8))
        zw, zh = round(TW * args.zoom), round(TH * args.zoom)
        im = im.resize((zw, zh), Image.LANCZOS)
        canvas = Image.new("L", (TW, TH), int(np.percentile(bg, 5)))
        canvas.paste(im, (round((TW - zw) / 2 + args.shift * TW), round((TH - zh) / 2)))
        bg = np.asarray(canvas).astype(np.float32)
    text = (args.text or title_of(cfg)).strip()
    if th.get("case", "upper") == "upper":
        text = text.upper()
    fpath = str(A.resolve_font(th["font"]))

    side = getattr(args, "side", "center")
    max_w = th["max_width"] if side == "center" else int(TW * 0.44)

    def layout(size, nl):
        font = ImageFont.truetype(fpath, size)
        track = float(th["tracking"]) * size
        lines = wrap_tracked(text, font, track, max_w, nl)
        widths = [sum(font.getlength(c) for c in ln) + track * (len(ln) - 1) for ln in lines]
        return font, track, lines, widths
    # fewest lines first: shrink the text to 70% before adding a line
    s0, fit = int(th["size"]), None
    for nl in range(1, int(th["max_lines"]) + 1):
        for size in range(s0, int(s0 * 0.7) - 1, -2):
            font, track, lines, widths = layout(size, nl)
            if max(widths) <= max_w:
                fit = size; break
        if fit:
            break
    size = fit or 30
    if not fit:
        font, track, lines, widths = layout(size, int(th["max_lines"]))
    asc, desc = font.getmetrics()
    lh = int((asc + desc) * 1.12)
    block = lh * len(lines)
    cy = {"upper": TH * 0.3, "lower": TH * 0.7}.get(args.pos, TH * 0.5)
    top = int(cy - block / 2)
    margin = TW * 0.06

    def x_of(wl):
        return {"left": margin, "right": TW - margin - wl}.get(side, TW / 2 - wl / 2)
    rows = [(x_of(wl), top + i * lh, ln, font, track) for i, (ln, wl) in enumerate(zip(lines, widths))]
    mask = np.asarray(text_layer((TW, TH), rows, (255, 255, 255, 255)).split()[3]
                      .filter(ImageFilter.GaussianBlur(70))).astype(np.float32) / 255
    mask = np.clip(mask / max(mask.max(), 1e-6) * 1.4, 0, 1)
    bg = bg * (1 - float(th["darken"]) * mask)
    img = Image.fromarray(bg.astype(np.uint8)).convert("RGBA")
    glow = text_layer((TW, TH), rows, (255, 255, 255, int(255 * float(th["glow_strength"]))))
    img = Image.alpha_composite(img, glow.filter(ImageFilter.GaussianBlur(int(th["glow"]))))
    img = Image.alpha_composite(img, text_layer((TW, TH), rows, (255, 255, 255, 255)))
    img.convert("RGB").save(f["thumbnail"], quality=92)
    kb = f["thumbnail"].stat().st_size / 1024
    print(f"wrote {f['thumbnail']}  ({TW}x{TH}, {kb:.0f} KB, frame at {fmt_clock(args.at)}, text {size} px)")


def chapter_block(meta):
    return "Chapters\n" + "\n".join(f"{fmt_clock(c['boundary_s'])} {c['title']}" for c in meta["chapters"])


def cmd_describe(args):
    d = video_dir(args.video)
    cfg = load_config(d)
    f = files(d, cfg)
    if not f["about"].exists():
        sys.exit("Write about.txt first (background paragraphs, then the hashtag line)")
    about = f["about"].read_text(encoding="utf-8").strip()
    block = chapter_block(chapters_meta(d, cfg))
    if "{chapters}" in about:
        text = about.replace("{chapters}", block)
    else:
        paras = re.split(r"\n\s*\n", about)
        if paras and all(w.startswith("#") for w in paras[-1].split()):
            text = "\n\n".join(paras[:-1] + [block, paras[-1]])
        else:
            text = about + "\n\n" + block
    f["description"].write_text(text.strip() + "\n", encoding="utf-8")
    print(f"wrote {f['description']}  ({len(text)} characters)")


# ----------------------------------------------------------------------------- status / check / made

def stage_list(d, cfg):
    f = files(d, cfg)
    meta = json.loads(f["chapters"].read_text()) if f["chapters"].exists() else None
    sims = meta and all((d / "visual" / c["visual"]).exists() for c in meta["chapters"])
    n = d.name
    return [
        ("script", f["script"].exists(), f"youtube.py script {n} <file>"),
        ("narration", f["narration"].exists(), f"youtube.py narrate {n}"),
        ("captions", f["captions"].exists() and f["timing"].exists(), f"youtube.py captions {n}"),
        ("chapters", bool(meta), f"write chapters.toml, then youtube.py chapters {n}"),
        ("visual brief", f["brief"].exists(), "write visual/brief.md"),
        ("chapter visuals", bool(sims), "write visual/chNN.py for every chapter"),
        ("preview visual", f["preview_visual"].exists(), f"youtube.py render {n} --preview"),
        ("preview", f["preview"].exists(), f"youtube.py assemble {n} --preview"),
        ("thumbnail", f["thumbnail"].exists(), f"youtube.py thumbnail {n} --at <s>"),
        ("description", f["description"].exists(), f"write about.txt, then youtube.py describe {n}"),
        ("full visual", f["visual"].exists(), f"youtube.py render {n}"),
        ("final", f["final"].exists(), f"youtube.py assemble {n}"),
        ("made", f["made"].exists(), f"youtube.py check {n}, then youtube.py made {n}"),
    ]


def out_of_date(d, cfg):
    f = files(d, cfg)
    warn = []
    mt = lambda p: p.stat().st_mtime if p.exists() else 0  # noqa: E731
    if f["narration"].exists() and mt(f["script"]) > mt(f["narration"]) + 1:
        warn.append("script.txt changed after the narration: narrate, then captions --recaption")
    if f["captions"].exists() and mt(f["narration"]) > mt(f["captions"]) + 1:
        warn.append("captions.srt is older than the narration: captions --recaption")
    if f["chapters"].exists() and mt(f["chapters_toml"]) > mt(f["chapters"]) + 1:
        warn.append("chapters.toml changed: youtube.py chapters (render re-checks it too)")
    for key, out in (("preview", f["preview"]), ("final", f["final"])):
        rec = d / "_build" / f"render_{key}.json"
        if out.exists() and rec.exists():
            vis = f["preview_visual"] if key == "preview" else f["visual"]
            if json.loads(rec.read_text())["inputs"] != manifest(d, cfg, vis)["inputs"]:
                warn.append(f"the {key} is out of date (an input changed since): assemble{' --preview' if key == 'preview' else ''}")
    if f["source"].exists() and f["script"].exists():
        pass
    return warn


def cmd_status(args):
    targets = [video_dir(args.video)] if args.video else sorted(
        (p for p in VIDEOS.iterdir() if p.is_dir() and p.name.isdigit()), key=lambda p: int(p.name)) \
        if VIDEOS.exists() else []
    if not targets:
        print("No videos yet."); return
    for d in targets:
        cfg = load_config(d)
        st = stage_list(d, cfg)
        done = [s for s in st if s[1]]
        nxt = next((s for s in st if not s[1]), None)
        print(f"{d.name:>4}  {title_of(cfg)}")
        if args.video:
            for name, ok, _ in st:
                print(f"      [{'x' if ok else ' '}] {name}")
        print(f"      {len(done)}/{len(st)} stages" + (f"; next: {nxt[2]}" if nxt else "; finished"))
        for w in out_of_date(d, cfg):
            print(f"      ! {w}")


def cmd_check(args):
    d = video_dir(args.video)
    cfg = load_config(d)
    f = files(d, cfg)
    fails, warns = [], []
    ok = lambda m: print(f"  ok    {m}")                             # noqa: E731
    fail = lambda m: (fails.append(m), print(f"  FAIL  {m}"))        # noqa: E731
    warn = lambda m: (warns.append(m), print(f"  WARN  {m}"))        # noqa: E731
    o = cfg["output"]
    timing = json.loads(f["timing"].read_text()) if f["timing"].exists() else None
    title = title_of(cfg)
    if not title:
        fail("no title in edit.toml")
    elif len(title) > 100 or re.search(r"[<>]", title):
        fail(f"title is {len(title)} characters or has < >: YouTube takes 100 at most, no angle brackets")
    else:
        ok(f"title ({len(title)} characters)")

    if not f["final"].exists():
        fail("no final render (youtube.py assemble)")
    else:
        pr = probe(f["final"])
        v = next((s for s in pr["streams"] if s["codec_type"] == "video"), None)
        a = next((s for s in pr["streams"] if s["codec_type"] == "audio"), None)
        num, den = map(int, v["r_frame_rate"].split("/"))
        if (v["width"], v["height"]) != (o["width"], o["height"]):
            fail(f"size {v['width']}x{v['height']}, expected {o['width']}x{o['height']}")
        elif abs(num / den - o["fps"]) > 0.01 or v["pix_fmt"] != "yuv420p":
            fail(f"{num / den:.2f} fps {v['pix_fmt']}, expected {o['fps']} fps yuv420p")
        else:
            ok(f"{v['width']}x{v['height']} {o['fps']} fps yuv420p")
        dur = float(pr["format"]["duration"])
        if timing and abs(dur - timing["total_s"]) > 0.25:
            fail(f"length {dur:.2f} s, expected {timing['total_s']:.2f} s")
        else:
            ok(f"length {fmt_clock(dur)} ({dur:.1f} s)")
        if a is None:
            fail("no audio")
        else:
            lv = A.lufs(f["final"])
            tgt = float(cfg["mix"]["target_lufs"])
            (ok if lv is not None and abs(lv - tgt) <= 1.0 else fail)(f"loudness {lv} LUFS (target {tgt})")
        rec = d / "_build" / "render_final.json"
        if not rec.exists() or json.loads(rec.read_text())["inputs"] != manifest(d, cfg, f["visual"])["inputs"]:
            fail("the final is out of date: an input changed after it was rendered (assemble again)")
        else:
            ok("final made from the current narration, captions, chapters, visual and settings")
        if timing:
            fr = gray_frames(f["visual"], [0.03, 0.5, 1.0, 1.5])
            if all(x is not None for x in fr):
                lit = float((fr[0] > 40).mean() * 100)
                motion = float(np.mean([np.abs(fr[i + 1] - fr[i]).mean() for i in range(3)]))
                (ok if lit > 2.5 or motion > 0.8 else warn)(
                    f"opening: {lit:.1f}% of frame one lit, motion {motion:.2f} in the first 1.5 s")
            if timing.get("title_band_px"):
                H = timing["height"]
                y0 = max(timing["title_band_px"][0] - 30, 0); y1 = min(timing["title_band_px"][1] + 45, H)
                ts = [0.03] + [timing["title_until_s"] * k / 6 for k in range(1, 7)]
                fr = gray_frames(f["visual"], ts)
                if all(x is not None for x in fr):
                    r0, r1 = int(y0 / H * 270), int(math.ceil(y1 / H * 270))
                    vals = [float((x[r0:r1] > 40).mean() * 100) for x in fr]
                    i = int(np.argmax(vals))
                    (ok if vals[i] <= 0.2 else fail)(
                        f"title band {'clear' if vals[i] <= 0.2 else 'overlapped'}: peak {vals[i]:.2f}% lit at "
                        f"{ts[i]:.1f} s (rows {y0}-{y1} px until {timing['title_until_s']:.1f} s)")

    if f["captions"].exists():
        cc = cfg["captions"]
        font = ImageFont.truetype(str(A.resolve(cc["font"], cfg, HERE)), int(cc["size"]))
        track, upper = A.cap_style(cc)
        long_ = [t for _, _, t in A.read_srt(f["captions"])
                 if len(A.wrap(t, font, cc["max_width"], track, upper)) > int(cc.get("max_lines", 2))]
        (fail if long_ else ok)(f"captions fit on {cc.get('max_lines', 2)} lines"
                                + (f" ({len(long_)} don't: \"{long_[0][:50]}\")" if long_ else ""))

    meta = json.loads(f["chapters"].read_text()) if f["chapters"].exists() else None
    if not meta:
        fail("no chapters (chapters.toml, youtube.py chapters)")
    else:
        b = [c["boundary_s"] for c in meta["chapters"]]
        gaps = [y - x for x, y in zip(b, b[1:] + [meta["total_s"]])]
        if len(b) < 3:
            fail(f"{len(b)} chapters: YouTube shows chapters only with 3 or more")
        elif min(gaps) < 10:
            fail("a chapter is shorter than 10 s: YouTube would ignore the chapter list")
        else:
            ok(f"{len(b)} chapters, shortest {min(gaps):.0f} s")

    if not f["description"].exists():
        fail("no description.txt (about.txt, then youtube.py describe)")
    else:
        desc = f["description"].read_text(encoding="utf-8")
        if len(desc) > 5000 or re.search(r"[<>]", desc):
            fail(f"description is {len(desc)} characters or has < >: 5000 at most, no angle brackets")
        else:
            ok(f"description ({len(desc)} characters)")
        if meta and chapter_block(meta) not in desc:
            fail("the description's chapter list doesn't match the chapters: run youtube.py describe")
        elif meta:
            ok("description chapter list matches")
        last = [p for p in re.split(r"\n\s*\n", desc.strip()) if p.strip()][-1].split()
        if not (3 <= len(last) <= 5 and all(re.fullmatch(r"#[a-z0-9]+", w) for w in last)):
            fail("the description should end with 3 to 5 lowercase hashtags on one line")
        else:
            ok(f"{len(last)} hashtags")
        if re.search(r"\*\*|__|^#+\s", desc, re.M):
            warn("the description has markdown in it (YouTube shows it literally)")

    if not f["thumbnail"].exists():
        fail("no thumbnail.jpg (youtube.py thumbnail)")
    else:
        im = Image.open(f["thumbnail"])
        kb = f["thumbnail"].stat().st_size / 1024
        (ok if im.size == (1280, 720) and kb < 2048 else fail)(f"thumbnail {im.size[0]}x{im.size[1]}, {kb:.0f} KB")
    print(f"\n{len(fails)} FAIL, {len(warns)} WARN")
    sys.exit(1 if fails else 0)


def cmd_made(args):
    d = video_dir(args.video)
    cfg = load_config(d)
    f = files(d, cfg)
    if not f["final"].exists():
        sys.exit("No final render yet")
    dur = A.probe_duration(f["final"])
    today = dt.date.today().isoformat()
    title = title_of(cfg)
    f["made"].write_text(f"made {today}\ntitle: {title}\nfinal: {f['final'].relative_to(d)}\n"
                         f"length: {fmt_clock(dur)}\n", encoding="utf-8")
    cat = json.loads(CATALOG.read_text()) if CATALOG.exists() else []
    cat = [c for c in cat if c.get("video") != int(d.name)]
    meta = json.loads(f["chapters"].read_text()) if f["chapters"].exists() else {"chapters": []}
    cat.append({"video": int(d.name), "title": title, "made": today, "length_s": round(dur, 1),
                "words": len(f["script"].read_text(encoding="utf-8").split()),
                "chapters": [c["title"] for c in meta["chapters"]]})
    CATALOG.write_text(json.dumps(sorted(cat, key=lambda c: c["video"]), indent=1))
    if TOPICS.exists():
        try:
            i0, i1, lines = find_topic(title)
        except SystemExit:
            print(f"  (no '# {title}' entry in topics.md to mark)")
        else:
            if not any(MADE_LINE.match(ln) for ln in lines[i0:i1]):
                lines[i0 + 1:i0 + 1] = ["", f"- **Made:** video {d.name}, {today}"]
                TOPICS.write_text("\n".join(lines), encoding="utf-8")
                print(f"  marked the entry made in {TOPICS.relative_to(ROOT)}")
    print(f"made: {f['made']}  (recorded in {CATALOG.relative_to(ROOT)})")


# ----------------------------------------------------------------------------- main

def main():
    ap = argparse.ArgumentParser(description="Synestharium long-form YouTube videos.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init"); p.add_argument("title"); p.set_defaults(fn=cmd_init)
    p = sub.add_parser("script"); p.add_argument("video")
    p.add_argument("source", nargs="?", help="a file or - (default: the entry in youtube-videos/topics.md)")
    p.add_argument("--chapters", action="store_true", help="redraft chapters.toml from the headings")
    p.set_defaults(fn=cmd_script)
    p = sub.add_parser("narrate"); p.add_argument("video"); p.set_defaults(fn=cmd_narrate)
    p = sub.add_parser("captions"); p.add_argument("video"); p.add_argument("--recaption", action="store_true")
    p.add_argument("--force", action="store_true"); p.set_defaults(fn=cmd_captions)
    p = sub.add_parser("chapters"); p.add_argument("video"); p.set_defaults(fn=cmd_chapters)
    p = sub.add_parser("contact"); p.add_argument("video"); p.add_argument("--chapter")
    p.add_argument("--per", type=int, default=6); p.add_argument("--times"); p.set_defaults(fn=cmd_contact)
    p = sub.add_parser("contact-sheet"); p.add_argument("video"); p.add_argument("--scene")
    p.set_defaults(fn=cmd_contact_sheet)
    p = sub.add_parser("stills"); p.add_argument("video"); p.add_argument("--at", required=True)
    p.add_argument("--full-res", action="store_true"); p.set_defaults(fn=cmd_stills)
    p = sub.add_parser("render"); p.add_argument("video"); p.add_argument("--preview", action="store_true")
    p.add_argument("--chapter", help="only these chapters, e.g. 3 or 2,5")
    p.add_argument("--motion-blur", type=int); p.set_defaults(fn=cmd_render)
    p = sub.add_parser("assemble"); p.add_argument("video"); p.add_argument("--preview", action="store_true")
    p.add_argument("--force", action="store_true"); p.set_defaults(fn=cmd_assemble)
    p = sub.add_parser("thumbnail"); p.add_argument("video"); p.add_argument("--at", type=float, required=True)
    p.add_argument("--text"); p.add_argument("--pos", default="center", choices=["center", "upper", "lower"])
    p.add_argument("--render", action="store_true", help="draw the frame from the chapter code, not visual.mp4")
    p.add_argument("--side", default="center", choices=["center", "left", "right"],
                   help="title column: centred over the frame, or beside the figure")
    p.add_argument("--zoom", type=float, default=1.0, help="enlarge the frame about its centre")
    p.add_argument("--shift", type=float, default=0.0, help="move the frame sideways, share of the width (+ = right)")
    p.set_defaults(fn=cmd_thumbnail)
    p = sub.add_parser("describe"); p.add_argument("video"); p.set_defaults(fn=cmd_describe)
    p = sub.add_parser("status"); p.add_argument("video", nargs="?"); p.set_defaults(fn=cmd_status)
    p = sub.add_parser("check"); p.add_argument("video"); p.set_defaults(fn=cmd_check)
    p = sub.add_parser("made"); p.add_argument("video"); p.set_defaults(fn=cmd_made)
    a = ap.parse_args()
    a.fn(a)


if __name__ == "__main__":
    main()
