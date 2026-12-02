# Synestharium production pipeline

## The one command

In Claude Code, from the `synestharium` folder:

```
/reel 4                     # topic 4 in the Obsidian vault
/reel Emergence Already Lost Once
/reel <any new topic>
/reel continue 18           # pick up a half-made reel
```

Topic ideas live in the Obsidian vault (`obsidian/`), as `## <number>. <Title>` entries
in `topics.md` (or any other note), in the format shown at the top of that file. A finished
reel gets a **Made:** line under its entry, and a `made.txt` in its own folder (the folder
copy is the lasting record, so made entries can be cleaned out of the vault).

1. Makes the next numbered folder in `reels/`.
2. Writes the script from the topic entry and `brief.md`. **Stops for your approval.**
3. Narrates it with your local voice (dry).
4. Writes phrase-by-phrase captions and works out the timing.
5. Visual: if there's a TouchDesigner render in `assets/td-inbox/`, it takes the oldest one
   and moves it into the reel folder. If the inbox is empty, Claude Code builds the visual
   in code (reel 21 is the reference, kept in `reference/reel21/`), and **stops for your approval** of a low-res preview.
6. Renders a preview with the Ethereal voice, music, captions and logo, and drafts the post
   caption (`post.txt`). **Stops for your approval.**
7. Renders the final to `reels/<N>/out/`, checks it (`reel.py check`), and marks it made.

The command itself is `.claude/commands/reel.md` (the only copy). The fixed steps are in
`reel.py`, `assemble.py` and `render_visual.py`, and you can run them by hand too.

## The scripts

Run from the `synestharium` folder. A reel can be given as `reels/17` or just `17`.

| command | what |
|---|---|
| `reel.py init "<title>"` | new numbered reel folder |
| `reel.py narrate reels/17` | `script.txt` → `narration.wav` (dry voice) |
| `reel.py visual reels/17` | take the oldest TouchDesigner render from the inbox, if any |
| `reel.py status [reels/17]` | which stage each reel has reached, what's next, what's out of date |
| `reel.py check reels/17` | QA the final render, captions and `post.txt` (exit code 1 on a FAIL) |
| `reel.py made reels/17` | write `made.txt` and the vault's Made line |
| `assemble.py reels/17 --captions` | captions and `_build/timing.json` only |
| `assemble.py reels/17 --preview` | 540×960 preview |
| `assemble.py reels/17` | final, 1080×1920 at 60 fps |
| `render_visual.py reels/17 [--preview \| --contact \| --stills 12,30]` | render a code-built visual from `visual/sim.py` |
| `reel.py prune [--days 7] [--dry-run]` | **permanently** delete reel folders untouched for that long (runs daily) |

All of these are `python3 reels/prod-pipeline/<script> ...`.

### Files in a reel folder

| file | what |
|---|---|
| `script.txt` | the approved script |
| `narration.wav` | dry narration |
| `captions.srt` | captions: edit freely, your edits are kept |
| `visual_td.mov` or `visual.mp4` | TouchDesigner render, or Claude's render (its `sim.py` is in `visual/`) |
| `edit.toml` | this reel's overrides (caption size, music, ...) |
| `post.txt` | the post caption: title, background, 5 hashtags |
| `made.txt` | written by `reel.py made` when the reel is finished |
| `out/` | preview and final |
| `_build/` | working files: Whisper words, timing, and a record of what each render was made from |

## Safety nets

- **Reel folders are temporary.** A daily scheduled task (`prune-old-reels`) runs
  `reel.py prune`, which permanently deletes any numbered reel folder nobody has touched for
  7 days: finals included, so download or upload what you need within the week. Git history
  keeps each reel's script, captions, post text and visual code. `reels/last_reel.txt` keeps
  reel numbers counting up, deletions are logged in `reels/prune.log`, and everything the
  pipeline relies on lives in `prod-pipeline/` (see `reference/README.md`).

- **Git.** The `synestharium` folder is a git repository. Pipeline code, configs, briefs, reel scripts,
  captions and post text are tracked; media and build output aren't (see `.gitignore`;
  Dropbox still backs those up). Commit after changing the pipeline, so any change can be
  undone with `git diff` / `git checkout`.
