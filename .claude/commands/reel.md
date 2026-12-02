---
description: Make a complete Synestharium reel from a topic (script, narration, visual, edit, captions) and its post caption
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
(Made entries are often cleaned out of the vault, so also run `reel.py status` and look
for a reel with that title marked `made`.)

If nothing matches, treat the argument as a new free topic.

Run every command from the synestharium folder (the one containing `assets/` and `reels/`).
There are three checkpoints where you stop and wait for Ben: after the script, after the
low-res visual preview (only when you build the visual yourself), and after the full preview
(which also approves the post caption). Everything else runs without asking.

**Resuming.** If the argument is an existing reel (`/reel continue 18`, or a topic that
`reel.py status` shows half-made), don't start a new folder: run
`python3 reels/prod-pipeline/reel.py status reels/<N>`. It reports the stage the reel has
reached from its files, the next step, and anything out of date. Carry on from there.

**When a script stops.** `assemble.py` refuses to use inputs that are out of date (a script
changed after narration, captions older than the narration, a code-built `visual.mp4`
rendered for an older narration). Do what the message says. Use `--force` only when Ben
says the mismatch is intended.

## 1. New reel folder

```
python3 reels/prod-pipeline/reel.py init "<entry title, or the free topic>"
```

It prints the new folder, `reels/<N>`. Use that path below. Pass the entry's title exactly
as its heading has it (without the number): `reel.py made` uses it to find the entry later.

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

Philosophy: quality comes from iterating in small steps, not from planning everything
up front. Reel 21's kaleidoscope visual is the standard Ben approved: match or beat it.
It lives in `reels/prod-pipeline/reference/reel21/` (see `reference/README.md`); numbered
reel folders are deleted after a week, so never rely on one.

**Work in small steps, never the whole visual in one go.** Each step should be one short
read, one file edit or one render. Don't plan the full brief or the full sim in your head
before writing anything: write a little, save it, then carry on from what's on disk.

**The renderer is shared; you only write `sim.py`.** Don't copy a `render.py` into the
reel. `reels/prod-pipeline/render_visual.py` draws any reel's `visual/sim.py`:

```
python3 reels/prod-pipeline/render_visual.py reels/<N> --contact [--times 0,4.5,9]   # contact sheet
python3 reels/prod-pipeline/render_visual.py reels/<N> --stills 18,30 [--full-res]   # stills
python3 reels/prod-pipeline/render_visual.py reels/<N> --preview                     # 540x960@30 + contact sheet
python3 reels/prod-pipeline/render_visual.py reels/<N>                               # full: reels/<N>/visual.mp4
```

Its docstring lists what `sim.py` must define (`W`, `H`, `DUR`, `TIMING`, `REEL`,
`dots(t)`) and the optional `CONTACT_T`, `GLOW`, `PAD` and `GAIN`. If the renderer itself
needs a change, make it in `render_visual.py` for every reel (keep the defaults
unchanged unless Ben agrees), never in a per-reel copy.

**Read only what you need from the reel 21 reference:**
- In `reels/prod-pipeline/reference/reel21/visual/sim.py`, read only the module docstring
  and the `dots(t)` interface (roughly the first 60 lines). Don't read the rest.
- Don't read its `visual/brief.md` in full: skim its scene table at most.
- To see the result, Read `reference/reel21/out/reel21_contact_sheet.png`.

**Keep the scope small:** 3 to 4 visual elements, 3 to 5 scenes, and about 12 beats in
the beat sheet. Fewer, clearer ideas beat many.

Do it in three stages: brief, build, low-res preview for Ben. Don't write render code
before the brief exists.

**A. Visual brief.** Copy `reels/prod-pipeline/visual-brief.md` to
`reels/<N>/visual/brief.md`, then fill it in **one section per edit**, saving after each.
For the beat sheet, pull times from `words.json` with a short Python one-liner rather
than working them out in your head. Aim for conceptual depth: a viewer
watching with the sound off should understand the process the reel is about, intuitively.
Plan it as several scenes, each showing one step or turn of the idea, with a small visual
vocabulary that keeps the same look throughout, and visible cause and effect, not a single
motif that moves for a minute. Make it as satisfying to watch and as high quality as
possible, with engagement in mind: a hook on frame one, satisfying moments, rhythm, a
payoff, and a clean, smooth render. The topic entry's **Visual direction** gives the concept;
the brief turns it into the process, the vocabulary, the scenes and a beat sheet tied to
`words.json` times. If a section can't be answered, the idea isn't ready yet: rethink it
rather than skipping the section.

**B. Build.** Write `sim.py` **one scene at a time**: write scene 1, render a short
low-res clip or contact sheet of it, check it, then add scene 2, and so on. Then check
the whole thing against the brief:

