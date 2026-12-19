#!/usr/bin/env python3
"""
Fixed steps of the /reel pipeline. Claude Code's /reel command calls these; you can
also run them by hand from the synestharium folder.

    python3 reels/prod-pipeline/reel.py init "memory reconsolidation"   # new numbered reel folder
    python3 reels/prod-pipeline/reel.py script reels/17                 # Ben's script: topics.md entry -> script.txt
    python3 reels/prod-pipeline/reel.py narrate reels/17                # script.txt -> narration.wav
    python3 reels/prod-pipeline/reel.py visual reels/17                 # take a TD render from the inbox, if any
    python3 reels/prod-pipeline/reel.py status [reels/17]               # which stage each reel is at, what's next
    python3 reels/prod-pipeline/reel.py check reels/17                  # QA the final render and post.txt
    python3 reels/prod-pipeline/reel.py made reels/17                   # add the Made line to its topic entry
    python3 reels/prod-pipeline/reel.py catalog                         # record made reels in reels/catalog.json
    python3 reels/prod-pipeline/reel.py stats [--import <buffer.json>]  # how each reel performed
    python3 reels/prod-pipeline/reel.py prune [--days 7] [--dry-run]    # PERMANENTLY delete reel folders untouched that long

TouchDesigner renders go in assets/td-inbox/. A reel that uses one moves it into its
own folder, so the inbox only ever holds renders that haven't been used yet.
"""

import _venv  # noqa: F401  (re-runs inside the pinned venv)
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent          # reels/prod-pipeline
REELS = HERE.parent                             # reels/
ROOT = REELS.parent                             # synestharium/
ASSETS = ROOT / "assets"
VOICE = ASSETS / "voice"
INBOX = ASSETS / "td-inbox"
VIDEO_EXT = {".mov", ".mp4", ".mkv", ".m4v", ".avi"}


def slugify(text, n=40):
    s = re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_")
    if len(s) > n:
        s = s[:n + 1]
        s = s[:s.rfind("_")] if "_" in s else s[:n]
    return s or "reel"


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                        "-of", "default=nw=1:nk=1", str(path)], capture_output=True, text=True)
    try:
        return float(r.stdout.strip())
    except ValueError:
        return None


def reel_dir(arg):
    d = Path(arg).expanduser()
    if str(arg).isdigit() and not d.is_dir():
        d = REELS / str(arg)                    # a bare reel number
    if not d.is_absolute():
        d = (Path.cwd() / d).resolve()
    if not d.is_dir():
        sys.exit(f"Not a reel folder: {d}")
    return d


LAST_REEL = REELS / "last_reel.txt"     # highest reel number ever used: folders get pruned


def cmd_init(args):
    nums = [int(p.name) for p in REELS.iterdir() if p.is_dir() and p.name.isdigit()]
    if LAST_REEL.exists() and LAST_REEL.read_text().strip().isdigit():
        nums.append(int(LAST_REEL.read_text().strip()))
    n = max(nums, default=0) + 1
    d = REELS / str(n)
    d.mkdir()
    LAST_REEL.write_text(f"{n}\n")
    slug = slugify(args.topic)
    entry_line = f"# Topic entry: {args.entry}\n" if args.entry else ""
    (d / "edit.toml").write_text(
        f"# Reel {n}: {args.topic}\n{entry_line}"
        f"# Per-reel overrides of reels/prod-pipeline/defaults.toml go here.\n\n"
        f"[output]\nname = \"{n}_{slug}\"\n")
    print(d)


def cmd_narrate(args):
    d = reel_dir(args.reel)
    script = d / "script.txt"
    if not script.exists():
        sys.exit(f"No script.txt in {d}")
    # The voice venv lives outside Dropbox (online-only files make imports crawl).
    # Override with SYNESTHARIUM_VOICE_VENV; the old in-folder .venv is the last fallback.
    venvs = [Path(os.environ["SYNESTHARIUM_VOICE_VENV"]).expanduser()] if os.environ.get("SYNESTHARIUM_VOICE_VENV") else []
    venvs += [Path.home() / ".venvs" / "synestharium-voice", VOICE / ".venv"]
    cands = [v / "bin" / "python" for v in venvs] + [v / "Scripts" / "python.exe" for v in venvs]  # Windows
    py = next((p for p in cands if p.exists()), None)
    if py is None:
        sys.exit(f"Voice environment not found (looked in {', '.join(map(str, venvs))}; see assets/voice/README.md)")
    out = d / "narration.wav"
    with open(script, "rb") as f:
        r = subprocess.run([str(py), "speak.py", "--card", "voice_card_dry.toml", "--out", str(out)],
                           cwd=VOICE, stdin=f)
    if r.returncode != 0 or not out.exists():
        sys.exit("Narration failed (see above)")
    dur = duration(out)
    print(f"{out}  ({dur:.2f} s)" if dur else str(out))


def cmd_visual(args):
    d = reel_dir(args.reel)
    have = [p for p in d.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXT]
    if have:
        print(f"HAVE {have[0].name}  (this reel already has a visual)")
        return
    INBOX.mkdir(exist_ok=True)
    renders = sorted((p for p in INBOX.iterdir()
                      if p.is_file() and p.suffix.lower() in VIDEO_EXT and not p.name.startswith(".")),
                     key=lambda p: p.stat().st_mtime)
    if not renders:
        print("NONE  (no TouchDesigner render in assets/td-inbox: build one)")
        return
    src = renders[0]
    dst = d / f"visual_td{src.suffix.lower()}"
    shutil.move(str(src), dst)
    dur = duration(dst)
    print(f"TD {dst.name}  (from td-inbox/{src.name}, {dur:.2f} s)" if dur else f"TD {dst.name}")
    if len(renders) > 1:
        print(f"   {len(renders) - 1} more render(s) still waiting in the inbox")


# ----------------------------------------------------------------------------- reel facts

