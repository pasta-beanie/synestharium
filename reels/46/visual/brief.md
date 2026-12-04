# Visual brief: reel 46, Intelligence Alone Will Not Save Humanity

Fill in every section before writing render code. The goal is conceptual depth: a viewer
watching with the sound off should come away understanding the process the reel is about,
intuitively, from what they saw. Be concrete: name shapes, positions, times.

## 1. Concept

- **One line:** a branching search learns to reach its target faster and straighter, and
  every arrival sends a wake outward that only a wider frame can see landing on others.
- **Why it embodies the script:** the search is intelligence (capability); its getting
  better is efficiency; the target it is pointed at is not chosen by the search itself; the
  wake is consequence, and the widening frame is Jonas's widened horizon of responsibility.
  Stopping the search is the reel's turn: progress as restraint.
- **Visual direction from the topic entry:** "Silver branching paths on black reach a near
  target with increasing efficiency while faint downstream effects spread beyond it. Widen
  the visible time horizon to reveal what the shortest path leaves behind." Followed
  directly: paths, near target, increasing efficiency, faint wakes, a zoom-out reveal. Added:
  a small field of dim points (people) the wakes reach, so "what it leaves behind" has
  someone on the receiving end, and a stop.

## 2. The process the viewer should understand

- **The process in plain steps:**
  1. A search branches out from a source and finds a target.
  2. Each new try is more efficient: fewer branches, a straighter line, a faster arrival.
     It can reach any target equally well; it doesn't choose which.
  3. Every arrival sends a ring outward past the target.
  4. Widen the frame: the rings land on many dim points far beyond, who never sent anything.
  5. The faster it gets, the more rings; then it stops, the rings settle, and a slower,
     wider search begins.
- **Visual vocabulary:**

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| source | us, capability | one bright dot with a soft halo, bottom of the focal area | never moves; every search starts here |
| paths | intelligence, search | thin silver filaments, bright growing tips, the winning path brighter and thicker | grow from the source toward a target; branch; dead branches fade |
| target | the goal | a thin ring, mid-bright | sits above the source; lights briefly when a path arrives |
| wake | consequence | a very faint thin ring expanding from the target | one per arrival; grows outward, fading slowly, never stops at the target |
| others | people elsewhere and later | small dim dots, no halo | still and silent; flash softly when a wake passes over them |

- **Cause and effect:** the wake leaves the target the instant a path touches it, and each
  dot flashes exactly as the ring crosses it. More arrivals per second visibly means more
  rings means a field that flickers more. Stopping the path stops the rings a beat later.
- **First showing:** source + paths + target alone (0 to 7 s); one dim dot next to the
  path at "beside someone" (4 s) that the branches pass without touching; the wake first
  at Jonas (18 s); the field of dots only when the frame widens (22 s).
- **Sound-off test:** something gets very good at reaching its goal, and every success
  ripples out onto many others who are far outside the goal's frame. When it stops, the
  others go quiet, and the next search grows slowly and reaches toward them.

## 3. Scenes

3 to 6 scenes. Each scene shows one step or one turn of the idea. Something must carry
over between scenes (an element, a shape, a camera move) so it reads as one story, not a
slideshow. Scenes should look clearly different from each other.

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over / transition |
|---|---|---|---|---|---|
| 1 | 0 to 8.5 | split atoms / sit beside someone | raw capability: a messy, wide search that still gets there | a wide branching burst from the source reaches the target at "atoms"; winning path lights, dead branches fade. At "beside" one dim dot appears beside the path, untouched | camera eases from the opening framing (below the title) to the main layout by 4.8 s |
| 2 | 8.5 to 15.5 | knowledge is extraordinary / cannot decide what deserves our care | efficiency; the search doesn't choose its end | tries 2 and 3: narrower, faster trees; at "extraordinary" a single clean line snaps source to target. At "decide" two more targets fade in left and right; three identical lines reach all three at once; at "care" the line holds on none of them in particular (all equal) | same source, same line look |
| 3 | 15.5 to 26 | Jonas: obligations beyond the people alive | the turn: consequences reach beyond the frame | side targets fade; the line arrives again and a wake ring leaves the target (18.9). At "beyond" (22.96) the camera pulls far out: the ring keeps going and crosses a wide field of dim dots, each flashing as it passes | zoom-out; the scene-1 dot becomes one of many |
| 4 | 26 to 37.5 | more efficient, cruelty intact / save time, work faster | efficiency multiplies consequence | from the wide view: arrivals repeat, each faster; one ring per arrival; at "faster" the rate climbs steeply, rings stack and the field flickers constantly | same wide framing, slow drift in |
| 5 | 37.5 to 45 | progress means... stop doing something we have become very good at | restraint | still pulsing at full speed until "stop" (41.12): the line releases, no new rings; the last rings travel out and fade; the field calms one dot at a time | stillness is the transition |
| 6 | 45 to 57.2 | people who inherit... cannot speak / their silence counted as a reason for care | the others as a reason | the dots glow steady and silent (45 to 50). At "silence" faint threads run from many dots back to the source; at "care" a new search grows from the source (the opening burst, regrowing); the camera eases back in to the opening framing | ends on the opening burst |

