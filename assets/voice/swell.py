#!/usr/bin/env python3
"""swell.py: render text to a .wav with reverb swells that peak on key words.

Mark key words or phrases in the text with {braces}:
  .venv/bin/python swell.py script.txt --out out.wav
Settings live in the [swell] section of voice_card.toml.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

import numpy as np

import speak
from speak import SR


def norm(w: str) -> str:
    return re.sub(r"[^\w']", "", w.lower())


def synth_timed(voice: speak.Voice, sentence: str):
    """Like Voice.synth, but also returns [(word, start, end)] in the spliced audio's time."""
    pieces, words, offset = [], [], 0.0
    for r in voice.pipe(sentence, voice=voice.tensor, speed=voice.speed, split_pattern=None):
        if r.audio is None:
            continue
        audio = r.audio.detach().cpu().numpy().astype(np.float32)
        toks = [t for t in (r.tokens or []) if t.text.strip()]
        inserts = []
        for i, t in enumerate(toks[:-1]):
            d = voice._pause_for(t.text)
            if d > 0 and t.start_ts is not None and t.end_ts is not None:
                inserts.append(((t.start_ts + t.end_ts) / 2, d))
        for t in toks:
            if t.start_ts is None or not norm(t.text):
                continue
            shift = sum(d for ts, d in inserts if ts < t.start_ts)
            words.append((norm(t.text), offset + t.start_ts + shift, offset + t.end_ts + shift))
        seg = voice._splice(audio, inserts)
        pieces.append(seg)
        offset += len(seg) / SR
    audio = np.concatenate(pieces) if pieces else np.zeros(0, np.float32)
    return audio, words


def find_phrase(words, phrase: list[str], start_idx: int):
    n = len(phrase)
    for i in range(start_idx, len(words) - n + 1):
        if [w[0] for w in words[i:i + n]] == phrase:
            return i, words[i][1], words[i + n - 1][2]
    return None


def envelope(n: int, spans: list[tuple[float, float]], sc: dict) -> np.ndarray:
    t = np.arange(n) / SR
    peak = 10 ** (sc.get("peak_db", -6.0) / 20)
    rise, fall = sc.get("rise", 1.2), sc.get("fall", 2.2)
    env = np.zeros(n, np.float32)
    for s, e in spans:
        g = np.zeros(n, np.float32)
        up = (t >= s - rise) & (t < s)
        g[up] = (t[up] - (s - rise)) / rise
        g[(t >= s) & (t <= e)] = 1.0
        dn = (t > e) & (t < e + fall)
        g[dn] = 1 - (t[dn] - e) / fall
        g = 0.5 - 0.5 * np.cos(np.pi * g)          # smooth S-curve on both ramps
        env = np.maximum(env, g * peak)
    return np.maximum(env, 10 ** (sc.get("floor_db", -60.0) / 20)).astype(np.float32)


def _ts(t: float) -> str:
    ms = int(round(max(t, 0) * 1000))
    return f"{ms // 3600000:02d}:{ms // 60000 % 60:02d}:{ms // 1000 % 60:02d},{ms % 1000:03d}"


