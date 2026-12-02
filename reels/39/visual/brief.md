# Visual brief: reel 39, Can a Machine Develop a Survival Instinct?

## 1. Concept

- **One line:** a number orbits inside a safe band; whenever it escapes, the machine
  reshuffles its own couplings at random until it stays in. Nothing else is inside.
- **Why it embodies the script:** the whole "survival" behaviour comes from one dumb rule
  (out of range → change settings), and the viewer sees every part of it, including the
  empty centre where a "someone" would be. During the struggle it looks like panic; the
  mechanism stays the same and the centre stays empty.
- **Visual direction from the topic entry:** "A geometric regulator changes its couplings
  after threshold failures; apparent self-preservation emerges from the update rule."
  Followed closely: polygon = regulator, threads = couplings, twin circles = permitted
  range, reshuffle on threshold failure. Departure: the variable is drawn as a polar trace
  (angle = time, radius = value), so its history is always visible as a ring, and the end
  uses two identical regulators running in sync, rather than one regulator beside an empty
  outline, because "what would separate them?" reads without sound when nothing visibly
  does. The empty outline survives as the empty circle at each regulator's centre.

## 2. The process the viewer should understand

- **The process in plain steps:**
  1. One number has to stay between two limits.
  2. Knocks from outside push it toward the edge.
  3. If it crosses, a pulse runs back into the machine and its couplings are reshuffled at
     random.
  4. It repeats until a shuffle happens to hold the number inside. That's all the
     "survival" there is.

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| dot + trace | the essential variable and its history | bright dot sweeping round clockwise (one turn ≈ 6 s), fading 1 px trail behind it; radius = value | moves only by the dynamics + kicks |
| band | the safe range | two thin concentric grey circles (dashed outer when idle) | fixed; flares where it's crossed |
| regulator | the machine's internal settings | hexagon of 6 nodes, 9 threads; thread brightness = coupling weight; a spoke from node 0 to the dot | rotates with the sweep; threads change only on a crossing |
| kick | outside disturbance | small grey grain flying in from beyond the band with a short tail | hits the dot, dot jumps |
| empty centre | where a "someone" would be | thin faint circle in the middle of the hexagon | never fills, never changes |

- **Cause and effect:** kick grain hits → the dot jumps outward (same frame). Dot crosses
  band → band flares at that point → a bright pulse runs down the spoke into node 0
  (≈0.3 s) → it spreads along the threads → threads cross-fade to new brightness (≈0.4 s)
  → the dot's motion visibly changes (calms or keeps swinging). Effect always follows its
  cause by a beat.
- **First showing:** dot + trace + band alone first (scenes 1–2); the regulator draws
  itself in scene 3, thread by thread; the empty centre is drawn last, alone, on "inside"
  (scene 4).
- **Sound-off test:** something is kept inside a ring; when it escapes, a signal goes back
  into a small machine that rearranges itself, again and again, until the thing stays put.
  Even when it thrashes like it's panicking, the machine is just reshuffling, its centre
  is empty, and two copies of it behave exactly alike.

## 3. Scenes

