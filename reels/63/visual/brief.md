# Visual brief: reel 63, Were You Ever a Separate Organism?

## 1. Concept

- **One line:** a small ring carrying its own loop of code crosses into a larger ring,
  multiplies, settles into its symmetry, and hands its code inward dot by dot until the two
  rings turn as one figure.
- **Why it embodies the script:** the script is about a boundary that dissolves over time.
  The rule makes the dissolving visible: the small ring keeps its membrane (still a separate
  thing) while its genome visibly drains into the host's centre (no longer separate). The
  viewer sees both at once and has to decide where the line is.
- **Visual direction from the topic entry:** the entry has none. Concept is mine: abstract
  rings and dot-loops in the reel 21 language (ordered, radial, compact), not a biology
  diagram.

## 2. The process the viewer should understand

- **The process in plain steps:**
  1. A small ring with its own loop of code lives alone.
  2. It crosses into a much larger ring and gains a second skin; inside, it divides.
  3. The copies settle into the host's symmetry, tethered to its centre.
  4. Their code moves, dot by dot, into the host's centre; the small loops nearly empty.
  5. Everything turns as one figure, which turns out to be one of many identical figures.

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| Small ring | the bacterium, later a mitochondrion | ring of fine bright dots, radius 0.15 | keeps its own membrane all reel; gains a fainter outer ring on entry |
| Code loop | its genome | closed loop of brighter dots inside a ring, spinning | dots only leave a loop by travelling to another loop |
| Large ring | the host cell | ring of fine dots, radius 1 | brightens when energy pulses reach it |
| Centre loop | the host nucleus | a code loop at the centre, radius ~0.3 | grows a dot for every dot that arrives |
| Tethers | partnership | hairlines from each small ring to the centre | carry the moving code dots |

- **Cause and effect:** a code dot leaves a small loop, runs down its tether and the
  centre loop gains one dot as it lands (count goes down there, up here). Energy pulses leave
  each small ring and the large ring flares when they arrive. Spins lock at "inseparable":
  first every loop spins at its own rate, then they all snap to one rate.
- **First showing:** frame one is the small ring alone, big and bright, its code loop
  spinning. The large ring only appears when the camera pulls back.
- **Sound-off test:** something small and separate got inside something bigger, multiplied
  and gave away its code to the centre until it was part of one figure. It still has its
  own ring, so is it separate or not?

## 3. Scenes

One continuous shot by default: if a single shot lets the viewer notice a pattern, see it
change and feel the payoff, keep it as one shot rather than cutting for variety. The rows
below are then its stages. Use 3 to 5 scenes only when the idea needs a change of scale,
place or framing that one shot can't reach. Either way, each stage is one step of a single
visual idea: the same elements at a new scale, density or relationship. Something carries
over (an element, a shape, a camera move) so it reads as one idea developing, not a
slideshow. Stages differ in what the elements are doing, not in what they are.

One continuous shot; the camera only pans and zooms.

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over / transition |
|---|---|---|---|---|---|
| 1 | 0 to 7.5 | bacteria lived independently | alone | small ring big in frame, code loop spinning, slow drift | the ring |
| 2 | 7.5 to 15.5 | inside your mitochondria, tiny structures, energy | engulfed, multiplied, working | pull back: large ring and centre loop appear; small ring crosses in, gains outer skin, shrinks in scale, divides 1→2→4→8; pulses flare the large ring | same small ring, now one of 8 |
| 3 | 15.5 to 24.5 | Margulis, partnerships, complex cells | partnership becomes structure | tethers draw from each small ring to centre; small rings glide into an 8-fold ring, snap at "complex" | tethers |
| 4 | 24.5 to 35.5 | genes moved into the nuclear genome; inseparable | the code moves; the boundary thins | code dots run down tethers; small loops empty to 3 dots, centre loop fills; at "inseparable" all spins lock | whole figure |
| 5 | 35.5 to 49.2 | you inherited; where would you draw the boundary | inheritance, then the question | pull back to a lattice of identical figures; push back in to the centre one, then into one small ring until it fills the frame like frame one; its two skins pulse in turn at "boundary" | ends on the small ring framing of frame one |

- **Turn:** at "You inherited" the camera pulls back and the figure is one of many: the
  merger already happened everywhere. Then the push into a single small ring at the
  question: up close it is the same ring we started with.
- **Ending:** loops. Returning is the idea: look closely at yourself and you find the
  free-living ring again, now with a second skin and a nearly empty loop. The last frame
  matches frame one's framing (same centre, same radius); the dissolve blends the two
  skins/one skin difference. Hold 46.3 to 47.8, dissolve from 47.8.

## 4. Beat sheet

Key word moments inside the scenes, from `_build/words.json` (narration clock).

