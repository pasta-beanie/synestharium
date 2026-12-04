# Visual brief: reel <N>

Fill in every section before writing render code. The goal is conceptual depth: a viewer
watching with the sound off should come away understanding the process the reel is about,
intuitively, from what they saw. Be concrete: name shapes, positions, times.

## 1. Concept

- **One line:** movement writes a field; the field changes the next movement.
- **Why it embodies the script:** the explorer has no map. Its only memory is what its past
  movement left on the ground, and it reads that on the spot. Remove the contrast in that
  record (coat everything) and the same rule stops working.
- **Visual direction from the topic entry:** "An exploring filament deposits a persistent
  field that genuinely changes its next movement. Compare identical environments with usable
  traces and an already coated substrate; use the same local navigation rule in both."
  Followed fully, plus the entry's code-based brief (vocabulary, Y fork, paired U-arenas,
  front withdrawn to reveal the field). Departures: no on-screen text labels (the renderer
  has none); "39/40" shown as an abstract tally of 40 marks split 39:1, not as 40 simulated
  organisms. Model is a minimal navigation analogy, not a Physarum model.

## 2. The process the viewer should understand

- **The process in plain steps:**
  1. A tip moves and leaves a faint stippled trail exactly where it has been.
  2. When the tip meets its own trail it turns toward unmarked ground.
  3. At a fork with one arm pre-marked, it takes the unmarked arm.
  4. Two identical U-traps, same rule: with its own readable trail it works its way out;
     on ground already coated everywhere, it keeps circling at the wall.
  5. Hide the tip: the trail alone holds the history, and it is what steers the next move.
- **Visual vocabulary:**

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| tip / front | the exploring slime mould | bright filament head with a short bright body | moves by the local score only |
| trail | deposited slime (the memory) | dim silver stipple, persistent | written under the tip, never fades |
| walls | obstacles (Y-maze, U-trap) | thin static lines, ~40% | tip cannot cross |
| food | attractant | soft pulsing glow of small dots | pulls the tip weakly |

- **Cause and effect:** the turn happens at the trail edge, on screen. At the fork and in
  scene 4, three short probe lines appear ahead of the tip, dim on marked ground, bright
  on unmarked; the tip follows the bright one on the next beat.
- **First showing:** tip + trail alone in an open round arena (0–13 s); walls and food
  arrive with the Y-maze; probes first at the fork; the coated arena last.
- **Sound-off test:** a crawling line avoids where it has already been, and picks the
  unmarked path at a fork. When the ground is marked everywhere, the same line gets stuck;
  the marks on the floor were doing the remembering.

## 3. Scenes

World: four arenas in a 2x2 grid (world px). A1 open round arena (-280,-230) R 200;
Y-maze box (-280, 230); U-trap with own trail (280,-230); U-trap pre-coated (280, 230).
The camera visits them in turn; the last scene pulls back to show all four records at once.

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over / transition |
|---|---|---|---|---|---|
| 1 | 0–13.6 | leaves its memory on the floor… avoid that marked ground | movement writes a trail; the trail turns the tip | A1: tip crawling, trail already 4 s long; on "avoid" it meets its trail and veers off | camera glides down to the Y-maze |
| 2 | 13.6–24.8 | two routes to food… one was marked… 39 of 40 took the unmarked route | choice by the record | Y walls draw, food glows at both arm ends; left arm fills with stipple on "marked"; tip comes up the stem, probes at the fork, takes the right arm; 40-mark tally splits 39:1 | camera rises to the right column |
| 3 | 24.8–36.5 | coating the ground… U-shaped trap… lost the power to distinguish | same rule, no usable contrast | two identical U-traps stacked; lower one fills with uniform stipple on "Coating"; both tips start together; upper works along the wall and out to the food on "unexplored"; lower keeps circling at the wall | camera closes on the upper arena |
| 4 | 36.5–46.8 | no conscious recollection… past movement changed the environment… guided the next move | the field alone carries the history | tip fades out: only walls + trail; trail swells on "changed the environment"; tip returns, three probes read the trail, it moves along the brightest probe on "next move" | pull back |
| 5 | 46.8–56.7 | the record was outside the organism… lives outside you? | the record, everywhere | overview of all four arenas, every trail still there, tips tiny; final 2 s ease back to A1 framing | dissolves into frame one |

- **Turn:** scene 3, the coated arena: the rule that just worked stops working, and the
  only thing that changed is the ground.