- Render a contact sheet with at least two frames per scene and Read it. Compare it to the
  brief, scene by scene: does each scene show its step clearly, does each element look the
  same wherever it appears, can you see the cause and effect, are the scenes clearly
  different from each other, and would the sound-off test pass? Is the first frame already
  alive, do the satisfying moments land, is any stretch static for more than about 3 s?
  Fix what fails and render
  the sheet again. Note what you changed in the brief's **Review log**.
- Look at one or two full-res stills too: line weight, grain and glow only show there.

**C. Low-res preview (checkpoint 2).** Render the visual at 540x960, 30 fps
(`render_visual.py reels/<N> --preview`), and mux the dry narration over it so Ben can
judge it against the voice:

```
ffmpeg -y -i reels/<N>/visual/out/preview_540x960.mp4 -i reels/<N>/narration.wav -c:v copy -c:a aac reels/<N>/visual/out/preview_voice.mp4
```

Show Ben the brief's one-line concept, the layers and the beat sheet in a few lines,
the contact sheet path and the preview path. **Stop and wait.** Revise the brief and the
code until Ben approves, then do the full render.

Avoid what reel 21's earlier versions did (no need to open them): one motif evolving
for a minute, with no scenes, and the process behind the idea not legible without the voice.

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
  `sim.py` is Python with NumPy; the shared renderer does the GLSL and the ffmpeg pipe.
  Run any helper scripts of your own from the synestharium folder as
  `python3 reels/<N>/visual/<script>.py` so they run without a permission prompt each time.
- Full render only after Ben approves the low-res preview.

## 6. Preview (checkpoint 3)

```
python3 reels/prod-pipeline/assemble.py reels/<N> --preview
```

Extract 4 to 6 stills from `reels/<N>/out/*_preview.mp4` across the reel (include one
during the captions and one on the logo) and look at them. Check that the captions are
readable over the visual. If they aren't, set `[captions] size`, `centre_y` or `shadow` in
`reels/<N>/edit.toml` and render the preview again.

Draft the post caption now (see **Post caption** below), save it to `reels/<N>/post.txt`,
and show it with the preview, so one approval covers the final render and the caption.

Then give Ben the preview's path and its length. **Stop and wait** for approval or changes.
Caption changes go in `post.txt`.
Common changes and where they go:

| Change | Where |
|---|---|
| Caption text, line break or timing | edit `captions.srt` |
| Caption size or position | `[captions]` in `edit.toml` |
| Different music bed | `[music] file` in `edit.toml` |
| Trim in-point of a TD render | `[timing] visual_in_s` in `edit.toml` |
| A script change | edit `script.txt`, then redo steps 3 and 4 (with `--recaption`) |
| Visual changes | update `visual/brief.md`, edit the code in `visual/`, re-render `visual.mp4` |

## 7. Final

```
python3 reels/prod-pipeline/assemble.py reels/<N>
python3 reels/prod-pipeline/reel.py check reels/<N>
```

`check` verifies the final's size, fps, pixel format, length, audio and loudness, that it
was rendered from the current captions, narration, visual and settings, and that
`post.txt` has the right shape (title of 100 characters or fewer, 5 lowercase hashtags, no
markdown or emoji). Fix every FAIL and render again. Mention any WARN to Ben.

Then mark it made:

```
python3 reels/prod-pipeline/reel.py made reels/<N>
```

This writes `reels/<N>/made.txt` and, if the reel came from a topic entry, adds
`- **Made:** reel <N>, <date>` at the end of that entry in the vault. If it says no entry
matched but the reel did come from one, run it again with `--entry <number>`.

Reply with the final file's path and length, then the full `post.txt` caption in a plain
fenced code block so Ben can copy it. Ben uploads the reel himself (Instagram, YouTube
Shorts, TikTok): end with a one-line reminder to turn on the AI-generated label on each
platform, and that the title line doubles as the YouTube title.

### Post caption

Plain text, no markdown, in this shape:

```
<Title>

<Background: 2 to 4 short sentences, about 40 to 80 words. The real story or finding
behind the reel, with the names and dates the script uses, in the brief's tone. Add the
one thing the reel had no room for if there is one, and keep evidence and interpretation
apart, as the brief says. No calls to action, no emoji.>

#tag1 #tag2 #tag3 #tag4 #tag5
```

- The title is the on-screen title from checkpoint 1 (as Ben approved it), at most 100
  characters, because it is also the YouTube title.
- Exactly 5 hashtags: specific to the topic first, then one or two broad ones that fit
  the project (for example #consciousness, #philosophy, #neuroscience). Lowercase, no
  spaces, nothing misleading.
- Quotes only if short and attributed. Never invent a source.
