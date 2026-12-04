# Visual brief: YouTube video <N>, "<title>"

The goal is conceptual depth: give the viewer something to notice, change its pattern or
relationship, and let the result register. Here that happens across chapters as well as
within them.

Fill in one section per edit, saving after each. Times come from `_build/chapters.json`
(each chapter's `words`, on its own clock) via a short Python one-liner, never by hand.

## 1. Concept

One sentence: what the whole film's visual is, and how it embodies the script's argument
(not illustrates it). Then two or three sentences on the arc: which motifs carry it,
how each one evolves from chapter to chapter, and where they land.

## 2. Vocabulary and motifs (shared by every chapter)

The small set of elements the whole film is built from, so the viewer learns the language
over 30 minutes. 4 to 6 elements at most. They live in `visual/common.py`. The look of each
element stays fixed for the whole film. What evolves is its rule or its relationships, and
that evolution is the motif. A motif can be recognised by how it moves or behaves as much as
by its shape, so it can carry across chapters at a new place or scale.

| Element | Stands for | Looks like | Rule it obeys | How it evolves across chapters |
|---|---|---|---|---|
| | | | | |

- **Cause and effect:** how the viewer sees one element act on another (timing, direction,
  the same shape reappearing transformed).
- **First showing:** where and how each element is introduced alone before it's combined.

## 3. Chapters

One row per chapter in `chapters.toml`. Each chapter is one movement of the argument with
its own dominant image, built from the shared vocabulary. Neighbouring chapters have
different dominant images, but something links each pair: an element, or a motif
recognisable by its motion or behaviour, not necessarily the same shape in the same place.
Choose the transition for the argument. Use a crossfade (the default) where the argument
continues, the morph hook (`MORPH = True`) where one thing should be seen *becoming*
another, and a clean cut where the argument breaks (a reversal, a new frame of reference).

| # | Chapter | Length | Idea it shows | Dominant image | Carries over / transition |
|---|---|---|---|---|---|
| 1 | | | | | |

## 4. Movements per chapter

Every chapter runs minutes, not seconds: split each into 3 to 5 movements tied to its
script, so the argument keeps moving. Quiet passages are welcome: slow drift, breathing,
sparse light under a reflective stretch of narration. Name them and give their length. A
quiet passage still has organic motion; it isn't a frozen frame. One short block per
chapter:

**Chapter 1**: <movement, start word and time> / <...> / <...>

## 5. Beats

6 to 15 per chapter, only where something visibly happens (a shape closing, a split, a snap
into symmetry), landed on key words. List them in each chapter file as `BEATS`.

## 6. Engagement

- Frame one: large, bright and already moving, clear of the title band until `title_until_s`.
- Every chapter opening is a small hook of its own: the viewer has just been told something new.
- Payoffs: which moments the film builds towards, and where they land.
- Rhythm: where it gathers (dense, fast) and the quiet passages from §4, placed so each
  payoff has room to register.
- The last chapter resolves the first: the ending echoes the opening composition.

## 7. Look and composition

Deep black, strictly monochrome, slow, fluid, organic, crisp and ordered (reel 21). Keep the figure compact, about half the frame height, with generous black around it (Ben, video 1). Focal point above
the caption band (`caption_band_px`), clear of the chapter cards' corner
(`chapter_card_box_px`) for 5 s after each chapter starts, and of the title band at the start.

Quality bar: eased motion (no linear starts or stops), elements that appear by drawing,
growing or fading, never in a single frame, and no banding in glows.

## 8. Technique

Which renderer features carry each element (dots, `lines`, bloom, motion blur), and the
helpers in `common.py`. Note anything expensive: the full render must stay near 50 ms a frame.

Use V3's effects where they show something, and say what each one shows. Phosphor trails
(`trail_s`) show a path or history. Depth fog separates one subject from the many. A bloom
peak marks the moment that lands. `AUDIO` modulates gently, and the visual must read
muted. The HUD stays off unless a number is the idea. Over 30 minutes, an effect switched
on for the whole film stops meaning anything. Tie each one to the chapters or motifs where
it shows something.

A clean cut: set `MORPH = True` and return `PREV_DOTS(t)` / `PREV_LINES(t)` until
`CHAPTER["first_word_s"]`, then your own shapes. Without that, the cut lands half of `xfade_s` (1.5 s by default) before
the chapter's first word, where the crossfade window starts. Check the frames either side
of the cut once at full quality: motion blur and phosphor trails can smear across it.

## 9. Risks

What could make a stretch dull, muddy, too busy or too dark; sameness across chapters
(motifs that don't actually evolve); effects used as wallpaper. How you will check each.

## 10. Review log

For each chapter: watch a short excerpt muted (can you see what changed before the
narration tells you?), then with sound (do narration and image add to each other?). Render
at least one key transition at final quality, not preview resolution, and check that what
carries over reads through the transition (for a crossfade, no banding in the dark
mid-fade). Note what each check showed and what you
changed.
