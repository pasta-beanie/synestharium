# Visual brief: reel <N>

Fill in every section before writing render code. The goal is conceptual depth: give the viewer
one thing to notice, change its pattern or relationship, and let the result register.
Someone watching muted on a phone should come away understanding the process from what
they saw. Be concrete: name shapes, positions, times.

## 1. Concept

- **One line:** what the visual *is* as a system or rule, not what it depicts.
  (Reel 21: "one fixed rule turns many private inputs into many different outputs.")
- **Why it embodies the script:** which idea from the script does the rule make visible,
  without illustrating it literally?
- **Visual direction from the topic entry:** quote it; say where you follow it and where
  you depart from it, and why.

## 2. The process the viewer should understand

- **The process in plain steps:** 3 to 5 short steps, as you'd explain it to a friend.
  (e.g. "1. a private input arrives. 2. it passes through one fixed rule. 3. the rule turns
  it into a pattern. 4. thousands of inputs, same rule, all different patterns.")
- **Visual vocabulary:** every element and what it stands for. Keep it small (3 to 5
  elements) and keep each one's look the same throughout, so the viewer learns it once.

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| | | | |

- **Cause and effect:** how does the viewer *see* one thing cause another? Timing (the
  effect follows the cause by a beat), direction of motion, the same shape reappearing
  transformed. A process is only legible if the causal link is visible.
- **First showing:** how each element is introduced alone, simply, before it's combined
  or multiplied. The first element shown is the one the viewer should notice. It should be
  readable at phone size in the first second.
- **Sound-off test:** in two sentences, what would someone watching with the sound off
  understand by the end?

## 3. Scenes

One continuous shot by default: if a single shot lets the viewer notice a pattern, see it
change and feel the payoff, keep it as one shot rather than cutting for variety. The rows
below are then its stages. Use 3 to 5 scenes only when the idea needs a change of scale,
place or framing that one shot can't reach. Either way, each stage is one step of a single
visual idea: the same elements at a new scale, density or relationship. Something carries
over (an element, a shape, a camera move) so it reads as one idea developing, not a
slideshow. Stages differ in what the elements are doing, not in what they are.

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over / transition |
|---|---|---|---|---|---|
| 1 | | | | | |

- **Turn:** where does the visual reveal something the viewer didn't expect (a change of
  scale, a reframing, the same thing seen differently)? Match it to the script's turn.
- **Ending:** the payoff lands and holds long enough to register (about 1 s of
  near-stillness) before the last `loop_xfade_s` begins. Nothing important happens inside
  the dissolve. Loop back to the opening only when returning *is* the idea: a cycle, a
  recurrence, a state that resets. Then say how the end becomes the start (the closer the
  final state is to frame one, the cleaner the loop). When it isn't, end on the payoff and
  use `[ending] mode = "logo"` in `edit.toml`.

## 4. Beat sheet

Key word moments inside the scenes, from `_build/words.json` (narration clock).

| Time (s) | Word | What happens | Beat tone? |
|---|---|---|---|
| | | | |

The rows marked as beat tones go into `sim.py` as `BEATS` (6 to 12: `(t, strength)` or
`(t, strength, pitch index)`). Each becomes a soft bell tone in the mix. Only mark moments
where something visibly lands: a shape closing, a split, a snap into symmetry.

## 5. Engagement and satisfaction

The visual should be as satisfying to watch as possible: something people replay.

- **Hook (first 1 to 2 s):** what moves or forms on frame one, before the viewer decides
  to scroll? Frame one must already hold something large, bright and moving, and legible:
  one form the viewer can name at a glance, not a busy field, whose motion already points
  toward the idea. At least ~3% of the frame lit and visible motion within half a second
  (`reel.py check` measures it;
  reels 17 and 19 opened on pure black). The on-screen title covers `title_band_px` until
  `title_until_s`, and the visual stays fully clear of it: nothing lit, glow included,
  from 30 px above the band to 45 px below it. Fit the opening between the title and the
  caption band, then ease into the main layout once the title is gone (`reel.py check`
  fails a visual that touches the title).
- **Satisfying moments:** list 2 to 4, with times. Things that land: a pattern
  completing or closing a loop, symmetry snapping into place, a shape that perfectly echoes
  an earlier one, a smooth reveal of scale (zoom out to find it was one of many), a precise
  cut or split, lines drawing themselves, everything aligning for one instant.
- **Rhythm:** tension and release across the reel. Where it builds, where it breathes.
  Outside the beat right after a payoff, nothing sits unchanged for more than about 3 s. A
  payoff gets a short hold (about 1 s) so it registers before the next change.
- **Payoff:** the image the viewer leaves with. It should feel earned by what came before.
- **Rewatch value:** a detail that rewards a second watch (a quiet echo, a hidden symmetry).

## 6. Quality bar

- Smooth: 60 fps, eased motion (no linear starts or stops), no jitter or popping. Elements
  appear by drawing, growing or fading, never by appearing in one frame.
- Clean: anti-aliased lines and points, no flicker or shimmering aliasing on fine detail,
  no banding in glows. Check fine lines at full resolution, not only on the contact sheet.
- Crafted: varied line weights and brightness so the eye has a hierarchy; precise geometry
  where geometry is the point.

## 7. Look

Deep black, strictly monochrome, slow, fluid and organic. Note anything specific: line weight
variety, where the highlights are, how bright the frame gets at its fullest, the speed of
the main motion.

## 8. Composition

Focal point per scene (px), kept clear of the caption band (`caption_band_px`) and the
platform UI (top 250 px, bottom 400 px).

Default scale: lay the scene out at full size, then draw the whole composition at 0.64x
around the focal point (`SCALE = 0.64` in sim.py, positions only, dot radii unchanged).
Ben set 0.8x on reel 33 (full-size layouts read too large on the phone), then asked for a
further 0.8x on reels 50 and 51 and made 0.64x the default (2026-12-03). The exception is
the opening (about the first 3 s): it can be closer and brighter to stop the scroll, as
long as it fits between the title (plus margins) and the caption band, then ease out to
the 0.64x layout.

## 9. Technique

Render approach, how scenes are switched or blended, rough cost per frame, what is reused.
The shared renderer draws `dots(t)` and optional `lines(t)` (soft capsules for strokes and
connections), with bloom and motion blur on by default (`BLOOM`, `MOTION_BLUR` in sim.py),
in the v3 look by default (HDR light, filmic roll-off, obsidian floor, grain; `LOOK = "v2"`
for the previous look, `LOOK_PARAMS` for its knobs: see render_visual.py).

Use V3's effects where they show something, and say what each one shows. Phosphor trails
(`trail_s`) show a path or history. Depth fog separates one subject from the many. A bloom
peak marks the moment that lands. `AUDIO` modulates gently, and the visual must read
muted. The HUD stays off unless a number is the idea. At phone size, check that fine
trails and fogged detail still read; drop an effect that doesn't.

## 10. Risks

What could make it confusing (too many symbols, vocabulary that changes look between
scenes, a cause that's hard to see), literal or illustrative, or repetitive, and an effect
used as decoration rather than to show a step. What you'll do about each.

## 11. Review log

After each contact sheet, and on the low-res preview: watch a short excerpt (about 10 s
around the turn or the payoff) muted at phone size. Can you see what changed before the narration tells you? Then watch it
with sound: do the narration and the image add to each other, or does one just repeat the
other? Note what you changed.
