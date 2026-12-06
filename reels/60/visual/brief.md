# Visual brief: reel 60, You Cannot Optimise Your Way Into Meaning

## 1. Concept

- **One line:** a score that is wired to a slow-growing thread tracks it faithfully, until
  it gets its own cheap inputs; then the score races while the thread stalls and thins.
- **Why it embodies the script:** Goodhart, made visible. The ring of ticks is the measure
  and the thread is the goal. At first every tick is caused by the thread, which you can see
  in a link line from the thread's head to the tick it lights. Once quick pulses can light
  ticks too, the coupling breaks, the count climbs faster than ever, and the thread fades.
  At the end the measure points at the thread again, but the thread closes itself into a whole
  form that no tick counted.
- **Visual direction from the topic entry:** none given. Built from the script.

## 2. The process the viewer should understand

- **Steps:** 1. a thread draws itself slowly, and each stretch of it lights one tick on the
  score ring (measure tracks goal). 2. the link snaps and short pulses start lighting ticks
  with tiny hops. 3. pulses multiply, the count races around the ring, and the thread slows,
  stops and fades. 4. the ticks turn inward and point at the thread again (measures in
  service). 5. the ring goes quiet and the thread closes into a complete figure that was
  never counted.
- **Visual vocabulary:**

| Element | Stands for | Looks like | Rule it obeys |
|---|---|---|---|
| thread | what matters: connection, the longer answer | one fine continuous rose curve (7 lobes) drawn by a bright head | advances only when given time; fades when neglected |
| ticks | the score | 120 short radial marks on a ring (R 330), unlit = faint, lit = bright | one tick lights per unit of input, clockwise from the top |
| link | the measure tracking the goal | a fine line from the thread head to the tick being lit | exists only while the thread drives the count |
| pulses | quick exchanges | small dots that hop in from the ring a short way and back | each hop lights one tick |

- **Cause and effect:** the link line fires from the thread head to the tick it lights,
  one beat apart. Later each pulse's return lands on the ring exactly as its tick lights.
  When pulses take over, the head visibly decelerates as the tick rate climbs.
- **First showing:** frame one shows the thread head already drawing its first lobe with the
  link reaching to the ring and ticks clicking on. Pulses arrive alone (one, then two) before
  they multiply.
- **Sound-off test:** the viewer sees a score that rises with a slow line, then gets its own
  quick inputs and races on while the line stalls and fades. At the end the line closes
  into a whole shape on its own, and the score just points at it.

## 3. Scenes

One continuous shot, centre (540, 950), no camera move.

| # | Time (s) | Script lines | Idea it shows | On screen | Carries over |
|---|---|---|---|---|---|
| 1 | 0–10.0 | numbers improve / Goodhart warned | measure tracks the goal | thread draws, link lights ticks in step | – |
| 2 | 10.0–18.5 | break down / satisfy instead | coupling breaks | link snaps at "break", first pulses light ticks | same ring and thread |
| 3 | 18.5–33.5 | conversations / count rises while connection thins | proxy races, goal thins | pulses multiply, ticks race full circle at "rises", head stops at "stop", thread fades to a ghost | same |
| 4 | 33.5–45.5 | analogy / measures can help / cannot decide | measures in service, not in charge | pulses settle, ticks turn inward to point at the thread at "help", thread re-brightens and resumes; ticks dim at "cannot decide" | same |
| 5 | 45.5–52.66 | what would you keep making room for | the uncounted whole | ring nearly dark, thread closes its last lobe on "score" and holds | logo card follows |

- **Turn:** at "break" (10.0) the link line snaps, and from then on the ring has a life of
  its own. The second turn comes at "help" (39.9), when the ticks rotate to aim at the thread.
- **Ending:** the rose closes at "score" (49.4), holds still and bright to 52.66, then the
  logo card. It doesn't loop, because the idea isn't a cycle.

## 4. Beat sheet

| Time (s) | Word | What happens | Beat tone? |
|---|---|---|---|
| 0.86 | improve | first tick lit by the link | yes (soft) |
| 10.02 | break | link line snaps | yes |
| 13.90 | tracked | first pulse lights a tick | yes |
| 16.66 | satisfy | pulse rate overtakes the thread | – |
| 24.14 | exchanges | pulses multiply | yes |
| 25.54 | stop | thread head stops | yes |
| 30.58 | rises | count completes a full lap, ring flares | yes |
| 31.72 | thins | thread dims to a ghost | – |
| 37.72 | us | pulses stilled | – |
| 39.88 | help | ticks rotate inward to point at the thread | yes |
| 44.48 | matter | ticks dim, thread alone is bright | yes (soft) |
| 49.36 | score | rose closes | yes (strong) |

## 5. Engagement and satisfaction

- **Hook:** a bright head drawing a smooth lobe at frame one, with a link line flicking to
  a ring of ticks that click on. The ring (R 330 at y 950) spans y 598 to 1302, clear of
  the title zone (to y 568) and the captions (from 1348).
- **Satisfying moments:** the link snapping (10.0), the ticks completing a lap with a flare
  (30.6), all 120 ticks swinging inward in one wave (39.9), the rose's final lobe closing
  exactly on its start (49.4).
- **Rhythm:** a calm opening, a tense build of pulses from 13 to 31, a release and breath
  at 33 to 38, the re-alignment at 40, then a slow, quiet close.
- **Payoff:** a complete, luminous seven-lobed rose inside a dim, quiet score ring.
- **Rewatch value:** the ticks the thread lit in stage 1 stay a touch brighter than the
  pulse-lit ones all the way through, so the early honest count is still visible inside
  the inflated one.

## 6. Quality bar

60 fps, eased speeds (the head's speed changes through smooth curves, never jumps). Ticks
fade on over 0.15 s. Fine lines are checked at full res.

## 7. Look

v3 default. The thread is the hero (I 0.8 to 1.0, head 1.6). Lit ticks are secondary (0.5),
unlit ticks substrate (0.12), pulses 0.6, the link 0.35. Phosphor trail short (0.25 s) for
the pulses.

## 8. Composition

Focal point (540, 950) throughout. The ring at R 330 is roughly the 0.64x scale already
(full size would fill the frame width). The rose sits inside it, radius 280.

## 9. Technique

`lines(t)` for the thread polyline (flat-end segments), the ticks and the link. `dots(t)`
for the thread head and the pulses. Thread draw progress s(t) comes from an eased speed
track, integrated numerically and normalised so it closes at 49.4. The tick count C(t) is
the count of events (link ticks plus pulse returns), each with a fixed time. Pulses come
from a seeded schedule. Cheap: about 2,500 segments per frame.

## 10. Risks

- Too many pulses could read as noise: keep them on the ring, short hops, at most about 10 at once.
- The link might not read as causal: make it fire exactly at each tick light, and keep it brief.
- Thread fading could read as a mistake: keep a visible ghost so it reads as thinning,
  not deletion.

## 11. Review log

- Sheet 1: the thread was 72% drawn before it stalled, leaving no payoff. Stage-1 speed was cut and post-"help" speed is now 2.6x, so it's 52% drawn at the stall and the last half races to close. Pulses were too faint (now 0.95, r 4.2, hop 62). Unlit ticks went 0.12 to 0.19 and S0 0.035 to 0.07 for a fuller frame one.
- Sheet 2: in stage 4 the link reached across the ring to a far tick. Now stage-4 ticks light at the tick nearest the thread head, so the measure follows the thread. Trail 0.25 to 0.18 so the pulses smear less.
