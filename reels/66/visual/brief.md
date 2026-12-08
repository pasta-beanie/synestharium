# Visual brief: reel 66

## 1. Concept

- **One line:** a ring of ten shapes that is culled and re-bred, generation after generation, while the thing doing the choosing moves from outside the ring to its centre.
- **Why it embodies the script:** the script's turn is who selects. First nobody (chance), then a visitor (Karl Sims), then the system itself, whose own preference shifts as it listens. The population's shapes follow whoever is choosing, so a "style" visibly emerges that no outside chooser asked for.
- **Visual direction from the topic entry:** none given. Built from the script alone.

## 2. The process the viewer should understand

- **The process in plain steps:**
  1. A population of different voices sounds in turn.
  2. Some vanish; the survivors copy themselves, slightly changed, into the gaps.
  3. An outside chooser circles the ones it likes; only those breed. The population drifts to its taste (soft, three-lobed).
  4. The chooser leaves. A listener forms in the centre, hears every voice, changes shape, and does the choosing itself.
  5. After a few fast generations every voice shares a spiky shape the outside chooser never picked.

- **Visual vocabulary:**

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| Voice | one sound in the population | closed wavy contour with two fainter inner echoes, on one of 10 slots of a ring | its outline is its genome; it brightens and swells when the playhead passes ("sounds") |
| Playhead | sounding | a pulse of brightness travelling round the ring | constant speed, one lap every 3 s; unison at the end |
| Selected mark | being chosen | a thin plain circle around a voice | only marked voices breed; unmarked ones shrink away |
| Cursor | the outside chooser (a person) | small bright ring with a dot, outside the big ring | moves round the outside, stops to mark |
| Listener | the system's own taste | one voice-like contour at the centre, joined to every voice by a faint line | pulses run inward when a voice sounds; its outline shifts; pulses run outward to mark |

- **Cause and effect:** a voice shrinks to nothing, then a neighbour visibly slides a copy of itself along the ring into the gap. The cursor stops, a circle draws, and only circled voices breed. Pulses run in along the lines, the listener changes shape, pulses run out, circles draw, the rest vanish.
- **First showing:** frame one is only the voices and the playhead. The cursor arrives alone at 12.5 s. The listener forms alone at 23 s, before its lines draw.
- **Sound-off test:** a ring of different shapes keeps being thinned and refilled with copies; first something outside picks, then something in the middle picks. By the end they have all become one strange spiky shape, and the outside chooser only watches.

## 3. Scenes

One continuous shot, fixed camera, centre (540, 960).

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over / transition |
|---|---|---|---|---|---|
| 1 | 0 to 4.8 | Imagine a population of sounds | a varied population, sounding | 10 different voices, playhead circling | hook |
| 2 | 4.8 to 12 | some vanished, others have descendants | blind selection and inheritance | 4 voices shrink away; neighbours slide copies into the gaps | same ring |
| 3 | 12.5 to 20.5 | Karl Sims, visitors selected | an outside taste shapes the population | cursor circles 4 three-lobed voices, the other 6 vanish, the 4 refill the ring | cursor is the only new thing |
| 4 | 21 to 32.5 | listen to its own offspring, change what it selects, a style emerges | the chooser moves inside and its taste drifts | cursor leaves; listener forms, lines draw, pulses in; three fast generations, listener morphing each time; all ten snap to one spiky shape | marks are the same circles as the cursor's |
| 5 | 33 to 38.5 | whether anything inside experiences beauty | the open question | lines fade, voices dim, the listener alone flares once and empties to an outline | |
| 6 | 39.5 to 44.8 | a taste different from your own | the result, seen from outside | voices bright, pulsing in unison; cursor returns and only circles, marking nothing | hold from 43.6 |

- **Turn:** 23 to 26.5 s. The choosing moves from the edge to the centre, and the centre starts changing shape.
- **Ending:** the unison population holds from 43.6 s; the dissolve (44.8 to 46.2) takes it back to the mixed population of frame one. Kept as a loop because breeding is a cycle (a new night, a new population). If Ben prefers the logo ending, set `[ending] mode = "logo"`.

## 4. Beat sheet

| Time (s) | Word | What happens | Beat tone? |
|---|---|---|---|
| 0.0 | Imagine | ring of 10 voices, playhead already moving | |
| 6.44 | vanished | 4 voices shrink away | yes |
| 8.76 | descendants | neighbours slide copies into the gaps | yes |
| 12.6 | Karl | cursor fades in outside the ring | |
| 15.8 | selected | first circle drawn (then three more to 17.0) | yes |
| 17.3 | liked | the 6 unmarked voices vanish | |
| 17.96 | shaping | the 4 chosen refill the ring | yes |
| 23.16 | the (ability) | listener forms in the centre | |
| 24.38 | listen | lines draw in, pulses start running inward | yes |
| 26.48 | change | listener changes shape, then marks its own choices | yes |
| 28.0, 29.5 | selects over time | two more generations, faster | yes (29.5) |
| 31.32 | emerge | all ten snap to the same spiky shape and orientation | yes |
| 35.7 | beauty | listener flares, then empties | yes |
| 41.06 | recognise | cursor returns, circles, marks nothing | yes |
| 43.6 | own | hold | |

## 5. Engagement and satisfaction

- **Hook:** ten distinct bright shapes in a ring, already spinning slowly with a pulse running round them. Sits between the title and the caption band.
- **Satisfying moments:** copies sliding into gaps (8.8, 18.0); circles drawing one by one (15.8 to 17.0); the snap into one shape (31.3); unison pulse (39.5 on).
- **Rhythm:** slow first generation, deliberate human pick, then three quick generations building to the snap; a quiet stretch on the question; a steady unison close.
- **Payoff:** ten identical spiky voices pulsing together while the cursor circles outside with nothing to choose.
- **Rewatch value:** the final shape is nowhere in the first frame, and the cursor never marks it.

## 6. Quality bar

60 fps, eased everything, voices grow and shrink rather than pop. Contours are tiled soft segments, checked at full res.

## 7. Look

Deep black, monochrome. Outer contours are the hero lines; inner echoes and the slot ring are faint. Brightest moments: the snap at 31.3 and the flare at 35.7.

## 8. Composition

Centre (540, 960) throughout. Ring radius 260, voice radius about 56, so the figure spans roughly y 620 to 1300: below the title's clear zone (ends 568) and above the caption band (1348). Already at the compact scale, so no opening zoom is needed. Cursor orbits at radius 365 only after the title is gone.

## 9. Technique

`lines(t)` for all contours, marks, connections; `dots(t)` for pulses, centres and the cursor dot. Generations are precomputed with a fixed seed as lifetimes per slot (genome, birth, parent, death). v3 look, default bloom, no trails, no fog, no HUD.

## 10. Risks

- Shapes too small to tell apart at phone size: keep to low harmonics, exaggerate amplitudes, make the human taste (3 soft lobes) and the final style (7 spikes, stretched) clearly different.
- Too many elements in stage 4: cursor is gone before the listener forms.
- The staged evolution could be read as a real experiment: the post caption says it is an illustration.

## 11. Review log

- Contact sheet 1 (2026-12-08): every stage reads; the trefoil population and the final spiky style are clearly different at sheet size. The snap flash at 31.9 s blew out to white, so it was cut to about a third. Full-res stills at 25.6 and 31.9 s: contours clean, no beading at joints, connection lines faint but present.
