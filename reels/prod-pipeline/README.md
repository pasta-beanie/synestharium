# Synestharium production pipeline

## The one command

In Claude Code, from the `synestharium` folder:

```
/reel 4                     # topic 4 in the Obsidian vault
/reel Emergence Already Lost Once
/reel <any new topic>
```

Topic ideas live in the Obsidian vault (`obsidian/`), as `## <number>. <Title>` entries
in `topics.md` (or any other note), in the format shown at the top of that file. A finished reel gets a **Made:**
line added under its entry.

1. Makes the next numbered folder in `reels/`.
2. Writes the script from the topic entry and `brief.md`. **Stops for your approval.**
3. Narrates it with your local voice (dry).
4. Writes phrase-by-phrase captions and works out the timing.
5. Visual: if there's a TouchDesigner render in `assets/td-inbox/`, it takes the oldest one
   and moves it into the reel folder. If the inbox is empty, Claude Code builds the visual
   in code (like reels 15 and 16).
6. Renders a preview with Ethereal voice (no music unless set in `edit.toml`), captions and logo. **Stops for your approval.**
7. Renders the final to `reels/<N>/out/`.

The command itself lives in `.claude/commands/reel.md`. The fixed steps are in `reel.py`
and `assemble.py`, and you can run them by hand too (see below).

### Files in a reel folder

| file | what |
|---|---|
| `script.txt` | the approved script |
| `narration.wav` | dry narration |
| `captions.srt` | captions: edit freely, your edits are kept |
| `visual_td.mov` or `visual.mp4` | TouchDesigner render, or Claude's render (code in `visual/`) |
| `edit.toml` | this reel's overrides (caption size, music, ...) |
| `out/` | preview and final |
| `_build/` | working files, safe to delete |

---

# The assembler

The CapCut edit for TouchDesigner reels, as one command.

## What it does

| CapCut step | Here |
|---|---|
| Trim the visual | Narration length + 2 s, then the logo |
| Ethereal voice filter, dialled back | A bright, airy stereo reverb (wet 0.22, 2.0 s tail) blended with the dry voice (approximation, tunable in `[ethereal]`) |
| Music | None by default; when `[music] file` is set: constant 0 dB (files in assets are pre-levelled), 2 s fade in and out across the whole reel |
| Logo | `seed-of-life.mp4` at 57% scale, Position Y 268, after a blink transition |
| Captions | Public Sans Italic, 44 px, phrase by phrase, mid-bottom, no animation |

## One-time setup (Mac)

```bash
brew install ffmpeg
python3 -m pip install numpy pillow faster-whisper
```

Python 3.11 or newer. The first caption run downloads the Whisper model once.

## Each reel

1. Make a folder, for example `synestharium/episodes/as_within/`, and put in it:
   - the TouchDesigner render (`.mov` or `.mp4`)
   - the narration `.wav`
   - the script `.txt` (optional, but it makes caption spelling exact)
2. Write the captions and check them:
   ```bash
   python3 reels/prod-pipeline/assemble.py episodes/as_within --captions
   ```
   This writes `captions.srt` in the episode folder. Open it and fix any word, line break
   or timing by hand. Your edits are kept on every later run.
3. Quick preview (540×960, about 30 s to render):
   ```bash
   python3 reels/prod-pipeline/assemble.py episodes/as_within --preview
   ```
4. Final (1080×1920, 60 fps):
   ```bash
   python3 reels/prod-pipeline/assemble.py episodes/as_within
   ```

Output goes to `out/` in the episode folder. Working files go to `_build/`.

## Per-episode changes

Copy `edit.example.toml` into the episode folder as `edit.toml` and keep only the lines you
want to change, such as caption size, a different music bed, or the trim in-point.
Everything else comes from `defaults.toml`.

## Notes

- If the render is shorter than it needs to be, it loops, and the script tells you.
- `--recaption` regenerates `captions.srt` from scratch (your edits are overwritten).
- The logo's Y follows CapCut's convention: pixels up from the centre of the frame.
- The Ethereal filter is a recreation, since CapCut's filter isn't available outside
  CapCut. If it doesn't sound right, export a short line from CapCut with the filter on
  and compare: `wet`, `decay_s` and `wet_lowpass_hz` make the biggest difference.
- Public Sans is included in `fonts/` (SIL Open Font License, see `fonts/OFL.txt`).