- **Turn:** the pull-out at "beyond" (22.96): the target that filled the frame is a small
  point in a field of others, and the ring we never noticed leaving it is still travelling.
- **Ending:** the closing question stays open: the new search has only begun when the
  camera arrives back at the opening framing. In the last 2.5 s it is literally the scene-1
  burst growing again (same seed, same growth phase, same camera), so frame one follows
  the last frame.

## 4. Beat sheet

Key word moments inside the scenes, from `_build/words.json` (narration clock).

| Time (s) | Word | What happens | Beat tone? |
|---|---|---|---|
| 1.36 | atoms | first path touches the target, target ring flashes | yes |
| 4.34 | beside | dim dot fades in beside the path | no |
| 9.44 | extraordinary | single straight line snaps source to target | yes |
| 11.90 | decide | side targets appear, three lines reach all three | yes |
| 14.02 | care | the three targets hold equal | no |
| 18.90 | Jonas | arrival, first wake ring leaves the target | yes |
| 22.96 | beyond | camera pulls out; the field of dots revealed | yes |
| 28.18 | efficient | arrivals quicken | no |
| 32.50 | machines | arrival cadence tightens | yes (soft) |
| 35.62 | faster | rate climbs steeply | no |
| 41.12 | stop | the line releases; no more rings | yes |
| 47.58 | speak | dots steady, silent | no |
| 52.14 | silence | threads from the dots to the source | yes |
| 53.92 | care | new slow search starts from the source | yes (soft) |

The rows marked as beat tones go into `sim.py` as `BEATS` (6 to 12: `(t, strength)` or
`(t, strength, pitch index)`). Each becomes a soft bell tone in the mix. Only mark moments
where something visibly lands: a shape closing, a split, a snap into symmetry.

## 5. Engagement and satisfaction

The visual should be as satisfying to watch as possible: something people replay.

- **Hook (first 1 to 2 s):** frame one is a wide silver branching burst already mid-growth,
  bright tips racing upward to a ring, framed large between the title (clear below
  y = 570) and the caption band (above 1300). It touches the target at 1.36 s.
- **Satisfying moments:** the first arrival flash (1.36); the clean straight line snapping
  in at "extraordinary" (9.44); three lines landing on three targets at once (11.9); the
  pull-out at "beyond" with the ring sweeping the field and dots flashing in its path
  (22.96); the hard stop at "stop" (41.12) and the field calming; threads converging on the
  source (52.1).
- **Rhythm:** busy wide burst (0 to 3), calming efficiency (8 to 15), one ring, then the
  reveal (19 to 26), building pulse to a frenzy (26 to 41), sudden stillness (41 to 50),
  quiet convergence and regrowth (50 to 57).
- **Payoff:** threads from the silent dots meeting at the source, and the search beginning
  again, slower and wider.
- **Rewatch value:** the single dot beside the path in scene 1 is the one closest to the
  source in the field; it's the first one the threads leave from in scene 6.

## 6. Quality bar

- Smooth: 60 fps, eased motion (no linear starts or stops), no jitter or popping. Elements
  appear by drawing, growing or fading, never by appearing in one frame.
- Clean: anti-aliased lines and points, no flicker or shimmering aliasing on fine detail,
  no banding in glows. Check fine lines at full resolution, not only on the contact sheet.
- Crafted: varied line weights and brightness so the eye has a hierarchy; precise geometry
  where geometry is the point.

