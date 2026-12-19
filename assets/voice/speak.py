#!/usr/bin/env python3
"""speak.py: offline text-to-speech in the Claude voice (Kokoro-82M + voice card).

Usage:
  python speak.py "Hello there."              speak aloud
  echo "Hello" | python speak.py              read from stdin
  python speak.py "Hi" --out hi.wav           save instead of playing
  python speak.py "Hi" --card other.toml      use another voice card
  python speak.py "Hi" --text-only            show the shaped text, don't synthesise
"""
from __future__ import annotations

import argparse
import logging
import os
import queue
import re
import sys
import threading
import tomllib
import unicodedata
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")
logging.getLogger("torch.distributed.elastic.multiprocessing.redirects").setLevel(logging.ERROR)
os.environ.setdefault("PYTORCH_ENABLE_MPS_FALLBACK", "1")

import numpy as np

SR = 24000
REPO = "hexgrad/Kokoro-82M"
HERE = Path(__file__).resolve().parent
DEFAULT_CARD = HERE / "voice_card.toml"


# --------------------------------------------------------------------------- card

def load_card(path: Path) -> dict:
    with open(path, "rb") as f:
        card = tomllib.load(f)
    card["_dir"] = path.resolve().parent
    return card


# --------------------------------------------------------------------------- text shaping

def _ensure_stop(s: str) -> str:
    s = s.rstrip()
    return s if not s or s[-1] in ".!?…:;," else s + "."


def _apply_replacements(text: str, table: dict[str, str]) -> str:
    for key in sorted(table, key=len, reverse=True):
        val = table[key]
        if re.search(r"\w", key):
            text = re.sub(rf"(?<!\w){re.escape(key)}(?!\w)", val, text)
        else:  # pure symbol: pad with spaces so it becomes its own word
            text = text.replace(key, f" {val} ")
    return text


# A simple tag (<br>, </b>, <br/>) is kept for the tag strip; a < or > next to an arrow (-, =) is kept too.
_CMP = re.compile(r"(</?[A-Za-z][A-Za-z0-9]*\s*/?>)|(?<![-=])<=|(?<![-=])>=|(?<![-=])<(?![-=/])|(?<![-=])>")
_CMP_WORDS = {"<=": " less than or equal to ", ">=": " greater than or equal to ",
              "<": " less than ", ">": " more than "}


def _compare_word(m: re.Match) -> str:
    return m.group(1) or _CMP_WORDS[m.group(0)]