VAULT = ROOT / "obsidian"


def reel_title(d):
    """The title init was given, from the first line of edit.toml ('# Reel N: <title>')."""
    edit = d / "edit.toml"
    if edit.exists():
        try:
            lines = edit.read_text(encoding="utf-8").splitlines()
        except (OSError, UnicodeDecodeError):
            return None
        m = re.match(r"#\s*Reel\s+\d+:\s*(.+)", lines[0]) if lines else None
        if m:
            return m.group(1).strip()
    return None


def load_cfg(d):
    import tomllib
    with open(HERE / "defaults.toml", "rb") as f:
        cfg = tomllib.load(f)
    edit = d / "edit.toml"
    if edit.exists():
        with open(edit, "rb") as f:
            over = tomllib.load(f)
        for k, v in over.items():
            if isinstance(v, dict):
                cfg.setdefault(k, {}).update(v)
            else:
                cfg[k] = v
    return cfg


def files(d):
    cfg = load_cfg(d)["output"]
    name = cfg.get("name", d.name)
    out = d / "out"
    visuals = sorted(p for p in d.iterdir() if p.is_file() and p.suffix.lower() in VIDEO_EXT
                     and "preview" not in p.stem.lower())
    return {
        "script": d / "script.txt",
        "narration": d / "narration.wav",
        "captions": d / "captions.srt",
        "timing": d / "_build" / "timing.json",
        "visual": visuals[0] if visuals else None,
        "preview": out / f"{name}_preview.mp4",
        "final": out / f"{name}_{cfg['width']}x{cfg['height']}.mp4",
        "loop": out / f"{name}_loop.mp4",
        "post": d / "post.txt",
        "made": d / "made.txt",
    }


def vault_notes():
    return [p for p in VAULT.rglob("*.md") if ".obsidian" not in p.parts]


def made_line_for(n):
    pat = re.compile(rf"^- \*\*Made:\*\* reel {n}\b", re.M)
    for note in vault_notes():
        if pat.search(note.read_text(encoding="utf-8")):
            return note
    return None


def is_made(d):
    """made.txt in the reel folder is the record; the vault's Made line may be cleaned up later."""
    return (d / "made.txt").exists() or made_line_for(d.name) is not None


def mtime(p):
    return p.stat().st_mtime if p and p.exists() else None


def newer(a, b):
    """True when a exists and was changed after b (with a second of slack)."""
    ta, tb = mtime(a), mtime(b)
    return ta is not None and tb is not None and ta > tb + 1


def render_stale(d, f, key):
    """Why the preview or final no longer matches its inputs ([] if it's current)."""
    out = f[key]
    if not out.exists():
        return []
    manifest = d / "_build" / f"render_{key}.json"
    if manifest.exists() and mtime(manifest) >= mtime(out) - 5:
        from assemble import fingerprint
        m = json.loads(manifest.read_text())
        was = m["inputs"]
        why = []
        if f["visual"] is None or f["visual"].name != was["visual"] or fingerprint(f["visual"]) != was["visual_fp"]:
            why.append("the visual")
        if fingerprint(f["narration"]) != was["narration_fp"]:
            why.append("narration.wav")
        if fingerprint(f["captions"]) != was["captions_fp"]:
            why.append("captions.srt")
        # a finished reel is frozen: later changes to the defaults don't make it stale
        if load_cfg(d) != m["config"] and not is_made(d):
            why.append("settings (edit.toml or defaults.toml)")
        return why
    # renders made before manifests existed: fall back to file times (edit.toml is too noisy)
    return [i.name for i in (f["captions"], f["narration"], f["visual"]) if i and newer(i, out)]


def reel_state(d):
    """(stage reached, next step, [warnings]) from the files alone."""
    f = files(d)
    warn = []
    if not is_made(d) and script_drift(d):
        warn.append(f"the script in topics.md has changed since script.txt: reel.py script reels/{d.name}")
    if newer(f["script"], f["narration"]):
        warn.append("script.txt changed after narration.wav: re-narrate, then --captions --recaption")
    if newer(f["narration"], f["captions"]):
        warn.append("narration.wav is newer than captions.srt: run --captions --recaption")
    if f["visual"] and f["visual"].stem == "visual" and f["timing"].exists():
        need = json.loads(f["timing"].read_text())["visual_s"]
        have = duration(f["visual"])
        if have is not None and abs(have - need) > 0.25:
            warn.append(f"visual.mp4 is {have:.2f}s but timing.json needs {need:.2f}s: re-render it")
    keys = ["final"] if f["final"].exists() else ["preview"]   # once there's a final, the preview doesn't matter
    for key in keys:
        why = render_stale(d, f, key)
        if why:
            warn.append(f"the {key} was rendered before changes to {', '.join(why)}: render it again")

    steps = [
        ("script", f["script"].exists(), f"reel.py script reels/{d.name} (Ben's script from topics.md)"),
        ("narration", f["narration"].exists(), f"reel.py narrate reels/{d.name}"),
        ("captions", f["captions"].exists() and f["timing"].exists(),
         f"assemble.py reels/{d.name} --captions"),
        ("visual", f["visual"] is not None, f"reel.py visual reels/{d.name}, or build the visual"),
        ("preview", f["preview"].exists(), f"assemble.py reels/{d.name} --preview (checkpoint 3)"),
        ("post", f["post"].exists(), "write post.txt and show it with the preview"),
        ("final", f["final"].exists(), f"assemble.py reels/{d.name}"),
        ("cutdown", f["loop"].exists(), f"assemble.py reels/{d.name} --cutdown"),
        ("checked", False, f"reel.py check reels/{d.name}"),
    ]
    if is_made(d) and f["final"].exists():
        return "made", None, warn
    reached = "folder"
    for name, done, nxt in steps:
        if not done:
            if name == "checked":
                break
            return reached, nxt, warn
        reached = name
    if is_made(d):
        return "made", None, warn
    return "final", f"reel.py check reels/{d.name}, then reel.py made reels/{d.name}", warn


