# Visual brief: YouTube video 1, "The Architecture of Madness"

Fill in one section per edit, saving after each. Times come from `_build/chapters.json`
(each chapter's `words`, on its own clock) via a short Python one-liner, never by hand.

## 1. Concept

A mind is drawn as a luminous mesh (the map) that builds itself over a field of faint,
drifting points (the world); every frame is a tug-of-war between where the mesh *expects*
its nodes to be and where the world's evidence actually is, and the film shows what
happens as the balance shifts. Thin tethers join each node to the evidence it answers to:
short and dim when the map fits, long and bright when the mind's construction has pulled
away from the world.

Arc: Chapter I builds the mesh from raw signal and shows it fitting the world well. II and
III push the expectation weight up and give random points too much brightness: the mesh
finds faces in noise, hears a tone that is not there, then rebuilds itself into a tight web
of meaning around brightened points, tethers stretched long. IV dissolves the mesh's
boundary into the field and lets glows rise and pass without being connected. V lays a
shared grid (inherited frameworks, other minds) under the single mesh. VI isolates one
node's certainty halo against its tether. VII lets the world push back: tethers pull taut,
other meshes correct this one, and the film settles on the opening composition, the mesh
fitted to the world and left open at its edges.

## 2. Vocabulary (shared by every chapter)

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| world | the territory, sensory evidence | ~300 faint grainy dots in a wide ellipse, each drifting slowly on its own sine path | never bends to the mind; only moves on its own clock |
| signal | raw input arriving | tiny bright specks streaming in from the frame edges toward world points, short trails | ends on a world point and brightens it for a moment |
| mesh | the map, the mind's construction | bright nodes joined by fine flat-ended lines (k-nearest graph of the nodes' home points) | each node sits at a blend: `(1-e)·expected + e·evidence`; `e` is the evidence weight |
| tether | prediction error | a hair-thin line from a node to its world point | brightness grows with its length: invisible when the map fits, bright when it doesn't |
| salience | significance assigned | a soft halo on a node, its edges brightened | can be given to any node, deserved or not |
| other mesh | another mind | the same mesh drawn dimmer, from its own seed, over the same world | follows the same rule; where two meshes disagree, tethers show it |

What carries across chapters is the mesh's behaviour more than its shape: nodes pulled
between expectation and evidence, tethers lengthening when the map leaves the world, halos
landing on whatever is given significance. The viewer can recognise that motion when the
mesh is re-formed as a face (II), a web (III), a dissolving field (IV) or a lattice (V).

## 3. Chapters

| # | Chapter | Length | Idea it shows | Dominant image | Opens on / ends on | Transition in |
|---|---|---|---|---|---|---|
| 1 | The Invisible Architect | 4:41 | perception is constructed: inference from signal | the mesh growing over the world, signal streaming in; the whole map swinging between two readings | opens bright mid-construction between title and captions / ends fitted, a few nodes drifting off | opens the film |
| 2 | The Machinery of Meaning | 5:45 | pattern and salience; expectation can make a percept | a face drawn by the mesh out of noise; halos on a chosen few; a tone ring heard with no tone | opens fitted, one point darts / ends on cue and phantom rings | crossfade |
| 3 | When the World Becomes Personal | 5:07 | aberrant salience: explanation built on wrongly weighted experience | the explanation web: spokes from a hub to unprovoked halos, tethers stretched | opens fitted / ends with the web loosened and another mind beside it | crossfade |
| 4 | Revelation and Disintegration | 6:22 | experience vs interpretation | the mesh dissolved into a bright field; a glow that reaching lines never touch; glows arising and passing | opens fitted / ends re-formed beneath passing glows | crossfade |
| 5 | The Social Construction of Normality | 5:16 | frameworks, institutions, consensus vs truth | a hex lattice under the mesh that turns with each era; minds moving together off the world | opens on the lattice / ends between lattice and world (discernment) | **clean cut** on "Imagine being born into a different century": a new frame of reference |
| 6 | The Problem of Certainty | 5:13 | the feeling of certainty is not evidence | one belief: big halo, long tether, evaluator ring, defending arcs, four probes; then a perfect circle broken open | opens on the belief's halo / ends with the mesh open, soft halos | crossfade |
| 7 | Returning to the World | 7:39 | reality pushes back; correction is shared | corrections in waves, the world refusing an imposed shape, three linked meshes converging, the world brightening | opens on the opening's problem / ends on the opening's composition, fitted and open, fading | crossfade |

