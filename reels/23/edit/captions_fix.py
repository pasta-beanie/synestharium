#!/usr/bin/env python3
"""Rewrite reels/23/captions.srt with hand-chosen phrase breaks, timed from Whisper words.

The automatic splitter broke several captions mid-phrase ("these / things are identical").
Each line below is one caption; times come from _build/words.json via assemble.py's aligner.
Run from the synestharium folder:  python3 reels/23/edit/captions_fix.py
"""
import json
import sys
from pathlib import Path

REEL = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REEL.parents[1] / "reels" / "prod-pipeline"))
import assemble  # noqa: E402
from PIL import ImageFont  # noqa: E402

PHRASES = """
Imagine travelling | in one direction forever,
only to arrive exactly | where you began.
No boundary.
No edge.
No outside.
A circle contains | a strange kind of infinity.
Its circumference is finite,
yet your journey | around it need never end.
Now imagine that space itself | possesses a similar property.
And then imagine | that time does too.
Einstein's relativity revealed
that space and time | are not independent.
They form | a four-dimensional geometry,
woven together | with matter and energy.
What you experience | as the passage of time
may be your journey | through that geometry.
But what happens when you extend | this idea to the entire universe?
In some cosmological models,
the Big Bang is not | an absolute beginning.
It is a transition.
An expanding universe | could eventually contract
into a Big Crunch,
giving rise to | another cosmic expansion.
Roger Penrose proposed | a different possibility:
that the unimaginably distant future | of one universe
could become | the beginning of another.
An endless succession | of cosmic aeons.
The death of one world | becoming the birth of the next.
And then there are fractals.
Structures in which patterns | recur across different scales.
Where magnification does not | necessarily reveal simplicity,
but further complexity.
Imagine a reality in which
the same fundamental principles | generate galaxies,
living organisms | and the nervous system
through which you experience them.
Not because these things | are identical,
but because they belong to the same | unfolding physical process.
Your brain is matter | organised into a system
capable of representing the world | from which it emerged.
The universe | has produced something
that can contemplate the universe.
But what if the distinction between | matter and mind is not fundamental?
What if they are two aspects | of something deeper,
just as space and time | are aspects of spacetime?
This remains | a philosophical possibility,
not an established scientific fact.
Yet it opens | an extraordinary question.
Perhaps you are not a mind | placed inside a universe.
Perhaps you are a process | within reality
through which reality becomes | locally aware of itself.
And perhaps | the deepest mystery is not
how something came from nothing,
but why we assume existence | must have had a beginning at all.
Return now to the circle.
Try to locate its first point.
Every point could be the beginning.
Every point could be the end.
What if the beginning of the universe | is not somewhere behind you?
What if beginning and ending | are simply how a finite mind
encounters something | without either?
"""


def main():
    cfg = assemble.load_config(REEL)
    cc = cfg["captions"]
    font = ImageFont.truetype(str(assemble.resolve(cc["font"], cfg, assemble.HERE)), int(cc["size"]))
    rows = [ln for ln in PHRASES.strip().splitlines() if ln.strip()]
    phrases = [ln.replace("|", " ").split() for ln in rows]
    texts = ["\n".join(part.strip() for part in ln.split("|")) for ln in rows]
    script_words = (REEL / "script.txt").read_text(encoding="utf-8").split()
    flat = [w for p in phrases for w in p]
    if [assemble.norm(w) for w in flat] != [assemble.norm(w) for w in script_words]:
        sys.exit("PHRASES don't match script.txt word for word")
    words = json.loads((REEL / "_build" / "words.json").read_text())["words"]
    assemble.split_phrases = lambda text, font, cc: phrases      # use our breaks as they are
    caps = assemble.build_captions(words, "x", font, cc)
    off = float(cfg["timing"]["narration_offset_s"])
    caps = [(s + off, e + off, texts[i]) for i, (s, e, _) in enumerate(caps)]
    srt = []
    for i, (s, e, t) in enumerate(caps, 1):
        srt += [str(i), f"{assemble.fmt_ts(s)} --> {assemble.fmt_ts(e)}", t, ""]
    (REEL / "captions.srt").write_text("\n".join(srt), encoding="utf-8")
    for s, e, t in caps:
        lines = assemble.wrap(t, font, cc["max_width"])
        flag = "  <-- 3 lines" if len(lines) > 2 else ""
        print(f"{s:7.2f} {e:7.2f}  {' / '.join(lines)}{flag}")


if __name__ == "__main__":
    main()
