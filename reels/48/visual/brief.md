# Visual brief: reel 48 — You Carry the Pattern of the Collective

## 1. Concept

- **One line:** a closed looping figure (a "phrase") is copied from circle to circle down
  a chain; each circle redraws what it received, pulled part of the way toward a faint
  figure of its own, so the pattern both survives and drifts.
- **Why it embodies the script:** the script is about inheritance by retelling (Bartlett's
  serial reproduction) applied to the way we speak. The copy rule makes it visible: you
  carry a figure you got from above, it is slightly reshaped by you, and it keeps travelling
  below you after your own copy has gone.
- **Visual direction from the topic entry:** none (entry 67 has only Narration and an
  anchor). Concept is mine, in the mandala/rosette family Ben likes.

## 2. The process the viewer should understand

- **The process in plain steps:**
  1. A circle holds a looping figure, traced over and over by a bright head (a voice).
  2. The figure arrived from a circle above, along a thread: same shape.
  3. Passed down a chain, each circle redraws what it received, then bends it toward its
     own faint dotted figure: by the end of the chain the figure has changed.
  4. Your figure goes on to the next circle and fans out to many below, even after yours
     has been erased.
  5. The next circle is empty: what goes there is open.
- **Visual vocabulary:**

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| ring | a person | thin dim circle | fades in when it enters the story |
| phrase | the way of speaking | bright closed Fourier loop, a head with a trail circling it | drawn on from a tip, unwound to erase, morphs smoothly |
| familiar | what that person is used to | faint dotted symmetric rosette inside the ring | never moves; the phrase bends toward it |
| thread + pulse | the handoff | dim line ring to ring, a bright dot running down it | the receiving ring draws only when the pulse lands |

- **Cause and effect:** the pulse leaves the giver and lands on the receiver; the receiver's
  tip starts drawing on that frame. Then its familiar glows and the figure visibly slides
  toward it. Erasing (unwinding) happens on "forgotten"; the children keep glowing.
- **First showing:** ring + phrase alone (0–14 s); thread + pulse from one parent (15–17 s);
  familiar appears at 22.4 s, faint, then brightens at "reshaped" before it is used widely.
- **Sound-off test:** a looping figure is handed down from circle to circle, slightly
  changed each time toward what each circle already holds. Yours came from above, outlives
  you below, and the next circle is waiting empty.

## 3. Scenes

3 to 6 scenes. Each scene shows one step or one turn of the idea. Something must carry
over between scenes (an element, a shape, a camera move) so it reads as one story, not a
slideshow. Scenes should look clearly different from each other.

World: ring radius 1. Chain on a vertical line: ring0 y=-7.8, ring1 -5.2, parent -2.6,
you 0, next 2.6. Tree below next: 2 rings (y 5.0), 4 (y 7.1), 8 (y 8.7), smaller.

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over / transition |
|---|---|---|---|---|---|
| 1 | 0–4.9 | someone else's voice… | a voice that is a shape | you ring, large, low framing; head circling; echo ripple on "voice" | eases up to main framing 3.3–4.8 |
| 2 | 4.9–17.5 | dropped a glass… same words, same tone… where you learned it | it isn't yours alone | dim twin figure fades in rotated, snaps onto yours ("same words"), heads lock ("same tone"); camera rises, parent ring above with the same figure, pulse down the thread lands on "learned" | parent ring + thread stay |
| 3 | 17.5–31.7 | Bartlett… chain… reshaped to fit the familiar | serial reproduction | zoom out to 5-ring chain; figures unwind; a new intricate figure drawn in ring0, passed down: each ring draws it, then bends it toward its dotted familiar; "familiar": first and last rings flare side by side, visibly different | chain stays; camera moves to you/next |
| 4 | 31.7–44.6 | a phrase can travel… spoken to → speak… remember… forgotten | it continues past you | pulse parent→you, you→next (next redraws your version); you unwind on "forgotten" while next fans out to 2, 4, 8 rings below (zoom out) | tree fades as camera returns |
| 5 | 44.6–52.6 | that old voice… what do you want the next person to hear? | open choice | parent, you, next stacked; pulse from parent redraws you; thread to the empty next ring, pulse stops halfway; settle to opening | parent/next fade, camera back to opening framing |

- **Turn:** at 41 s the scale reveal: your figure fanning out into a tree of 14 rings while
  your own copy unwinds (script turn: "long after you've forgotten saying it").
- **Ending:** pulse halts midway to an empty ring on "hear?"; then everything but you fades
  and the camera eases back to the opening framing by 51.8 s. The head's circling period
  divides DUR exactly, so the last frame equals frame one.

## 4. Beat sheet

Key word moments inside the scenes, from `_build/words.json` (narration clock).