def cmd_status(args):
    if args.reel:
        dirs = [reel_dir(args.reel)]
    else:
        dirs = sorted((p for p in REELS.iterdir() if p.is_dir() and p.name.isdigit()),
                      key=lambda p: int(p.name))
    for d in dirs:
        stage, nxt, warn = reel_state(d)
        title = reel_title(d) or ""
        line = f"{d.name:>4}  {stage:<10} {title[:50]}"
        if nxt:
            line += f"\n      next: {nxt}"
        print(line)
        for w in warn:
            print(f"      ! {w}")


# ----------------------------------------------------------------------------- made line

def find_entries(title=None, number=None):
    """Every copy of a '## <n>. <Title>' entry, one per note (an approved reverse-reel entry
    lives in topics.md and in its pillar note): a list of (note, lines, start, end), end exclusive."""
    hits = []
    for note in vault_notes():
        lines = note.read_text(encoding="utf-8").splitlines(keepends=True)
        heads = [(i, re.match(r"## (\d+)\.\s+(.*)", ln)) for i, ln in enumerate(lines)]
        heads = [(i, m) for i, m in heads if m]
        for k, (i, m) in enumerate(heads):
            hit = (number is not None and m.group(1) == str(number)) or \
                  (title is not None and slugify(m.group(2), 200) == slugify(title, 200))
            if hit:
                end = heads[k + 1][0] if k + 1 < len(heads) else len(lines)
                hits.append((note, lines, i, end))
                break
    return hits


def find_entry(title=None, number=None):
    """The first copy of an entry, as find_entries gives it, or None."""
    hits = find_entries(title, number)
    return hits[0] if hits else None


def reel_entry(d):
    """The topic entry number init recorded ('# Topic entry: N' in edit.toml), if any."""
    edit = d / "edit.toml"
    if edit.exists():
        m = re.search(r"^#\s*Topic entry:\s*(\d+)", edit.read_text(encoding="utf-8"), re.M)
        if m:
            return m.group(1)
    return None


def entries_for(d, number=None):
    number = number or reel_entry(d)
    return find_entries(number=number) if number else find_entries(title=reel_title(d))


def entry_for(d, number=None):
    hits = entries_for(d, number)
    return hits[0] if hits else None


SCRIPT_HEAD = re.compile(r"^###\s+(script|narration)\s*$", re.I)
META_LINE = re.compile(r"^\s*[-*]\s+\*\*[^*]+:\*\*")   # '- **Label:** value' metadata bullet


def entry_script(lines, start, end):
    """Ben's script from an entry's '### Script' (or '### Narration') section, as plain text.
    Only markdown is removed (links keep their text); the words are untouched."""
    i = next((k for k in range(start + 1, end) if SCRIPT_HEAD.match(lines[k].strip())), None)
    if i is None:
        return None
    body = []
    for ln in lines[i + 1:end]:
        if ln.startswith("### ") or ln.startswith("## ") or ln.strip() == "---":
            break
        if META_LINE.match(ln):          # '- **Intellectual anchor:** ...' etc. is entry metadata
            break
        body.append(ln.rstrip("\n"))
    text = "\n".join(body)
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)          # [text](url) -> text
    text = re.sub(r"(\*\*|__)(.+?)\1", r"\2", text)                  # bold
    text = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", text)  # *italic*
    text = re.sub(r"^\s*>\s?", "", text, flags=re.M)                 # quotes
    text = re.sub(r"^[ \t]*[-*+][ \t]+", "", text, flags=re.M)            # bullet markers
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    return text + "\n" if text else None


def cmd_script(args):
    """Copy Ben's script from the reel's topic entry into script.txt, verbatim."""
    d = reel_dir(args.reel)
    hit = entry_for(d, args.entry)
    if not hit:
        sys.exit(f"No topic entry matches reel {d.name} ('{reel_title(d)}'). Pass --entry <number>.")
    note, lines, start, end = hit
    head = lines[start].strip()
    text = entry_script(lines, start, end)
    if not text:
        sys.exit(f"'{head}' in {note.relative_to(ROOT)} has no '### Script' or '### Narration' section yet.\n"
                 f"Ben adds the script there; then run this again.")
    if args.entry and not reel_entry(d):
        edit = d / "edit.toml"
        first, _, rest = edit.read_text(encoding="utf-8").partition("\n")
        edit.write_text(f"{first}\n# Topic entry: {args.entry}\n{rest}", encoding="utf-8")
    out = d / "script.txt"
    words = len(text.split())
    if out.exists() and out.read_text(encoding="utf-8") == text:
        print(f"script.txt already matches {head} ({words} words)")
        return
    changed = out.exists()
    out.write_text(text, encoding="utf-8")
    print(f"{'Updated' if changed else 'Wrote'} {out.relative_to(ROOT)} from '{head}' in "
          f"{note.relative_to(ROOT)}: {words} words, about {words / 2.2:.0f} s of narration")
    if changed and (d / "narration.wav").exists():
        print("  the narration is now out of date: reel.py narrate, then assemble.py --captions --recaption")


def script_drift(d):
    """True when the entry's script no longer matches script.txt (None if it can't tell)."""
    f = d / "script.txt"
    if not f.exists():
        return None
    hit = entry_for(d)
    if not hit:
        return None
    note, lines, start, end = hit
    text = entry_script(lines, start, end)
    return None if text is None else text != f.read_text(encoding="utf-8")


