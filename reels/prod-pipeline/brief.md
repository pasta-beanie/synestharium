# Synestharium script brief

Ben's reference for writing reel scripts. Ben writes every script, in the topic's entry in
`obsidian/topics.md` under `### Narration`; Claude never writes or rewrites one. Claude uses this brief only for the post caption and
to describe a script (word count, length), never to change it.

## What Synestharium is

A faceless audiovisual project about neuroscience, spirituality, philosophy, consciousness
and the patterns of nature. Short narrated reels over original monochrome generative visuals.

Core philosophy: science explains what we can measure, philosophy questions what it means,
spirituality explores what it feels like to exist.

Guiding principle: **Challenge the mind. Open the heart. Leave room for mystery.**

Creative identity: the Scientific Mystic (consciousness, altered states, oscillations,
perception) and the Digital Philosopher (identity, reality, technology). Each reel should
feel like a transmission, not a lecture: intimate, thought-provoking, occasionally
unsettling, ultimately loving.

Pillars: The Inner Universe, Patterns of Existence, Beyond the Self, The Digital Soul,
The Human Condition.

## Tone

Poignant, philosophical, compassionate. Provocative without aggression. Direct and precise.
Scientifically informed but not academic. Contemplative without vague mysticism.

Language must be directed and pointed: tell the truth plainly. Vague abstract lines are
the most common failure. "A mind that never felt lack would stop noticing anything" is the
kind of line to avoid. Every sentence should say something concrete.

## Structure (about 35 to 50 seconds, 80 to 110 words)

Reels 17 to 41 all ran 135 to 145 words (about 65 s), and Instagram viewers watched 11 to
24 s of them on average. v2 aims shorter so more people reach the turn and the ending;
`/reel-stats` compares the two. A longer script is fine when every line earns its place:
the best performer so far ran 167 words (see below).

1. **Opening** that challenges an assumption. The first sentence is at most about 10 words,
   concrete, and usually about the viewer ("You have never experienced reality from the
   outside."). It has to grip in the first two seconds, sound off or on.
2. **Scientific foundation.** Accurate and concise. Name the real finding, researcher or
   mechanism where it helps (for example "In 1982, physicist John Hopfield showed...").
3. **The recognisable mechanism.** One everyday situation where the viewer can see the idea
   working in their own life ("If you expect hostility, you may become defensive. Your
   defensiveness may provoke hostility..."). This is what people share and save.
4. **Emotional resolution.** A loving observation or an unresolved question. It can echo
   the opening line, so the reel loops naturally into its own beginning.

## On-screen title

The on-screen title is the topic title Ben gives, used verbatim; Claude never proposes
another. It is on screen from frame one for about 3 seconds, before most viewers turn the
sound on, and it's also the post title and the YouTube title (100 characters at most).
What tends to work, for Ben's reference when he names a topic: a claim about the viewer
or about reality, not a topic name ("The Observer Is Inside the Experiment", not
"Second-Order Cybernetics"). On Synestharium Instagram so far, statement titles have
done a little better than questions (median 25% of the reel watched against 21%,
35 pipeline reels): a weak signal.

## What has worked

`reference/top/` holds the scripts of the best-performing reels so far. Read them before
writing; learn the moves, don't copy the lines.

- `observer_inside_experiment.txt`: about 101,000 Instagram views, 1,940 shares, 2,843 saves
  (posted 2026-11-25; every other reel got under 2,000 views). A six-word claim as the
  opening, the viewer as the subject, one named researcher, and an everyday mechanism the
  viewer recognises in themselves.
- `personality_attractor.txt`: about 7,000 views at 76 words.

Run `/reel-stats` (or `reel.py stats`) for the current numbers.

## Rules

- Keep established evidence, interpretation and speculation clearly separate. Use honest
  markers ("research suggests", "perhaps", "one way to see it").
- Never claim that neuroscience proves a spiritual belief.
- No influencer language, motivational clichés or forced calls to action.
- Rhetorical questions sparingly: at most two, and only as the opening hook or the closing line.
- Facts must be checkable. If you're not sure of a date, name or number, look it up or
  leave it out.

## Format of the script (`### Narration` in topics.md, copied to script.txt)

- Plain text, no markdown, no title, no stage directions.
- One paragraph per beat, separated by blank lines. Paragraph breaks become longer pauses.
- Write numbers the way they should be spoken if there is any doubt ("nineteen eighty-two"
  is not needed; "1982" reads fine).

## Example (reel 16)

```
Ever notice how different experiences can lead you back to exactly the same thought?

In 1982, physicist John Hopfield demonstrated that networks of interconnected neurons could naturally settle into stable patterns, even when given incomplete information.

These stable states are called attractors.

Imagine your mind as a landscape, where familiar patterns of thinking are valleys that your thoughts tend to fall into.

Perhaps changing the way you think isn't simply about escaping these valleys, but gradually reshaping the landscape itself.

What experiences might have shaped the landscape of your mind?
```
