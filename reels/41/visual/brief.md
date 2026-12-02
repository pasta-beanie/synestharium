# Visual brief: reel 41, Can Something Be Alive Without Wanting to Live?

Fill in every section before writing render code. The goal is conceptual depth: a viewer
watching with the sound off should come away understanding the process the reel is about,
intuitively, from what they saw. Be concrete: name shapes, positions, times.

## 1. Concept

- **One line:** a blind local rule (compare now with a moment ago: better, keep going; worse, turn) makes a moving point drift toward a source it never sees.
- **Why it embodies the script:** the script claims direction doesn't need desire. The visual shows direction arising from nothing but a comparison and a coin flip: no line to the target, no map, and one agent often heads the wrong way. The population is still drawn in.
- **Visual direction from the topic entry:** "A minimal moving agent changes its run persistence according to recent local conditions, without a map of a destination." I follow it closely: an agent, faint contours of concentration, a short trail that shows recent sampling, and the shifting source at the end. I leave out the inset with the curved turning-probability arrow and fold the rule into the trail instead: solid trail = getting better, broken trail = getting worse. That keeps the vocabulary at four elements and avoids a diagram.

## 2. The process the viewer should understand

- **The process in plain steps:**
  1. A point swims straight, then tumbles: it stops, flickers and picks a random new heading.
  2. If things got better during the run, it keeps going longer. If they got worse, it tumbles sooner.
  3. Many points following the same rule pile up around a source none of them can see.
  4. Move the source and the crowd follows it, with no plan and no line to the goal.
  5. Up close, one point alone still looks as if it is choosing.

- **Visual vocabulary:**

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| agent | the bacterium | bright 3 px head with a 2.5 s fading trail | constant speed; straight runs; heading changes only at tumbles |
| trail texture | recent sampling: better or worse | solid while concentration rose over the last ~0.8 s, broken into dashes while it fell | computed from the agent's own history, never from the source position |
| tumble | the random turn | a 14 px ring of dots that pulses out and fades around the head, with a soft kink in the trail | probability per second is low on a solid trail and high on a broken one |
| field | sugar concentration | faint dotted concentric contours around a soft dim core | static until scene 4, then it drifts slowly |

- **Cause and effect:** the trail changes texture first, and the tumble pulse follows a beat later. A broken trail almost always ends in a pulse within ~0.5 s. Solid runs stay long. The viewer learns "dashes lead to a turn" from repetition.
- **First showing:** scene 1 shows the agent and the tumble alone on black (no field, solid trail). The field contours fade in at "better" (12.7 s), and only from then on does the trail texture change. The crowd arrives at 21 s, after the rule is understood.
- **Sound-off test:** a lone point zigzags at random, and once the contour rings appear you can see it keeps going when it heads inward and turns when it heads outward. Zoomed out, a crowd using the same zigzag gathers on the rings' centre and follows it when it moves, though nothing ever points at it.

## 3. Scenes

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over / transition |
|---|---|---|---|---|---|
| 1 | 0–11.3 | "A bacterium can swim… at random." | run and tumble, with no goal | one agent on black, close up, running straight and then pulsing into a new heading; the trail is solid | the agent and its trail |
| 2 | 11.3–21.3 | "If the last few seconds got better… That's the whole rule." | the rule: better means keep going, worse means turn | field contours fade in around the agent (source off to the upper right); inward runs stay long and solid; outward runs break into dashes and pulse quickly | the same agent; the camera stays put |
| 3 | 21.3–33.4 | "No map, no goal… teleonomy." | many agents, one rule, and they gather | camera pulls back (zoom 1 → 0.32) to show ~90 agents scattered over the field; they gradually condense on the centre of the contours, and the hero is lost among them | the field and the hero |
| 4 | 33.4–44.6 | "Living things are organised… Purpose, without a planner." | following without foresight | the source drifts slowly along an arc; the crowd smears after it like a comet, lagging behind and never leading; the source stops and the crowd condenses again on "Purpose" | the crowd and the field |
| 5 | 44.6–66.76 | "None of this tells us… another living thing wants?" | from inside you can't tell | camera dives back onto the hero (zoom 0.32 → 1.1, following it); the crowd and field fade almost to nothing; one agent keeps running and tumbling on black; a final long unresolved run, then it settles | it returns to scene 1's framing |

- **Turn:** the pull-back at "No map, no goal" (21.3 s) shows that the lone zigzag was one of many, and that together they find the source. A second turn at "None of this" (45 s): the camera goes back to the single agent, and without the context it looks wilful again.
- **Ending:** the final scene mirrors scene 1 (one point on black). The question stays open: from here, is that choice or rule? The last tumble lands on "wants" (63.4 s), then one slow run fades out over the 2 s settle.

## 4. Beat sheet

| Time (s) | Word | What happens |
|---|---|---|
| 0.0 | (frame 1) | agent already mid-run, trail present |
| 1.9 | "sugar" | first tumble pulse |
| 5.5 | "coli runs" | long straight run begins |
| 7.74 | "tumbles" | tumble pulse, sharp new heading |
| 12.74 | "better" | contours fade in; the agent is on an inward run, trail solid, run keeps going |
| 16.18 | "worse" | agent heading outward; trail breaks into dashes |
| 16.96 / 17.3 | "tumbles more" | two quick pulses |
| 19.68 | "rule" | inward run again, solid and long |
| 21.34 | "No map" | pull-back starts; the crowd fades in |
| 24.22 | "drifts" | crowd density visibly leaning toward the centre |
| 31.46 | "teleonomy" | crowd condensed on the source: the first "it found it" moment |
| 34.28 | "organized" | source begins to drift along an arc |
| 39.04 | "planning" | crowd strung out behind the source like a comet |
| 42.16 | "Purpose" | source stops; crowd condenses on it again |
| 45.02 | "None" | dive back to the hero begins |
| 47.06 | "feels" | crowd and field mostly faded |
| 50.2 | "direction" | the hero makes a long solid run |
| 56.62 | "steer" | tumble pulse |
| 63.4 | "wants" | last tumble pulse |
| 64.8–66.76 | (settle) | one slow run, fading to black-ish before the logo |

