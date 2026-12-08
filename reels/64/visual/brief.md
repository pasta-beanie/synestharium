# Visual brief: reel 64, Should the Dead Be Allowed to Keep Talking?

Fill in every section before writing render code. The goal is conceptual depth: give the viewer
one thing to notice, change its pattern or relationship, and let the result register.
Someone watching muted on a phone should come away understanding the process from what
they saw. Be concrete: name shapes, positions, times.

## 1. Concept

- **One line:** a voice is a closed waveform ring around its speaker; when the speaker goes,
  the ring breaks into stored fragments, and a copy rebuilt from those fragments can keep
  sending to the listener for as long as nobody stops it.
- **Why it embodies the script:** the reel is about a voice that outlives its source and
  the question of who decides when it stops. The rule makes visible: the copy has the same
  shape as the voice but an empty centre (nobody is there), it can run forever, and the
  ending is a choice, not an event.
- **Visual direction from the topic entry:** none given. The concept above is mine; it
  follows the channel look (ordered rings, fine lines, a compact figure).

## 2. The process the viewer should understand

- **The process in plain steps:**
  1. A speaker (bright dot) wears its voice (a rippling ring) and sends pulses down to a
     listener (small ring).
  2. The speaker goes dark; the voice breaks into fragments that hang in an outer ring:
     the messages and recordings.
  3. The fragments flow back and rebuild the ring as dots, locking onto the old shape. Same
     voice, empty centre. It starts sending again.
  4. The two ends pull apart (different wishes), come back together (both agree), and the
     pulses keep coming and pile up around the listener.
  5. The listener decides: the copy releases dot by dot, the listener's rings settle into
     one calm ring.
- **Visual vocabulary:**

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| Speaker | the person | bright solid dot, centre of the voice ring | only exists while they live; never returns |
| Voice ring | their voice | fine closed ring, radius rippled by a travelling wave (r ~ 110 px) | solid line while real; dotted (the same wave, sampled) when copied |
| Fragments | messages and recordings | short arcs of the broken ring on a faint outer orbit | broken from the ring at death; flow back to build the copy |
| Pulses | each thing said | thin arcs travelling from voice ring to listener | each arrival leaves a ring round the listener |
| Listener | you | small fine ring below, plus the rings pulses leave | grows heavier with every arrival; settles to one ring at the end |

- **Cause and effect:** a pulse leaves the voice ring and, on arrival, the listener ring
  flickers and gains a ring (one beat later). The ring breaks exactly when the speaker dot
  goes out. The copy is visibly assembled from the same fragments that broke off. At the
  end the release sweeps round the ring and the listener's rings relax after it.
- **First showing:** frame one: voice ring with its speaker, already rippling, one pulse
  already on its way to the listener. Fragments appear only by breaking off at 4.2 s.
- **Sound-off test:** a voice outlived its speaker and was rebuilt from pieces into a copy
  with nobody in the middle, which kept talking to someone until that someone let it go.
  The weight piling up round the listener shows that continuing has a cost.

## 3. Scenes

One continuous shot by default: if a single shot lets the viewer notice a pattern, see it
change and feel the payoff, keep it as one shot rather than cutting for variety. The rows
below are then its stages. Use 3 to 5 scenes only when the idea needs a change of scale,
place or framing that one shot can't reach. Either way, each stage is one step of a single
visual idea: the same elements at a new scale, density or relationship. Something carries
over (an element, a shape, a camera move) so it reads as one idea developing, not a
slideshow. Stages differ in what the elements are doing, not in what they are.

One continuous shot, five stages.

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over / transition |
|---|---|---|---|---|---|
| 1 | 0 – 5.5 | Imagine hearing ... funeral | a living voice reaching you | speaker dot + solid rippling voice ring at y 760; pulses descend to the listener at y 1160, each arrival adds a ring. At "funeral" (4.2) the dot goes out and the ring snaps into 12 arcs that drift out to an orbit | the arcs stay on screen as the fragments |
| 2 | 5.5 – 16.5 | Then they ask ... has died | the copy is built from the fragments | at "Then" (6.0) fragments slide back inward and resolve into a dotted ring with the same wave; at "went" (7.1) a first pulse from the copy lands. 9 – 14: fragments keep feeding dots in (messages, recordings), a faint outline of the original ring shows; at "imitate" (14.2) the dotted ring locks onto it. The centre stays empty | same ring, now dotted |
| 3 | 16.5 – 28.5 | Cambridge ... very different things | two parties, two wishes | a fine line draws between the copy and the listener (17.5 – 20.7, "consent"); "imitated" (23.2) the copy's ring brightens, "receiving" (24.9) the listener does; at "different" (27.1) they pull apart: copy rises to y 640, listener drops to y 1240, the line thins | same elements, distance changes |
| 4 | 28.5 – 35.5 | And even if both agreed ... painful to continue | continuing has a cost | "agreed" (30.5) they snap back together; pulses come faster; each leaves a ring round the listener, which thickens into a dense bright band by "painful" (33.4) | listener rings carry over |
| 5 | 35.5 – 43.9 | If you could hear ... say goodbye? | the ending is a choice | "whenever" (37.4) listener sends a pulse up, the copy answers at once (twice); "decide" (39.5) pulses stop; "goodbye" (40.4) the copy's dots release one by one in a sweep round the ring and fade upward; the listener's band relaxes into one calm ring. Hold. | final frame: one ring, alone |

- **Turn:** 6.0 "Then they ask how your day went": the voice that broke comes back, built
  from its own pieces, with nothing in the middle. The viewer saw it break a second ago.
