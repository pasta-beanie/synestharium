# Visual brief: reel 65

## 1. Concept

- **One line:** a weak periodic shape sits just inside a wall it can never reach; random
  jitter on its outline is what carries its peaks across the wall, and each crossing fires
  a ray.
- **Why it embodies the script:** the rays (impulses) only exist when noise is present,
  and they only carry the shape's rhythm when the noise is the right size. Too little:
  silence. Too much: rays everywhere, no shape. The sweet spot is seen, not told.
- **Visual direction from the topic entry:** none given. Concept is mine.

## 2. The process the viewer should understand

- **Steps:**
  1. A five-lobed shape turns slowly inside a ring. Its lobes come close to the ring but never touch it. Nothing happens outside.
  2. The outline starts to tremble. Where a lobe is nearest the ring, the tremble tips it over, and a ray shoots outward from that spot.
  3. The rays come in five turning arms: the outside now carries the shape of the inside.
  4. More tremble: the outline thrashes, rays fire at every angle, the five arms are gone.
  5. Back to the middle: the arms return. Remove the tremble entirely: the outside goes dark.

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| Shape | the weak signal | a soft five-lobed closed outline with fainter nested copies inside, turning slowly | radius = base + small wave; never reaches the ring by itself |
| Ring | the threshold | one thin, steady circle | never moves |
| Tremble | noise | the shape's outline wrinkling and writhing | its size is set by the dial, nothing else |
| Ray | a nerve impulse | a short bright stroke leaving the ring outward, with a flash where it crossed | fires only where outline crosses ring |
| Dial | amount of noise | a short fine track under the figure with a bright marker; three ticks (none, middle, too much) | marker moves first, the tremble follows |

- **Cause and effect:** the dial marker moves, then the outline trembles more, then rays
  appear, always in that order with a short lag. Each ray starts with a flash exactly on
  the ring at the point the outline pokes through.
- **First showing:** frame one is the shape alone inside the ring, bright, turning. The
  dial is there at zero. Tremble comes next, then the first ray alone.
- **Sound-off test:** a quiet shape can't reach its boundary until it is shaken; a little
  shaking makes the outside echo the shape, a lot of shaking drowns it. Take the shaking
  away and nothing gets out at all.

## 3. Scenes

One continuous shot, fixed camera.

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over |
|---|---|---|---|---|---|
| 1 | 0 to 2.0 | "Imagine a whisper so faint" | the faint signal, silent | shape turning inside ring, dial at zero | |
| 2 | 2.0 to 11.5 | "adding noise actually helps you hear it" + Douglass | the claim: noise makes it heard | dial slides to the middle, outline trembles, five ray arms turn | same shape, same ring |
| 3 | 11.5 to 17.2 | "A weak movement might be too small" | the bare signal falls short | dial back to zero, rays stop, lobes approach the ring and miss | |
| 4 | 17.2 to 24.4 | "Add a little random vibration... when the signal peaks" | crossings happen at the peaks | dial eases up slowly; first single rays, only at lobes, then full arms | |
| 5 | 24.4 to 28.5 | "Add too much" | pattern lost | dial to maximum, outline thrashes, rays at all angles | |
| 6 | 28.5 to 37.7 | "sweet spot... stochastic resonance" | the optimum | dial settles on the middle tick; arms return; at "resonance" an outer echo of the five-lobed shape lights up around the ray tips | |
| 7 | 37.7 to end | "remove every trace of noise" | without noise, nothing | dial to zero, rays and echo die, shape alone as on frame one | equals frame one |

- **Turn:** 24.5, more of the helpful thing destroys what it built.
- **Ending:** loop. Returning is the idea: the last line asks what vanishes without
  noise, and the picture returns to the silent opening. Silent from about 40.3 s, held
  to the dissolve at 41.8 s. Shape rotation is periodic over the reel so the seam matches.

## 4. Beat sheet

