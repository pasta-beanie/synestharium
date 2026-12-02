# Visual brief: reel 42, Can the Universe Compute Without a Computer?

## 1. Concept

- **One line:** a rippling field only becomes a computer once three things are specified
  around it: where inputs enter, where its state is probed, and a trained readout that
  turns the probed ripples into an answer.
- **Why it embodies the script:** the script's test is "what enters, what changes, and how
  an answer is read". The same field is shown first on its own (just dynamics), then with
  those three parts drawn around it. The answer is computed from the field for real: a
  linear readout trained on simulated input orders, so the pointer never moves by itself.
- **Visual direction from the topic entry:** "Different input histories leave
  distinguishable transient patterns; an explicitly trained readout maps those patterns to
  task outputs." Followed exactly, and so is the entry's code-based brief (white pulses =
  input, silver field = reservoir, fixed probes, trained readout; order task; settle at the
  end). Departure: no text labels on screen ("reservoir analogy"); the captions carry the
  words and the field is drawn as a wave field, which the script itself frames as an
  analogy ("the liquid need not be literal water").

## 2. The process the viewer should understand

1. A field ripples on its own. Nothing is being asked of it.
2. Inputs enter at fixed ports: one pulse (A) or a double pulse (B).
3. Each input sends ripples through the field; the order of inputs leaves a different
   pattern for a while (transient), then fades.
4. Probes sample the field at fixed points; a trained readout combines them and a pointer
   swings to the answer: which input came last.
5. When the field settles, the answer is gone: the information lived in the changing.

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| Field | the reservoir (the "liquid") | ~1,800 silver dots on a hex lattice in a disc (r 250 px), brightness = local wave amplitude | a damped 2-D wave equation; only sources change it |
| Input pulse | what enters | white bead(s) running along a short port line into the disc edge: A = one bead (upper port), B = two beads (lower port) | injects a ripple where it enters |
| Probe | where the state is read | small ring of 14 dots around a centre dot, at 5 fixed points; centre brightness = local energy | samples, never changes the field |
| Readout | the trained answer | lines from each probe to a node under the field; a pointer on a half-arc with two marks: one dot (A last) and two dots (B last) | pointer = tanh(w · probe energies), w fitted on simulated sequences |

- **Cause and effect:** a bead reaches the disc edge, then a ring of ripples leaves that
  exact point a frame later; probes brighten when the ripples reach them; readout lines
  brighten with their probes; the pointer moves only after the probes light.
- **First showing:** field alone (scene 1); ports draw in, then one test bead (scene 2);
  probes grow as rings; readout lines draw from probes to the node, last.
- **Sound-off test:** the same ripples are "just water" until ports, probes and a readout
  are drawn around them; then a different input order makes the pointer point a different
  way. When the field goes still the pointer drifts back to the middle.

## 3. Scenes

3 to 6 scenes. Each scene shows one step or one turn of the idea. Something must carry
over between scenes (an element, a shape, a camera move) so it reads as one story, not a
slideshow. Scenes should look clearly different from each other.

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over / transition |
|---|---|---|---|---|---|
| 1 | 0–8 | "A river follows fluid dynamics … solving a problem." | dynamics alone | the field already alive on frame one: two big wavefronts crossing plus light "rain" ripples everywhere; nothing around the disc | the field (stays put all reel) |
| 2 | 8–16 | "To call something a computation … how an answer is read." | the three things you must specify | rain stops; ports draw in from the left at "enters"; a test bead runs in and its ripple spreads at "changes"; probes grow at "answer"; readout lines and pointer arc draw at "read" | ports, probes, readout stay |
| 3 | 16–33 | "In 2002 … extract information for a task." | the machine runs: input → ripples → probes → answer | field calm; "Inputs perturb": bead A then double bead B enter; at "recurrent" faint links light between neighbouring dots; probes brighten as ripples arrive; at "readouts" the lines light; pointer swings to the B mark at "task" | same rig |
| 4 | 33–47 | "The liquid need not be literal water … settled internal states." | order matters; the answer lives in the transient | swapped order: B then A; pointer swings to the A mark; at "settled" the field goes still, probes dim, pointer drifts back to the middle | same rig, quieter |
| 5 | 47–65.2 | "It does not establish … a computation?" | one rig is not the universe; the open question | readout and probes fade; camera eases out: the disc shrinks and six more ripple fields appear around it, none with ports or probes; at "physical change" one bead enters the centre disc and its probes and readout flicker back for the answer, then fade; camera eases back in, rain resumes, two big pulses fire so the end matches frame one | the disc, back to the opening framing |

