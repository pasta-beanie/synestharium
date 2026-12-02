# Visual brief: reel <N>

Fill in every section before writing render code. The goal is conceptual depth: a viewer
watching with the sound off should come away understanding the process the reel is about,
intuitively, from what they saw. Be concrete: name shapes, positions, times.

# Visual brief: reel 24, Does Your Brain Edit the Present?

## 1. Concept

- **One line:** what you see at a moment is built from what arrives just *after* it.
  Light from the future of a motion flows backwards into the past moment and settles
  there as the percept.
- **Why it embodies the script:** the script says later information constructs an earlier
  moment, and that perception is assembled across overlapping windows, like a film edited
  as it unfolds. The visual makes that backward flow literal as a rule: each "seen" ring is
  assembled from particles drawn out of a short window of the real ring's *future* path.
  Change the future, and the seen past moves.
- **Visual direction from the topic entry:** "A moving silver ring and central flash share
  a position at one exact frame. Replay identical pre-flash motion with different
  post-flash trajectories, then expose the timeline. Preserve stimulus geometry; separate
  any modelled judgement from the stimulus itself." Followed: silver ring, central flash,
  exact alignment, three identical approaches with continue / stop / reverse futures,
  then the timeline. The real ring (solid) and the seen ring (dashed, dimmer) never share a
  look, so stimulus and model stay separate. Departure: Ben's script goes further into
  "overlapping windows" and "a film being edited", so after the experiment the reel zooms
  out to a strip of ring snapshots with overlapping windows sliding along it, and ends on a
  "now" that is always slightly behind the leading edge. Motion is slowed: 80 ms is drawn
  as a visible stretch, never as a claim about real timing.

## 2. The process the viewer should understand

- **The process in plain steps:**
  1. A ring moves; a flash fires inside it, perfectly aligned.
  2. The ring keeps moving for a short window after the flash.
  3. That window's motion flows back to the flash moment and forms the "seen" ring,
     so the seen ring lands where the future pointed (ahead, on the spot, or behind).
  4. This happens continuously: overlapping windows along time, each building a moment
     a little after it happened. What you get is the finished, smooth "now", always a
     touch behind the leading edge.
- **Visual vocabulary:**

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| Ring | the physical moving object | solid silver ring, 46 px radius, ~3 px line, bright | constant velocity; never eased, never displaced |
| Flash | the brief event | small white disk (14 px) at the ring centre, one bright pulse that decays in 0.25 s, leaves a faint pin mark | appears only when its centre equals the ring centre |
| Seen ring | the percept (a model, not the stimulus) | dashed ring, same radius, dimmer, softer | is assembled from window particles; sits where the window's motion averages |
| Window | the ~80 ms after a moment that the brain gathers | a faint band along the ring's path after the flash, bracketed by two short ticks; its sparks fly *backwards* to the flash moment | always starts at the moment it builds and extends forward in time |

- **Cause and effect:** the window lights up on the ring's path *after* the flash, then its
  sparks travel back against the motion to the flash point and the dashed ring condenses
  there. Different futures (three tracks) visibly produce three differently placed seen
  rings from identical pasts.
- **First showing:** ring alone moving (frame 1) → flash added, aligned → seen ring appears
  offset (no explanation yet) → window shown and the backward flow explains it.
- **Sound-off test:** the viewer sees that three identical rings, flashed at the same
  place, end up "seen" in three different places depending on what they did next, because
  the seen ring is built out of the moments after. Then they see that this building runs
  continuously, so the "now" you see is assembled from just-later moments.

## 3. Scenes