| Time (s) | Word | What happens | Beat tone? |
|---|---|---|---|
| 0.0 | Imagine | shape alone, turning | |
| 2.0 | adding | dial starts to slide | |
| about 2.8 | noise / actually | first ray | yes |
| 4.1 | hear it | five arms established | yes |
| 11.5 | (pause) | dial drops to zero, last rays fade | yes (soft) |
| 14.2 | small | lobes visibly short of the ring, silent | |
| 17.2 | Add | dial starts to ease up | |
| about 19 | combined | first lone ray at a lobe | yes |
| 22.5 | peaks | arms fully formed | yes |
| 24.5 | Add too much | dial to max, burst everywhere | yes |
| 28.5 | Under | dial eases back | |
| 30.9 | spot | marker lands on middle tick, arms clean | yes |
| 33.8 | resonance | outer echo shape lights | yes |
| 38.6 | remove | dial falls to zero | |
| about 40 | noise | last ray; silence | yes (soft) |

## 5. Engagement and satisfaction

- **Hook:** frame one is a bright nested five-lobed form turning inside a ring, between
  the title and the captions; by 2.5 s it is throwing rays.
- **Satisfying moments:** first ray leaving exactly at a lobe tip (about 19 s); marker
  clicking onto the middle tick as chaos resolves into five arms (30.9); outer echo
  completing the figure (33.8); everything going quiet (40).
- **Rhythm:** on (2 to 11), off (12 to 17), slow build (17 to 24), overload (24 to 28),
  resolve and hold (29 to 37), off (38 to end).
- **Payoff:** ring with five turning ray arms and the echo outline: the inside shape
  rebuilt outside the wall, by noise.
- **Rewatch value:** the opening and the ending are the same silent frame, but the second
  time you know what is missing.

## 6. Quality bar

As the template. Rays ease out and fade; the dial marker moves on eased curves; the echo
fades in. Check the trembling outline at full res for aliasing.

## 7. Look

Deep black, monochrome. Hierarchy: rays and flashes brightest; shape outline bright;
nested copies and ring mid; dial and echo fine and quiet. Rotation about one lobe spacing
every 8.6 s.

## 8. Composition

Fixed centre (540, 930). Ring radius 200 px (already the 0.64 layout: a 312 px ring
scaled). Rays reach about 310 px from centre, so the figure spans y 620 to 1240: below
the title zone (ends 568) and above the caption band (1348). Dial at y 1285, 220 px wide.
No camera move, so the loop seam is exact.

## 9. Technique

`lines(t)` for outline, nested copies, ring, rays, dial, echo; `dots(t)` for flashes and
the dial marker. Noise is a sum of 40 angular harmonics with drifting phases: a pure
function of t. Ray events are found once at import by stepping the outline at 120 Hz and
recording ring crossings per 3 degree sector with a refractory time. v3 look, default
bloom and motion blur; no trails, fog or HUD (the dial is the only readout and is drawn
in-scene).

## 10. Risks

- Outline tremble too fine to read on a phone: keep the harmonics low (features 8 degrees
  or wider) and the amplitude tens of px at maximum.
- Rays in the "right" state not obviously five-armed: tune the middle noise level so
  crossings away from lobes are rare; check by histogram.
- The dial reading as UI clutter: keep it fine and small, no labels.
- Opening too dim for the check: nested copies give the shape a body.

## 11. Review log

- Sheet 1: figure too small, rays too sparse to read as five arms (4 per second). Ring
  200 to 225 px, sweet-spot noise 12 to 19 px rms, shorter refractory: about 12 to 17 rays
  per second at the sweet spot, lobe alignment 0.6 to 0.8 against 0.15 at maximum noise.
- Sheet 2: nested copies trembled too and turned to clutter. Now only the outer outline
  carries noise; the inner copies stay clean (signal versus signal plus noise). Rays
  longer. Echo pulled in so it clears the dial.
- Full-res stills: at maximum noise the outline folded through the centre; floored.
- Preview: opening measured 1.6% lit; seven nested copies and a heavier outline give 2.7%.
  Title zone 0% lit.