def shape_text(raw: str, card: dict) -> list[list[str]]:
    """Turn markdown-ish text into paragraphs of speakable sentences."""
    tc = card.get("text", {})
    code_line = tc.get("code_block_line", "I've put the code on screen.")
    url_line = tc.get("url_line", "the link")

    t = raw.replace("\r\n", "\n").replace("\r", "\n")

    # Code blocks (including an unclosed one at the end).
    t = re.sub(r"(```|~~~).*?(\1|\Z)", f"\n\n{code_line}\n\n", t, flags=re.S)
    # Images and links keep their text; bare URLs become a short phrase.
    t = re.sub(r"!\[([^\]]*)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", t)
    t = re.sub(r"<?(https?://|www\.)\S+?>?(?=[\s)\]]|[.,;:!?](\s|$)|$)", url_line, t)
    # Inline code.
    if tc.get("read_inline_code", True):
        t = re.sub(r"`([^`\n]+)`", lambda m: m.group(1).replace("_", " "), t)
    else:
        t = re.sub(r"`[^`\n]+`", "", t)

    # Line-level markdown.
    lines_out = []
    for line in t.split("\n"):
        s = line.strip()
        if re.fullmatch(r"[-*_=]{3,}", s):                       # horizontal rule
            lines_out.append("")
            continue
        if re.fullmatch(r"\|?\s*:?-{2,}:?\s*(\|\s*:?-{2,}:?\s*)*\|?", s):  # table separator
            continue
        s = re.sub(r"^>+\s?", "", s)                              # blockquote
        m = re.match(r"^#{1,6}\s+(.*)$", s)                       # header -> own paragraph
        if m:
            lines_out += ["", _ensure_stop(m.group(1)), ""]
            continue
        m = re.match(r"^([-*+•]|\d+[.)])\s+(.*)$", s)             # bullet / numbered item
        if m:
            lines_out.append("\x00" + _ensure_stop(m.group(2)))   # \x00 marks a forced line end
            continue
        if "|" in s and s.count("|") >= 2:                        # table row
            cells = [c.strip() for c in s.strip("|").split("|") if c.strip()]
            lines_out.append("\x00" + _ensure_stop(", ".join(cells)))
            continue
        lines_out.append(s)
    t = "\n".join(lines_out)

    # Emphasis / strikethrough.
    t = re.sub(r"(\*\*|__)(.+?)\1", r"\2", t, flags=re.S)
    t = re.sub(r"(?<![\w*])\*(?!\s)(.+?)(?<!\s)\*(?![\w*])", r"\1", t)
    t = re.sub(r"(?<!\w)_(?!\s)(.+?)(?<!\s)_(?!\w)", r"\1", t)
    t = re.sub(r"~~(.+?)~~", r"\1", t)

    # Dashes and ellipses -> canonical characters the model treats as punctuation.
    t = t.replace("...", "…")
    t = re.sub(r"\s+(--|–|-)\s+", " — ", t)
    t = re.sub(r"\s*—\s*", " — ", t)

    # Comparisons keep their direction in speech; arrows (-> <- =>) and tags (<br>) stay plain.
    # Runs before the replacement table, which turns "->" into "to" and would leave a bare "<".
    t = _CMP.sub(_compare_word, t)
    t = t.replace("°", " degrees ")

    # Symbols and abbreviations.
    t = re.sub(r"~\s*(?=[\d$£€])", "about ", t)
    t = t.replace("~", "")
    t = _apply_replacements(t, tc.get("replacements", {}))
    t = re.sub(r"(\d)\s*%", r"\1 percent", t)
    t = t.replace("%", " percent")
    t = re.sub(r"(?<![\d\-/])(\d{1,4})\s*[-–]\s*(\d{1,4})(?![\d\-/])", r"\1 to \2", t)  # ranges
    t = re.sub(r"(\d)x\b", r"\1 times", t)
    t = re.sub(r"#(\d)", r"number \1", t)
    t = re.sub(r"£\s?(\d[\d,]*(?:\.\d+)?)", r"\1 pounds", t)
    t = re.sub(r"€\s?(\d[\d,]*(?:\.\d+)?)", r"\1 euros", t)

    # Drop emoji and other pictographs, and leftover markdown characters.
    t = "".join(ch for ch in t if unicodedata.category(ch) != "So")
    t = re.sub(r"[*#`|<>]", " ", t)
    t = re.sub(r"[ \t]+([.,;:!?…])", r"\1", t)

    # Paragraphs -> sentences.
    paragraphs = []
    for block in re.split(r"\n\s*\n", t):
        parts = []
        for line in block.split("\n"):
            line = line.strip()
            if not line:
                continue
            if line.startswith("\x00"):
                if parts:
                    parts[-1] = _ensure_stop(parts[-1])
                line = line[1:]
            parts.append(line)
        para = re.sub(r"\s+", " ", " ".join(parts)).strip()
        if not para:
            continue
        sentences = re.split(r"(?:(?<=[.!?…])|(?<=[.!?…][\"'”’)]))\s+(?=[\"'“‘(\[]?[A-Z0-9])", para)
        sentences = [s.strip() for s in sentences if re.search(r"\w", s)]
        if sentences:
            paragraphs.append(sentences)
    return paragraphs


# --------------------------------------------------------------------------- engine

def _cache_has(names: list[str]) -> bool:
    hub = os.environ.get("HF_HUB_CACHE") or os.path.join(
        os.environ.get("HF_HOME", os.path.expanduser("~/.cache/huggingface")), "hub")
    snap = Path(hub) / f"models--{REPO.replace('/', '--')}" / "snapshots"
    if not snap.is_dir():
        return False
    files = ["config.json", "kokoro-v1_0.pth"] + [f"voices/{n}.pt" for n in names]
    return any(all((d / f).exists() for f in files) for d in snap.iterdir())