## 5. Engagement and satisfaction

- **Hook (first 1 to 2 s):** the agent is already running across frame 1 with a long glowing trail, and the first tumble pulse fires at 1.9 s. The point visibly "decides" before the viewer knows anything.
- **Satisfying moments:**
  - 12.7 s: the contours fade in, and the agent's earlier path suddenly makes sense against them.
  - 16.2–17.7 s: the trail shatters into dashes, then two quick pulses (cause, then effect).
  - 21.3–24 s: the pull-back shows the single zigzag was one of ninety.
  - 31.5 s: the crowd has condensed into a bright knot on the centre of the rings.
  - 42.2 s: after chasing the moving source, the crowd snaps back into a tight knot.
  - 63.4 s: the last pulse, alone, echoing the first one at 1.9 s.
- **Rhythm:** sparse and intimate (0–21 s), widening and building density (21–33 s), a flowing chase (34–42 s), release (42 s), then intimate and quiet again (45 s to the end). Tumbles every 1–4 s keep it from going static.
- **Payoff:** the knot forming on a source no agent can see, then a lone point on black that once more looks as if it chooses.
- **Rewatch value:** on a second watch you can predict every tumble from the dashes a beat before it fires. The hero's dive at 45 s lands on the same agent that was lost in the crowd.

## 6. Quality bar

- 60 fps, constant agent speed, tumbles with headings eased over 0.25 s (no instant snaps), the camera zoom eased in log space.
- Trails are sampled by arc length (dot spacing ~1.6 px on screen at any zoom), so lines stay continuous with no beading. The dash pattern is fixed along arc length, so dashes don't crawl.
- Contours are dotted rings with fixed angular spacing in screen px, dim (0.12), so they never compete with the agents.
- Check a 1080x1920 still of the trail and a pulse for beading and halo banding.

## 7. Look

Pure black. Agent heads at full brightness (intensity 1.0, radius 2.6 px); trails fade from 0.7 to 0 over 2.5 s at 1.2 px; tumble pulse rings at 0.6, 1 px dots; contours at 0.10–0.14; the source core is a soft dim cluster (0.25). Agent speed ~110 px/s at zoom 1. In the crowd scenes the agents shrink with the zoom only partly (radius x0.7), so the knot glows without blowing out. Peak brightness is the knot at 31 s and 42 s.

## 8. Composition

Focal point (540, 760) throughout, SCALE = 0.8. Scenes 1, 2 and 5: the camera keeps the hero within ±220 px of the focal point (soft follow). Scenes 3 and 4: the camera centres on the field's source, so the knot sits on the focal point and the crowd occupies roughly y 300–1220. Caption band 1329–1470 and the bottom 400 px are only reached by faint outer crowd agents and contours, never by the focus.

## 9. Technique

Everything is dots for the reel 21 render.py (unchanged). `sim.py` precomputes all agent paths once at import, on a fixed 240 Hz world clock with seed 41: positions, headings and tumble times. The hero is scripted (a list of tumble times and headings) until 21.3 s, then it follows the rule like everyone else. The rule: memory window 0.8 s, dc = c(now) − c(0.8 s ago); tumble rate 0.35/s if dc > 0, 2.2/s if dc < 0. The source path is a function of t. The camera is keyframed (centre and zoom), and `dots(t)` projects the trail and history samples. Cost: about 90 agents × ~200 trail dots plus rings, ~25k dots per frame.

## 10. Risks

- A single success looks intentional: that's what scene 3 is for. Many agents, visible wrong-way runs, and only the average converges.
- Dashes could read as decoration: they appear only after the field does, and they always precede a pulse. Check on the contact sheet.
- Convergence could be too slow to read in ~10 s: tune speed, tumble rates and the starting spread; agents may start partly pre-warmed (sim starts at t = −6 s) so the drift is already underway.
- The crowd could be too busy: cap it at ~90 agents and use shorter trails when zoomed out.
- The scene 5 dive needs the hero to be findable: brighten its head slightly from 44 s.

## 11. Review log

After each contact sheet: did the sound-off test pass, scene by scene? What you changed.

- **v1 (low-res preview):** scenes 1–2 pass sound-off: the zigzag, the rings fading in, and dashes before each tumble read clearly. The first version doubled back over its own trail on the outward run (changed that heading from 150° to 105°) and its trail was too short to show history (lengthened from 2.5 to 5 s, zoom 1.15). In scene 3 the crowd was already gathered before the pull-back because of the −6 s pre-warm: the crowd now spawns at 18.8 s scattered over a 1600 px radius, moving at 220 px/s with memory 0.35 s and tumble rates 0.5 and 10 per s, and visibly condenses between 21 and 31 s. In scene 4 the camera followed the source, so its motion was invisible: the camera is now fixed on the arc midpoint and the arc lengthened to 1.1 rad, so the rings slide down-left and the crowd smears after them. Scene 5: the hero is brightened from 44 s so the dive lands on a findable point. Tumbles on "steer" and "wants" are confirmed. The crowd moving faster than the hero isn't noticeable because the zoom levels differ.
