# Visual brief: reel 53, Who Owns the Information Inside Your Brain?

## 1. Concept

- **One line:** a private flow inside a ring can only leave through an opening; once a
  sample leaves, it becomes a written line that can be copied and routed anywhere, out of
  the owner's reach.
- **Why it embodies the script:** the script's argument is about the moment data crosses a
  boundary. Reading is narrow and needs the person (the decode only works through an open
  gate, with a calm field, after training), but what happens after the crossing is
  unbounded. The ring and its gates make "inside / outside" and "who opens it" visible
  without drawing a brain or a scanner.
- **Visual direction from the topic entry:** none given. My own concept. Rewatch detail:
  the dash lengths in the written rows are the word lengths of real sentences: the hook
  line itself, and Tang et al.'s published example (heard: "I don't have my driver's
  license yet", decoded: "She has not even started to learn to drive yet").

## 2. The process the viewer should understand

- **The process in plain steps:**
  1. A mind is a ring with a soft private flow inside.
  2. A sentence goes in through the top; a scan line sweeps the flow; samples leave
     through a gate at the bottom and write a new sentence outside, similar but not the same.
  3. That only works with training (repeated sweeps) and a calm field; when the flow
     resists, the writing breaks. Close the gate and nothing leaves.
  4. Once written outside, the line is copied and branches out of the frame, to uses the
     ring never sees.

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| ring | the person's boundary | thin bright circle with gaps (gates) that open and close | nothing crosses except through an open gate |
| flow | private activity | ~900 soft streaks swirling inside the ring, organic, dimmer | stays inside; turbulent when the person resists |
| scan line | the recording | a fine horizontal line sweeping down through the ring, lighting the flow it crosses | each sweep lets samples out |
| data | recorded samples | small evenly spaced bright dots in single file | travel along paths at constant speed, never swirl |
| row | a sentence, a written record | a line of rounded dashes, lengths = word lengths | drawn left to right by the arriving data |

- **Cause and effect:** the stream only flows while the scan line passes and the bottom gate
  is open; the row draws exactly where the stream's head lands. Turbulence in the flow
  scatters the row a beat later. Closing the gate stops the stream and the row fades. Copies
  leave from the row along branches, so every later use visibly comes from that one row.
- **First showing:** frame one shows ring, flow, scan line, data and row together, small,
  as the hook (the whole process in one image). Scene 2 replays it slowly with the input
  sentence added. Branching only appears in scene 4.
- **Sound-off test:** a sentence goes into a closed circle and a different but similar
  sentence comes out, only through an opening, and only when the inside is calm. Once
  written outside, it multiplies and leaves the frame in directions the circle can't follow.

## 3. Scenes

3 to 6 scenes. Each scene shows one step or one turn of the idea. Something must carry
over between scenes (an element, a shape, a camera move) so it reads as one story, not a
slideshow. Scenes should look clearly different from each other.

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over / transition |
|---|---|---|---|---|---|
| 1 | 0 – 4.7 | Your brain scan can become someone else's sentence. | the whole process at once (hook) | ring + flow, scan sweeping, data pouring from the bottom gate writing the hook row below; row completes on "sentence" | camera eases out to the main layout after the title (3.3 → 4.8) |
| 2 | 4.7 – 14.0 | In 2023 … listened to stories. | heard in, decoded out, similar meaning | input row draws at the top, breaks into data that fall in through the top gate; scan sweeps; data leave the bottom and write a longer row; at "stories" both rows light together | same ring and rows |
| 3 | 14.0 – 28.5 | MRI … training … Cooperation … not unrestricted access | it needs training, cooperation, an open gate | rapid sweeps rewrite the row, noisy → settled (locks on "person"); flow turns turbulent on "Cooperation", the row scatters, re-forms on "decoding"; the bottom gate snaps shut on "not", the stream stops, the row fades, the ring is whole | the closed ring |
| 4 | 28.5 – 36.0 | Murakami … cannot inspect. | a mind used for data it can't see | camera closes in; a small sealed inner ring draws itself; the flow is pushed outside it; a foreign stream crosses the ring left→right through side gates, circles inside the inner ring in a precise pattern, leaves | inner ring unwinds, side gates close |
| 5 | 36.0 – 50.5 | Real research … every later use … new purpose for your data. | recording → copies → new purpose | camera drops; bottom gate reopens, a record row writes ("recording"); copies branch from its ends, splitting out of the frame on "every later use"; branches fade to one agreed path, then a new branch sprouts from it on "discovering" | the stream from the row |
| 6 | 50.5 – 56.4 | Who should get to decide what happens next? | the open question | the stream stops at a fork with three faint unchosen paths; dots gather and hover there; then everything eases back to the opening framing and the hook row starts writing | returns to frame one |