## 4. Movements per chapter

All times video clock (from `_build/chapters.json` via the chapter files' `T_*` names).

**Chapter 1**: construction already under way, signal streaming (0:00) / "Light enters" signal swells (1:01) / "There is no image" mesh completes (1:19) / "A shadow could" whole map swings between two readings (2:07) / "predictive processing" nodes lag the world and snap back (2:30) / "A map is not" map offset, then settles (3:22) / "no system that makes inferences" nine nodes drift, tethers brighten (4:07).

**Chapter 2**: "Something moves" a world point darts, the mesh leans toward it / "we anticipate, recognise, associate, search" four waves / "face in a cloud" the mesh draws a face, tethers long, until "Faces" / Faces, Voices, Movement, Threats, Signs: five groups halo in turn / "only a fraction" the mesh dims to a lit few; "your name" one far node / "Dopamine" significance travelling outward along the graph / too little sensitivity (dim) vs selectivity (all halos) / "Participants learned" cue + tone pairings; "Subsequently" cue alone rings the mesh (phantom ring, no tone sound).

**Chapter 3**: Kapur, fitted / love, grief: three loved nodes bend the mesh gently (songs, places, details) / "In psychosis" halos appear on ordinary nodes, no signal behind them / "central insight" the web forms: spokes to a hub, tethers long ("disconnected from external evidence") / "heterogeneous" the hub wanders / "from outside" pull back, "from within" dive to the hub, world fades / "Compassion" the web loosens / "not a fundamentally different" another mind beside it.

**Chapter 4**: Mystical, unity, visions, sacredness: unison breathing / "temporary dissolution" boundary fades, mesh melts into a brightened world / "frightening" turbulence / six assessment spokes, one per dimension; "No single characteristic" balanced ring / "experience and its interpretation" a glow, reaching lines stop short; "additional claims" they reach further, still short / "Both conclusions exceed" two lines from opposite sides halt / "arise and pass away" unconnected glows; intensity, beauty, difficulty / "Spirituality and groundedness" mesh re-forms.

**Chapter 5**: "different century": lattice turns with language, explanations, understanding / Religion, Science, Families: three more lattices / "medicalised" an outlier enclosed by a ring / "Psychosis can profoundly" a real disturbance; "Effective treatment" it recovers / "authority" lattice brightens, mesh pinned; "merely an exercise" it eases / "Social consensus" every mind shifts together off the world; a dissenter elsewhere / "tested, criticised" all converge on the world / "Discernment".

**Chapter 6**: Confidence, Doubt, Conviction, Uncertainty: the halo's size per word / three ordinary mistakes snap back ("And yet you were wrong") / evaluator ring vs halo / "sophisticated explanations" defending arcs; "investigate" one line to the evidence / "every possible outcome" all signal bent into the belief / "expose itself" / four probes, one per question / "A final understanding" perfect circle; "resistance" world lights beyond it / maturity: open mesh.

**Chapter 7**: opening's drift / compare, repeat, communicate, adjust: four correction waves / "materials that resist" imposed shape, "Reality pushes back" it yields / intuition runs ahead, a few nodes wrong / Sleep, Nourishment, Relationships, the body: quarters firm up / "overwhelming" a turbulent patch, close-up; "dignity" it calms / "connection" other minds, bridges; "correct one another" converge / insight, error, suffering, recovery / care, curiosity, compassion waves; "part of the mystery" pull back; "construction needs to change" mesh retracts and regrows / "ordinary world": conversation, tree, hand, music light the world / "live beautifully" back to the opening's framing, fade.

## 5. Beats

Listed in each `chNN.py` as `BEATS` (6 to 20 per chapter). In chapter II the tone beats sound only on real tone trials: the phantom trials are silent, so the film itself plays the experiment.

## 6. Engagement

- Frame one: the mesh 86% grown and brighter than anywhere else, signal streaming in, fitted between the title band (+45 px) and the captions; a clip keeps the band dark until 5.3 s.
- Chapter hooks: II a point darts; III love bends the mesh; IV the boundary melts; V a lattice turns; VI one node's halo swells; VII the opening's drift returns.
- Payoffs: the face out of noise (II, ~5:45), the phantom ring with no tone (II, ~9:30), the explanation web (III, ~12:00), dissolution (IV, ~16:40), the perfect circle broken (VI, ~30:55), three minds converging (VII, ~36:15).
- Rhythm: gathers in II (trials) and III (web); breathes in IV (glows) and VII's last minutes (world brightening).
- The last chapter resolves the first: same mesh seed and the same framing between title and captions.

## 7. Look and composition

Deep black, strictly monochrome. The world is a wide ellipse (760 x 380 layout px, x0.64 on
screen: about 970 x 490 px) centred at (960, 520), so it uses the width and sits between
the top-left card corner and the captions. Each chapter has a slow camera (offset + zoom)
for its movements; close-ups never put the focal point under the caption band. The mesh
is the brightest thing on screen; the world stays faint grain so the gap between them
(the tethers) is readable.

## 8. Technique

All `lines()` for edges, tethers and rings (flat ends, negative half-width, so polylines
don't bead); `dots()` for world points, nodes, specks and salience halos (two wide, faint
dots per node). Default bloom; motion blur 4 in the full render. `common.py`: `Frame`
(layout -> screen, x0.64 around the focal point, camera), `world_pos`, `Mesh` (k-nearest
graph, growth order by graph distance), `assign` (greedy one-to-one map onto a template),
`hex_lattice`, `Signals`, `draw_*`, easing (`ramp`, `window`, `pulse`, `kf`) and
`word_time` / `phrase_time` on the chapter clock. Every chapter caches one build per t.
A frame of world + mesh + signals costs about 0.6 ms in Python, far under 50 ms.

## 9. Risks

- Too faint at 960x540: the world grain and tethers may vanish in the preview. Check full-res
  stills, raise intensities if the world reads as empty black.
- Seven chapters of the same mesh could feel like one motif drifting: each chapter gets its
  own dominant template (grid, face, web, open field, shared lattice, single halo, many
  meshes) and its own camera.
- Busy: many tethers + halos at once can turn to fog. Keep tethers to the nodes that matter
  in dense scenes (mask), and keep the world dim.
- Static stretches in long talky passages: the world always drifts, signals keep arriving,
  and every movement has a camera move.

## 10. Review log

- ch1 sheet: frame one small and dim, top row cut by the title clip; ambiguity read as random jitter; world grain invisible. Grew the opening to 86%, more margin, brighter; ambiguity is now a coherent swing of the whole map; world 0.16 -> 0.40, tethers k 0.30 -> 0.55.
- Whole-film sheet: too many frames the same idle oval net. III (web) and IV (dissolution) distinct; II, V, VI not. Stronger salience halos (shared), II mesh dimmer so the lit few stand out, IV dissolution held to "interpretation" with a faint mesh under the glow, V lattice twice as bright, VI belief with a large halo, brighter ring, arcs and probes.
- ch7: 100 s with nothing new after "wisdom": added open edges, retract-and-regrow on "construction needs to change", pull-back on "part of the mystery".
- Whisper spellings (recognize, organized, "Mitchell Faucult", dropped "Faces"): chapter phrase lookups use Whisper's words; captions are the script's.
- Ben on the first preview: low quality, not satisfying; captions too large and bold; the visual took most of the screen. Rebuilt the vocabulary: the mesh is now an ordered rose window (7 rings, 169 nodes, arcs along rings, spokes inward, growing ring by ring from the centre) over a disc of fine dust, about half the frame height, turning once per 15 minutes; salience is fine rings, not blobs; the experience and the arising glows are ripples; other minds are the same window at their own angle, so agreement is the windows merging. The face is the inner rings re-formed (outline, two eyes, mouth), kept upright. Captions 27 px Regular, glow 6 (edit.toml).
- Full render (2026-12-04, against the updated template): the frame check flagged "no hero light" in every chapter (hero+peak about 0.03% of the frame), so nothing read as the brightest point. Mesh nodes 0.55 -> 0.95 (common.py `draw_mesh`): 0.05 to 0.17% hero+peak in chapters I, II and V, with edges and dust unchanged, so the hierarchy holds. IV -> V is now a clean cut on the first word (ch05 `MORPH`, chapter IV drawn until `CUT`), since the argument breaks there; the lattice is there at once and eases its pull on the mesh over the first line. Muted check: can you see what changed before the narration tells you? At the cut, yes: rose window, then lattice.
- Still flagged after that: IV's dissolution and interpretation stretch and VI at 25% (hero+peak 0.04%). Those passages dim the mesh on purpose so one thing leads (the experience glow, the belief), so I brightened those cores (glow 0.9 -> 1.5, belief 0.9 -> 1.5) rather than the mesh, and accepted the flag.