- **Out-of-date inputs stop the assembler.** `assemble.py` stops if `script.txt` changed
  after the narration, if `captions.srt` is older than the narration, if captions run past
  the end of the narration, or if a code-built `visual.mp4` is shorter than the narration
  needs. `--force` carries on anyway.
- **Render records.** Each preview and final writes `_build/render_preview.json` or
  `render_final.json` (input fingerprints plus the full settings). `status` and `check` use
  them to tell when a render no longer matches its inputs.
- **`check`** catches a wrong size, fps or pixel format, a wrong length (override with
  `[check] length_s` in `edit.toml`, as reel 23 does), missing audio, loudness away from
  −15.5 LUFS (±1), a stale final, captions over 2 lines, and a malformed `post.txt`.

---

# The assembler

The CapCut edit for TouchDesigner reels, as one command.

## What it does

| CapCut step | Here |
|---|---|
| Trim the visual | Narration length + 2 s, then the logo |
| Ethereal voice filter, dialled back | A bright, airy stereo reverb (wet 0.22, 2.0 s tail) blended with the dry voice (approximation, tunable in `[ethereal]`) |
| Music | `waves.mp3` at −12.5 dB by default, constant level, 2 s fade in and out across the whole reel. Set `[music] file = ""` in `edit.toml` for none |
| Logo | `seed-of-life.mp4` at 57% scale, Position Y 268, after a blink transition |
| Captions | Public Sans Italic, 44 px, phrase by phrase, mid-bottom, no animation |

Full-range TouchDesigner renders (MJPEG `.mov`, `yuvj420p`) are converted to standard
limited-range `yuv420p`.

## One-time setup (Mac)

```bash
brew install ffmpeg
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3 -m venv ~/.venvs/synestharium-pipeline
~/.venvs/synestharium-pipeline/bin/python -m pip install -r reels/prod-pipeline/requirements.lock.txt
```

The scripts restart themselves inside `~/.venvs/synestharium-pipeline` when it exists
(see `_venv.py`), so you still run them as `python3 reels/prod-pipeline/...`. The venv lives
outside Dropbox on purpose. `requirements.txt` holds the pins that matter;
`requirements.lock.txt` is the exact set. To upgrade, change a pin, reinstall, re-assemble a
finished reel into a scratch folder and run `reel.py check` on it before making new reels.
`SYNESTHARIUM_NO_VENV=1` bypasses the venv. The narration voice has its own venv (see
`assets/voice/README.md`).

The first caption run downloads the Whisper model once.

## By hand, for any folder

1. Put in a folder: the visual (`.mov` or `.mp4`), the narration `.wav`, and the script
   `.txt` (optional, but it makes caption spelling exact).
2. Write the captions and check them:
   ```bash
   python3 reels/prod-pipeline/assemble.py path/to/folder --captions
   ```
   Open `captions.srt` and fix any word, line break or timing by hand. Your edits are kept
   on every later run.
3. Quick preview (540×960): `assemble.py path/to/folder --preview`
4. Final (1080×1920, 60 fps): `assemble.py path/to/folder`

Output goes to `out/` in the folder. Working files go to `_build/`.

## Per-reel changes

`edit.toml` in the reel folder holds only the lines you want to change, such as caption
size, a different music bed, or the trim in-point (see `edit.example.toml`). Everything else
comes from `defaults.toml`.

## Notes

- If a TouchDesigner render is shorter than it needs to be, it loops, and the script tells
  you. A code-built `visual.mp4` that's too short stops the assembler instead.
- `--recaption` regenerates `captions.srt` from scratch (your edits are overwritten).
- The logo's Y follows CapCut's convention: pixels up from the centre of the frame.
- The Ethereal filter is a recreation, since CapCut's filter isn't available outside
  CapCut. If it doesn't sound right, export a short line from CapCut with the filter on
  and compare: `wet`, `decay_s` and `wet_lowpass_hz` make the biggest difference.
- Public Sans is included in `fonts/` (SIL Open Font License, see `fonts/OFL.txt`).