def cmd_made(args):
    import datetime
    d = reel_dir(args.reel)
    n = d.name
    today = datetime.date.today().isoformat()
    record = d / "made.txt"
    if not files(d)["final"].exists():
        sys.exit(f"Reel {n} has no final render yet.")
    hits = entries_for(d, args.entry)
    if not hits:
        if not record.exists():
            record.write_text(f"made {today}\ntopic: {reel_title(d) or '(free topic)'}\n", encoding="utf-8")
        record_in_catalog(d)
        if made_line_for(n):
            print(f"Already marked: reel {n} has a Made line in {made_line_for(n).relative_to(ROOT)}")
        else:
            print(f"Marked reel {n} as made ({record.relative_to(ROOT)}). No topic entry matches "
                  f"'{reel_title(d)}', so nothing changed in the vault; if it came from one, pass --entry <number>.")
        return
    if not record.exists():
        _, lines, start, _ = hits[0]
        record.write_text(f"made {today}\ntopic: {lines[start].strip()[3:]}\n", encoding="utf-8")
    pat = re.compile(rf"^- \*\*Made:\*\* reel {n}\b", re.M)
    made = f"- **Made:** reel {n}, {today}\n"
    for note, lines, start, end in hits:
        if pat.search("".join(lines[start:end])):
            print(f"Already marked in {note.relative_to(ROOT)}")
            continue
        # insert after the entry's last content line, before its trailing blank lines and '---'
        j = end
        while j > start + 1 and lines[j - 1].strip() in ("", "---"):
            j -= 1
        last = lines[j - 1]
        if not last.endswith("\n"):
            lines[j - 1] = last + "\n"
        # a list item after a paragraph needs a blank line
        lines.insert(j, made if last.lstrip().startswith("- ") else "\n" + made)
        note.write_text("".join(lines), encoding="utf-8")
        print(f"Added to {note.relative_to(ROOT)}, under '{lines[start].strip()}':\n  {made.strip()}")
    record_in_catalog(d)


# ----------------------------------------------------------------------------- check

def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries",
                        "format=duration:stream=codec_type,codec_name,width,height,r_frame_rate,pix_fmt",
                        "-of", "json", str(path)], capture_output=True, text=True)
    return json.loads(r.stdout or "{}")