def _wrap(text: str, width: int = 42) -> str:
    """Split into at most two balanced lines."""
    if len(text) <= width:
        return text
    words = text.split()
    if len(words) < 2:
        return text
    best = min(range(1, len(words)),
               key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
    return " ".join(words[:best]) + "\n" + " ".join(words[best:])


def split_cue(sentence: str, words, max_chars: int = 84):
    """One cue per sentence; a sentence too long for two lines splits at the middle-most comma."""
    if len(sentence) <= max_chars or "," not in sentence:
        return [(words[0][1], words[-1][2], sentence)]
    toks = sentence.split()
    commas = [i for i, t in enumerate(toks[:-1]) if t.endswith(",")]
    if not commas:                                   # the only commas are inside numbers, like 1,000
        return [(words[0][1], words[-1][2], sentence)]
    cut = min(commas, key=lambda i: abs(len(" ".join(toks[:i + 1])) - len(sentence) / 2)) + 1
    a, b = " ".join(toks[:cut]), " ".join(toks[cut:])
    # Kokoro's word list matches the text word-for-word here (punctuation is separate and skipped).
    if len(words) != len(toks):
        return [(words[0][1], words[-1][2], sentence)]
    return [(words[0][1], words[cut - 1][2], a), (words[cut][1], words[-1][2], b)]


def write_srt(path: Path, cues, hold: float = 0.4, min_gap: float = 0.05) -> None:
    """One cue per sentence; each stays up a little after the last word, never overlapping."""
    lines = []
    for i, (s, e, text) in enumerate(cues):
        end = e + hold
        if i + 1 < len(cues):
            end = min(end, cues[i + 1][0] - min_gap)
        lines += [str(i + 1), f"{_ts(s - 0.05)} --> {_ts(end)}", _wrap(text), ""]
    path.write_text("\n".join(lines), encoding="utf-8")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("textfile", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--card", type=Path, default=speak.DEFAULT_CARD)
    ap.add_argument("--srt", type=Path, help="also write timed subtitles (one cue per sentence)")
    args = ap.parse_args()

    card = speak.load_card(args.card)
    sc = card.get("swell", {})
    raw = args.textfile.read_text()
    keys = [[norm(w) for w in k.split()] for k in re.findall(r"\{([^}]+)\}", raw)]
    raw = re.sub(r"\{([^}]+)\}", r"\1", raw)

    items = speak.plan(speak.shape_text(raw, card), card)
    lead_in = card.get("pauses", {}).get("lead_in", 0.08)
    voice = speak.Voice(card)
    post = speak.Post(card)

    chunks, words, cues, t0 = [], [], [], 0.0
    for i, (sentence, gap) in enumerate(items):
        audio, w = synth_timed(voice, sentence)
        lead = lead_in if i == 0 else 0.0
        words += [(x, s + t0 + lead, e + t0 + lead) for x, s, e in w]
        if w:
            cues += split_cue(sentence, [(x, a + t0 + lead, b + t0 + lead) for x, a, b in w])
        chunk = np.concatenate([np.zeros(int(lead * SR), np.float32), audio,
                                np.zeros(int(gap * SR), np.float32)])
        chunks.append(chunk)
        t0 += len(chunk) / SR
    raw_audio = np.concatenate(chunks)
    raw_audio = np.concatenate([raw_audio, np.zeros(int(sc.get("fall", 2.2) * SR), np.float32)])

    # Locate key words in order.
    spans, idx = [], 0
    for k in keys:
        hit = find_phrase(words, k, idx)
        if hit is None:
            print(f"  ! key word not found: {' '.join(k)}", file=sys.stderr)
            continue
        idx, s, e = hit
        spans.append((s, e))
        print(f"  swell on '{' '.join(k)}' at {s:.2f}s", file=sys.stderr)

    # Dry chain: the normal voice card effects.
    dry = post.effects(raw_audio)

    # Swell bus: full-wet reverb, filtered, pre-delayed, then ridden by the envelope.
    from pedalboard import HighpassFilter, LowpassFilter, Pedalboard, Reverb
    bus = Pedalboard([
        HighpassFilter(cutoff_frequency_hz=sc.get("highpass_hz", 300)),
        Reverb(room_size=sc.get("room_size", 0.8), damping=sc.get("damping", 0.45),
               wet_level=1.0, dry_level=0.0, width=0.0),
        LowpassFilter(cutoff_frequency_hz=sc.get("lowpass_hz", 6500)),
    ])
    wet = bus(raw_audio[np.newaxis, :], SR)[0]
    pd = int(sc.get("predelay", 0.04) * SR)
    wet = np.concatenate([np.zeros(pd, np.float32), wet[:len(wet) - pd]])
    # Match the wet bus loudness to the dry voice so peak_db means "relative to the voice".
    rms = lambda x: np.sqrt(np.mean(x[np.abs(x) > 1e-4] ** 2) + 1e-12)
    wet *= rms(dry) / rms(wet)
    mix = dry + wet * envelope(len(wet), spans, sc)

    # Trim trailing near-silence, keep a short tail.
    loud = np.where(np.abs(mix) > 1e-3)[0]
    if len(loud):
        mix = mix[:loud[-1] + int(0.3 * SR)]

    import soundfile as sf
    post.set_gain_from(mix)
    out = post.finish(mix)
    sf.write(args.out, out, SR, subtype="PCM_16")
    if args.srt:
        write_srt(args.srt, cues)
        print(f"Saved {args.srt} ({len(cues)} cues)", file=sys.stderr)
    print(f"Saved {args.out} ({len(out) / SR:.1f}s, {len(spans)} swells)", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