3 to 6 scenes. Each scene shows one step or one turn of the idea. Something must carry
over between scenes (an element, a shape, a camera move) so it reads as one story, not a
slideshow. Scenes should look clearly different from each other.

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over / transition |
|---|---|---|---|---|---|
| 1 | 0–5.9 | "A machine can protect… fearing death" | something keeps itself inside a limit | dot already sweeping with a full ring of trace; a kick hits at 1.1 s, the dot is flung to the outer circle, then sinks back to the middle by "death" | dot, trace, band carry into all scenes |
| 2 | 6.0–19.2 | robot, charger, "only a number kept above a limit" | it's just one number kept above a line | outer circle dims, inner circle brightens; the dot drains steadily inward and jumps back outward just before the inner line (twice: ~8.4 "dies", ~16.8 "above"), drawing a sawtooth crown; at "Inside" 14.5 everything but dot and inner circle dims | the sawtooth crown is the trace, which keeps fading out into scene 3 |
| 3 | 19.3–38.7 | Ashby, "drifts out… at random… safe again" | ultrastability: cross → reshuffle until stable | the hexagon draws itself ("Design for a Brain"), threads appear one by one, spoke connects to the dot ("Ashby"); the dot starts swinging wider; it crosses at "range" 30.7 → pulse → reshuffle; still swinging; crosses again ~34.4 "at random" → reshuffle → swing dies away to a calm circle by "safe again" 36.8 | regulator is now part of the machine for the rest of the reel |
| 4 | 38.8–56.7 | "keeps running… anything inside wants to… the unsettling part is us… struggle… fear… evidence" | the mechanism explains the behaviour; whatever we read into it isn't visible | slight pull-back; kicks arrive and are absorbed without crossing (keeps running). On "inside" 43.7 the empty circle draws at the hexagon's centre. On "struggle" 50.9 a burst of kicks: rapid crossings, three reshuffles, the hexagon deforms hard, looks like panic; on "evidence" 54.8 it has quietened, the centre still empty | the regulator, now with its empty centre |
| 5 | 56.8–64.3 | "What would separate… wants to live?" | two identical machines; nothing visible separates them | the regulator rises and shrinks; an identical twin draws itself below it and joins in sync (same kicks, same reshuffles at "machine" 60.1); both settle, slower and dimmer, from 62.3 | final hold, settling |

- **Turn:** scene 4's struggle at "struggle to stay alive": the most dramatic motion in the
  reel, which reads as fear, while the empty centre, drawn just before, stays empty
  through it. Then scene 5 doubles the machine: "the same thing seen twice".
- **Ending:** two identical regulators side by side, both calm, both centres empty. The
  question stays open; motion slows to a near-still orbit over the last 2 s.

## 4. Beat sheet

Key word moments inside the scenes, from `_build/words.json` (narration clock).

| Time (s) | Word | What happens |
|---|---|---|
| 0.0 | (frame 1) | dot mid-sweep, full trace ring, kick grain already flying in |
| 1.10 | protect | kick hits, dot flung outward, stops just short of the outer circle |
| 3.76 | death | dot back at mid-band, calm |
| 8.40 | battery | drain reaches the inner line → snaps back outward (recharge 1) |
| 14.54 | Inside | outer circle + trail dim; only dot and inner limit stay bright |
| 17.22 | limit | inner circle brightens; recharge 2 just above it |
| 20.90 | design | hexagon nodes draw themselves; threads follow one by one |
| 25.14 | Ashby | spoke connects node 0 to the dot: the circuit is complete |
| 30.74 | range | first crossing → band flare → pulse → reshuffle 1 |
| 34.54 | random | second crossing → reshuffle 2 |
| 36.76 | safe | swing has died away; calm circle |
| 43.72 | inside | empty circle draws at the hexagon's centre |
| 50.94 | struggle | burst of kicks; crossings + reshuffles at ~51.2, 52.2, 53.4 |
| 54.78 | evidence | quiet again; centre still empty |
| 57.54 | separate | regulator rises, twin draws below |
| 60.10 | machine | shared kick → both reshuffle identically |
| 62.3–64.3 | (settle) | both slow and dim slightly |

## 5. Engagement and satisfaction

The visual should be as satisfying to watch as possible: something people replay.

- **Hook:** frame 1 has the sweeping dot, a full ring of trail and an incoming grain; the
  hit at 1.1 s flings the dot to the edge: a near-miss in the first second.
- **Satisfying moments:** the sawtooth crown closing round the ring (scene 2); the
  hexagon drawing itself thread by thread and the spoke snapping onto the dot (20.9–25.1);
  the pulse running inward and threads re-weighting (30.7, 34.5); the wild swing
  collapsing into a clean circle at "safe again" (36.8); the twin appearing and locking
  into perfect sync (57.5–60).
- **Rhythm:** calm → near-miss (1 s) → steady drain/recharge pulse (scene 2) → slow build
  of the swing (scene 3) → release into a circle → quiet absorbing (scene 4) → the big
  struggle (51–54) → release → duet, settle. The sweep never stops, so nothing is static.
- **Payoff:** two identical calm machines, both empty at the centre.
- **Rewatch value:** the twin's trace holds a ghost of the struggle too, though it never
  lived it: the same state, so the same history.