3 to 6 scenes. Each scene shows one step or one turn of the idea. Something must carry
over between scenes (an element, a shape, a camera move) so it reads as one story, not a
slideshow. Scenes should look clearly different from each other.

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over / transition |
|---|---|---|---|---|---|
| 1 | 0 – 13.0 | hook, Eagleman & Sejnowski, strange illusion | the stimulus | Ring crossing left→right on one track (y 760), flash fires at centre x 540 on "saw" (3.2), then two more passes, each flashing at centre | ring and track continue into 2 |
| 2 | 13.0 – 20.8 | moving object aligns with flash… different positions | the illusion | One slow pass; flash on "flash" (16.1); on "perceive" the dashed seen ring fades in *ahead* of the flash, while a pin mark stays where the flash was | the pass ends; track splits into three |
| 3 | 20.8 – 34.0 | the following eighty milliseconds… postdiction | the cause: later input builds the earlier moment | Three tracks (y 560/760/960). Identical approaches, one shared flash at x 540. After the flash: continue / stop / reverse. On "following" the window lights after each flash and its sparks fly back; three dashed rings condense ahead / on / behind the pin. On "postdiction" all three click into place | tracks compress into one strip as the camera pulls back |
| 4 | 34.0 – 48.5 | frame by frame… overlapping windows… not instantaneous | many moments, each built late | Turn: pull back. The single track becomes a strip of evenly spaced ring snapshots ("frames") appearing one by one on "frame by frame"; on "overlapping" windows start sliding along the strip, overlapping, each sending sparks back to build a dashed ring a little behind it | the strip keeps scrolling |
| 5 | 48.5 – 71.2 | finished composition… not a photograph… film edited… how much is past? | the hidden assembly; the late present | Scaffolding (snapshots, windows) fades on "without noticing"; only one smooth dashed ring is left gliding. "photograph": a single snapshot freezes and fades. "film being edited": snapshots return as a scrolling strip, windows working at the right edge, the dashed "now" ring trailing just behind the solid leading ring. Final question: gap stays open; everything slows and dims for the last 2 s | settles to a slow dim glide |

- **Turn:** scene 4's pull-back: what was one experiment becomes a continuous process,
  every moment built by the window after it. Matches "Rather than experiencing reality
  frame by frame".
- **Ending:** a solid ring leading, its dashed "now" a short gap behind, both gliding
  slowly and dimming; the gap is the open question. Last 2 s: no new events.

## 4. Beat sheet

Key word moments inside the scenes, from `_build/words.json` (narration clock).

| Time (s) | Word | What happens |
|---|---|---|
| 0.0 | What | ring already gliding in from the left |
| 3.18 | saw? | first flash, ring centred on it |
| 11.28 | illusion. | third pass flashes; track holds |
| 13.78 | moving | slow pass begins |
| 16.10 | flash, | flash at centre, pin mark left |
| 17.32 | perceive | dashed seen ring fades in ahead of the pin |
| 18.88 | positions. | offset fully visible: solid ring gone, pin vs dashed ring |
| 21.2 | Their | track splits into three |
| 25.38 | following | first flash on the three tracks; futures diverge, windows light |
| 26.14 | milliseconds | window sparks fly back to the flash point |
| 29.18 | earlier | three dashed rings condensed: ahead / on / behind |
| 32.40 | postdiction | all three click (brightness pulse); pins and rings hold |
| 36.50 | frame | pull-back: snapshots start appearing one per beat |
| 40.34 | overlapping | windows begin sliding along the strip, overlapping |
| 46.50 | instantaneous. | windows and dashed rings at full rhythm |
| 52.12 | noticing | snapshots and windows fade; one smooth dashed ring left |
| 56.90 | photograph. | one snapshot freezes bright and fades |
| 60.56 | edited | strip returns scrolling, windows working at leading edge |
| 65.28 | now, | dashed "now" ring visibly trailing the solid ring |
| 67.78 | past? | gap holds; motion slows and dims to 71.2 | |

## 5. Engagement and satisfaction

The visual should be as satisfying to watch as possible: something people replay.

- **Hook (first 1 to 2 s):** the ring is already gliding toward centre on frame one with a
  faint trail; it reaches centre and flashes on "saw" (3.2 s). The question "will it line
  up?" holds attention.
- **Satisfying moments:** the exact ring/flash alignment (3.2, 16.1); sparks streaming
  backwards and condensing into a dashed ring (26–29); three rings clicking into
  ahead/on/behind at once (32.4); the pull-back revealing one track as a strip of frames
  (36.5); overlapping windows sliding in rhythm (40–47); the scaffolding melting away to
  one smooth ring (52).