| Time (s) | Word | What happens | Beat tone? |
|---|---|---|---|
| 1.90 | voice | echo ripple out of your figure | yes |
| 10.54 | words | twin figure snaps onto yours | yes |
| 12.62 | tone | heads lock in phase, flash | yes |
| 16.10 | learned | pulse from parent lands on you | yes |
| 19.96 | passed | ring0 draws the original story | — |
| 21.44 | people | pulse lands ring1, it redraws + bends | yes |
| 24.20 | received | pulse lands on you (in the chain) | yes |
| 25.90 | traveled | pulse lands next | — |
| 29.26 | familiar | first + last rings flare: drift visible | yes |
| 37.60 | else | your version lands in next | yes |
| 41.60–43.40 | forgotten | you unwind; cascade 2→4→8 rings | yes (42.5) |
| 46.10 | voice | parent pulse redraws you, echo | yes |
| 49.30 | hear | pulse halts halfway to empty ring | — |

The rows marked as beat tones go into `sim.py` as `BEATS` (6 to 12: `(t, strength)` or
`(t, strength, pitch index)`). Each becomes a soft bell tone in the mix. Only mark moments
where something visibly lands: a shape closing, a split, a snap into symmetry.

## 5. Engagement and satisfaction

- **Hook:** frame one: your figure large (ring r=240 px) centred at y 960, between the title
  (clear zone 386–568) and the captions (1348); a bright head already circling, ripple on 1.9 s.
- **Satisfying moments:** twin snapping onto your figure (10.5); heads locking (12.6);
  figures morphing into their familiars along the chain (21–27); first vs last flare (29.3);
  cascade 2→4→8 drawing themselves (41.6–43.9).
- **Rhythm:** intimate (0–17) → widening chain (18–31) → close two-ring exchange (32–40) →
  big fan-out (41–44) → quiet three-ring stack and an unfinished handoff (45–52).
- **Payoff:** the stack of three circles: the old voice above, you, an empty circle below
  with a pulse waiting halfway.
- **Rewatch value:** your figure at frame one is the same one that comes down the chain
  from ring0, already bent through two other people.

## 6. Quality bar

Eased motion everywhere (smoothstep keyframes); figures draw on from a tip, never pop;
240 segments per figure; thin rings 1 px half-width; check at full res.

## 7. Look

Deep black, monochrome. Hierarchy: head/pulse brightest (1.4), phrase body 0.35–1.0 with a
trail behind the head, rings 0.22, threads 0.15, familiar dots 0.1–0.35. Head circles in
DUR/13 ≈ 4.0 s.

## 8. Composition

Camera = (world centre, px per unit, screen centre y). SCALE 0.8 already folded into the px
per unit values below.
- opening 0–3.3: you, 240 px/u, screen y 960 → main by 4.8: 190 px/u, y 760.
- scene 2 (15): centre wy -1.3, 150 px/u, y 760.
- scene 3 (19): centre wy -2.6, 80 px/u, y 800 (rings span 304–1296).
- scene 4 (32): centre wy 1.3, 150 px/u, y 760; collective (42.5): wy 4.0, 95 px/u, y 790.
- scene 5 (45.5): centre wy 0, 150 px/u, y 760; end (51.8): back to opening.

## 9. Technique

`lines(t)` for rings, figures, threads, echoes; `dots(t)` for heads, tips, pulses, familiar
dots. Figures are complex Fourier sums over harmonics -6..7; morph = interpolate
coefficients, normalise to max radius 0.8. Each ring has a keyframed state (alpha, draw
fraction, morph, brightness). ~5k segments/frame, cheap.

## 10. Risks

- Too many rings in the fan → tiny figures: keep tree to 3 generations, fade it fast.
- Morph too subtle to read: α 0.5 per ring in the chain, familiar glows while it pulls.
- Familiar dots read as a second phrase: keep them dotted and much dimmer, never animated.

## 11. Review log

- v1 contact (scenes 1-2): figure too plain and dim; made figures loopier, strokes brighter.
- Strokes beaded at capsule joints (halo sums per capsule). Fixed in sim.py `poly()`:
  sub-pixel chords with intensity x L/(2 hw), curves sampled at 600 points. Smooth now.
- Scene 3 at full res: chain reads; first (scribble) vs last (6-petal rosette) clearly
  different at "familiar". Ring size 80 px/u is small but legible.
- Opening measured on preview: 1.74% lit, motion 0.35 (weak). Echo grid every 0.35 s,
  grow 0.8, repeated on the same grid before DUR so the loop matches: now 2.89%, 1.34.
  Title band clear (0.0%).
- 4.8-10 s was static apart from the head: twin now fades in at 7.4 s ("someone used
  to say") rotating 1.9 rad into the snap at 10.54 s.

- Preview stills: chain's top ring touched the logo mark and the parent sat in the top UI
  at 43.8 s. Chain framing now 78 px/u at y 825; parent + its thread fade out 40.6-41.8
  and return 44.4-45.2 for "that old voice".
- Scene 5 stack framed at 125 px/u, centre -0.3, y 810 so the parent ring clears the logo/top UI.
