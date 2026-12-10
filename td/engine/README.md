# The Synestharium engine (`td/engine.toe`)

One TouchDesigner project that makes fresh visuals for the five theme pillars and exports them
to the visual inbox (`assets/td-inbox/`), where `/reel` and `/reverse-reel` pick them up.
This guide is for Ben and for any future Claude session asked to use, change or extend it.

**Scope.** The engine only makes and exports visuals. It does not watch the inbox, analyse
clips, pick topics, write scripts or touch `/reel`. Those stay separate on purpose (Ben, 2026-12-10).

## 1. Using it (Ben)

Open `td/engine.toe`. Select `/project1/engine`: its parameters are the whole interface.

| Control | What it does |
|---|---|
| **Pillar** | Which sketch is live. Only that one cooks; the other four are switched off. |
| **New Variation** | Picks a fresh random seed and restarts the clock. |
| **Seed** | The take. Type a seed back in to reproduce a take exactly, frame for frame. |
| **Preview** | Restarts the clock at 0 and opens the 1080 x 1920 output in a window. Loops every Duration. |
| **Draft Export** | Renders the take at 540 x 960 into `td/engine/test_exports/` (`draft_...`). Never the inbox. Quick, for judging a take. |
| **Export** | Renders the take at full size. With **Test Export** on (the default) it goes to `td/engine/test_exports/` (`test_...`); with it off, to the inbox. |
| **Test Export** | On: exports stay out of the real queue. Turn it off only for a take you want `/reel` to use. |
| **Duration** | Seconds per take (default 60). Every sketch times its arc to this. |
| **Status** | What it is doing (also printed in the textport). |

The usual loop: Pillar, New Variation, Preview (repeat until a take is good), Draft Export if you
want to watch it as a file, then Test Export off, Export.

The daily run, `/daily-engine`, does all of this from a Claude session: it picks two
pillars from what Buffer shows was posted lately, opens the engine (it can launch
`engine.toe` itself), exports a clip per pillar into the inbox and runs `/reverse-reel`
on each.

### Framing page

- **Art scale** 0.8: each sketch draws a square, placed at 0.8 x the canvas width (864 px), centred.
- **Offset Y** -80 px: the one place the vertical position is set (negative is up). The square's
  centre sits at 960 + Offset Y = 880 px: upper-middle, ending above the captions (centred at 1400).
- **Keep title band dark at start**: the reel title band (416 to 523 px plus the pipeline's
  30 / 45 px margins) stays dark for the first 3.3 s, then opens over 0.5 s, so a render always
  passes `reel.py check`'s title test. The band is the pipeline's `[title]` centre_y 470 ± 1.4 x
  size 38 (`defaults.toml`); it lives in the `frame` TOP's `uTitle` uniform (x top, y bottom),
  so if the title's position or size changes in `defaults.toml`, change `uTitle` to match.
  (It was 376 to 483 until 2026-12-10, 40 px too high: reel 72 failed the title check.)

## 2. Exports

- Format: H.264 MP4, 60 fps, yuv420p, 1080 x 1920 (drafts 540 x 960). The same as the renders
  the inbox has had (checked against reels 68 to 71).
