# Visual brief: reel 25 — When the Pattern Starts Controlling Its Parts

## 1. Concept

- **One line:** 61 fixed oscillators, each turning a hand and nudging its timing toward the others; a readout computed from their hands at every step; the readout is the whole, and it never acts on anything except through the parts themselves.
- **Why it embodies the script:** the shared beat (order parameter) appears out of mutual nudging, then is shown to be nothing but the hands summed. The perturbation shows both directions at once: the collective pulls the stray hand back, and the stray hand moves the collective.
- **Visual direction from the topic entry:** "Fixed-position phase oscillators create a collective rhythm. Derive its order parameter from the oscillators at every step; perturb one oscillator and show both its return and the resulting collective shift. Never introduce a hidden master clock." Followed fully. Departure: the readout is a phase circle (each oscillator's phase as a dot on one ring, arrow to their centroid), not an inset of vector chains: it reads at phone size, and the dot-per-oscillator mapping makes "the readout is the parts" literal.

## 2. The process the viewer should understand

- **Steps:** 1. Each node has its own rhythm (a hand turning at its own speed). 2. Each nudges its timing toward the others; the hands fall into one beat. 3. Collect every hand's direction onto one ring: their average is an arrow, the shared beat. 4. Knock one hand off: it is pulled back, and the arrow wobbles too, because it is made of that hand. 5. Remove the arrow: the field keeps beating. There was never a conductor.
- **Visual vocabulary:**

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| node + hand | one oscillator | dim fixed point, a short line of dots, bright tip; tip flares when it passes 12 o'clock (its "beat") | Kuramoto: dθ = ω_i + K·R·sin(ψ − θ_i), positions never move |
| phase dot | the same oscillator's phase, read out | small dot on a thin ring above the field, at the hand's angle | pure readout, θ_i placed on the ring |
| arrow | order parameter Z = mean(e^{iθ}) | line of dots from ring centre to the centroid of the phase dots; length = coherence | recomputed from current θ every frame, never integrated |
| halo | the oscillator under perturbation | thin dotted circle around one node | marks node 0-adjacent node in scenes 1 and 5 |
| stream | the direction of influence (scene 4 only) | tiny travelling dots along straight paths node↔ring | decorative transport of the same dots, no dynamics |

- **Cause and effect:** a hand's angle always equals its phase dot's angle (same clock convention), so moving a hand visibly moves its dot, which visibly moves the arrow. Coupling ramp is followed within ~1 s by hands aligning. The kick hits the hand first; the dot and arrow respond on the same frame; the hand returns over ~1.5 s.
- **First showing:** three hands alone, zoomed in, drifting apart (scene 2) before 61 appear. Phase dots fly one by one from tips to the ring before the arrow grows. Halo appears 0.5 s before the kick.
- **Sound-off test:** separate turning hands fall into step; their directions are gathered onto a ring and averaged into an arrow. One hand is knocked out, gets pulled back, the arrow wobbles with it, then the arrow dissolves back into the hands and the beat goes on without it.

## 3. Scenes (v2: six distinct looks, one vocabulary)

v2 vocabulary: **hand** (node, hand, bright tip, fading tip trail), **link** (a small copy of a hand), **chain** = links laid tip to tail, its end is the order parameter Z (length = coherence, direction = collective phase), **halo**, **beat pulse** (a dot that leaves a hand when its tip passes 12 o'clock and travels to the centre; an expanding ring of dots leaves the chain when the chain passes 12). The phase-dot ring and streams of v1 are gone.

| # | Time (s) | Script lines | Idea it shows | On screen (look) | Carries over / transition |
|---|---|---|---|---|---|
| 1 | 0–6.5 | "no leader… back into time" | a leaderless beat corrects a stray | MACRO: camera ×3.6 on the haloed hand and its neighbours, big sweeping trails turning together; kick on "wandering", hand swings back; camera pulls out to the whole hex field by "time" | field fades 5.8–7.0 |
| 2 | 7–19.8 | "field of oscillators… shared beat" | locking from mutual nudging | LONG EXPOSURE: trails 0.6 s long, so drift looks like scribbles; 3 hands → 61; coupling ramps; trails comb into identical parallel arcs, unison flare on "beat" | field stays |
| 3 | 19.8–33.5 | "Haken… order parameters… timing and strength" | the whole is a sum of the parts | CHAIN: field dims; a faint ring (max reach) draws around the centre; from "behaviour" each hand sends a link that flies in and attaches tip to tail; the chain grows straight and long because the hands agree; flare on "timing", ring brightens on "strength" | chain stays as the field rearranges |
| 4 | 33.5–44.5 | "parts create… circular causality" | two directions of dependence | MANDALA: hands glide from hex into a circle around the chain; faint spokes; every beat each hand sends a pulse inward (contracting ring of dots) that lands on the chain ("parts create"); chain sends expanding rings outward ("in turn"); both alternate on "circular causality" | ring layout stays |
| 5 | 44.5–54 | "Knock one beat off… beats themselves" | reciprocal perturbation | CLOSE-UP: camera ×1.6 between the haloed hand and the centre; kick on "off"; its inward pulse now arrives late, out of the ring; chain tip draws its deviation (×8) as a small loop; hand back on "pulls it back"; loop pulses on "shifts slightly" | camera eases out |
| 6 | 54–64.2 | "No conductor… shape you?" | no conductor | EMPTY CENTRE: chain breaks into its links, which fly back into their hands (reverse of scene 3); spokes fade; the circle of hands keeps beating, inward pulses still meet at an empty centre; flare on "shape"; settle | end |

- **Turn:** scene 6, the chain (the apparent conductor) flies apart into the hands, and the beat continues, its pulses converging on nothing.
- **Ending:** circle of hands, empty centre, contracting pulses dimming; last 2 s settle.

## 4. Beat sheet

| Time (s) | Word | What happens |
|---|---|---|
| 0.0 | The | macro, hands sweeping together |
| 3.6 | wandering | kick |
| 4.9 | time | back in step, camera out |
| 7.1 | Picture | three hands, long trails |
| 9.9–12.5 | Each … others | 58 more grow outward, camera pulls back |
| 10.8–16.4 | nudges → | coupling ramps |
| 17.9 | beat | trails combed, unison flare |
| 19.9–21.5 | In the 1970s | field dims, reach-ring draws |
| 25.8–28.6 | behaviour … order | links fly in, chain grows |
| 30.3 / 31.0 | timing / strength | chain tip flare / reach-ring brightens |
| 32.6–34.2 | (pause) → The parts | hex glides into circle |
| 34.2 | parts | inward pulses on |
| 37.3 | turn | outward rings on |
| 42.0 | circular | both |
| 44.5 | — | camera in, halo |
| 45.5 | off | kick |
| 47.0 | pulls | hand back |
| 49.5 | shifts | trace pulse |
| 54.1 | No | chain breaks, links fly home |
| 60.7 | shape | unison flare |
| 62.2 | — | settle |

## 5. Engagement and satisfaction

- **Hook:** frame one is 61 hands already turning in unison, tips flaring together; within 3.5 s one is knocked out and visibly hauled back.
- **Satisfying moments:** unison flare when the field locks (17.9 s); phase dots streaming onto the ring and clustering (25.8–28.4 s); the arrow springing out to their centroid (28.6 s); the stray hand swinging back into line (47 s); the dots raining back into the hands as the readout dissolves (54–56 s).
- **Rhythm:** tension in the drifting hands (7–14 s), release at lock (18 s); calm measurement (20–33 s); loop of streams (34–44 s); renewed tension at the kick (45 s), release (48 s); dissolution and calm (54–64 s). The constant rotation and beat flares keep every stretch moving.
- **Payoff:** the arrow dissolving into the hands while the beat continues.
- **Rewatch value:** the haloed node in scene 1 is the same node kicked in scene 5; the arrow in scene 3 always points where the field's hands point.

## 6. Quality bar

60 fps, all transitions eased (smoothstep), the kick applied as a 0.25 s torque pulse, not a one-frame jump. Lines are dense dot chains (1.4 px spacing at full res) so they read as continuous anti-aliased strokes.

## 7. Look

Black, pure grey. Hands mid-grey (0.5), tips bright (1.0 on beat flare, 0.6 otherwise), nodes dim (0.25), ring very dim (0.18), arrow brightest steady element. Rotation ~0.4 turns/s.

## 8. Composition

Field: hex disc centred (540, 880), radius ~290 → y 590–1170, clear of captions (1329–1470) and bottom UI (1520). Readout ring centred (540, 420), radius 125 → y 295–545, below the 250 px top UI. Scene 2 zooms ×2.4 around the field centre.

## 9. Technique

`sim.py`: Kuramoto mean-field, N=61 hex nodes, ω ~ N(2π·0.4, 0.5) rad/s seeded, RK4 with dt = 1/240, precomputed for two runs (scene 1 locked run; main run 7–64.2 s with K(t) schedule and kick) and stored, θ(t) linearly interpolated. Z recomputed from θ at every RK substep and every frame. Diagnostic: mean-field form vs pairwise sum agree to 1e-12; K=0 gives independent drift. `dots(t)` returns dot chains for hands, ring, arrow, phase dots, streams, halo. `render.py` reused from reel 21.

## 10. Risks

- Arrow reads as a controller: it only appears after the hands lock, it is visibly built from the phase dots, and it dissolves while nothing changes.
- The collective shift from one kick is ~3 % of the arrow: shown as a trace magnified ×8 around the expected path; the hands and dots are never magnified. Ben should know the trace is magnified (no on-screen label in this renderer).
- 61 streams would clutter: only 12.
- Global coupling: not presented as local waves; positions are fixed and do not interact spatially.

## 11. Review log

- **Pass 1 (scenes 1–2):** lock and hook kick read clearly. Hands looked like static ticks in stills → added 14-sample fading tip trails (motion reads in every frame). Slowed coupling ramp (KMAX 3.0→2.4, ramp ends 1.5 s before "beat") so lock lands on "shared beat" (R 0.85 at 16 s, 0.97 at 17 s). Kick increased to 2.95 rad so the return is legible; scene-5 kick moved to "off" (45.6 s) so the hand is back on "pulls it back" (dev < 0.05 rad at 47.0 s).
- **Pass 2 (all scenes):** magnified trace drew a large circle (deviation measured in the fixed frame while the arrow rotates) → measured in the co-rotating frame of a no-kick reference run, now a small loop at the arrow tip. Phase dots, streams and halo too faint at phone size → brightened/enlarged. Sound-off test: passes scene by scene; streams in scene 4 remain the least self-explanatory element.
- Diagnostic: mean-field vs pairwise coupling forms agree to 4e-16.
- **v2 (Ben: "more satisfying, multiple scenes"):** v1 kept one layout (hex + small ring) for 64 s, so scenes blurred together. Rebuilt as six distinct looks with one vocabulary: macro hook (×3.6), long-exposure lock (0.65 s trails comb into parallel arcs), chain of links built tip to tail (the order parameter as a literal sum), hex → mandala circle with spokes and inward/outward beat pulses, close-up kick (×1.38) where the knocked link visibly bends the chain, empty centre with pulses converging on nothing. Phase-dot ring and streams removed. Contact sheet + stills at 27.8 / 36.4 / 46.3 s checked; scene-5 zoom reduced from 1.6 so the circle mostly stays in frame.
- **v2.1 (Ben: "make the big clock hand straight"):** the chain was drawn as the literal cumulative sum, so per-oscillator phase lags made it crooked. Attached links are now drawn evenly spaced on a straight line from the centre to the true summed endpoint (length and direction unchanged = N·SEG·Z). Links in flight travel straight to the current tip (no curved arcs).