- **Ending:** payoff is the release at 40.4 – 41.5, then a slow breathing hold of the lone
  listener ring until 43.9. Returning to frame one would undo the goodbye, so
  `[ending] mode = "logo"` (set in edit.toml).

## 4. Beat sheet

Key word moments inside the scenes, from `_build/words.json` (narration clock).

| Time (s) | Word | What happens | Beat tone? |
|---|---|---|---|
| 2.38 | name | a pulse lands on the listener | yes, soft |
| 4.20 | funeral | speaker dot goes out, ring breaks into 12 arcs | yes, strong, low |
| 6.00 | Then | fragments start flowing back | no |
| 7.12 | went | copy's first pulse lands | yes |
| 12.38 | messages | fragments feed into the ring | no |
| 14.20 | imitate | dotted ring locks onto the original outline | yes, strong |
| 20.66 | consent | line between copy and listener completes | yes, soft |
| 27.14 | different | copy and listener pull apart | yes |
| 30.50 | agreed | they snap back together | yes |
| 33.36 | painful | the listener's band peaks | yes, low |
| 37.44 | whenever | listener calls, copy answers | no |
| 40.42 | goodbye | the copy releases dot by dot | yes, strong |

The rows marked as beat tones go into `sim.py` as `BEATS` (6 to 12: `(t, strength)` or
`(t, strength, pitch index)`). Each becomes a soft bell tone in the mix. Only mark moments
where something visibly lands: a shape closing, a split, a snap into symmetry.

## 5. Engagement and satisfaction

The visual should be as satisfying to watch as possible: something people replay.

- **Hook (first 1 to 2 s):** a bright rippling ring with a glowing centre, a pulse already
  falling toward a smaller ring below. Ring at y 760 (top edge ~630, clear of the title
  margin at 568), listener at 1160, all above the caption band (1348).
- **Satisfying moments:** 4.2 the clean break into 12 arcs; 6.0 – 7.1 the arcs gliding
  back into a dotted ring; 14.2 the dotted ring snapping exactly onto the original
  outline; 40.4 the release sweeping round the ring.
- **Rhythm:** calm open, sharp break, slow rebuild (builds to 14.2), stretched tension
  (pull apart 27), quick release (snap 30.5), mounting density (31 – 34), quiet call and
  answer (36 – 39), release and breath (40 – 44). Pulses and the travelling ripple keep
  every stretch moving.
- **Payoff:** one calm listener ring alone, the space above it empty.
- **Rewatch value:** the copy's wave is exactly the original's, but its centre is always
  empty; the first and last pulse from the copy both land on a beat.

## 6. Quality bar

- Smooth: 60 fps, eased motion (no linear starts or stops), no jitter or popping. Elements
  appear by drawing, growing or fading, never by appearing in one frame.
- Clean: anti-aliased lines and points, no flicker or shimmering aliasing on fine detail,
  no banding in glows. Check fine lines at full resolution, not only on the contact sheet.
- Crafted: varied line weights and brightness so the eye has a hierarchy; precise geometry
  where geometry is the point.

## 7. Look

Deep black, monochrome, v3 look. Hero: voice ring (I 0.85, fine 1.6 px lines), speaker dot
peak (I 1.6). Copy dots I 0.75, radius 2.6 px. Fragments I 0.5. Pulses I 0.4, thin.
Listener ring I 0.7, its added rings 0.25 each, summing to a bright band at "painful".
Main motion slow: ripple travels round the ring once every ~6 s; pulses take ~1.6 s to fall.
Short phosphor trails (trail_s 0.12) on fragments and release dots only through motion.

## 8. Composition

Screen px directly (the figure is already compact: about 640 px tall of 1920, 380 px
wide). Voice/copy centre (540, 760), R 120; listener centre (540, 1160), r 34. Pull-apart:
(540, 660) and (540, 1240). Fragment orbit R 190 (top 570, only after the title is gone).
Listener band outer radius at most 80 (bottom 1320 at y 1240: clear of 1348).

## 9. Technique

Pure NumPy sim: voice ring as 360 short line segments (lines(t), flat ends); copy as 72
dots(t); fragments as 12 arc polylines; pulses as arcs of a circle centred on the voice,
clipped to a downward cone, drawn as segments. Positions from motion.py Tracks/Springs.
State is a pure function of t (pulse schedule fixed list). Bloom and motion blur default.
Phosphor trails show the fragments' paths. No fog, no HUD, AUDIO not used.

## 10. Risks

- Pulses read as decoration: keep them few (one every ~2 s), and make every arrival leave a
  visible ring.
- Dotted vs solid too subtle at phone size: dots well spaced (72 round a 120 px ring).
- Pull-apart reads as nothing: move 100 px each and thin the line so the tension shows.
- Busy listener band: cap at 7 rings, evenly spaced, so it reads as weight, not noise.

## 11. Review log

After each contact sheet, and on the low-res preview: watch a short excerpt (about 10 s
around the turn or the payoff) muted at phone size. Can you see what changed before the narration tells you? Then watch it
with sound: do the narration and the image add to each other, or does one just repeat the
other? Note what you changed.

- Sheet 1 (stages 1-2): phosphor trails turned fast arcs and pulses into stacked stripes. Trails off; motion blur only.
- Sheet 2 (all stages): every stage reads muted (break, rebuild, lock, line, pull apart, snap back, pile-up, release). Full-res stills: listener rings too faint and tight to read as weight; pulses faint; ripple lumpy. Rings 9 px apart and brighter, pulses brighter and thicker, higher harmonics of the wave reduced for a cleaner shape.