- Frame-exact: TouchDesigner leaves real time while recording and stops on an exact frame count.
  A take re-exported from the same seed is bit-identical (tested: every frame's hash matched).
- Inbox names: `synestharium_<NNN>_<pillar>_s<seed>_<seconds>s.mp4`. NNN continues after the
  highest number in the inbox and in `exports.csv` (it started at 006, after `synestharium_005`).
  Test and draft exports never use up a number.
- Safe hand-off: every export renders into `td/engine/_render/` and is moved to its folder only
  when complete, so `/reel` never sees a half-written file. Nothing is ever overwritten (a clash
  gets `_2`, `_3`...).
- `td/engine/exports.csv` logs every export: index, date, pillar, seed, seconds, test, file.
  It is the record of which seed made which clip.
- Speed on the MacBook: a 60 s take takes about 1 to 2 minutes; a draft is faster.

## 3. The five sketches

Each is a GLSL shader in `sketches/`, a pure function of (time, seed). No feedback, no state:
any frame of any take can be rendered on its own, on either machine (the hash is an integer
PCG hash, not `sin`, so GPUs agree). Seeds decide behaviour, not just texture.

| Pillar | The rule | Pattern, then the turn | What the seed changes |
|---|---|---|---|
| **Beyond the Self** | Contour rings of a distance field around one centre (a self). | Rings breathe outward from one point; unseen others arrive and bend them; the rings reconnect around the others and the self's centre goes quiet inside a landscape it belongs to. | A ring of equals, a crowd on one side, or one large other that approaches and absorbs it; ring spacing; when the self lets go and how much remains. |
| **Patterns of Existence** | Phyllotaxis: seeds born at the centre, each turned by one angle from the last, keeping their birth angle. | Golden-angle spirals flow outward; the angle at the centre drifts to a simple fraction and arms bloom from the middle, push the old field out as a ring, and the golden field regrows inside them. | 2, 3, 5, 8 or 13 arms; density; birth rate; timing. |
| **The Digital Soul** | Two copies of one 64-cell cellular automaton printing upward; only where they differ is lit. | Opens close up on one flipped bit already branching, pulls back to the whole tape; a second flip on the far side collides with the first (in linear rules they cancel into holes); near the end the copy becomes the original again and the figure is cut off and rises away. | The rule (90 Sierpinski, 60 / 102 one-sided fractals, 110 travelling particles, 54 torn lattice), print speed, where and when the bits flip. |
| **The Human Condition** | Ensō: one dry brush attempting a circle again and again. | Cold open on the finished circle eroding to dust; attempts land heavy, thin to bristle tails, leave gaps and fade to ghosts; one slower attempt closes (a brief bloom), the ink wicks outward. Ends where it began, so it loops. | Attempts on one circle, shrinking like growth rings, or wandering until the closing one is centred; brush weight and dryness; rhythm; direction; whether the ghosts let go. |
| **The Inner Universe** | Log-polar self-similar iris: every pupil holds another iris. | An endless fall into the eye; at the turn the motion rests and every nested eye lines up its fibres into one continuous starburst, then lets go. | Fall in then rise back out; a steady fall until the pupil dilates and swallows its iris; or stillness, a plunge several eyes deep, and settling. Also the scale ratio and fibre density. |

How they were chosen: for each pillar two seriously different directions were built and
compared; the losers (a hatched membrane, orbital resonance, a learning line, lifelines,
a starfield-to-network) read as textures or familiar tropes at phone size.

## 4. Checks every take should pass

These were run on every pillar and should be rerun after changing a sketch:

1. **Opening** (`reel.opening_metrics`): frame one more than 2.5% lit (pixels above 40/255),
   or more than 0.8 mean change over the first 1.5 s. All five pass.
2. **Title band** (`reel.title_clearance`): 0% lit in the band while the title is up.
3. **No strobing**: mean change between consecutive frames stays smooth (no sudden spikes).
   Two bugs of this kind were found and fixed: Patterns' outer seeds jumping when the angle
   drifted, and Inner Universe's eyes turning more than a fibre spacing per frame to align.
4. **Nothing sits still for more than about 3 s**, except a short hold after the payoff.

## 5. For a Claude session working on it

Use the TouchDesigner MCP with `td/engine.toe` open (check `project_info`).

- Network: `/project1/engine` (shortcut `parent.Engine`, extension `EngineExt` promoted, so
  `op('/project1/engine').Export()` works). Inside: one baseCOMP per pillar
  (`beyond_the_self`, `patterns_of_existence`, `digital_soul`, `human_condition`,
  `inner_universe`), each with `shader` (textDAT synced to `sketches/<name>.glsl`), `art`
  (glslTOP, 1080 x 1080, rgba16float), `out`. Then `select` (switchTOP on Pillar), `frame`
  (glslTOP running `frame.glsl`: placement, monochrome, roll-off, title band, dither), `out`,
  `rec` (moviefileoutTOP), `controls` (parameterexecuteDAT), `engine_ext` (textDAT synced to
  `engine_ext.py`).
- Uniforms: every sketch gets `uA` = (time s, seed, duration s). The clock is
  `parent.Engine.Time()`: frames since the last Preview/Export start, divided by 60.
- The Digital Soul also has `tape` (glslTOP, 2 x 1024, rgba32float, `digital_soul_tape.glsl`)
  and `take` (`digital_soul_take.py`, what the seed decides; feeds `uCA` and `uCB`).
- Edit the files on disk, not the DATs. After an edit, make TD reload it if it hasn't:
  `d = op(path); f = d.par.file.eval(); d.par.file = ''; d.par.file = f`. For the extension,
  also pulse `reinitextensions` on `/project1/engine`.
- To judge a sketch without exporting, set the art TOP's `vec0valuex` to a fixed time (clear its
  expression first), `cook(force=True)` the art, `select`, `frame` and `out`, and `save()` a PNG;
  restore the expression `parent.Engine.Time()` after. Make contact sheets across times and seeds.
- To export from Python: set `Pillar`, `Seed`, `Duration`, then `op('/project1/engine').Export()`
  (uses Test Export) or `.Export(draft=True)`. It is asynchronous: watch `par.Status` until it
  starts with `exported`. Never turn Test Export off unless Ben asks for that take in the inbox.
- Cost: each sketch renders in under about 9 ms a frame, so Preview holds 60 fps.

### Adding or replacing a sketch

1. Write `sketches/<name>.glsl` with `uniform vec4 uA;` and the square in `vUV` (draw the figure
   within about 0.85 of the half-width; the frame shader handles placement and tone).
2. Copy one pillar COMP, point its `shader` DAT at the new file, add the name to the Pillar menu
   and to `PILLARS` in `engine_ext.py` (same order), and connect its `out1` to the next `select` input.
3. Run the checks in section 4 on several seeds before using it.

## Files

| File | What |
|---|---|
| `../engine.toe` | The project. |
| `engine_ext.py` | Controls, clock, export, naming, log. |
| `frame.glsl` | The shared 1080 x 1920 output. |
| `sketches/*.glsl`, `sketches/digital_soul_take.py` | The five sketches. |
| `exports.csv` | Export log (in git). |
| `test_exports/`, `_render/` | Test and draft clips, and renders in progress (media stays out of git). |