- **Turn:** scene 5's zoom out: the rig that looked like a computer is one disc among many
  rippling fields that have no ports or readouts, which is exactly "it does not establish
  that the universe is one enormous computer".
- **Ending:** the readout fades (the question is left open), rain resumes and the same two
  pulses as frame one fire 1 s before the end, so the last frames already look like frame
  one before the assembler's 1.4 s dissolve.

## 4. Beat sheet

Key word moments inside the scenes, from `_build/words.json` (narration clock).

| Time (s) | Word | What happens | Beat tone? |
|---|---|---|---|
| 0.0 | (frame one) | two wavefronts already crossing | |
| 8.3 | "To call" | rain stops, the field starts to clear | |
| 11.28 | "enters" | ports draw in; test bead starts running | |
| 12.0 | "what changes" | test bead hits the disc edge, ripple leaves it | yes (0.8, pitch 0) |
| 13.54 | "answer" | probe rings grow | |
| 14.02 | "read" | readout lines finish drawing into the node; pointer arc appears | yes (0.7, pitch 4) |
| 22.06 | "Inputs" | bead A enters | yes (0.9, pitch 0) |
| 22.56 | "perturb" | double bead B enters | yes (0.9, pitch 2) |
| 23.08 | "recurrent" | links between neighbouring dots fade in | |
| 27.32 | "traces" | probe centres glow with their energy | |
| 29.90 | "readouts" | readout lines light by probe energy | |
| 31.78 | "task" | pointer lands on the B mark | yes (1.0, pitch 5) |
| 33.94 | "liquid" | double bead B enters | yes (0.8, pitch 2) |
| 34.96 | "literal" | bead A enters | yes (0.8, pitch 0) |
| 38.9 | "transient" | pointer lands on the A mark | yes (1.0, pitch 4) |
| 44.78 | "settled" | field goes still, probes dim, pointer drifts to centre | |
| 48.76 | "universe" | camera eases out, six fields appear | yes (0.7, pitch 1) |
| 54.98 | "change" | a bead enters the centre disc | yes (0.8, pitch 0) |
| 56.0 | "answer" | pointer snaps to the A mark | yes (1.0, pitch 5) |
| 64.2 | (end) | the two opening pulses fire again | |

The rows marked as beat tones go into `sim.py` as `BEATS` (6 to 12: `(t, strength)` or
`(t, strength, pitch index)`). Each becomes a soft bell tone in the mix. Only mark moments
where something visibly lands: a shape closing, a split, a snap into symmetry.

## 5. Engagement and satisfaction

The visual should be as satisfying to watch as possible: something people replay.

- **Hook (first 1 to 2 s):** frame one is the whole disc lit by two large circular
  wavefronts (fired 1 s before frame one) crossing at its centre, plus rain ripples: bright,
  already moving. The title band (374–565) sits just above the disc (top edge at 565).
- **Satisfying moments:** (1) 12.0 s a single bead hits the edge and one clean ring opens
  from that exact point; (2) 14.0 s readout lines draw themselves from five probes and meet
  in the node at once; (3) 31.8 s the pointer lands exactly on the two-dot mark that
  matches the last input; (4) 38.9 s the swapped order sends it to the one-dot mark;
  (5) 48.8 s the camera eases out to reveal seven rippling discs; (6) 64 s the opening
  wavefronts return.
- **Rhythm:** busy rain (0–8) → clearing and building the rig (8–16) → calm wait (16–22) →
  inputs and the answer (22–32) → second run (34–39) → stillness (44–47) → the wide view
  (48–54) → one last answer (55–56) → release back to the opening (57–65). Something moves
  every 2–3 s: ripples never fully stop except at "settled", where the stillness is the point.
- **Payoff:** the wide view of many rippling discs with one rig blinking an answer, then
  letting go: computation as something specified around a process, not a property of it.
- **Rewatch value:** the bead shapes (one, two) and the answer marks (one dot, two dots)
  are the same shapes, so on replay the viewer can predict the pointer before it moves.

## 6. Quality bar

- Smooth: 60 fps with motion blur, eased camera and fades (smoothstep), no popping:
  ports and readout lines draw along their length, probe rings grow from radius 0.
