# Visual brief: reel 27 — Is Authenticity Always Worth the Cost?

## 1. Concept

- **One line:** a shape made of nested contours meets a frame; the outer contour bends to
  the frame while the inner contours keep their own shape, and how deep the bending goes
  is the whole story.
- **Why it embodies the script:** adapting (outer layer conforms, core intact) is fine and
  reversible; habit is when the bending reaches the core and the memory of the original
  shape fades; refusing all bending makes the shape scrape what it meets.
- **Visual direction from the topic entry:** the entry has none (narration only). Concept
  is my own; it follows the project look (monochrome, generative, dots).

## 2. The process the viewer should understand

1. A shape has its own form, all the way through (5 nested contours).
2. A frame arrives; the outer contour bends to fit it, the inner ones barely move.
3. When the frame leaves, the shape springs back: adapting is reversible.
4. Bend the same way often enough and the bending reaches the core; the faint memory of
   the original form fades. 5. A shape that never bends scatters whatever it touches.

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| self | you | 5 nested organic contours of drifting dots, outer brightest | own radius r_self(θ); each layer lerps toward the frame by its own depth k |
| frame | an audience | sparse dotted outline (circle / square / triangle), dim | never moves through the self; it asks a shape |
| ghost | what you'd have said freely | very faint static trace of r_self | visible when self is bent; fades when habit sets in |
| stage line | Goffman's front/back | one thin horizontal line drawing itself | above = in front of a frame, below = backstage |

- **Cause and effect:** the frame always appears first; the outer contour bends a beat
  later, then inner ones with decreasing amount. Removing the frame → spring back with a
  small overshoot. In habit, each pulse leaves a residue (the bend stays a bit deeper).
- **First showing:** the self alone on frame 0; first frame at 1.5 s (loose circle, barely
  any bend), then a tight square (strong outer bend).
- **Sound-off test:** a shape fits itself to different frames from the outside in and
  springs back, until repetition makes the bend permanent and its original outline is lost.
  A shape that refuses to bend at all breaks the frames around it.

## 3. Scenes

3 to 6 scenes. Each scene shows one step or one turn of the idea. Something must carry
over between scenes (an element, a shape, a camera move) so it reads as one story, not a
slideshow. Scenes should look clearly different from each other.

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over / transition |
|---|---|---|---|---|---|
| 1 | 0–7.9 | friend / boss / both feel like you | two versions, both you | self splits in two: left in a loose circle frame (barely bends), right in a tight square (outer bends hard); both glow equally | copies slide back together into one |
| 2 | 7.9–29.3 | Goffman, on stage, backstage, not pretending | front / back | stage line draws itself; self rises above it into a square frame and bends, sinks below and springs back; rises again, inner core glows unchanged | line fades, self recentres |
| 3 | 29.3–39.7 | care, discretion, safety, no full access | adapting is fluent | three frames in turn (circle, triangle, square), the outer contour follows each smoothly; at "access" the inner layers dim, only the surface shows | frame dissolves into habit square |
| 4 | 39.7–48.5 | repeated → stops feeling like a choice → lose track | habit | square frame pulses in and out; each pulse the bend goes one layer deeper and relaxes less; ghost fades out at "lose track" | all 5 layers square |
| 5 | 48.5–64.3 | refusing, careless, closing question | rigidity / choice | self snaps back to its own shape, rigid and bright; frames drift through and their dots scatter on contact (burst at "careless"); then one frame, self breathes between bent and own with core intact; settle | — |

- **Turn:** scene 4 — the bend that used to spring back stops springing back; the ghost
  vanishes. Then scene 5 inverts it: no bend at all is also damage.
- **Ending:** one frame stays; the self rests half-bent, outer layer between the two
  shapes, ghost faintly visible: the question left open. Drift slows over the last 2.5 s.

## 4. Beat sheet

Key word moments inside the scenes, from `_build/words.json` (narration clock).