- **Ending:** overview holds on the question, then eases back to the A1 opening framing;
  the assembler dissolves into frame one (A1 with a shorter trail) — a clean seam.

## 4. Beat sheet

| Time (s) | Word | What happens | Beat tone? |
|---|---|---|---|
| 1.96 | memory | trail flashes under the tip | yes |
| 8.74 | deposits | trail brightens as it is laid | — |
| 10.78 | avoid | tip meets its trail and veers | yes |
| 13.96 | 2012 | Y-maze walls draw | yes |
| 19.24 | marked | left arm fills with stipple | yes |
| 23.16 | unmarked | tip takes the right arm | yes |
| 23.60 | route | tally 39:1 lands | — |
| 25.98 | ground | lower U arena coated | yes |
| 33.9–35.0 | unexplored | upper tip clears the U, reaches food | yes (35.0) |
| 37.5 | conscious | tip withdraws, trail alone | yes |
| 41.82 | changed | trail swells | — |
| 45.08 | next move | tip returns and moves on the bright probe | yes |
| 48.08 | outside | pull back to all four records | yes |

## 5. Engagement and satisfaction

- **Hook:** A1 at 1.5x, centred y 960 (span 660–1260, clear of title zone and captions):
  bright tip already crawling with a 4 s trail behind it; flash on "memory".
- **Satisfying moments:** veer at the trail edge (10.8); left arm flooding with stipple and
  the decisive right turn (19.2–23.2); upper tip sliding out of the U while the lower
  circles (33–35); tip vanishing to leave a complete drawing of its history (37.5).
- **Rhythm:** calm crawl → crisp fork → tense split-screen → quiet reveal → wide release.
- **Payoff:** four arenas, four records, all made by the same rule.
- **Rewatch value:** the overview shows the coated arena's lone scribble knotted at the wall.

## 6. Quality bar

Precomputed sims at ~45 steps/s screen time, interpolated between steps; tip body drawn
with sub-pixel capsules (reel 48 `poly()`); stipple deterministic (seeded jitter per step).

## 7. Look

Black. Tip 1.5, tip body 0.9 fading, trail stipple 0.12–0.25 per dot (accumulates where
revisited), walls 0.4, food 0.5 pulsing, probes 0.3–0.9.

## 8. Composition

Camera (world centre, zoom, screen y): A1 opening 1.5 @ 960 → 1.7 @ 800 by 4.8 s; Y 1.6 @
800; U column 1.0 @ 810 (370–1250); upper U 1.7 @ 800; overview 0.9 @ 800; back to A1 1.5 @ 960.

## 9. Technique

`model.py`: grid field M (3 px cells), probe 7 headings at 16 px, score = persistence
cos(dθ) + food pull cos(heading to food) - wM·M/(M+K) + noise, walls reject; saturating
sense, so a coated floor (M=8) gives no usable contrast. Sims precomputed at import; frames
read paths. Trail = 2 seeded jittered dots per step (additive). Same rule and seed in both
U arenas.

## 10. Risks

- Contrast must be real, not chosen: seed sweep (20 seeds, U 140x60, wF 1.0, wM 6,
  deposit 1.0, sigma 7, persist 0.6, noise 0.3): own trail escaped 20/20 (median 339
  steps); coated 0/20 within 2500 steps. Shown seed is typical of that.
- Avoid implying slime is a wall: the tip does cross its trail when it has to.
- Tally could read as clutter: keep it small, under the Y, brief.

## 11. Review log

- Model check before building: U-trap 20 seeds, own trail 20/20 escape vs coated 0/20;
  Y-maze with left arm marked 40/40 right, unmarked control 17 R / 23 L.
- Y-maze needed an even upward pull (same for both arms) or the tip dithered in the stem.
- U arena box shrunk to 340x260 around the U so the trap reads at phone size.
- Arenas out of focus dim to 0.3 (coated arena to 0.08 behind scene 4's caption area).
- Opening measured weak (0.76% lit, motion 0.12): A1 trail pre-laid 16 s, denser (3 dots
  per step) and brighter, tip crawls 2.2x until the title clears (and again into the loop):
  now 2.9% lit. Title band clear.
- Trail look unified across arenas (0.24, 3 dots/step); coat stays dimmer (0.16).
- 37.8-41.8 s was near static: slow push-in on the trail (2.5 -> 2.85).