- **Turn:** scene 4 (Murakami): until then data only leaves the ring; now foreign data
  passes through it and is processed in a chamber the flow can't enter. Scene 5 then
  swings to the "immediate" real case: the copies.
- **Ending:** the fork holds still with the dots waiting (the question), then the fork
  fades, the camera returns to the opening framing (zoom 0.78, lower), the scan resumes
  from the top and the stream writes the hook row, as on frame one.

## 4. Beat sheet

Key word moments inside the scenes, from `_build/words.json` (narration clock).

| Time (s) | Word | What happens | Beat tone? |
|---|---|---|---|
| 0.78 | scan | scan line already crossing the ring, flow lights under it | no |
| 2.42 | sentence | hook row's last dash closes | yes |
| 4.76 | In (2023) | input row starts drawing at the top | no |
| 6.52 | Jerry | input row breaks into data, falls into the top gate | yes |
| 9.22 | meaning | output row's last dash lands | yes |
| 13.14 | stories | input ghost and output row light together | no |
| 15.0 – 18.8 | MRI … training | 5 fast sweeps, row rewritten closer each time | no |
| 18.82 | person | row locks to its target | yes |
| 21.18 | Cooperation | flow turns turbulent, row scatters | no |
| 22.88 | decoding | flow calms, row snaps back | yes |
| 25.42 | not | bottom gate snaps shut | yes |
| 29.58 | Murakami | inner ring starts drawing; closes ~30.4 | yes (30.4) |
| 31.82 | process | foreign stream reaches the inner ring | no |
| 34.24 | inspect | inner ring flashes as the flow slides around it | yes |
| 40.70 | recording | record row completes | yes |
| 42.60 | every | branches split to level 3, out of frame | yes |
| 47.78 | discovering | new branch sprouts from the agreed path | yes |
| 52.04 | decide | stream halts at the fork | yes |

The rows marked as beat tones go into `sim.py` as `BEATS` (6 to 12: `(t, strength)` or
`(t, strength, pitch index)`). Each becomes a soft bell tone in the mix. Only mark moments
where something visibly lands: a shape closing, a split, a snap into symmetry.

## 5. Engagement and satisfaction

The visual should be as satisfying to watch as possible: something people replay.

- **Hook (first 1 to 2 s):** frame one: the ring (r ≈ 234 px on screen) full of bright
  swirling flow, the scan line mid-sweep, data pouring out of the bottom gate and the hook
  row half written below. Framed between the title (clear below 568 px) and the captions
  (above 1348 px): ring top ≈ 650 px, row ≈ 1270 px.
- **Satisfying moments:** the hook row's last dash closing on "sentence" (2.42); the input
  row dissolving into a falling ribbon of dots that threads the top gate (6.5); the row
  snapping from scattered back into dashes on "decoding" (22.88); the gate snapping shut
  (25.42); the inner ring drawing itself closed (30.4); the branch cascade splitting
  1 → 2 → 4 → 8 on "every later use" (41.9–43.2).
- **Rhythm:** busy hook → slow, readable scene 2 → quick training sweeps (tension) →
  turbulence → release when the gate closes and everything goes quiet → the precise,
  strange chamber → the branching burst → one path → a hold at the fork → return.
- **Payoff:** the branches leaving the frame from one small written row, then the fork
  where the dots wait.
- **Rewatch value:** the dash lengths spell real sentences (hook line; Tang et al.'s
  heard and decoded examples); the record row in scene 5 is the hook row again.

