#!/usr/bin/env python3
"""
Episode-specific narrator for reel 23 ("What If the Universe Has No Outside?").

Uses the standard dry voice (assets/voice/speak.py + voice_card_dry.toml) unchanged, but
places the silences by hand: the brief asks for deliberate pauses around the key ideas
and a slower final question, which the uniform paragraph pause of `reel.py narrate`
can't give.

Run with the voice venv, from the synestharium folder:
    ~/.venvs/synestharium-voice/bin/python reels/23/narration/narrate.py

Writes reels/23/narration.wav (dry, loudness-normalised like speak.py) and
reels/23/narration/segments.json (start/end of every paragraph on the narration clock).
Synthesised sentences are cached in narration/cache/, so re-timing the pauses is instant.
"""

import hashlib
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
REEL = HERE.parent
ROOT = REEL.parent.parent
VOICE_DIR = ROOT / "assets" / "voice"
sys.path.insert(0, str(VOICE_DIR))

import numpy as np                      # noqa: E402
import soundfile as sf                  # noqa: E402
import speak                            # noqa: E402

BASE_SPEED = 1.22     # voice card default is 0.93; Ben chose a brisker read so the loop fits under 3:00
SENT_GAP = 0.20       # between sentences inside a paragraph
PARA_GAP = 0.42       # default between paragraphs
LEAD_IN = 0.08

# Per-paragraph overrides: index -> dict(gap=after, sent=sentence gap inside, speed=...)
# Long gaps mark the turns of the argument; the visual changes state inside them.
OVR = {
    0: dict(gap=0.6),                    # Imagine travelling ... where you began.
    1: dict(gap=1.1, sent=0.38),         # No boundary. No edge. No outside.
    4: dict(gap=0.9),                    # And then imagine that time does too.
    7: dict(gap=0.6),                    # But what happens ... entire universe?
    8: dict(gap=0.55),                   # ... It is a transition.
    12: dict(gap=1.0),                   # The death of one world ... birth of the next.
    13: dict(gap=0.5),                   # And then there are fractals.
    14: dict(gap=0.6),
    16: dict(gap=0.55),
    18: dict(gap=1.2),                   # The universe has produced something ...
    22: dict(gap=0.55),                  # Yet it opens an extraordinary question.
    24: dict(gap=0.8),                   # ... reality becomes locally aware of itself.
    25: dict(gap=1.3),                   # ... a beginning at all.
    26: dict(gap=0.7, speed=1.10),       # Return now to the circle.
    27: dict(gap=1.0, speed=1.10),       # Try to locate its first point.
    28: dict(gap=0.9, sent=0.45, speed=1.10),
    29: dict(gap=1.2, speed=1.06),       # What if the beginning ... behind you?
    30: dict(gap=0.0, speed=0.98),       # the final question, slow
}


def main():
    card = speak.load_card(VOICE_DIR / "voice_card_dry.toml")
    card["pauses"].update(comma=0.07, semicolon=0.14)   # slightly tighter inline pauses
    paras = speak.shape_text((REEL / "script.txt").read_text(encoding="utf-8"), card)
    voice = None
    cache = HERE / "cache"
    cache.mkdir(exist_ok=True)
    SR = speak.SR

    def synth(sentence, speed):
        nonlocal voice
        key = hashlib.sha1(f"{sentence}|{speed}|{card['voice']['blend']}|{card['pauses']}".encode()).hexdigest()[:16]
        f = cache / f"{key}.npy"
        if f.exists():
            return np.load(f)
        if voice is None:
            voice = speak.Voice(card)
        voice.speed = speed
        a = voice.synth(sentence).astype(np.float32)
        np.save(f, a)
        return a

    parts = [np.zeros(int(LEAD_IN * SR), np.float32)]
    t = LEAD_IN
    segs = []
    for pi, para in enumerate(paras):
        o = OVR.get(pi, {})
        speed = o.get("speed", BASE_SPEED)
        start = t
        for si, s in enumerate(para):
            a = synth(s, speed)
            parts.append(a); t += len(a) / SR
            if si < len(para) - 1:
                g = o.get("sent", SENT_GAP)
                parts.append(np.zeros(int(g * SR), np.float32)); t += int(g * SR) / SR
        segs.append({"i": pi, "s": round(start, 3), "e": round(t, 3), "text": " ".join(para)})
        g = o.get("gap", PARA_GAP) if pi < len(paras) - 1 else 0.25
        parts.append(np.zeros(int(g * SR), np.float32)); t += int(g * SR) / SR
        print(f"{pi:2d} {start:7.2f}-{t:7.2f}  {' '.join(para)[:70]}", file=sys.stderr)

    audio = np.concatenate(parts)
    post = speak.Post(card)
    audio = post.effects(audio)
    post.set_gain_from(audio)
    audio = post.finish(audio)
    out = REEL / "narration.wav"
    sf.write(out, audio, SR, subtype="PCM_16")
    (HERE / "segments.json").write_text(json.dumps(segs, indent=1))
    print(f"Saved {out} ({len(audio) / SR:.2f} s)", file=sys.stderr)


if __name__ == "__main__":
    main()