## 6. Quality bar

- Smooth: 60 fps, eased motion (no linear starts or stops), no jitter or popping. Elements
  appear by drawing, growing or fading, never by appearing in one frame.
- Clean: anti-aliased lines and points, no flicker or shimmering aliasing on fine detail,
  no banding in glows. Check fine lines at full resolution, not only on the contact sheet.
- Crafted: varied line weights and brightness so the eye has a hierarchy; precise geometry
  where geometry is the point.

## 7. Look

Deep black, strictly monochrome. Brightest: the dot (and the travelling pulse). Mid: trace
head, threads at high weight, band flares. Faint: band circles (~0.35), threads at low
weight (~0.15), empty centre (~0.3). Trace fades linearly over one sweep. Sweep: one turn
per ~6.3 s. Frame never gets brighter than the struggle's flares.

## 8. Composition

Focal point (540, 760) for scenes 1–4: band at radius 300 ± 50 px (full size, so
≈240 ± 40 after 0.8 scale), hexagon radius 120, empty centre radius 28. Kicks enter from
radius ~520. Scene 5: two regulators stacked at 0.64 scale, centres (540, 760 ± 262) before the
0.8 scale. Lowest drawn point ≈ 760 + 0.8·(350) = 1040, well above the caption band
(1329–1470) and the bottom 400 px.

Default scale: lay the scene out at full size, then draw the whole composition at 0.8x
around the focal point (`SCALE = 0.8` in sim.py, positions only, dot radii unchanged).
Ben set this default on reel 33: full-size layouts read too large on the phone.

## 9. Technique

reel 21's `render.py` (instanced dots, additive, filmic tonemap) unchanged except for a
per-reel contact-sheet time list. `sim.py` precomputes the variable v(t) on a 1/240 s grid
at import: designed segments (drain/recharge in scene 2) and a damped oscillator whose
damping is set by the current coupling epoch (unstable epochs grow, the final epoch damps),
plus kick impulses. Reshuffle times = the first band crossing after each unstable epoch
starts, found from the precomputed v, so cause always precedes effect. Thread weights per
epoch from a fixed seed. Lines (circles, threads, spoke, trace) are drawn as dots every
~1.6 px. ~6–8k dots per frame.

## 10. Risks

- Polar trace may read as decoration, not "a number over time": scene 2's sawtooth makes
  it legible (drain, snap back) before anything else is added.
- Reshuffle too subtle: band flare + pulse + node flash + thread crossfade, all on one
  beat; threads change brightness by a lot.
- Struggle reads as heartbeat/face (anthropomorphic): keep it geometric and irregular, no
  rhythmic pulsing, no symmetry.
- Twin scene may feel like a gimmick: the twin draws in with the same vocabulary and
  locks into sync, so it reads as "copy".

## 11. Review log

- Pass 1 (scenes 1–2): band circles looked identical to the trace → band made dashed,
  dimmer, with a local glow near the dot as it approaches the edge; dot enlarged.
- Pass 2 (scene 3): fixed an off-by-one in the epoch table (the "stable" shuffle was
  being skipped). Changing rhythm on a reshuffle now keeps the swing's amplitude, so the
  calm comes from damping and not from a jump. Epoch 1's damping is solved so its first
  crossing lands at 30.3 s ("drifts out of its safe range"). The second crossing is
  caused by a visible kick at 34.25 s. Reshuffles land at 30.3, 34.4, 51.1, 52.4, 53.8
  and 59.9 s.
- Radius soft-saturates (±99 px max) so the struggle never reaches the hexagon.
- Scene 5 changed from side by side to stacked vertically: side by side forced 0.45 scale;
  stacked fits 0.64 and stays above the caption band (lowest point ≈1170 px).
- Kick grains made longer and brighter: they were too small to read as the cause at
  phone size.
- Sound-off check (contact sheet): 1 kick and recovery ✓; 2 sawtooth drain and recharge
  ✓; 3 regulator draws itself, petals grow, cross, pulse, calm circle ✓; 4 absorbed
  kicks, empty centre, struggle with a deformed hexagon ✓; 5 two identical machines ✓.
  The sweep never stops, so no static stretch is longer than 3 s.