## 6. Quality bar

- Smooth: 60 fps, eased motion (no linear starts or stops), no jitter or popping. Elements
  appear by drawing, growing or fading, never by appearing in one frame.
- Clean: anti-aliased lines and points, no flicker or shimmering aliasing on fine detail,
  no banding in glows. Check fine lines at full resolution, not only on the contact sheet.
- Crafted: varied line weights and brightness so the eye has a hierarchy; precise geometry
  where geometry is the point.

## 7. Look

Deep black, monochrome. Hierarchy: ring and rows brightest and crisp; data dots bright
small points; flow soft mid-grey streaks with bright flecks where the scan crosses; branch
paths very faint guides under their dots. Flow speed slow (one lap ≈ 12 s), data fast and
regular (≈ 420 world px/s), so organic vs mechanical reads at a glance.

## 8. Composition

World layout (full size): ring centre (540, 720), R = 300; top gate at 12 o'clock, bottom
gate at 6; input row y = 230; output/record row y = 1230.
Camera: screen = Cs + (world − Cw) · zoom.
- Opening/ending: zoom 0.78, Cw (540, 825) → Cs (540, 960): ring top ≈ 644 px, row ≈ 1270 px.
- Main (3.3 → 4.8 ease): zoom 0.64 (SCALE), Cw = Cs = (540, 800): input row 435 px, ring
  centre 736 px, output row 1075 px.
- Scene 4: zoom 0.8 on the ring centre (ring 496–976 px).
- Scene 5: Cw (540, 1000), zoom 0.64: ring centre 621 px, record row 947 px, branches
  y 850–1060 px, leaving the frame at the sides.
Everything stays above the caption band (1348) and below the UI line (250).

## 9. Technique

`sim.py` returns `dots(t)` (data dots, flecks) and `lines(t)` (ring arcs, row dashes,
flow streaks as 2-segment trails, scan line, branch guides). All analytic in t:
- flow: particle on (r, θ0 + ω(r)·t) in a canonical disc, then a smooth sine domain warp;
  turbulence adds per-particle sine jitter scaled by `turb(t)`; inner-ring scene remaps r
  into an annulus. Soft clamp keeps it inside the ring.
- streams: a dot at arc length s on a path exists iff the gate was open at t − s/v, so
  emission and gating are pure functions of t.
- rows: dash list from word lengths, draw progress = write head position.
- scene weights are smoothstep envelopes over the scene table; camera eases between keyframes.
~3–4k primitives per frame; cheap.

## 10. Risks

- Too many ideas for 56 s: keep 5 elements only; branches are made of the same data dots;
  the inner ring reuses the ring's look.
- Scene 4 reads as random: make the foreign stream precise (single file, even spacing) and
  the flow visibly bend around the inner ring.
- Rows too small at 0.64x: dash half-width 6 world px (≈ 4 px on screen), check on stills.
- The hook is busy at a small scale: the opening is closer (0.78) and the row is short.

## 11. Review log

After each contact sheet: did the sound-off test pass, scene by scene? What you changed.

- v1 sheet, scenes 1–3: flow too dim and read as noise → 5-point trails over 0.5 s,
  brighter. Turbulence on "Cooperation" blew the ring out to white → jitter amplitude
  42 and trail intensity divided by (1 + 2.2·turb). Scan switched from a continuous
  rate to explicit sweeps, so every stream lines up with a sweep (scan → stream).
- Scene 4 passed first time: the flow visibly pushed into an annulus, pentagram in the chamber.
- Scene 5: the "agreed" path was a zigzag at the frame edge and the new branch left the
  frame at once (not legible) → the whole tree fades, one straight study path grows on
  "Imagine", and the new branch peels off it and arcs up past the ring on "discovering".
- Scene 6: waiting dots merged into a bar and the unchosen paths were barely visible
  → queue gap 12, paths brighter and longer.
- Opening was 2.3 % lit → flow gain 1.35 for the opening and the ending (2.8 % lit,
  title band 0). Last frame matches frame one (framing, sweep phase, row progress).
- Sound-off test: passes scene by scene on the preview sheet.