class Voice:
    def __init__(self, card: dict):
        vc = card["voice"]
        self.card = card
        self.speed = float(vc.get("speed", 1.0))
        blend = vc["blend"]
        # Stay fully offline when everything is already downloaded.
        if _cache_has(list(blend)):
            os.environ["HF_HUB_OFFLINE"] = "1"
        else:
            print("First run for this blend: downloading model/voices once…", file=sys.stderr)

        import torch
        from loguru import logger
        logger.remove()
        from kokoro import KPipeline

        self.pipe = KPipeline(lang_code=vc.get("accent", "a"), repo_id=REPO,
                              device=vc.get("device", "cpu") or None)
        total = sum(blend.values())
        mixed = None
        for name, w in blend.items():
            part = self.pipe.load_single_voice(name) * (w / total)
            mixed = part if mixed is None else mixed + part
        self.tensor = mixed

        path = card["_dir"] / vc.get("tensor_file", "claude_voice.pt")
        try:
            same = path.exists() and torch.equal(torch.load(path, weights_only=True), mixed)
        except Exception:
            same = False
        if not same:
            torch.save(mixed, path)

    # -- pauses ----------------------------------------------------------------
    def _pause_for(self, tok: str) -> float:
        p = self.card.get("pauses", {})
        tok = tok.strip()
        if tok in {",", "(", ")"}:
            return p.get("comma", 0.1)
        if tok in {";", ":"}:
            return p.get("semicolon", 0.18)
        if tok in {"—", "–"}:
            return p.get("dash", 0.22)
        if tok == "…":
            return p.get("ellipsis", 0.32)
        return 0.0

    @staticmethod
    def _splice(audio: np.ndarray, inserts: list[tuple[float, float]]) -> np.ndarray:
        """Insert silence at the given times, snapped to the quietest nearby point."""
        if not inserts:
            return audio
        env = np.convolve(np.abs(audio), np.ones(120) / 120, mode="same")  # 5 ms smoothing
        win = int(0.04 * SR)
        fade = int(0.003 * SR)
        out, last = [], 0
        for ts, dur in sorted(inserts):
            c = int(ts * SR)
            lo, hi = max(last, c - win), min(len(audio), c + win)
            if hi <= lo:
                continue
            cut = lo + int(np.argmin(env[lo:hi]))
            seg = audio[last:cut].copy()
            if len(seg) > fade:
                seg[-fade:] *= np.linspace(1, 0, fade)
            out += [seg, np.zeros(int(dur * SR), np.float32)]
            last = cut
            nxt = audio[last:last + fade]
            if len(nxt) == fade:
                audio = audio.copy()
                audio[last:last + fade] *= np.linspace(0, 1, fade)
        out.append(audio[last:])
        return np.concatenate(out)

    def synth(self, sentence: str) -> np.ndarray:
        pieces = []
        for r in self.pipe(sentence, voice=self.tensor, speed=self.speed, split_pattern=None):
            if r.audio is None:
                continue
            audio = r.audio.detach().cpu().numpy().astype(np.float32)
            toks = [t for t in (r.tokens or []) if t.text.strip()]
            inserts = []
            for i, t in enumerate(toks):
                if i == len(toks) - 1:      # sentence-final punctuation: handled by sentence pause
                    break
                d = self._pause_for(t.text)
                if d > 0 and t.start_ts is not None and t.end_ts is not None:
                    inserts.append(((t.start_ts + t.end_ts) / 2, d))
            pieces.append(self._splice(audio, inserts))
        return np.concatenate(pieces) if pieces else np.zeros(0, np.float32)


# --------------------------------------------------------------------------- post-processing

class Post:
    """Stateful effects chain so streamed chunks join seamlessly (reverb tails carry over)."""

    def __init__(self, card: dict):
        from pedalboard import HighShelfFilter, PeakFilter, Pedalboard, Reverb
        pc = card.get("post", {})
        fx = []
        hs = pc.get("high_shelf", {})
        if hs.get("enabled", True):
            fx.append(HighShelfFilter(cutoff_frequency_hz=hs.get("cutoff_hz", 7500),
                                      gain_db=hs.get("gain_db", -3.0), q=hs.get("q", 0.7)))
        wm = pc.get("warmth", {})
        if wm.get("enabled", True):
            fx.append(PeakFilter(cutoff_frequency_hz=wm.get("centre_hz", 250),
                                 gain_db=wm.get("gain_db", 1.5), q=wm.get("q", 0.8)))
        rv = pc.get("reverb", {})
        if rv.get("enabled", True):
            fx.append(Reverb(room_size=rv.get("room_size", 0.12), damping=rv.get("damping", 0.6),
                             wet_level=rv.get("wet", 0.07), dry_level=rv.get("dry", 0.93),
                             width=rv.get("width", 0.0)))
        self.fx = Pedalboard(fx)
        ld = pc.get("loudness", {})
        self.loud_on = ld.get("enabled", True)
        self.target = ld.get("target_lufs", -18.0)
        self.ceiling = 10 ** (ld.get("peak_ceiling_db", -1.0) / 20)
        self.gain = None

    def _limit(self, x: np.ndarray) -> np.ndarray:
        """Transparent peak limiter: only acts on samples above the ceiling (no make-up gain)."""
        if np.abs(x).max() <= self.ceiling:
            return x
        from scipy.ndimage import maximum_filter1d, uniform_filter1d
        env = maximum_filter1d(np.abs(x), size=int(0.004 * SR))          # ~2 ms look-ahead/behind
        g = np.minimum(1.0, self.ceiling / np.maximum(env, 1e-9))
        g = np.minimum(g, uniform_filter1d(g, size=int(0.003 * SR)))      # smooth without overshoot
        return np.clip(x * g, -self.ceiling, self.ceiling)

    def effects(self, audio: np.ndarray) -> np.ndarray:
        if len(audio) == 0:
            return audio
        return self.fx(audio[np.newaxis, :].astype(np.float32), SR, reset=False)[0]

    def set_gain_from(self, audio: np.ndarray) -> None:
        if not self.loud_on:
            self.gain = 1.0
            return
        import pyloudnorm as pyln
        try:
            lufs = pyln.Meter(SR).integrated_loudness(audio.astype(np.float64))
            if not np.isfinite(lufs):
                raise ValueError
        except Exception:  # too short to measure: fall back to RMS of voiced samples
            voiced = audio[np.abs(audio) > 0.01]
            lufs = 20 * np.log10(np.sqrt(np.mean(voiced ** 2)) + 1e-9) if len(voiced) else self.target
        gain_db = float(np.clip(self.target - lufs, -20, 20))
        self.gain = 10 ** (gain_db / 20)

    def finish(self, audio: np.ndarray) -> np.ndarray:
        if self.gain is None:
            self.set_gain_from(audio)
        if len(audio) == 0:
            return audio
        out = audio * self.gain if self.loud_on else audio
        return self._limit(out).astype(np.float32)