| Time (s) | Word | What happens | Beat tone? |
|---|---|---|---|
| 0.0 | Some | small ring alone, loop spinning | no |
| 5.86 | independently | ring makes a small free swerve | no |
| 7.5 | (pause) | camera starts pulling back, large ring draws itself | no |
| 9.52 | mitochondria | small ring crosses the large ring; outer skin closes around it | yes |
| 11.10 | structures | first division 1→2 | yes (soft) |
| 12.36 / 13.32 | supply / cells | divisions 2→4, 4→8 | no |
| 13.94 | energy | pulses reach the large ring, it flares | yes |
| 18.94 | partnerships | tethers draw from each ring to the centre | no |
| 22.62 | complex | small rings snap into the 8-fold ring, fine ring flash | yes |
| 27.72 | genes | code dots start arriving at the centre | yes (soft) |
| 31.10 | nuclear genome | last dot lands, centre loop full | yes |
| 34.02 | inseparable | all spins lock to one rate, unison pulse | yes |
| 36.60 | inherited | pull back reveals the lattice of identical figures | yes |
| 41.70 | become one | back in on the centre figure | no |
| 45.28 | boundary | the small ring's two skins pulse in turn, framing matches frame one | yes |

The rows marked as beat tones go into `sim.py` as `BEATS` (6 to 12: `(t, strength)` or
`(t, strength, pitch index)`). Each becomes a soft bell tone in the mix. Only mark moments
where something visibly lands: a shape closing, a split, a snap into symmetry.

## 5. Engagement and satisfaction

The visual should be as satisfying to watch as possible: something people replay.

**Filled in:**
- Hook: a large bright ring of dots (radius ~260 px at (540, 975)) with a spinning inner
  code loop and a faint inner speckle, already turning on frame one. Sits between the
  title band (ends 568 with margin) and the caption band (1348).
- Satisfying moments: the outer skin closing around the ring as it crosses in (9.5); the
  divisions 1→2→4→8 (11 to 13.3); the snap into 8-fold symmetry (22.6); the spins locking
  (34.0); the lattice reveal (36.6).
- Rhythm: calm alone (0 to 7.5), busy middle (8 to 14), easing glide (16 to 22.6), steady
  drip of code (25 to 31), lock and breathe (33 to 35), wide reveal (36 to 40), slow push
  in and hold (41 to 47.8).
- Payoff: the single small ring filling the frame again, double-skinned, its loop
  nearly empty.
- Rewatch value: the dot count. Frame one's loop has 12 code dots, the last frame's has 3.

**Template guidance:**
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

**Filled in (6 to 9):**
- Quality: every dot fades or travels in, nothing pops. Divisions are a ring pinching
  into two (the two daughters slide apart from one centre, radii unchanged). Camera on
  eased log-zoom Tracks. 60 fps, motion blur on.
- Look: v3. Membranes I ~0.55, fine dots 2.2 px; code dots I ~0.9, 3.2 px (the hero);
  tethers hairlines I 0.25; travelling code dots I 1.2 with a short phosphor trail
  (`trail_s` 0.12) so their path reads. Large ring flare up to I 1.1. Host-derived outer
  skin is fainter (I 0.35) than the bacterium's own (0.55) so the two remain
  distinguishable.
- Composition: world units, host radius 1 centred at world 0. Main layout: host 330 px
  radius at screen (540, 860) (spans 530 to 1190, clear of caption band 1348 and
  UI). Opening: bacterium radius 0.15 at zoom ~1730 px/unit, centred at (540, 975), clear of
  the title band 386 to 568 and the captions. Ending framing identical to the opening.
- Technique: dots(t) + lines(t) (tethers, as short flat segments), pure functions of t.
  Mito positions: a division tree with fixed birth times; free positions from
  motion.drift, blended into the 8-fold ring by a Track. Code dots assigned per mito,
  each with a transfer time; travelling dots interpolate along the tether. Lattice: 18
  copies of the centre figure at hex offsets, faded with distance. Cost: a few thousand
  dots, cheap.

## 10. Risks

What could make it confusing (too many symbols, vocabulary that changes look between
scenes, a cause that's hard to see), literal or illustrative, or repetitive, and an effect
used as decoration rather than to show a step. What you'll do about each.

- 8 small rings at phone size may read as clutter: keep them compact (r 0.15) and fine,
  code dots the only bright thing.
- Code transfer could look like random sparkle: one tether lit per transfer, dots travel
  in a staggered, regular rhythm, and the centre loop visibly densifies.
- Could look like a textbook cell diagram: no cristae, no organelle shapes, only rings
  and loops.
- The double skin may be invisible at main scale: it is mainly for the close-ups (9.5 and
  the end).

## 11. Review log

After each contact sheet, and on the low-res preview: watch a short excerpt (about 10 s
around the turn or the payoff) muted at phone size. Can you see what changed before the narration tells you? Then watch it
with sound: do the narration and the image add to each other, or does one just repeat the
other? Note what you changed.

**Log**
- Sheet 1 (0 to 15.5 s): phosphor trails smeared the whole frame during the pull-back;
  daughters clumped in overlapping pairs. Trails off; daughters now relax onto a loose ring
  before the snap.
- Sheet 2 (whole reel): arc reads muted (alone, inside, x8, symmetry, code drains to the
  centre, lock, many, back to one). Lattice too dense and edge to edge: spacing 2.7, wide
  zoom 150, stronger distance fade. Full centre loop merged into a thick band: smaller,
  dimmer dots. End close-up too busy: everything but the target ring dims 60% from
  "where".
- Opening measured 0.9% lit, motion low: added a slowly circulating interior field (close-ups
  only, so the end matches). Now motion 1.9 (> 0.8), title zone clear (max 11/255).
