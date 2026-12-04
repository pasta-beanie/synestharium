# Visual brief: YouTube video <N>, "<title>"

Fill in one section per edit, saving after each. Times come from `_build/chapters.json`
(each chapter's `words`, on its own clock) via a short Python one-liner, never by hand.

## 1. Concept

One sentence: what the whole film's visual is, and how it embodies the script's argument
(not illustrates it). Then two or three sentences on the arc across chapters: where it
starts, how it turns, where it lands.

## 2. Vocabulary (shared by every chapter)

The small set of elements the whole film is built from. Each keeps the same look and the
same rule wherever it appears, so the viewer learns the language over 30 minutes. 4 to 6
elements at most. They live in `visual/common.py`.

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| | | | |

## 3. Chapters

One row per chapter in `chapters.toml`. Each chapter is one movement of the argument with
its own dominant image, built from the shared vocabulary. Neighbouring chapters should be
clearly different, so the crossfade reads as a turn.

| # | Chapter | Length | Idea it shows | Dominant image | Opens on / ends on (for the crossfades) |
|---|---|---|---|---|---|
| 1 | | | | | |

## 4. Movements per chapter

Every chapter runs minutes, not seconds: split each into 3 to 5 movements tied to its
script, so nothing holds the same state for more than about 20 s. One short block per
chapter:

**Chapter 1**: <movement, start word and time> / <...> / <...>

## 5. Beats

6 to 15 per chapter, only where something visibly happens (a shape closing, a split, a snap
into symmetry), landed on key words. List them in each chapter file as `BEATS`.

## 6. Engagement

- Frame one: large, bright and already moving, clear of the title band until `title_until_s`.
- Every chapter opening is a small hook of its own: the viewer has just been told something new.
- Payoffs: which moments the film builds towards, and where they land.
- Rhythm: where it breathes (slow, sparse) and where it gathers (dense, fast).
- The last chapter resolves the first: the ending echoes the opening composition.

## 7. Look and composition

Deep black, strictly monochrome, slow, fluid, organic. 16:9: use the width. Focal point above
the caption band (`caption_band_px`), clear of the chapter cards' corner
(`chapter_card_box_px`) for 5 s after each chapter starts, and of the title band at the start.

## 8. Technique

Which renderer features carry each element (dots, `lines`, bloom, motion blur), and the
helpers in `common.py`. Note anything expensive: the full render must stay near 50 ms a frame.

## 9. Risks

What could make a stretch dull, muddy, too busy or too dark, and how you will check it.

## 10. Review log

What each contact sheet or preview showed, and what you changed.