# --------------------------------------------------------------------------- orchestration

def plan(paragraphs: list[list[str]], card: dict) -> list[tuple[str, float]]:
    """(sentence, silence after it) for every sentence."""
    p = card.get("pauses", {})
    items = []
    for pi, para in enumerate(paragraphs):
        for si, s in enumerate(para):
            last_in_para = si == len(para) - 1
            last = last_in_para and pi == len(paragraphs) - 1
            gap = 0.25 if last else p.get("paragraph", 0.7) if last_in_para else p.get("sentence", 0.3)
            items.append((s, gap))
    return items


def render_chunks(voice: Voice, post: Post, items, lead_in: float):
    """Yield effected (pre-loudness) chunks, one per sentence."""
    for i, (sentence, gap) in enumerate(items):
        audio = voice.synth(sentence)
        parts = [np.zeros(int(lead_in * SR), np.float32)] if i == 0 else []
        parts += [audio, np.zeros(int(gap * SR), np.float32)]
        yield post.effects(np.concatenate(parts))


def save(voice: Voice, post: Post, items, lead_in: float, out: Path) -> None:
    import soundfile as sf
    audio = np.concatenate(list(render_chunks(voice, post, items, lead_in)))
    post.set_gain_from(audio)
    audio = post.finish(audio)
    sf.write(out, audio, SR, subtype="PCM_16")
    print(f"Saved {out} ({len(audio) / SR:.1f}s)", file=sys.stderr)


def play(voice: Voice, post: Post, items, lead_in: float, device) -> None:
    import sounddevice as sd
    q: queue.Queue = queue.Queue(maxsize=16)
    stop = threading.Event()

    def producer():
        try:
            for chunk in render_chunks(voice, post, items, lead_in):
                if stop.is_set():
                    return
                q.put(post.finish(chunk))
        except Exception as e:  # surface errors in the main thread
            q.put(e)
        finally:
            q.put(None)

    threading.Thread(target=producer, daemon=True).start()
    stream = sd.OutputStream(samplerate=SR, channels=1, dtype="float32", device=device)
    try:
        with stream:
            while True:
                chunk = q.get()
                if chunk is None:
                    break
                if isinstance(chunk, Exception):
                    raise chunk
                stream.write(chunk.reshape(-1, 1))
    except KeyboardInterrupt:
        stop.set()
        stream.abort()
        raise


def main() -> int:
    ap = argparse.ArgumentParser(description="Speak text in the Claude voice (offline).")
    ap.add_argument("text", nargs="*", help="text to speak (omit to read stdin)")
    ap.add_argument("--out", type=Path, help="save to this .wav instead of playing")
    ap.add_argument("--card", type=Path, default=DEFAULT_CARD, help="voice card .toml")
    ap.add_argument("--text-only", action="store_true", help="print the shaped text and exit")
    args = ap.parse_args()

    if args.text:
        raw = " ".join(args.text)
    elif not sys.stdin.isatty():
        raw = sys.stdin.read()
    else:
        ap.error("give some text, or pipe it in on stdin")

    card = load_card(args.card)
    paragraphs = shape_text(raw, card)
    if args.text_only:
        for para in paragraphs:
            for s in para:
                print(s)
            print()
        return 0
    if not paragraphs:
        print("Nothing to say.", file=sys.stderr)
        return 0

    items = plan(paragraphs, card)
    lead_in = card.get("pauses", {}).get("lead_in", 0.08)
    voice = Voice(card)
    post = Post(card)
    if args.out:
        save(voice, post, items, lead_in, args.out)
    else:
        dev = card.get("playback", {}).get("device", "") or None
        if isinstance(dev, str) and dev.isdigit():
            dev = int(dev)
        play(voice, post, items, lead_in, dev)
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