- **Rhythm:** steady passes (0–13) → slow, close, single event (13–21) → build with three
  tracks and backward flow (21–33), release on "postdiction" → widen and quicken (34–47) →
  quiet: scaffolding gone (49–55) → freeze (57) → gentle resume (59–67) → settle.
- **Payoff:** the solid ring leading and the dashed "now" just behind it: the present you
  see trails the world by the width of a window.
- **Rewatch value:** in scene 3 the three approaches are identical to the pixel until the
  flash; in the end scene the dashed ring trails by exactly the scene-3 window width.

## 6. Quality bar

- Smooth: 60 fps, eased motion (no linear starts or stops), no jitter or popping. Elements
  appear by drawing, growing or fading, never by appearing in one frame.
- Clean: anti-aliased lines and points, no flicker or shimmering aliasing on fine detail,
  no banding in glows. Check fine lines at full resolution, not only on the contact sheet.
- Crafted: varied line weights and brightness so the eye has a hierarchy; precise geometry
  where geometry is the point.

## 7. Look

Deep black, strictly monochrome. Brightest: the flash pulse and the solid ring. Mid: seen
rings (dashed, ~55 %), sparks. Dim: tracks (~8 %), pin marks, snapshots (~30 %). Ring
speed ~300 px/s in scenes 1 and 3, ~170 px/s in scene 2; the strip scrolls ~120 px/s.
Fine sparks (1–1.5 px) against heavier rings (3 px) give the hierarchy.

## 8. Composition

Caption band 1329–1470 px. Scenes 1–2 focus at (540, 760). Scene 3 tracks at y 560 /
760 / 960 (all above 1100). Scenes 4–5: strip at y 760, leading edge around x 700. Nothing
above y 400 or below y 1150 except faint track ends.

## 9. Technique

Reel 21's renderer (instanced glowing dots, additive, filmic tonemap, grain). Every
element is sampled as dots: ring 90 dots, dashed ring 12 dash segments of dots, tracks
as sparse dots, sparks as single dots with short tails. sim.dots(t) is a pure function of
t; scenes are piecewise functions with eased crossfades (intensity) between them. Stimulus
positions are linear in t within a pass, never eased. Camera = a global scale + offset
used only in scenes 3→4.

## 10. Risks

- Seen ring confused with real ring → always dashed and dimmer, never solid.
- Backward flow too fast to read → sparks take ~1.2 s, slowed time; trail points
  against the motion direction.
- Scene 4 too abstract → keep the same ring look for snapshots; the windows send sparks
  exactly as in scene 3.
- Repetitive passes in scene 1 → only 3 passes, the third already slower to lead into 2.
- Claiming the percept → the dashed ring is a model illustration; offsets are modest.

## 11. Review log

After each contact sheet: did the sound-off test pass, scene by scene? What you changed.

- v1 (scenes 1-3): window drawn as rails + ticks read as a box around the ring → replaced
  by a long-exposure smear of the ring over the window plus two small ticks. Scene 3 ring
  speed lowered to 120 px/s so the rings enter at 21.9 (no 3 s empty gap after the split);
  window = 1.0 s = 120 px, same as scenes 4-5. Stop-mode smear reduced to one copy (it
  stacked into a glowing blob). Added a timeline trace (29.6-32) that draws the identical
  approach and the diverging futures, so 29-34 isn't static. Pins brightened.
- v1 (scenes 4-5): percept rings on the same line as the snapshots overlapped into an
  unreadable strip → split into two rows: top = what happened (ring, snapshots, windows),
  bottom = what you see (dashed rings), sparks fly back-and-down. Finished percept lands
  DLAG = 156 world px behind the ring (window + gather + travel), not the plain band width.
- Sound-off check: 1-3 pass (identical approaches, three different dashed rings vs the
  pins). 4 passes once the rows split. Weak spots: 35 s handover (new ring appears at the
  strip's lead while scene 3 fades), 53-57 is sparse (one dashed ring gliding).