| Time (s) | Word | What happens |
|---|---|---|
| 1.46 | oldest | self splits; left copy meets a loose circle frame, barely bends |
| 3.42 | boss | tight square frame closes on right copy; outer contour snaps square |
| 5.12 | both | both copies brighten equally |
| 8.00 | 1956 | stage line starts drawing left→right (done by 13.68 "theatre") |
| 15.04 | on stage | self rises above the line into a square frame, outer bends |
| 18.86 | backstage | self sinks below the line |
| 20.50 | drop | spring back to own shape with overshoot wobble |
| 26.78 | pretending | (risen again, bent) inner core flares: still itself inside |
| 30.84 / 32.90 / 33.92 | care / discretion / safety | circle, triangle, square frames in turn; outer contour follows each |
| 37.52 | access | inner layers dim to ~25% |
| 40.56–42.76 | repeated … choice | square pulses ×4; each pulse bends one layer deeper |
| 44.72 | lose | ghost fades out (gone by 46.34 "freely") |
| 48.62 | refusing | snap back to own shape, rigid, bright |
| 54.00 | careless | frame dots scatter in a burst on contact |
| 58.62 | choose | outer layer bends to the last frame, core intact |
| 60.82 → 64.3 | perform | relax to half-bent; settle |

## 5. Engagement and satisfaction

The visual should be as satisfying to watch as possible: something people replay.

- **Hook:** frame 0 — the self already flowing (dots streaming along its contours,
  counter-rotating per layer), and the split begins at 1.46 s.
- **Satisfying moments:** square snap at 3.42; stage line drawing itself 8–13.7; spring
  back with overshoot at 20.5; the habit pulses landing on a rhythm 40.5–43; scatter burst
  at 54.0.
- **Rhythm:** busy start (split), calm stage scene, fluent scene 3, tension rising in
  habit, release-by-damage in 5, then slow breath and settle.
- **Payoff:** the half-bent shape with its faint ghost: you can see both forms at once.
- **Rewatch value:** the ghost at the end has the exact outline of frame 0's self.

## 6. Quality bar

- Smooth: 60 fps, eased motion (no linear starts or stops), no jitter or popping. Elements
  appear by drawing, growing or fading, never by appearing in one frame.
- Clean: anti-aliased lines and points, no flicker or shimmering aliasing on fine detail,
  no banding in glows. Check fine lines at full resolution, not only on the contact sheet.
- Crafted: varied line weights and brightness so the eye has a hierarchy; precise geometry
  where geometry is the point.

## 7. Look

Outer contour brightest and finest-spaced; inner contours progressively dimmer and
sparser. Frames are dim, wide-spaced dots (clearly "other"). Ghost ~15% brightness, tiny
dots. Drift speed along contours ~0.05 rad/s, alternating direction per layer; slows to
~0 when rigid (scene 5 start) and at the end.

## 8. Composition

Focal centre (540, 760), self radius ~230 px. Scene 1 copies at x=300 / 780, radius 160.
Scene 2: stage line y=930; front position y=680, back position y=1140 (radius 150 →
bottom 1290, clear of the 1329–1470 band). Nothing below 1300 px or above 300 px.

## 9. Technique

Reel 21's render.py as is (dot splats, moderngl). sim.py builds every element as point
lists each frame: self = 5 contours × ~500 pts from polar r(θ) = lerp(r_self, r_frame, k_i);
frames from polygon radial functions. Scene parameters are piecewise eased curves of t.
Cost: ~3–4k dots per frame, trivial.

## 10. Risks

- Bend too subtle to read → square frame is strongly different from r_self; outer layer
  k up to 1.
- Inner/outer depth difference invisible → space layers clearly (r × 1, .8, .62, .46, .3).
- Scene 5 scatter reads as noise → only frame dots scatter, self stays clean.
- Too many frame shapes → only circle, triangle, square.

## 11. Review log

- S1 sheet: frames too faint to read as "other" → frame dots brighter and larger (0.75, r 1.9).
- S2 sheet: backstage self grazed the stage line → line to y=895, front to y=640.
- S3 sheet: circle → triangle → square bend reads clearly; inner dim at "access" visible.
- S4 sheet: residue per squeeze legible; ends as concentric squares, ghost gone. Pass.
- S5 sheet: scatter random and dim, read as noise → dots now burst radially away from the
  self with a brief flash, and the self pushes out slightly (3.5%) on each contact.
- Full sheet: seams continuous; removed a stray spring at 28.9 s that popped at the 29.3 cut.
- Full-res 17.5 s: lines clean, glow soft, ghost legible but quiet.
- Sound-off: split/bend, front/back spring, fluent adapting, habit squares, rigid scatter,
  half-bent ending — each scene shows its step.
