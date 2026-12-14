---
description: Make a complete long-form Synestharium YouTube video from its title in youtube-videos/topics.md (narration, chapter visuals, captions, chapter cards, mix, thumbnail, description)
argument-hint: <the video's title, as its '# ' heading in youtube-videos/topics.md>
allowed-tools: Bash(python3 reels/:*), Bash(ffmpeg:*), Bash(ffprobe:*), Bash(ls:*), Bash(mkdir:*), Read, Write, Edit, Glob, Grep, WebSearch, WebFetch
---

Make the Synestharium YouTube video titled: **$ARGUMENTS**

If no title was given, ask for one and stop.

Ben gives only the title. Everything else comes from his entry in `youtube-videos/topics.md`
and is yours to do. There is **one checkpoint**: the low-res preview with the chapter plan,
thumbnail and description (step 7). Everything before and after it runs without asking.

Run every command from the synestharium folder. All commands below are
`python3 reels/prod-pipeline/youtube.py ...` (written `youtube.py` here); its docstring is the
full reference, including what a chapter visual must define.

## 0. Find the entry, or resume

In `youtube-videos/topics.md` each video is a `# <Title>` heading, and its `## ` headings
(`## I. The Invisible Architect`) are its chapters. Everything under them is Ben's script.

- Run `youtube.py status`. If a video with this title is already there, carry on from the
  stage it reports (`youtube.py status <N>` lists the stages and anything out of date). If it
  was made (`made.txt`, or a `- **Made:**` line under the heading), tell Ben and ask before
  making another.
- Otherwise check that the entry exists: `grep -n "^# " youtube-videos/topics.md`. Matching
  ignores case and punctuation. If there is no such heading, list the titles that are there
  and stop.

**Claude writes the script when the entry has none** (Ben, 14 Dec 2026: "let Claude write
the Synestharium scripts"): write it under the entry's `### Narration`, modelled on Ben's own
scripts with every claim sourced, and show it in full at the checkpoint. If Ben has written
one, use it as written. **Change nothing else in topics.md** (only `youtube.py made` adds its
Made line). The title is Ben's too:
use it exactly as he gave it. If a fact, name or date in the script looks wrong, say so in
one line with your source at the checkpoint; changing it is Ben's call.

## 1. Folder, script, chapters

```
python3 reels/prod-pipeline/youtube.py init "<title, exactly as Ben gave it>"
python3 reels/prod-pipeline/youtube.py script <N>
```

`init` prints `youtube-videos/<N>`. `script` copies the entry into `script.txt` verbatim (the
headings are dropped, link text kept) and drafts `chapters.toml` from the `## ` headings, minus
their "I." numbering (the chapter cards add numerals). If it says `NO HEADINGS`, write
`chapters.toml` yourself: 5 to 10 chapters at the script's real turns, titles in the script's
own words, each `starts` the chapter's first words exactly as in `script.txt`.

## 2. Narration (long: run it in the background)

```
python3 reels/prod-pipeline/youtube.py narrate <N>
```

About 1 minute per 4 minutes of script. Start it with `run_in_background` and read the
script and plan the visual while it runs (step 4 A only needs the script and chapters).

## 3. Captions, timing, chapter times

```
python3 reels/prod-pipeline/youtube.py captions <N>
```

Whisper takes a few minutes on 30 minutes of audio. It writes `captions.srt`,
`_build/timing.json` (frame size, total length, the bands to keep clear), `_build/words.json`
and `_build/chapters.json`, and prints each chapter's start and length. Skim `captions.srt`
for misheard names (fix the text, keep the timings). If a chapter is reported too short,
merge it in `chapters.toml` and run `youtube.py chapters <N>`.

## 4. Visual: code-built, chapter by chapter

The reel standards apply in full (reel 21 is the bar: `reels/prod-pipeline/reference/`): deep
black, strictly monochrome, slow, fluid, organic; original generative work that embodies the
idea, not illustrates it; conceptual depth, meaning a viewer with the sound off should follow
the process the film is about. Long-form adds: 30 minutes must not feel like one motif
drifting. The film is several chapters with a shared visual language, and each chapter has
several movements.

**Work in small steps**: one short read, one file edit or one render at a time; write a
little, save, carry on from what's on disk.

**A. Brief.** Copy `reels/prod-pipeline/youtube-visual-brief.md` to
`youtube-videos/<N>/visual/brief.md` and fill it in one section per edit. Pull chapter and
word times from `_build/chapters.json` with Python one-liners. Every section must be answered.
If one can't be, the idea isn't ready yet.

**B. Shared vocabulary.** Write `visual/common.py`: the 4 to 6 elements from the brief, as
functions returning dots/lines arrays, plus shared easing and layout helpers. Lay out at full
size, then scale positions by `SCALE = 0.64` around the focal point (Ben's default; dot radii
unchanged). Frame is 1920×1080: keep the figure compact (about half the frame height) with generous black around it; ordered, crisp forms (Ben, video 1).

**C. Chapters.** Write `visual/ch01.py`, `ch02.py`, ... one at a time. Each starts with
`W, H, FPS, DUR, T0, CHAPTER, TIMING, VIDEO, PARAMS` already defined (see the docstring) and
defines `dots(t)` on its own clock, optionally `lines(t)`, `BEATS`, and the look overrides. The
chapter's first word is at `CHAPTER["first_word_s"]`; the first and last `xfade_s` seconds
crossfade with the neighbours, so open and close on calm, readable frames (unless the
brief names a morph or a cut there). After each
chapter:

```
python3 reels/prod-pipeline/youtube.py contact <N> --chapter <k>      # 6 frames across it
```

Read the sheet. Check it against the brief: does each movement show its step, does the
vocabulary look the same as in the other chapters, does something carry over into the next
chapter (an element, or a motif by its motion), with the transition the brief names, is anything outside the brief's named quiet passages static for more than ~20 s?
Fix, re-render the sheet, and note what changed in the brief's review log. Check one or two
full-res stills too (`youtube.py stills <N> --at <s> --full-res`, video-clock times): line
weight, grain and glow only show there.

Rules every chapter keeps:
- The focal point stays above `caption_band_px` and out of `chapter_card_box_px` (top left)
  for 5 s after the chapter starts.
- Chapter 1's opening: frame one large, bright and already moving (~3% of the frame lit,
  motion in the first half second), fitted **between** the title band and the captions, with
  nothing lit, glow included, from 30 px above `title_band_px` to 45 px below it until
  `title_until_s`. Then ease into the main layout.
