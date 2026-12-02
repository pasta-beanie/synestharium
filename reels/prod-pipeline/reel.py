#!/usr/bin/env python3
"""
Fixed steps of the /reel pipeline. Claude Code's /reel command calls these; you can
also run them by hand from the synestharium folder.

    python3 reels/prod-pipeline/reel.py init "memory reconsolidation"   # new numbered reel folder
    python3 reels/prod-pipeline/reel.py narrate reels/17                # script.txt -> narration.wav
    python3 reels/prod-pipeline/reel.py visual reels/17                 # take a TD render from the inbox, if any

TouchDesigner renders go in assets/td-inbox/. A reel that uses one moves it into its
own folder, so the inbox only ever holds renders that haven't been used yet.
"""

import argparse
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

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
    if not d.is_absolute():
        d = (Path.cwd() / d).resolve()
    if not d.is_dir():
        sys.exit(f"Not a reel folder: {d}")
    return d


def cmd_init(args):
    nums = [int(p.name) for p in REELS.iterdir() if p.is_dir() and p.name.isdigit()]
    n = max(nums, default=0) + 1
    d = REELS / str(n)
    d.mkdir()
    slug = slugify(args.topic)
    (d / "edit.toml").write_text(
        f"# Reel {n}: {args.topic}\n"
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


def main():
    ap = argparse.ArgumentParser(description="Synestharium reel steps")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("init", help="make the next numbered reel folder")
    p.add_argument("topic")
    p.set_defaults(fn=cmd_init)
    p = sub.add_parser("narrate", help="render script.txt to narration.wav (dry voice)")
    p.add_argument("reel")
    p.set_defaults(fn=cmd_narrate)
    p = sub.add_parser("visual", help="take the oldest TouchDesigner render from the inbox")
    p.add_argument("reel")
    p.set_defaults(fn=cmd_visual)
    args = ap.parse_args()
    args.fn(args)


if __name__ == "__main__":
    main()
