---
description: Make a complete Synestharium reel from a topic (script, narration, visual, edit, captions)
argument-hint: <topic number or title from the Obsidian vault, or a new topic>
allowed-tools: Bash(python3 reels/:*), Bash(ffmpeg:*), Bash(ffprobe:*), Bash(ls:*), Bash(mkdir:*), Read, Write, Edit, Glob, Grep, WebSearch, WebFetch
---

Make a new Synestharium reel about: **$ARGUMENTS**

If no topic was given, ask for one and stop.

## 0. Find the topic

Topics live in the Obsidian vault at `obsidian/` (in the synestharium folder). Search
every `.md` note in it (skip `.obsidian/`) for an entry matching the argument:

- a number matches a heading `## <number>. <Title>` in any note (usually `topics.md`)
- text matches such a heading's title, or a note's file name, case-insensitive, close
  enough is fine

An entry is everything under its heading up to the next `## ` heading, or the whole note
if it matched by file name. If one matches, read the whole entry. It's the creative brief for this
reel: use its hook, core idea, anchors, twist, evidence status and closing question for
the script, and its visual direction for the visual. If the entry already has a **Made:**
line, tell Ben which reel it was and ask whether to make another one before going on.

If nothing matches, treat the argument as a new free topic.

Run every command from the synestharium folder (the one containing `assets/` and `reels/`).
There are two checkpoints where you stop and wait for Ben: after the script, and after the
preview. Everything else runs without asking.

## 1. New reel folder

```
python3 reels/prod-pipeline/reel.py init "<entry title, or the free topic>"
```

It prints the new folder, `reels/<N>`. Use that path below.

## 2. Script (checkpoint 1)

1. Read `reels/prod-pipeline/brief.md`. Follow it exactly. With a topic entry, build
   the script from the entry: its opening hook and closing question are starting points
   to tighten for speech, not lines to copy word for word. Quotes from sources may be used
   if they're short and attributed out loud. Never read out links or citations.
2. Check any fact, name, date or study you plan to use with a web search unless you're
   certain of it.
3. Write `reels/<N>/script.txt` in the format the brief describes.
4. Show Ben the script in full, with its word count, an estimated length (about 2.3 words
   per second), a suggested on-screen title, and one line on which pillar it belongs to.
5. **Stop and wait.** Revise until Ben approves. Save each revision to `script.txt`.

## 3. Narration

```
python3 reels/prod-pipeline/reel.py narrate reels/<N>
```

This writes `reels/<N>/narration.wav` with the dry voice. The Ethereal filter is added in
step 6, so don't add reverb here.

## 4. Captions and timing

```
python3 reels/prod-pipeline/assemble.py reels/<N> --captions
```

This writes `reels/<N>/captions.srt`, plus `_build/words.json` (Whisper word times) and
`_build/timing.json` (exact visual length, frame size, fps and the caption band). Read
`captions.srt` and fix any caption that's obviously wrong (a misheard word that slipped
through, a phrase split in an awkward place). Keep the timings unless one is clearly off.

## 5. Visual

```
python3 reels/prod-pipeline/reel.py visual reels/<N>
```

- **`TD ...`**: a TouchDesigner render was taken from `assets/td-inbox/` and moved into the
  reel folder. Use it. If it's shorter than `visual_s` in `timing.json`, tell Ben that it
  will loop.
- **`HAVE ...`**: the reel already has a visual. Use it.
- **`NONE`**: build the visual yourself, as below.

### Building a visual

Reel 21 is the reference for approach, quality and file layout. Read only what you need:

- Reuse `reels/21/visual/render.py` as is (copy it into `reels/<N>/visual/`).
- In `reels/21/visual/sim.py`, read only the module docstring and the `dots(t)`
  interface. Don't read the rest of it, and don't open `sim_mandala.py` or
  `sim_particles.py`: they're old versions.

Work in small steps, never the whole visual in one go:

1. Copy `reels/prod-pipeline/visual-brief.md` to `reels/<N>/visual/brief.md`, then fill
   in one section per edit.
2. Keep the scope small: 3 to 4 visual elements and about 12 beats in the beat sheet.
3. Build `sim.py` one scene at a time. Render a low-res preview of each scene and check
   it before starting the next.

- Put all code in `reels/<N>/visual/`. The only file you write at the top level of the reel
  folder is the finished `reels/<N>/visual.mp4`. Previews, stills and contact sheets stay
  inside `visual/`, because the assembler treats any video at the top level as the visual.
- Silent, H.264, yuv420p, CRF 16 or lower, at the `width`, `height` and `fps` in
  `timing.json`, and exactly `visual_s` seconds long.
- If the topic entry has a **Visual direction**, that is the brief for the visual.
  Follow its concept. Everything below still applies.
- Look: deep black background, strictly monochrome (no colour at all), slow, hypnotic,
  fluid, organic movement, minimal clutter. The visual should embody the idea of the script,
  not illustrate it literally. Original generative work: fields, flows, particles,
  attractors, fractals, feedback, geometry.
- Layout: keep the focal point clear of the caption band (`caption_band_px` in
  `timing.json`) and of the platform UI (top 250 px, bottom 400 px). Captions sit
  mid-bottom, so the visual's centre of interest belongs above them.
- Timing: use `words.json` to land key visual moments on key words of the script. The last
  2 seconds after the narration should settle rather than build: the assembler blinks into
  the logo there.
- Rendering is offline and deterministic: frame by frame, fixed seeds, no wall-clock time.
  Python with NumPy, and moderngl for GLSL if needed, piped to ffmpeg. Run your scripts
  from the synestharium folder as `python3 reels/<N>/visual/<script>.py` so they run
  without a permission prompt each time.
- Render a low-res preview and a contact sheet first. Look at the contact sheet yourself
  (Read the PNG) and fix anything that's off before the full render.

## 6. Preview (checkpoint 2)

```
python3 reels/prod-pipeline/assemble.py reels/<N> --preview
```

Extract 4 to 6 stills from `reels/<N>/out/*_preview.mp4` across the reel (include one
during the captions and one on the logo) and look at them. Check that the captions are
readable over the visual. If they aren't, set `[captions] size`, `centre_y` or `shadow` in
`reels/<N>/edit.toml` and render the preview again.

Then give Ben the preview's path and its length. **Stop and wait** for approval or changes.
Common changes and where they go:

| Change | Where |
|---|---|
| Caption text, line break or timing | edit `captions.srt` |
| Caption size or position | `[captions]` in `edit.toml` |
| Change the music bed (default waves.mp3 at -12.5 dB) | `[music] file` in `edit.toml` |
| Trim in-point of a TD render | `[timing] visual_in_s` in `edit.toml` |
| A script change | edit `script.txt`, then redo steps 3 and 4 (with `--recaption`) |
| Visual changes | edit the code in `visual/` and re-render `visual.mp4` |

## 7. Final

```
python3 reels/prod-pipeline/assemble.py reels/<N>
```

If the reel came from a topic entry, add a line at the end of that entry in the vault note:
`- **Made:** reel <N>, <YYYY-MM-DD>`

Reply with the final file's path and length in one or two lines.