- The last chapter ends settled (the picture fades out over the last 3 s, with `tail_s` of
  visual after the last word for YouTube's end screen).
- Deterministic: fixed seeds, no wall-clock time. Keep `dots(t)` cheap: the full render
  should stay near 50 ms a frame (~40 min for 30 min of video). Precompute in module scope.

Once every chapter is written, render the whole-film sheet and the low-res visual:

```
python3 reels/prod-pipeline/youtube.py contact <N> --per 6
python3 reels/prod-pipeline/youtube.py render <N> --preview
```

Renders are cached per chapter: after a change only that chapter (and the crossfade into the
next) is redrawn. `--chapter 3` draws just one.

## 5. Preview

```
python3 reels/prod-pipeline/youtube.py assemble <N> --preview
```

Title (Ben's, verbatim) from frame one, the Ethereal voice, the music bed ducked under the
voice with soft tones on the beats, word-by-word captions, the chapter cards, the watermark
and the fade out, at 960×540. Extract 6 to 8 stills across it (frame one with the title, a
chapter card, a transition, captions over a busy stretch, the last frame) and look at them.
Fix caption legibility with `[captions]` in the video's `edit.toml` if needed.

## 6. Thumbnail and description

**Thumbnail.** Pick the strongest frame (bright, clear shape, room for the text):

```
python3 reels/prod-pipeline/youtube.py thumbnail <N> --at <s> --render [--pos upper|lower]
```

`--render` draws it from the chapter code at full quality (there is no full `visual.mp4`
yet). The text is the title; `--text "<shorter>"` only if Ben asks. Look at it.

**Description.** Write `about.txt` (plain text, no markdown, no emoji, no `<` or `>`):

```
<2 to 3 short paragraphs, about 80 to 150 words: what the film explores and the real
research behind it, with the names and dates the script uses, in the brief's tone
(reels/prod-pipeline/brief.md). Keep evidence and interpretation apart. Never invent a
source. No calls to action.>

#tag1 #tag2 #tag3 #tag4 #tag5
```

3 to 5 lowercase hashtags, topic-specific first (YouTube shows the first three above the
title). Then `youtube.py describe <N>` writes `description.txt` with the chapter timestamps
inserted before the hashtags. YouTube turns them into chapters.

## 7. Checkpoint: stop for Ben

Show Ben, briefly:
- the chapter table (start time, length, title) and the brief's one-line concept,
- the preview path and length, the contact sheet path, the thumbnail path,
- the full `description.txt` in a plain fenced code block,
- any fact in the script that looked wrong (one line each, with a source),
- how long the full render will take (about 1.4 min per minute of video).

**Stop and wait.** Changes go where they belong: visuals in `visual/` (re-render only the
chapters touched), captions in `captions.srt`, mix and layout in `edit.toml`
(`[music]`, `[captions]`, `[title]`, `[chapter_cards]`, `[tones]`), chapters in
`chapters.toml` then `youtube.py chapters <N>`, the description in `about.txt` then
`describe`. A script change is Ben's, in topics.md: then `script`, `narrate`,
`captions --recaption`, re-render.

## 8. Final (unattended)

After Ben approves:

```
python3 reels/prod-pipeline/youtube.py render <N>        # run_in_background: ~1.4 min per minute of video
python3 reels/prod-pipeline/youtube.py assemble <N>
python3 reels/prod-pipeline/youtube.py check <N>
```

Run the full render in the background and don't poll it: you're told when it ends. `check`
verifies size, fps, length, loudness (−14 LUFS), that the final matches its current inputs,
the opening and title band, caption lines, chapter rules (3 or more, each 10 s or longer), the
description (length, chapter list, hashtags, no markdown) and the thumbnail. Fix every FAIL
and re-run what it names; mention any WARN. Then:

```
python3 reels/prod-pipeline/youtube.py made <N>
```

It writes `made.txt`, records the video in `youtube-videos/catalog.json` and adds
`- **Made:** video <N>, <date>` under the entry's heading in topics.md.

Reply with the final's path and length, the thumbnail's path, and `description.txt` in a
plain fenced code block. Ben uploads it himself: remind him in one line to turn on YouTube's
altered or synthetic content label and to add the end screen in the last 12 seconds.