- Clean: field dots are small (r 2.4 px) on a regular lattice so ripples read as smooth
  bands without aliasing; check one full-res still.
- Crafted: hierarchy: beads and pointer brightest, probe rings mid, field silver, links
  faintest.

## 7. Look

Deep black, strictly monochrome. Field base at 10% intensity rising to ~100% on
wavefronts; beads and pointer at full white; ports and readout lines 1.5–2 px, links
0.8 px at ~8%. Bloom default. Wave speed ~170 px/s, so a ripple crosses the disc in
about 3 s: slow and fluid.

## 8. Composition

Disc centre (540, 815), radius 250 (the 0.8x layout of a 312 px disc). Ports: two short
lines from x 175 to the disc edge at about ±35° left of centre (y ≈ 680 and 950). Probes:
five fixed points in the right half of the disc. Readout node (540, 1190), pointer arc
radius 70 above it (1120–1190). Caption band 1307–1492 and the bottom 400 px stay clear;
the title band ends at 565, the disc top. Scene 5 eases the camera to 0.42x around
(540, 815) and back; dot radii unchanged.

## 9. Technique

A damped 2-D wave equation on a 128×128 grid covering the disc (sponge beyond the edge),
stepped at 240 Hz, precomputed once for the whole timeline with every scripted source and
cached as frames at 60 fps (`visual/cache/`, ignored by git); `dots(t)` interpolates the
cached frames at the lattice points. Probe features: leaky-integrated local energy
(τ 0.6 s). Readout: ridge regression on 60 simulated two-input sequences (random gap and
timing, held-out 20 for testing), target +1 = B last, −1 = A last; the pointer angle is
tanh of the readout on the live probe features, so it is computed, not animated. Scene 5's
other discs reuse the field at time offsets and rotations. `lines(t)` draws ports, links,
probe-to-node lines and the pointer. Cost: a few thousand dots and lines per frame.

## 10. Risks

- A pretty ripple is not evidence of computation: the rig (ports, probes, readout) is drawn
  explicitly and appears only when the script names it.
- A faked answer: the pointer comes only from the trained readout; report the held-out
  accuracy in the review log, and if a run gives the wrong answer, show it rather than
  forcing it.
- Too many symbols: four elements only, no text; beads and marks share shapes.
- Rain hiding the inputs: rain stops at 8 s and only returns in scene 5.

## 11. Review log

- **Physics:** first build piled up a static offset (displacement kicks with no restoring
  force), so energy never decayed and the readout was at chance (55%). Fixed with zero-mean
  kicks, a weak restoring force and a fixed outer wall.
- **Readout:** 5 probes, one timescale: 61% held-out. 8 probes, two timescales, log-ratio
  features: 77%. 16 probes in two rings, three timescales (0.4, 1.5, 4 s): **94.5%
  held-out** (96% at 1-2 s after the last input, 99% at 2-4 s, 89% at 4-6 s, 94% at 6-8 s).
  On the reel: run 1 (A, then B) → B; run 2 (B, then A) → A; run 3 (A alone) → A. The
  needle wobbles as run 2 fades (39-43 s) before the energy gate centres it at "settled";
  kept, since it is what the readout does. Probes went from 5 to 16, so the rig has 16
  rings and 16 readout lines.
- **Contact sheet 1:** readout lines too bright (a broom over the field) → base 0.06,
  lit by probe energy only after "readouts". Wide view read as flat grey discs (dots pile
  up at 0.42x) → crossfade to every other lattice point during the zoom. Second answer had
  no beat → beats now come from every reveal and input.
- **Stills:** needle points to the two-dot mark at 32 s and the one-dot mark at 38.5 s;
  arc and marks too small at phone size → arc radius 92, mark dots larger; probe rings
  now scale with the camera.
- **Contact sheet 2:** sound-off reads scene by scene: dynamics alone → rig drawn → input,
  ripples, probes, answer → swapped order, other answer → still field, needle centred →
  one disc among many → back to the opening. Opening: 2.0% of frame one lit, motion 1.34
  (passes `check`). End frame matches frame one.
- **Ben, preview 1: brighter and more contrast.** `GAIN = 1.5`; field floor 0.07 → 0.035 with a
  steeper ramp (A0 at the 97th percentile); ports, rings, readout lines, links and arc
  brighter. Frame one now 4.2% lit (was 1.5%); highlights about 60% brighter.
