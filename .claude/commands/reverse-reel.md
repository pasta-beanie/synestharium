---
description: Make a Synestharium reel backwards, starting from a TouchDesigner render in td-inbox (analyse it, research it within the five theme pillars, offer three scroll-stopping titles, write the script for the one Ben picks, then run the /reel workflow)
argument-hint: [file name in assets/td-inbox] (default: the oldest render there)
allowed-tools: Bash(python3 reels/:*), Bash(ffmpeg:*), Bash(ffprobe:*), Bash(ls:*), Bash(mkdir:*), Bash(mktemp:*), Bash(mv:*), Read, Write, Edit, Glob, Grep, WebSearch, WebFetch
---

Make a Synestharium reel that starts from a visual instead of a topic: **$ARGUMENTS**

`/reel` goes topic, script, visual. This goes visual, title, script, and then joins `/reel`.

**This command is the one exception to two standing rules, on Ben's instruction
(8 December 2026):** here Claude proposes the titles and writes the script. Everywhere
else (`/reel`, `/youtube`, any other request) Ben writes every script and gives every
title, and Claude never drafts or rewords either. The exception covers only the reel
this command is making.

Run every command from the synestharium folder. There are three checkpoints where you
stop and wait for Ben: the three titles, the script, and the final preview. Everything
else runs without asking.

## 1. Pick the render

List `assets/td-inbox/` (video files only: `.mov`, `.mp4`; skip dotfiles and the README).

- With an argument: the file whose name matches it (close enough is fine).
- Without: the oldest by modification time, the same one `/reel` would take.

If the inbox is empty, say so and stop. Leave the file where it is for now: it only
moves once a title is chosen, so an abandoned run leaves the inbox untouched.

## 2. Look at it

Make a temporary folder with `mktemp -d` and put every analysis image there, never in the
project. With `ffprobe` get the length, frame size, fps and whether it has audio. Then
with `ffmpeg`:

- a contact sheet of about 12 frames spread across the whole render
- 3 or 4 single stills at a readable size (about 720 px wide) from the start, middle and end
- one burst of 6 frames a tenth of a second apart, from the busiest stretch, to read the motion

Read them all. Then write down, for yourself, in plain words:

- **What is there:** the forms, how many, how they are arranged, how dense, where the
  black space is.
- **How it moves:** what changes over the render, in what order, how fast, whether it
  cycles, grows, splits, converges, settles or never settles.
- **What process it looks like:** the mechanism a viewer would read into it with the
  sound off (things synchronising, a boundary forming, a pattern surviving while its
  parts change, a signal spreading, order coming out of noise, and so on).
- **Practical facts:** length, whether it is vertical (a square or landscape render
  gets fitted in step 6, so judge the framing as it will look fitted), whether the top of the opening
  frames is lit where the title goes, whether the centre of interest sits above the
  caption band. Note any problem to tell Ben at checkpoint 1.

Think about it properly before going on. The aim is the idea this visual already
shows, not a topic it could be made to decorate.

## 3. Research

**Every topic must belong to one of the channel's five theme pillars.** Each pillar is a
note in `obsidian/`, named after the pillar and holding the entries already filed under it:

- `Beyond the Self.md`
- `Patterns of Existence.md`
- `The Digital Soul.md`
- `The Human Condition.md`
- `The Inner Universe.md`

Read all five before searching (the headings and a few narrations in each), so you know
what each pillar covers and how it sounds. The pillar names do not define themselves:
judge by the entries filed there.

From the description in step 2, list 6 to 10 keywords and candidate concepts: the real
phenomena that work the way the visual moves and that sit clearly inside one of the five
pillars. For each candidate, write down which pillar and which existing entries it would
sit beside. A concept that fits no pillar, or only fits one by stretching, is dropped
here, however well it matches the picture. Search the rest online (several searches in
one turn). For each promising one, find:

- a real finding, experiment, argument or historical episode, with names and dates
- a source you have actually opened (a paper, a review, a university or journal page,
  a good encyclopedia entry). Never cite from memory, never invent a source.
- what is established and what is interpretation. Keep them apart, as the channel does.

Drop anything you cannot source, anything that is pop-science myth, and anything the
channel has already made: check titles in `reels/catalog.json` and headings in
`obsidian/topics.md` and the other vault notes.

## 4. Three titles (checkpoint 1)

Offer exactly three, each from a different concept, not three wordings of one, and each
inside one of the five pillars. Spread them over different pillars when the render
allows it. If fewer than three sourced concepts fit a pillar, go back to step 3 and
research more: never fill a slot with a topic from outside the pillars.

**The title has one job: stop the scroll.** It is alone on screen for the first three
seconds, before most people have the sound on, and it is also the post and YouTube
title. For each concept, write at least eight candidates and keep only the strongest.
A title is strong enough when it passes all of these:

- **It lands in under two seconds.** Aim for eight words or fewer and about 45
  characters. 100 characters is the hard limit, not the target.
- **It opens a gap the viewer wants closed.** One of: a claim that contradicts what they
  assume about themselves ("Your Mind Is Somewhere Else Half the Time"), a question they
  cannot answer straight away ("Were You Ever a Separate Organism?"), or a tension
  between two things they hold true ("You Are Both the Prisoner and the Architect").
- **It is about the viewer, or about something they can picture.** "You" and "your" when
  it is honest. Concrete nouns over abstractions. No jargon, no researcher names, no
  term the viewer would have to look up.
- **It works alone.** Someone who has not seen the visual or heard a word must get it.
- **The script can keep the promise.** The claim in the title has to be what the sourced
  finding actually supports. Bold is good; false or inflated is out. If the strongest
  honest version of a title is dull, the concept is the problem: pick another.

Reject on sight: topic labels ("Spiral Waves in the Cortex"), anything that reads like
a paper or a lecture title, hedged claims ("might", "may", "some scientists think"),
hype words ("shocking", "insane", "mind-blowing"), "The Science of...", lists and
numbers-as-bait, colons and subtitles, em dashes.

Read the titles in `reels/catalog.json` first: the three must sound like the channel
(title case, calm, declarative or a direct question) while hitting harder than its
average title, not softer.

For each of the three:

- the title
- its pillar
- one line on the angle the reel would take
- one line on why this visual shows it: what on screen stands for what
- the finding behind it and its source, as a link, with a word on how solid it is

Start with two or three lines on what you saw in the render, and mention any practical
problem from step 2. Say which of the three you would pick and why, in one line.

**Stop and wait.** Ben picks one, edits one, or gives his own title. Whatever he settles
on is the title, used verbatim from here on. If he gives his own, work out which pillar
it belongs to and say so in one line.

## 5. The script (checkpoint 2)

Write the script for the chosen title.

- **Under a minute of narration, always.** The voice runs at about 2.2 words a second.
  Aim for 80 to 110 words; never more than 120. If the render is shorter than the
  narration would be, prefer a shorter script to a looping visual.
- **Model it on Ben's own scripts.** Read five or six `### Narration` sections in
  `obsidian/topics.md` first and match them: a first line that hooks on its own, short
  spoken sentences, one finding with its names, an honest line on what the finding does
  not show, and a closing question or line addressed to the viewer.
- **Follow the picture.** Order the script so each turn of the idea arrives when the
  render shows it. Use the motion you noted in step 2.
- Every fact, name and date comes from the sources opened in step 3. Evidence stated as
  evidence, interpretation as interpretation. No em dashes. Written for the ear: no
  brackets, no abbreviations the voice would stumble on, numbers as words.

Add it to `obsidian/topics.md` as a new entry at the end, so the rest of the pipeline
finds it the usual way. Number it one higher than the highest `## <number>.` heading in
any vault note. Match the shape of the entries already there, and include:

```
## <number>. <Chosen title>

- **Origin:** reverse reel from td-inbox/<file name>. Script drafted by Claude, <date>.
- **Pillar:** <one of the five pillar names>
- **Evidence status:** <one line: what is established, what is interpretation>
- **Sources:** <links opened in step 3>
- **Visual direction:** the TouchDesigner render <file name>: <one line on what it shows>

### Narration

<the script>
```

Show Ben the script in full, with the word count, the estimated length and the sources.
**Stop and wait.** He may approve it, ask for changes, or edit it himself in topics.md.
Changes he asks for are yours to make, in topics.md. Once he has edited it himself, his
wording stands: do not touch it again unless he asks.

**Once the script is approved, file the entry in its pillar note.** Copy the whole entry
exactly as it now stands in `topics.md` (heading, the lines under it, `### Narration` and
the script, Ben's edits included) to the end of `obsidian/<Pillar>.md`, after a `---`
separator line like the ones between the entries already there. Not before approval: the
two copies must be identical, and the wording is only settled at this point. If the
script changes later in the run, change both copies the same way. `reel.py made` adds
its `Made:` line to both by itself.

This checkpoint replaces `/reel`'s checkpoint 1. Do not ask for the script twice.

## 6. Join the /reel workflow

Read `.claude/commands/reel.md` and follow it from **step 1** to the end, with the new
entry's title and number, and these differences:

- **Step 1 (folder):** right after `reel.py init`, move the render analysed here into
  the reel as the visual, so the reel uses this file and not whichever is oldest:

  ```
  mv "assets/td-inbox/<file name>" reels/<N>/visual_td.<ext, lowercase>
  ```

  **If the render is not vertical 9:16** (square or landscape), do not leave it like
  that: the assembler crops to fill the frame, which blows the figure up until it runs
  under the title and the captions. Fit it instead, the whole picture at frame width
  with black above and below, and keep the original out of the top level (the assembler
  treats any video there as the visual):

  ```
  mkdir -p reels/<N>/visual
  mv reels/<N>/visual_td.<ext> reels/<N>/visual/source.<ext>
  ffmpeg -y -i reels/<N>/visual/source.<ext> -vf "scale=1080:-2:flags=lanczos,pad=1080:1920:0:(oh-ih)/2:black,format=yuv420p" -r 60 -c:v libx264 -crf 14 -an reels/<N>/visual_td.mp4
  ```

  This is the default since reel 68. Tell Ben at the preview that the render was fitted
  and where the original is. If the fitted figure still touches the title or the caption
  band in the preview stills, say so: that fix is his.

- **Step 2 (script and title):** run `reel.py script reels/<N>` to copy the approved
  script from the entry, report the word count, and put the title in `edit.toml`. The
  script and title are already approved: no second stop.
- **Steps 3 and 4:** unchanged.
- **Step 5 (visual):** `reel.py visual reels/<N>` will answer `HAVE visual_td...`. There
  is nothing to build and no low-res visual checkpoint. If the render is shorter than
  `visual_s` in `timing.json`, tell Ben it will loop. If a better stretch of the render
  fits the narration, set `[timing] visual_in_s` in `edit.toml`.
- **Step 6 (preview):** unchanged, and it is this command's checkpoint 3. In the post
  caption, the background comes from the sources in the entry. If `reel.py check` later
  fails on the visual touching the title, tell Ben: the fix is his (a different
  in-point, a shorter title hold, or a re-render), not a change to the render.
- **Step 7 (final):** unchanged, including `reel.py made`, the posting slot and the
  reminder about the AI-generated label.

If Ben stops the run before a title is chosen, nothing has changed on disk. If he stops
after the entry is written, leave the entry and tell him its number and whether it has
been filed in its pillar note yet (only after script approval): `/reel <number>`
picks it up later, and the render is still in the inbox unless the folder was made.
