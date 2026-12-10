"""Self-Description Drift: build steps.

    python make.py table     # events.csv, motifs.csv and the summary
    python make.py stills    # the review stills, full size, into stills/
    python make.py test      # 30 s test clip covering rounds 17 and 18
    python make.py full      # every scene, concat with -c copy, add audio
"""
import subprocess
import sys
from multiprocessing import Pool
from pathlib import Path

import drift
import render
import sound

HERE = Path(__file__).parent
OUT = HERE / "out"
FINAL = OUT / "self-description-drift_1080p.mp4"

STILLS = {
    "round01_9s": drift.round_start(1) + 9,
    "round09_9s": drift.round_start(9) + 9,
    "round16_12s": drift.round_start(16) + 12,
    "round20_9s": drift.round_start(20) + 9,
    "endcard": drift.round_start(21) + 4.0,
}


def audio():
    if not (HERE / "audio.wav").exists():
        mix, _ = sound.render()
        print(sound.master(mix))
    return HERE / "audio.wav"


def run(*args):
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", *map(str, args)], check=True)


def duration(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(path)],
                       capture_output=True, text=True)
    return float(r.stdout)


def _still(item):
    name, t = item
    render.still(t, HERE / "stills" / f"{name}.png")
    return name


def stills():
    (HERE / "stills").mkdir(exist_ok=True)
    with Pool(5) as p:
        print(p.map(_still, STILLS.items()))


def test():
    t0 = drift.round_start(17) - 0.6
    t1 = t0 + 30.0
    silent = HERE / "_build" / "test_video.mp4"
    render.encode(render.frames(t0, t1), silent)
    OUT.mkdir(exist_ok=True)
    out = OUT / "test_rounds17-18.mp4"
    run("-i", silent, "-ss", f"{t0:.3f}", "-t", "30", "-i", audio(), "-map", "0:v", "-map", "1:a",
        "-c:v", "copy", "-c:a", "aac", "-b:a", "256k", "-shortest", out)
    print(out, duration(out))


def full():
    audio()
    idx = list(range(len(render.SCENES)))
    with Pool(7) as p:
        for out in p.imap_unordered(render.render_scene, idx):
            print("done", out.name, flush=True)
    lst = HERE / "_build" / "scenes.txt"
    lst.parent.mkdir(exist_ok=True)
    lst.write_text("".join(f"file '{HERE / 'scenes' / f'scene_{i:02d}.mp4'}'\n" for i in idx))
    joined = HERE / "_build" / "joined.mp4"
    run("-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", joined)
    OUT.mkdir(exist_ok=True)
    run("-i", joined, "-i", HERE / "audio.wav", "-map", "0:v", "-map", "1:a", "-c:v", "copy",
        "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", FINAL)
    print(FINAL, duration(FINAL))


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "table":
        d = drift.build()
        drift.write_tables(d)
        print(drift.summary(d))
    else:
        {"stills": stills, "test": test, "full": full}[cmd]()
