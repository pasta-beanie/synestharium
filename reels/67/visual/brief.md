# Visual brief: reel 67

## 1. Concept

- **One line:** every point of a memory keeps its place, but the two kinds of feeling attached to the points decay at different rates each time time passes over them.
- **Why it embodies the script:** the fading affect bias is a difference in decay rate. The figure starts harsh (mostly unpleasant marks), time sweeps over it, the harsh marks die quickly, the soft ones barely change, and the same figure ends up looking warm. The structure (what you remember) never fades; only the charge (what you feel) does.
- **Visual direction from the topic entry:** none given. This concept is mine.

## 2. The process the viewer should understand

- **The process in plain steps:**
  1. A chapter of life is a disc of moments. Most carry a harsh mark, some a soft glow.
  2. Time passes over it as a ring, again and again.
  3. Each pass, the harsh marks lose a lot, the glows lose a little.
  4. Every moment is still there as a point, but only the glows can still be felt, and they form a pattern that was hidden at the start.

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| Core dot + faint ring tracks | the memory itself (facts) | 127 small crisp dots on 6 concentric rings, thin guide circles | never fades; rings counter-rotate slowly |
| Cross | unpleasant feeling attached to a moment | small sharp X on the dot, flickering | loses 40% each time the time ring passes |
| Orb | pleasant feeling attached to a moment | soft round glow on the dot, breathing slowly | loses 5% each time the time ring passes |
| Time ring | time passing | thin bright circle expanding from the centre | sweeps outward; marks dim exactly as it crosses them |

- **Cause and effect:** a mark dims at the instant the time ring crosses its radius, so dimming spreads outward with the ring. Same ring, two visibly different losses.
- **First showing:** frame one is the whole disc, crosses dominant. The marks are shown as separate from the dots at "feelings attached" (marks swell, dots stay). The time ring first appears alone at "over time".
- **Sound-off test:** a harsh flickering disc is swept by rings; the sharp marks vanish fast while the soft glows stay and bloom into a six-fold flower. The dots where the crosses were are still there, cold.

## 3. Scenes

One continuous shot, fixed framing.

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over |
|---|---|---|---|---|---|
| 1 | 0 to 8.7 | lonely apartment / one more evening | the chapter as it was lived: mostly harsh | full disc, crosses flicker and flash on "lonely", orbs swell on "evening" | |
| 2 | 8.7 to 18.3 | Walker studied feelings over time | feelings are attached to memories; time arrives | dots ripple, marks swell apart from dots, first time ring | same disc |
| 3 | 18.3 to 25.3 | unpleasant faded faster / fading affect bias | unequal decay | seven more rings, crosses collapse, orbs hold | same disc |
| 4 | 26.6 to 33.2 | remember the loneliness / warmth feels closer | remembered vs felt | cold dots ripple crisply; orbs grow and brighten into the flower | same disc |
| 5 | 34.5 to end | which can you still feel | the question | orbs breathe on "feel", cold dots tick on "remember", hold | dissolves to frame one |

- **Turn:** at 26.6 the crosses are gone and the hidden six-fold pattern of orbs is suddenly the whole picture.
- **Ending:** hold from about 40.0. Loop: geometry at the end equals frame one (ring rotations are multiples of the symmetry), so the dissolve only restores the faded charge, which is the act of missing it: going back.

## 4. Beat sheet

| Time (s) | Word | What happens | Beat tone? |
|---|---|---|---|
| 1.26 | lonely | crosses flash outward from the centre | yes |
| 6.18 | evening | orbs swell softly | yes |
| 9.2 | (Psychologist) | core dots ripple | no |
| 13.46 | feelings | marks swell away from the dots and settle | yes |
| 15.82 | over (time) | first time ring | yes |
| 18.46 | average | ring 2 | yes |
| 19.4 to 24.2 | unpleasant ... fading | rings 3 to 8, about one a second | yes (4 of them) |
| 28.16 | loneliness | cold dots ripple, crisp, no glow | yes |
| 30.28 | warmth | orbs grow and brighten from the centre out | yes |
| 37.52 | feel | orbs breathe once | yes |
| 39.28 | remember | cold dots tick once | yes |

## 5. Engagement and satisfaction

- **Hook:** a full flickering disc of 127 marks, rings already counter-rotating, crosses flashing in a wave at 1.3 s.
- **Satisfying moments:** each ring sweep dimming marks as it passes (15.8 to 25); the hidden flower appearing as the crosses die (about 24 to 26); the orbs blooming at "warmth" (30.3).
- **Rhythm:** agitated flicker at the start, a clock-like run of sweeps in the middle, calm at the end. The flicker stopping is itself the release.
- **Payoff:** a calm six-fold flower of glows in a field of cold points.
- **Rewatch value:** the flower is there from frame one, hidden under the crosses.

## 6. Quality bar

60 fps, eased changes, marks dim smoothly over about 0.3 s as the ring crosses. Fine crosses and guide circles checked at full resolution.

## 7. Look

Deep black, monochrome. Hierarchy: guide circles faintest, core dots small and crisp, crosses thin and sharp, orbs the only soft wide glow, time ring thin and bright. Fullest frame is the opening; brightest points are the orbs after 30 s.

## 8. Composition

Focal point (540, 930), disc radius about 300 px (a 470 px layout drawn at 0.64). Spans y 630 to 1230: clear of the title band and its margins (ends 568) and of the caption band (starts 1348). Fixed framing for the whole reel, so the end matches frame one.

## 9. Technique

Shared renderer, v3 look. dots(t) for core dots and orbs, lines(t) for crosses, guide circles and the time ring. No trails (nothing travels fast enough to need a history), bloom on: it is what separates orb from cross. About 127 dots and 900 short segments a frame.

## 10. Risks

- Cross and orb too alike in monochrome: crosses are thin lines with no glow and flicker; orbs are round, wide and steady.
- "Only the bad fades" would overstate the finding: orbs visibly lose a little on every pass too.
- Slow rotation alone would read static: flicker, sweeps and ripples keep every stretch changing.

## 11. Review log

- Contact sheet 1: the process read clearly, but the orbs dimmed almost as much as the crosses by 26 s, which hid the difference in decay and overstated the fading of pleasant feelings. Raised the orbs' starting brightness and softened their loss curve so they stay clearly lit after the eighth ring; the bloom at "warmth" now reaches the outer ring before "closer" ends.