## 7. Look

Deep black, strictly monochrome, slow and fluid. Paths: hairline silver (half-width
~1.3 px) with brighter tips; winning path ~2.2 px and brighter. Source: the brightest
thing on screen. Target ring: mid-bright, 1.5 px. Wakes: faintest element (0.15 to 0.3).
Dots: dim (0.25), flashing to 0.8. Brightest frames: the opening burst and the frenzy.

## 8. Composition

Focal point per scene (px), kept clear of the caption band (`caption_band_px`) and the
platform UI (top 250 px, bottom 400 px).

Caption band 1348 to 1451; title band 416 to 523 until 3.3 s (nothing lit above
y = 570 until then). World units: source (0, +1), target (0, -1).
- Opening (0 to 3.3, and the last 2.5 s): world unit 300 px, centre y 960: source at
  1260, target at 660, burst spread ±1.4 units horizontally.
- Main (from 4.8 s, scenes 1 to 2): SCALE 0.8, unit 240 px, centre y 850: source 1090,
  target 610.
- Wide (from 23 s, scenes 3 to 5): unit ~55 px, centre on the target region so the
  field (radius up to 9 units around the target) fills 250 to 1300.
- Scene 6 eases from wide back to the opening framing.

Default scale: lay the scene out at full size, then draw the whole composition at 0.8x
around the focal point (`SCALE = 0.8` in sim.py, positions only, dot radii unchanged).
Ben set this default on reel 33: full-size layouts read too large on the phone. The
exception is the opening (about the first 3 s): it can be closer and brighter to stop the
scroll, as long as it fits between the title (plus margins) and the caption band, then
ease out to the 0.8x layout.

## 9. Technique

Render approach, how scenes are switched or blended, rough cost per frame, what is reused.
The shared renderer draws `dots(t)` and optional `lines(t)` (soft capsules for strokes and
connections), with bloom and motion blur on by default (`BLOOM`, `MOTION_BLUR` in sim.py).

Trees precomputed once at import: a tip-growth search from source toward the target with
angle noise and branch probability per try (wide for try 1, narrow later, a straight line
at the end), each segment stamped with its growth step. A tree at time t draws segments
with step < progress(t); the winning path is backtracked from the arriving tip. Arrivals
in scenes 3 to 5 come from a list of arrival times (the cadence curve), each with a
straight line draw and one wake ring; wakes are circles drawn as lines(t) segments, dot
flashes computed from |dist - ring radius|. Field: ~260 dots, fixed seed, blue-noise-ish
in an annulus around the target. Camera: log-zoom keyframes. Everything is a pure
function of t.

## 10. Risks

What could make it confusing (too many symbols, vocabulary that changes look between
scenes, a cause that's hard to see), literal or illustrative, or repetitive. What you'll
do about each.

- Wakes too faint to read in the wide view: give the first ring a brighter leading edge
  and make the dot flashes the main signal.
- Scene 4's pulsing could feel repetitive over 15 s: the cadence keeps accelerating and
  the camera drifts, and the stop breaks it.
- The three targets in scene 2 could read as "choosing": keep all three identical and lit
  equally.
- Opening burst touching the title: check stills at 0, 1.5, 3.0 for anything above 570.

## 11. Review log

After each contact sheet: did the sound-off test pass, scene by scene? What you changed.

- v1 scene 1: filaments looked beaded (additive capsule caps at joints). Trimmed each
  capsule's start by 1.6 half-widths; straight lines drawn as single capsules. Beside dot
  moved clear of the burst and brightened.
- v1 scenes 3 to 6: target ring blew out in the frenzy (flash summed over many arrivals):
  capped. Threads at 53 to 54 s too strong: dimmed, faded earlier. Added an arrival at
  16.4 s so 14 to 19 s isn't static.
- Sound-off: scene 1 messy search reaches goal; 2 clean line, any of three goals; 3 ring
  leaves the goal and the pull-out shows it crossing a field of dots; 4 faster arrivals,
  stacked rings, flickering field; 5 stop, rings travel out, calm; 6 threads from the
  dots to the source, burst regrows = frame one. Passes.
- Checks: frame one 5.4% lit (>40/255), nothing lit above y 568 before 3.3 s. Field dots
  pass behind the caption band only during the pull-out (dim, 0.3).
