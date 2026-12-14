---
description: Make a complete Synestharium reel from a topics.md entry and Ben's script in it (title, narration, visual, edit, captions, short loop) and its post caption
argument-hint: <topic number or title in obsidian/topics.md> (the script is in its ### Narration section)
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
reel: its `### Narration` section is Ben's script (step 2), its **Visual direction** (and
its `### Code-based visual brief`, when there is one) is the concept for the visual, and its
anchors and evidence status inform the post caption. If the entry already has a **Made:**
line, tell Ben which reel it was and ask whether to make another one before going on.
(Made entries are often cleaned out of the vault, so also run `reel.py status` and look
for a reel with that title marked `made`.)

If nothing matches, treat the argument as a new free topic.

Run every command from the synestharium folder (the one containing `assets/` and `reels/`).
There are three checkpoints where you stop and wait for Ben: after his script and the title, after the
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
python3 reels/prod-pipeline/reel.py init "<entry title, or the free topic>" --entry <number>
```

It prints the new folder, `reels/<N>`. Use that path below. Pass the entry's title exactly
as its heading has it (without the number) and its number as `--entry` (leave `--entry`
out only for a free topic): `reel.py script` and `reel.py made` use them to find the entry.

## 2. Script and title (checkpoint 1)

**Claude writes the script** (Ben, 14 Dec 2026: "let Claude write the Synestharium scripts").
If the topic's entry in `obsidian/topics.md` already has a `### Narration` (or `### Script`)
section, use it as written. Otherwise write one the way `/reverse-reel` step 5 does (modelled
on Ben's own scripts, every claim sourced), add it to the entry under `### Narration`, and
show it in full at this checkpoint.

1. Copy it into the reel:

   ```
   python3 reels/prod-pipeline/reel.py script reels/<N>
   ```

   It finds the entry (by the number `init` recorded, else by title), copies the section
   verbatim into `script.txt` (markdown links keep their text, the URL is dropped; nothing
   else changes), and prints the word count and estimated length. If the entry has no
   script section yet, tell Ben it's missing from that entry and stop. If the reel came
   from a free topic with no entry, ask Ben which entry holds the script (`--entry <n>`).
2. Report, without editing anything: the word count, the estimated length, and one line on
   which pillar it fits. If a fact, name or date in it looks wrong, say so in one line with
   your source; changing it is Ben's call, in topics.md.
3. The on-screen title is the topic title Ben gave (the entry's heading, without the
   number), used verbatim. Never propose another. It's on screen from frame one for the
   first 3 seconds, before most people turn the sound on, and it's also the post and
   YouTube title. If it's over 100 characters, say so: YouTube will refuse it.
4. **Stop and wait** for Ben's go-ahead on the script. If he changes the
   script in topics.md, run `reel.py script reels/<N>` again (`reel.py status` warns when
   topics.md and `script.txt` differ).
5. Once approved, put the title in `reels/<N>/edit.toml`:
   ```
   [title]
   text = "<the approved title>"
   ```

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

**Keep the scope small:** 3 to 4 visual elements, one continuous shot or 3 to 5 scenes, and about 12 beats in
the beat sheet. Fewer, clearer ideas beat many.

Do it in three stages: brief, build, low-res preview for Ben. Don't write render code
before the brief exists.

**A. Visual brief.** Copy `reels/prod-pipeline/visual-brief.md` to
`reels/<N>/visual/brief.md`, then fill it in **one section per edit**, saving after each.
If the topic entry has a `### Code-based visual brief`, start from it: carry its decisions
into the matching sections rather than inventing new ones.
For the beat sheet, pull times from `words.json` with a short Python one-liner rather
than working them out in your head. Aim for conceptual depth: a viewer
watching with the sound off should understand the process the reel is about, intuitively.
Plan it as one continuous shot whose stages each show one step or turn of the idea, or as
3 to 5 scenes when one shot can't reach the next step. Never cut for variety. Use a small
visual vocabulary that keeps the same look throughout, and visible cause and effect, not a
motif that only drifts. Make it as satisfying to watch and as high quality as
possible, with engagement in mind: a hook on frame one, satisfying moments, rhythm, a
payoff, and a clean, smooth render. The topic entry's **Visual direction** gives the concept;
the brief turns it into the process, the vocabulary, the scenes and a beat sheet tied to
`words.json` times. If a section can't be answered, the idea isn't ready yet: rethink it
rather than skipping the section.

**B. Build.** Write `sim.py` **one scene (or stage) at a time**: write the first, render a
short low-res clip or contact sheet of it, check it, then add the next, and so on. Then check
the whole thing against the brief:

- Render a contact sheet with at least two frames per scene or stage and Read it. Compare
  it to the brief, stage by stage: does each one show its step clearly, does each element
  look the same wherever it appears, can you see the cause and effect, does each stage
  develop the one idea, and would the sound-off test pass (muted, can you see what changed
  before the narration tells you)? Is the first frame already alive and
  legible, do the satisfying moments land and get a beat to register, is any stretch
  outside those holds static for more than about 3 s?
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

Avoid what reel 21's earlier versions did (no need to open them): one motif drifting for
a minute with no visible steps, so the process wasn't legible without the voice.

- Put all code in `reels/<N>/visual/`. The only file you write at the top level of the reel
  folder is the finished `reels/<N>/visual.mp4`. Previews, stills and contact sheets stay
  inside `visual/`, because the assembler treats any video at the top level as the visual.
- Silent, H.264, yuv420p10le (the v3 look's 10-bit intermediate; yuv420p for v2), CRF 16 or lower, at the `width`, `height` and `fps` in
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
- Timing: use `words.json` to land key visual moments on key words of the script. The
  payoff lands and holds (about 1 s) before the last `loop_xfade_s` (in `timing.json`),
  when the assembler dissolves the end into frame one; nothing important happens inside
  the dissolve. Return to the opening composition only when returning is the idea (a
  cycle, a recurrence, a reset); the closer the end is to frame one, the cleaner the loop.
  Otherwise end on the payoff and set `[ending] mode = "logo"` in `edit.toml`.
- Opening: frame one is the hook. Something large, bright and already moving: at least
  ~3% of the frame lit, visible motion within the first half second. Never an empty or
  near-black frame. The title sits in `title_band_px` until `title_until_s`: the visual
  must stay fully clear of it there (Ben's default since reel 45). Nothing lit, glow
  included, from 30 px above the band to 45 px below it (the underline). Fit the opening
  between the title and the caption band (hold a lower or smaller framing until the title
  is gone, then ease into the main layout), and, when the reel loops, end on that same
  framing.
  `reel.py check` measures both and fails a visual that touches the title.
- Sound: list the visual's key moments in `sim.py` as `BEATS` (6 to 12 of them: a shape
  closing, a split, a snap into symmetry). Each becomes a soft tone in the mix, so sound
  lands with motion. Mark beats only where something visibly happens.
- Renderer: besides `dots(t)`, `sim.py` can return `lines(t)` (soft capsules: strokes,
  filaments, connections) instead of chains of dots. Bloom and motion blur are on by
  default; leave them on unless the brief needs a crisper look.
- Rendering is offline and deterministic: frame by frame, fixed seeds, no wall-clock time.
  `sim.py` is Python with NumPy; the shared renderer does the GLSL and the ffmpeg pipe.
  Run any helper scripts of your own from the synestharium folder as
  `python3 reels/<N>/visual/<script>.py` so they run without a permission prompt each time.
- Full render only after Ben approves the low-res preview.

## 6. Preview (checkpoint 3)

```
python3 reels/prod-pipeline/assemble.py reels/<N> --preview
```

Extract 4 to 6 stills from `reels/<N>/out/*_preview.mp4` across the reel (include frame
one with the title, one during the captions, and the last frame, which should match frame
one) and look at them. Check that the captions are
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
| On-screen title text or timing | `[title] text`, `hold_s` in `edit.toml` |
| Logo card ending instead of the loop | `[ending] mode = "logo"` in `edit.toml` |
| Tones louder, quieter or off | `[tones] gain_db` / `enabled` in `edit.toml`; beats in `sim.py` |
| Music dips more or less under the voice | `[music] duck_db` in `edit.toml` |
| Short loop from a different stretch | `[cutdown] start_s` in `edit.toml` |
| Trim in-point of a TD render | `[timing] visual_in_s` in `edit.toml` |
| A script change | edit `script.txt`, then redo steps 3 and 4 (with `--recaption`) |
| Visual changes | update `visual/brief.md`, edit the code in `visual/`, re-render `visual.mp4` |

## 7. Final

```
python3 reels/prod-pipeline/assemble.py reels/<N>
python3 reels/prod-pipeline/assemble.py reels/<N> --cutdown
python3 reels/prod-pipeline/reel.py check reels/<N>
```

`--cutdown` makes `out/<name>_loop.mp4`: a ~11 s seamless loop of the visual's busiest
stretch with the music and tones, no voice or captions. Ben posts it separately. (The
reason given at first, that visual-only loops reach 2 to 5 times more people, came from
@bnsh_av's posts, which `reel.py stats` used to mix in. On Synestharium's own Instagram,
8 visual-only posts had a median of ~610 views against ~520 for narrated ones: about the
same. Keep making it until Ben decides otherwise.) Set `[cutdown] start_s` in `edit.toml` to choose
the stretch yourself.

`check` verifies the final's size, fps, pixel format, length, audio and loudness, that it
was rendered from the current captions, narration, visual and settings, that the loop
seam is clean, how strong the opening is, the script length, the short loop and beats,
and that `post.txt` has the right shape (title of 100 characters or fewer, 5 lowercase
hashtags, no markdown or emoji). Fix every FAIL and render again. Mention any WARN to Ben.

Then mark it made:

```
python3 reels/prod-pipeline/reel.py made reels/<N>
```

This writes `reels/<N>/made.txt`, records the reel in `reels/catalog.json` (kept after the
folder is pruned, so `/reel-stats` can compare reels later) and, if the reel came from a
topic entry, adds
`- **Made:** reel <N>, <date>` at the end of that entry in the vault. If it says no entry
matched but the reel did come from one, run it again with `--entry <number>`.

**Suggest a posting slot.** TikTok and YouTube Shorts distribute far fewer posts that come
within a few hours of the channel's last one (Buffer data, December 2026: a TikTok post
8 h or more after the previous one had a median of ~220 views; under 4 h, ~18). Read
`[posting]` in `defaults.toml` (at most `max_per_day` narrated reels per channel per day,
`min_gap_h` apart). Call Buffer's `list_posts` with `status: ["scheduled", "sent"]` and
`dueAt` from 24 h ago to 3 days ahead, and name the earliest time that keeps the rule on
every Synestharium channel (TikTok and YouTube first; Instagram is less sensitive). If
other made reels are waiting, give each its own slot. Never create, schedule or edit a
post in Buffer.

Reply with the final file's path and length, the short loop's path, the suggested slot,
then the full `post.txt` caption in a plain fenced code block so Ben can copy it. Ben uploads the reel himself (Instagram, YouTube
Shorts, TikTok): end with a one-line reminder to turn on the AI-generated label on each
platform, and that the title line doubles as the YouTube title.

### Post caption

Plain text, no markdown, in this shape:

```
<Title>

<Opening: one short sentence to the viewer that states the reel's claim plainly
("You are not a passive witness to reality."). Not a date or a citation.>

<Background: 2 to 4 short sentences. The real story or finding behind the reel, with the
names and dates the script uses, in the brief's tone. Add the one thing the reel had no
room for if there is one, and keep evidence and interpretation apart, as the brief says.>

<Optional: one sentence on the visual as a generative piece, when it shows the process in
a way worth naming ("Every particle responds to its neighbours...").>

<Closing: one reflective question to the viewer about their own life, or a short line
that lands the idea. Not a call to action.>

#synestharium #tag2 #tag3 #tag4 #tag5
```

Why this shape (Buffer data, Synestharium Instagram, 17 November to 5 December 2026): the
hand-made posts talk to the viewer, end on a question and carry #synestharium. Among them,
posts with #synestharium got about 47 saves and shares per 1,000 reached against about 30
without, and posts closing on a question about 49 against 36. Pipeline captions opened
with "In <year>, <names>..." and never used the brand tag, and drew about half the saves
and shares. Fewer than 40 posts a group, and the visuals differ too: treat it as a
direction, not a law. `/reel-stats` will show whether it holds.

- The title is the topic title Ben gave, verbatim, at most 100 characters, because it is
  also the YouTube title.
- About 50 to 110 words between the title and the hashtags. No emoji, no em dashes, no
  "follow", "like" or "link in bio".
- Exactly 5 hashtags, lowercase, no spaces: #synestharium, then 2 or 3 specific to the
  topic, then one or two broad ones that fit (#consciousness, #philosophy, #neuroscience,
  #generativeart). Nothing misleading.
- Quotes only if short and attributed. Never invent a source.