def loudness(path):
    r = subprocess.run(["ffmpeg", "-nostats", "-i", str(path), "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r.stderr)
    return float(m[-1]) if m else None


def cmd_check(args):
    d = reel_dir(args.reel)
    f = files(d)
    cfg = load_cfg(d)
    o = cfg["output"]
    res = []                                    # (level, message)

    def ok(msg): res.append(("ok", msg))
    def warn(msg): res.append(("WARN", msg))
    def fail(msg): res.append(("FAIL", msg))

    # ---- final render
    final = f["final"]
    if not final.exists():
        fail(f"no final render ({final.relative_to(d)})")
    else:
        info = probe(final)
        streams = info.get("streams", [])
        v = next((s for s in streams if s["codec_type"] == "video"), None)
        a = next((s for s in streams if s["codec_type"] == "audio"), None)
        if not v:
            fail("final has no video stream")
        else:
            num, den = map(int, v["r_frame_rate"].split("/"))
            fps = num / den
            if (v["width"], v["height"]) != (o["width"], o["height"]):
                fail(f"final is {v['width']}x{v['height']}, expected {o['width']}x{o['height']}")
            elif abs(fps - o["fps"]) > 0.01:
                fail(f"final is {fps:g} fps, expected {o['fps']}")
            elif v.get("pix_fmt") != "yuv420p":
                fail(f"final pixel format is {v.get('pix_fmt')}, expected yuv420p")
            else:
                ok(f"final is {v['width']}x{v['height']} at {fps:g} fps, {v['codec_name']} yuv420p")
        if not a:
            fail("final has no audio")
        dur = float(info.get("format", {}).get("duration", 0))
        expect = cfg.get("check", {}).get("length_s")      # for one-off edits (reel 23: no logo)
        if expect is None and f["timing"].exists():
            expect = json.loads(f["timing"].read_text())["total_s"]
        if expect is not None:
            if abs(dur - expect) > 0.1:
                fail(f"final is {dur:.2f}s, expected {expect:.2f}s")
            else:
                ok(f"length {dur:.2f}s as expected")
        else:
            warn("no _build/timing.json to check the length against")
        if dur > 90:
            warn(f"{dur:.0f}s is over 90 s: fine for YouTube Shorts and Instagram (up to 3 min), "
                 f"but check the platform limits you post to")
        if a:
            lufs = loudness(final)
            target = args.lufs if args.lufs is not None else float(cfg.get("mix", {}).get("target_lufs", -15.5))
            lo, hi = target - 1.0, target + 1.0
            if lufs is None:
                warn("couldn't measure loudness")
            elif lo <= lufs <= hi:
                ok(f"loudness {lufs:.1f} LUFS (target {target:g})")
            else:
                warn(f"loudness {lufs:.1f} LUFS, outside {lo:g} to {hi:g}")
        stale = render_stale(d, f, "final")
        if stale:
            fail(f"final was rendered before changes to {', '.join(stale)}: render it again")
        else:
            ok("final matches its current inputs")

    # ---- engagement (pipeline v2)
    tm = timing(d)
    if f["visual"]:
        om = opening_metrics(f["visual"], float(cfg["timing"].get("visual_in_s", 0)))
        if om is None:
            warn("couldn't measure the opening")
        elif om[0] >= 2.5 or om[1] >= 0.8:
            ok(f"opening: {om[0]:.1f}% of frame one lit, motion {om[1]:.2f} in the first 1.5 s")
        else:
            warn(f"weak opening: {om[0]:.1f}% of frame one lit, motion {om[1]:.2f} in the first 1.5 s "
                 f"(aim for >2.5% lit or >0.8 motion: something large and moving on frame one)")
        if tm and tm.get("title_band_px"):
            tc = title_clearance(f["visual"], tm, float(cfg["timing"].get("visual_in_s", 0)))
            if tc is None:
                warn("couldn't measure the title band")
            elif tc[0] <= 0.2:
                ok(f"title clear of the visual (peak {tc[0]:.2f}% of the title band lit, at {tc[1]:.1f} s)")
            else:
                fail(f"the visual overlaps the title: {tc[0]:.1f}% of the title band lit at {tc[1]:.1f} s "
                     f"(keep everything, glow included, out of rows {tc[2]}-{tc[3]} px until "
                     f"{tm['title_until_s']:.1f} s: move or shrink the opening, or set [title] centre_y)")
    nw = script_words(d)
    if nw is not None:
        if nw > 110:
            warn(f"script is {nw} words (v2 suggests 80 to 110, 35 to 50 s; Ben's call)")
        else:
            ok(f"script {nw} words")
    if tm.get("narration_s") and tm["narration_s"] > 50:
        warn(f"narration is {tm['narration_s']:.0f}s (v2 suggests 35 to 50 s)")
    if tm.get("ending") == "loop" and final.exists():
        a0, a1 = gray_frames(final, [0.0, -0.02])
        if a0 is not None and a1 is not None:
            keep = np.ones(a0.shape[0], bool)
            tb = tm.get("title_band_px")
            if tb:                              # the title is only on the first frame
                s_ = a0.shape[0] / o["height"]
                keep[max(0, int((tb[0] - 30) * s_)):int((tb[1] + 30) * s_)] = False
            seam = float(np.abs(a0[keep] - a1[keep]).mean())
            (ok if seam < 1.5 else fail)(f"loop seam: last frame differs from the first by {seam:.2f}"
                                         + ("" if seam < 1.5 else " (should be under 1.5): it won't loop cleanly"))
    if tm.get("pipeline_version", 1) >= 2:
        if f["loop"].exists():
            ok(f"short loop for reach: {f['loop'].name} ({duration(f['loop']):.1f}s)")
        else:
            warn(f"no short loop yet: assemble.py reels/{d.name} --cutdown")
        if f["visual"] and f["visual"].stem == "visual":
            bj = d / "visual" / "beats.json"
            nb = len(json.loads(bj.read_text())) if bj.exists() else 0
            if nb:
                ok(f"{nb} visual beats with tones")
            else:
                warn("no BEATS in sim.py, so no tones land with the visual")

    # ---- captions
    if f["captions"].exists():
        blocks = [b for b in re.split(r"\n\s*\n", f["captions"].read_text(encoding="utf-8-sig").strip()) if b]
        long_ = [b.splitlines()[0] for b in blocks if len(b.splitlines()) > 4]
        if long_:
            warn(f"captions with more than 2 lines: #{', #'.join(long_)}")
        else:
            ok(f"{len(blocks)} captions, none over 2 lines")
    else:
        fail("no captions.srt")

    # ---- post caption
    post = f["post"]
    if not post.exists():
        fail("no post.txt")
    else:
        text = post.read_text(encoding="utf-8").strip()
        paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
        title = paras[0] if paras else ""
        tags_line = paras[-1] if paras else ""
        body = " ".join(paras[1:-1])
        tags = tags_line.split()
        if "\n" in title or not title:
            fail("post.txt should start with a one-line title")
        elif len(title) > 100:
            fail(f"title is {len(title)} characters; YouTube allows 100")
        else:
            ok(f"title ({len(title)} chars): {title}")
        if len(tags) != 5 or not all(re.fullmatch(r"#[a-z0-9_]+", t) for t in tags):
            fail(f"last line should be exactly 5 lowercase hashtags, got: {tags_line[:80]}")
        else:
            ok(f"hashtags: {tags_line}")
        if "#synestharium" not in tags:
            warn("no #synestharium tag (hand-made posts with it got ~1.6x the saves and shares)")
        words = len(body.split())
        if not 40 <= words <= 130:
            warn(f"caption body is {words} words (aim for 50 to 110)")
        else:
            ok(f"caption body {words} words")
        opening = paras[1] if len(paras) > 2 else ""
        if re.match(r"(In|By|Around)\s+(the\s+)?\d{4}", opening):
            warn("caption opens with a date: open with one line to the viewer, then the background")
        if "—" in text:
            warn("post.txt contains an em dash")
        if re.search(r"\*\*|__|^#+\s|\[[^\]]+\]\(", text, re.M):
            warn("post.txt looks like it contains markdown")
        if re.search("[\U0001F300-\U0001FAFF\u2600-\u27BF]", text):
            warn("post.txt contains emoji")

    # ---- made record
    if is_made(d):
        ok("marked as made")
    else:
        warn(f"not marked as made yet: reel.py made reels/{d.name}")

    width = max(len(l) for l, _ in res)
    for level, msg in res:
        print(f"  {level:<{width}}  {msg}")
    fails = sum(1 for l, _ in res if l == "FAIL")
    warns = sum(1 for l, _ in res if l == "WARN")
    print(f"Reel {d.name}: {'FAILED' if fails else 'passed'} ({fails} fail, {warns} warn)")
    sys.exit(1 if fails else 0)


# ----------------------------------------------------------------------------- engagement metrics

def gray_frames(path, times, w=270, h=480):
    out = []
    for t in times:
        args = ["-sseof", str(t)] if t < 0 else ["-ss", str(t)]
        r = subprocess.run(["ffmpeg", "-v", "error", *args, "-i", str(path), "-frames:v", "1",
                            "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "gray", "-"],
                           capture_output=True)
        out.append(np.frombuffer(r.stdout, np.uint8).reshape(h, w).astype(np.float32)
                   if len(r.stdout) == w * h else None)
    return out


def opening_metrics(visual, vis_in=0.0):
    """How strong the visual's first 1.5 s is: % of frame one lit, and mean frame change.
    Reels 17-41 ranged 0-3% lit and 0-4.9 motion; the strongest openings had >2.5% or >0.8."""
    fr = gray_frames(visual, [vis_in + 0.03, vis_in + 0.5, vis_in + 1.0, vis_in + 1.5])
    if any(x is None for x in fr):
        return None
    lit = float((fr[0] > 40).mean() * 100)
    motion = float(np.mean([np.abs(fr[i + 1] - fr[i]).mean() for i in range(3)]))
    return round(lit, 2), round(motion, 3)


TITLE_MARGIN_PX = (30, 45)   # above / below title_band_px (below covers the underline)


def title_clearance(visual, tm, vis_in=0.0):
    """Peak % of the title band (plus margins) lit (>40 of 255) while the title is on screen.
    Returns (peak %, time of peak, band top px, band bottom px)."""
    H = int(tm.get("height", 1920))
    y0 = max(int(tm["title_band_px"][0]) - TITLE_MARGIN_PX[0], 0)
    y1 = min(int(tm["title_band_px"][1]) + TITLE_MARGIN_PX[1], H)
    until = float(tm.get("title_until_s", 3.3))
    ts = [0.03] + [until * k / 6 for k in range(1, 7)]
    fr = gray_frames(visual, [vis_in + t for t in ts])
    if any(x is None for x in fr):
        return None
    r0, r1 = int(y0 / H * 480), int(np.ceil(y1 / H * 480))
    vals = [float((x[r0:r1] > 40).mean() * 100) for x in fr]
    i = int(np.argmax(vals))
    return round(vals[i], 2), ts[i], y0, y1


def script_words(d):
    s = d / "script.txt"
    return len(s.read_text(encoding="utf-8").split()) if s.exists() else None


def timing(d):
    t = d / "_build" / "timing.json"
    return json.loads(t.read_text()) if t.exists() else {}


# ----------------------------------------------------------------------------- catalog

CATALOG = REELS / "catalog.json"          # every reel made, kept after its folder is pruned


def load_catalog():
    return json.loads(CATALOG.read_text()) if CATALOG.exists() else {}


def catalog_entry(d):
    f = files(d)
    tm = timing(d)
    cfg = load_cfg(d)
    made = (d / "made.txt").read_text(encoding="utf-8").split("\n")[0].replace("made ", "") \
        if (d / "made.txt").exists() else None
    post_title = None
    if f["post"].exists():
        lines = f["post"].read_text(encoding="utf-8").strip().splitlines()
        post_title = lines[0].strip() if lines else None
    om = opening_metrics(f["visual"], float(cfg["timing"].get("visual_in_s", 0))) if f["visual"] else None
    return {
        "reel": int(d.name),
        "title": post_title or reel_title(d),
        "topic": reel_title(d),
        "made": made,
        "length_s": round(duration(f["final"]), 2) if f["final"].exists() else None,
        "narration_s": tm.get("narration_s"),
        "words": script_words(d),
        "pipeline": tm.get("pipeline_version", 1),
        "ending": tm.get("ending", "logo"),
        "captions": cfg["captions"].get("reveal", "phrase") if tm.get("pipeline_version", 1) >= 2 else "phrase",
        "visual": "touchdesigner" if f["visual"] and f["visual"].stem != "visual" else "code",
        "opening_lit_pct": om[0] if om else None,
        "opening_motion": om[1] if om else None,
        "cutdown": f["loop"].exists(),
    }


def record_in_catalog(d):
    e = save_catalog_entry(d)
    print(f"Recorded reel {d.name} in {CATALOG.relative_to(ROOT)}: {e['length_s']}s, {e['words']} words, "
          f"pipeline v{e['pipeline']}")


def save_catalog_entry(d):
    cat = load_catalog()
    cat[d.name] = catalog_entry(d)
    CATALOG.write_text(json.dumps(dict(sorted(cat.items(), key=lambda kv: int(kv[0]))), indent=1) + "\n")
    return cat[d.name]


def cmd_catalog(args):
    """(Re)record every made reel that still has its folder."""
    n = 0
    for d in sorted((p for p in REELS.iterdir() if p.is_dir() and p.name.isdigit()), key=lambda p: int(p.name)):
        if is_made(d) and files(d)["final"].exists():
            save_catalog_entry(d); n += 1
    print(f"catalog: {n} reels recorded in {CATALOG.relative_to(ROOT)} ({len(load_catalog())} in total)")


# ----------------------------------------------------------------------------- stats

STATS = REELS / "stats.json"              # Buffer post metrics, imported by `reel.py stats --import`


def norm_title(s):
    return re.sub(r"[^a-z0-9]", "", (s or "").lower().replace("’", "'"))


def read_buffer_posts(path):
    """Posts from a Buffer list_posts result: the MCP's saved file ([{type, text}]), its JSON
    text, or a plain list of posts."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    if isinstance(data, list) and data and isinstance(data[0], dict) and "text" in data[0] and "type" in data[0]:
        data = json.loads(data[0]["text"])
    if isinstance(data, dict):
        data = data.get("edges", data.get("posts", []))
    posts = []
    for e in data:
        p = e.get("node", e)
        m = p.get("metrics")
        if isinstance(m, list):
            m = {x.get("type") or x.get("name"): x.get("value") for x in m}
        posts.append({
            "id": p["id"], "service": p.get("channelService"), "channel": p.get("channelId"),
            "sent": p.get("sentAt"), "due": p.get("dueAt"),
            "title": (p.get("text") or "").strip().split("\n")[0].strip(),
            "metrics": m or {}, "metrics_at": p.get("metricsUpdatedAt"),
        })
    return posts


def stats_cfg():
    import tomllib
    with open(HERE / "defaults.toml", "rb") as f:
        cfg = tomllib.load(f)
    return cfg.get("posting", {}), set(cfg.get("stats", {}).get("channels", []))


def posting_density(posts, platform=None):
    """Median views by the gap since the previous post on the same channel. TikTok and YouTube
    Shorts distribute far fewer posts that follow another within a few hours ([posting])."""
    import datetime
    import statistics
    rule, _ = stats_cfg()
    gap_h = rule.get("min_gap_h", 8)
    when = lambda p: datetime.datetime.fromisoformat((p.get("due") or p["sent"]).replace("Z", "+00:00"))
    now = datetime.datetime.now(datetime.timezone.utc)
    by_ch = {}
    for p in posts:
        if (p.get("due") or p.get("sent")) and (not platform or p["service"] == platform):
            by_ch.setdefault((p["service"] or "?", p.get("channel")), []).append(p)
    rows, close = {}, 0
    for (svc, _), ps in by_ch.items():
        ps.sort(key=when)
        for a, b in zip(ps, ps[1:]):
            gap = (when(b) - when(a)).total_seconds() / 3600
            if (now - when(b)).days < 7:
                close += gap < gap_h
            if (now - when(b)).total_seconds() < 86400 * 2:
                continue                       # still climbing: leave out of the comparison
            if b["metrics"].get("views") is None:
                continue                       # Buffer has not filled in this post's metrics yet
            k = "under 4 h" if gap < 4 else f"4 to {gap_h:g} h" if gap < gap_h else f"{gap_h:g} h or more"
            rows.setdefault(svc, {}).setdefault(k, []).append(b["metrics"]["views"])
    if not rows:
        return
    print(f"\nViews by gap since the previous post on the same channel (rule: {gap_h:g} h, "
          f"at most {rule.get('max_per_day', 2)} a day):")
    for svc, ks in sorted(rows.items()):
        cells = "   ".join(f"{k}: n={len(v)} median {statistics.median(v):.0f}" for k, v in
                           sorted(ks.items(), key=lambda kv: ("under" not in kv[0], "or more" in kv[0])))
        print(f"  {svc:<9} {cells}")
    if close:
        print(f"  {close} post(s) in the last 7 days came less than {gap_h:g} h after the previous one on its channel")


def cmd_stats(args):
    import statistics
    stats = json.loads(STATS.read_text()) if STATS.exists() else {}
    if args.import_file:
        new = 0
        for path in args.import_file:
            for p in read_buffer_posts(path):
                new += p["id"] not in stats
                stats[p["id"]] = p
        STATS.write_text(json.dumps(stats, indent=1) + "\n")
        print(f"imported: {len(stats)} posts in {STATS.relative_to(ROOT)} ({new} new)")
    if not stats:
        sys.exit("No stats yet: run /reel-stats in Claude Code (or reel.py stats --import <file>).")
    # Synestharium's channels only: the Buffer organisation also holds @bnsh_av's Instagram.
    _, mine = stats_cfg()
    posts = [p for p in stats.values() if not mine or p.get("channel") in mine]
    skipped = len(stats) - len(posts)
    cat = load_catalog()
    by_title = {}
    for p in posts:
        by_title.setdefault(norm_title(p["title"]), []).append(p)
    # TikTok captions come back from Buffer on one line, title and body run together, so a
    # catalog title also matches a post whose first line starts with it.
    for e in cat.values():
        t = norm_title(e["title"])
        for k, ps in list(by_title.items()):
            if k != t and len(t) >= 12 and k.startswith(t):
                by_title.setdefault(t, []).extend(x for x in ps if x not in by_title[t])

    def row(e, p):
        m = p["metrics"]
        v, avg = m.get("views"), m.get("averageTimeWatched")
        avg_s = f"{avg:>6.1f}s" if avg is not None else f"{'-':>7}"     # YouTube reports none
        pct = f"{100 * avg / e['length_s']:3.0f}%" if avg and e.get("length_s") else "   -"
        return (f"{v or 0:>6} {avg_s} {pct} {m.get('saves', 0) or 0:>5} {m.get('shares', 0) or 0:>5}"
                f" {m.get('reach', 0) or 0:>6}")

    def keep_best(ps):
        """One post per platform: a re-post replaces a failed one, so keep the most viewed."""
        best = {}
        for p in ps:
            k = p["service"]
            if k not in best or (p["metrics"].get("views") or 0) > (best[k]["metrics"].get("views") or 0):
                best[k] = p
        return list(best.values())

    def engaged(p):
        m = p["metrics"]
        return 1000 * ((m.get("saves") or 0) + (m.get("shares") or 0)) / max(1, m.get("reach") or 0)

    print(f"{'reel':>4} {'v':>1} {'len':>4} {'words':>5}  {'platform':<9} {'views':>6} {'avg':>7} {'watch':>4} "
          f"{'saves':>5} {'share':>5} {'reach':>6}  title")
    groups = {}
    matched = set()
    for key, e in sorted(cat.items(), key=lambda kv: int(kv[0])):
        ps = by_title.get(norm_title(e["title"]), [])
        matched.update(p["id"] for p in ps)
        ps = [p for p in keep_best(ps) if not args.platform or p["service"] == args.platform]
        for p in sorted(ps, key=lambda p: p["service"] or ""):
            print(f"{e['reel']:>4} {e['pipeline']:>1} {e['length_s'] or 0:>4.0f} {e['words'] or 0:>5}  "
                  f"{p['service'] or '?':<9} {row(e, p)}  {e['title'][:44]}")
            if p["service"] == "instagram" and p["metrics"].get("views"):
                g = groups.setdefault(e["pipeline"], [])
                avg = p["metrics"].get("averageTimeWatched") or 0
                g.append((p["metrics"]["views"], avg, avg / e["length_s"] if e.get("length_s") else 0,
                          p["metrics"].get("saves") or 0, p["metrics"].get("reach") or 0))
    other = [p for p in posts if p["id"] not in matched and p["metrics"].get("views")
             and (not args.platform or p["service"] == args.platform)]
    if other:
        print(f"\nSynestharium posts not in the catalog (made by hand, or posted under another title): {len(other)}")
        for p in sorted(other, key=lambda p: -(p["metrics"].get("views") or 0))[:10]:
            m = p["metrics"]
            avg = m.get("averageTimeWatched")
            print(f"  {p['service'] or '?':<9} {m.get('views', 0):>6} views  "
                  f"{f'{avg:5.1f}s avg' if avg is not None else '    - avg'}"
                  f"  {(p['sent'] or '')[:10]}  {p['title'][:40] or '(no caption)'}")
    if groups:
        print("\nInstagram by pipeline version (mean per reel):")
        for v, g in sorted(groups.items()):
            a = np.array(g, dtype=float)
            saves_k = 1000 * a[:, 3].sum() / max(1, a[:, 4].sum())
            print(f"  v{v}: {len(g):>2} reels  {a[:, 0].mean():6.0f} views  {a[:, 1].mean():5.1f}s avg watch"
                  f"  {100 * a[:, 2].mean():3.0f}% watched  {saves_k:4.1f} saves per 1k reached")
    for svc in ["instagram", "tiktok", "youtube"]:
        if args.platform and svc != args.platform:
            continue
        made = [p for e in cat.values() for p in keep_best(by_title.get(norm_title(e["title"]), []))
                if p["service"] == svc and p["metrics"].get("views")]
        hand = [p for p in other if p["service"] == svc]
        if made and hand:
            if svc == "instagram":
                print("\nPipeline reels against hand-made posts (medians):")
            f = lambda ps: (f"n={len(ps):>3} {statistics.median(p['metrics']['views'] for p in ps):>6.0f} views"
                            + (f"  {statistics.median(engaged(p) for p in ps):4.1f} saves+shares per 1k reached"
                               if svc == "instagram" else ""))
            print(f"  {svc:<9} pipeline {f(made)}   hand-made {f(hand)}")
    posting_density(posts, args.platform)
    fresh = max((p.get("metrics_at") or "" for p in posts), default="")
    print(f"\nmetrics as of {fresh[:16] or '?'} (Buffer refreshes daily; recent posts are still climbing)"
          + (f"; {skipped} posts from other channels left out" if skipped else ""))


# ----------------------------------------------------------------------------- prune

def last_activity(d):
    """Newest modification time of the folder or anything in it."""
    newest = d.stat().st_mtime
    for root, dirs, fs in os.walk(d):
        for name in dirs + fs:
            try:
                newest = max(newest, os.lstat(os.path.join(root, name)).st_mtime)
            except FileNotFoundError:
                pass
    return newest


def cmd_prune(args):
    """Permanently delete reel folders nobody has touched for --days days."""
    import datetime
    import time
    cutoff = time.time() - args.days * 86400
    log = REELS / "prune.log"
    removed = []
    for d in sorted((p for p in REELS.iterdir() if p.name.isdigit()), key=lambda p: int(p.name)):
        if d.is_symlink() or not d.is_dir() or d.resolve().parent != REELS.resolve():
            continue                            # only real numbered folders directly in reels/
        last = last_activity(d)
        if last >= cutoff:
            continue
        age = (time.time() - last) / 86400
        label = f"reel {d.name} ({reel_title(d) or 'untitled'}), untouched for {age:.1f} days"
        if args.dry_run:
            print(f"would delete {label}")
            continue
        shutil.rmtree(d)
        removed.append(label)
        print(f"deleted {label}")
        stamp = datetime.datetime.now().isoformat(timespec="seconds")
        with open(log, "a", encoding="utf-8") as f:   # log each one before the next delete
            f.write(f"{stamp}  deleted {label}\n")
    if not removed and not args.dry_run:
        print(f"nothing to delete (no reel folder untouched for {args.days:g} days)")


def main():
    ap = argparse.ArgumentParser(description="Synestharium reel steps")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", help="make the next numbered reel folder")
    p.add_argument("topic")
    p.add_argument("--entry", help="the topic entry's number in the vault")
    p.set_defaults(fn=cmd_init)
    p = sub.add_parser("script", help="copy Ben's script from the topic entry into script.txt")
    p.add_argument("reel")
    p.add_argument("--entry", help="topic number, if the reel title doesn't match a heading")
    p.set_defaults(fn=cmd_script)
    p = sub.add_parser("narrate", help="render script.txt to narration.wav (dry voice)")
    p.add_argument("reel")
    p.set_defaults(fn=cmd_narrate)
    p = sub.add_parser("visual", help="take the oldest TouchDesigner render from the inbox")
    p.add_argument("reel")
    p.set_defaults(fn=cmd_visual)
    p = sub.add_parser("status", help="which stage each reel is at, and what's next")
    p.add_argument("reel", nargs="?")
    p.set_defaults(fn=cmd_status)
    p = sub.add_parser("check", help="QA the final render, captions and post.txt")
    p.add_argument("reel")
    p.add_argument("--lufs", type=float, help="target loudness (default: [mix] target_lufs, ±1)")
    p.set_defaults(fn=cmd_check)
    p = sub.add_parser("made", help="add the Made line to the reel's topic entry")
    p.add_argument("reel")
    p.add_argument("--entry", help="topic number, if the title doesn't match a heading")
    p.set_defaults(fn=cmd_made)
    p = sub.add_parser("catalog", help="record every made reel in reels/catalog.json")
    p.set_defaults(fn=cmd_catalog)
    p = sub.add_parser("stats", help="per-reel post performance from imported Buffer metrics")
    p.add_argument("--import", dest="import_file", nargs="+", help="Buffer list_posts result file(s) to add")
    p.add_argument("--platform", choices=["instagram", "tiktok", "youtube"])
    p.set_defaults(fn=cmd_stats)
    p = sub.add_parser("prune", help="permanently delete reel folders untouched for --days days")
    p.add_argument("--days", type=float, default=7)
    p.add_argument("--dry-run", action="store_true", help="only list what would be deleted")
    p.set_defaults(fn=cmd_prune)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
