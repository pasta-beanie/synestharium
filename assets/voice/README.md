# Claude voice (offline TTS)

A new, original text-to-speech voice built on [Kokoro-82M](https://huggingface.co/hexgrad/Kokoro-82M).
It runs entirely on your machine once the model has downloaded (about 330 MB, one time).
The voice is a blend of stock Kokoro voice styles. It is not a clone of any real person
and does not imitate any official Claude voice.

Everything you might want to tweak lives in **`voice_card.toml`**.

## Setup

Needs **Python 3.10 to 3.12** (Kokoro doesn't support 3.13+ yet) and **espeak-ng**.

### macOS (Apple Silicon)
```bash
brew install espeak-ng python@3.12
cd /path/to/voice
/opt/homebrew/bin/python3.12 -m venv ~/.venvs/synestharium-voice
~/.venvs/synestharium-voice/bin/pip install -r requirements.txt
```

Keep the venv **outside Dropbox**: Dropbox makes its files online-only, and then every
import waits on a download (narration can stall for many minutes). `reel.py narrate` looks
for `$SYNESTHARIUM_VOICE_VENV`, then `~/.venvs/synestharium-voice`, then `./.venv`.
The same goes for Windows: create the venv somewhere like `%USERPROFILE%\.venvs\synestharium-voice`.

### Windows (RTX 4070)
1. Install Python 3.12 and the espeak-ng `.msi` from the espeak-ng GitHub releases page.
2. Then:
   ```powershell
   py -3.12 -m venv .venv
   .venv\Scripts\pip install torch --index-url https://download.pytorch.org/whl/cu124
   .venv\Scripts\pip install -r requirements.txt
   ```
3. In `voice_card.toml`, set `device = "cuda"`.

### First run
The first run downloads the model and voices from Hugging Face. After that, `speak.py`
switches itself to offline mode automatically whenever everything it needs is cached.

## Usage

(Use `.venv/bin/python` on macOS/Linux and `.venv\Scripts\python` on Windows.)

```bash
.venv/bin/python speak.py "Hello, I'm Claude."               # speak aloud
pbpaste | .venv/bin/python speak.py                           # read from stdin
.venv/bin/python speak.py "Hello" --out hello.wav             # save a file instead
.venv/bin/python speak.py "Hello" --card cards/other.toml     # use another voice card
.venv/bin/python speak.py --text-only < notes.md              # show what it *will* say
```

Playback streams sentence by sentence: the first sentence starts while the rest render.
Press Ctrl+C to stop.

## What happens to your text

1. **Text shaping.** Markdown is stripped: headers, bold and italics, and bullets.
   Links are read as their link text and bare URLs as "the link". Code blocks become
   "I've put the code on screen." Symbols and abbreviations (`%`, `&`, `e.g.`, `vs`, `~`,
   ranges like `3-5`) are expanded. Numbers are read naturally by Kokoro's G2P.
2. **Synthesis.** Each sentence is spoken whole, so its intonation stays natural.
3. **Pauses.** Extra silence is spliced in at commas, colons and semicolons, dashes and
   ellipses, using Kokoro's word timings, at the quietest nearby point so there are no
   clicks. More silence goes between sentences and paragraphs.
4. **Post-processing.** A high-shelf cut, low-mid warmth and a small dry room reverb,
   then loudness normalisation to the target LUFS with a peak ceiling.

## Tuning by ear

Edit `voice_card.toml`, save, re-run. Things worth trying:

| Want | Change |
|---|---|
| Different voice identity | `[voice] blend` weights, or swap voices (the list is on the Kokoro model page) |
| More British pronunciation | `accent = "b"` |
| Slower / faster | `speed` (0.90 to 0.96 is the calm zone) |
| More breathing room | raise values in `[pauses]` |
| Less sibilance | `high_shelf.gain_db` lower (e.g. -4.5) or `cutoff_hz` lower |
| Fuller / thinner | `warmth.gain_db` |
| Drier / roomier | `reverb.wet` (keep it under 0.12) |
| Louder / quieter | `loudness.target_lufs` |
| Change how something is read | add an entry to `[text.replacements]` |

The blended voice tensor is saved as `claude_voice.pt` and rebuilt automatically when you
change the blend.

## Files

- `speak.py`: the CLI
- `voice_card.toml`: every tunable parameter
- `claude_voice.pt`: the saved blended voice tensor
- `audition.py`: renders blend variants into `auditions/` for comparison
- `phase1_test.py`: a smoke test using a stock voice
