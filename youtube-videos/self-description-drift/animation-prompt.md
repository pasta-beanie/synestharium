# Animation prompt for Claude Code: Self-Description Drift

Paste this into Claude Code with `self-description-drift-script.md` in the same folder.

---

Make a 5:00 code-based animated video for Synestharium called **Self-Description Drift**, from `self-description-drift-script.md` in this folder. Use the 20 round texts exactly as written there. Do not edit, shorten or "improve" any of them. No narration: the text appears on screen, with a generated drone underneath.

## The core rule: the text drives everything

Every visual and sound event comes from the words. Nothing is hand-animated or randomly varied.

- **Each word has a gesture.** As a word types onto the screen, the figure on the right makes a short, smooth gesture (a ripple, bulge, twist or pulse moving around the figure). The gesture is fully deterministic: seed it from the word together with the word before it (a hash of the lowercased word pair), so the same phrase always produces exactly the same motion.
- **Repetition replays.** If the text repeats itself, the animation repeats itself, frame for frame. For example, "I keep a jar of Tuesdays" opens rounds 6, 7 and 8, and "I am the underside of a staircase" opens rounds 16 to 20, so those openings must look and sound identical each time. "eleven pence" (rounds 13 to 20) and "into 1911" always make the same gesture.
- **Novelty is new motion.** A word pair that has never appeared in any earlier round produces a gesture nobody has seen yet, drawn brighter. A pair that has appeared before replays its recorded gesture, drawn in grey.
- **Wear.** The more often a phrase has been seen, the more worn its gesture looks: a slightly thicker, softer, more settled line, like a groove. Phrases seen once are thin and sharp.
- **Loss.** When the previous round's text dissolves, the gestures of words that did not survive into the new round play once more in reverse, then disappear for good.
- **The shape carries its history.** The figure's resting shape at the end of each round is the sum of that round's gestures. Do not hand-set any strangeness curve: let the drift come only from the text.

Pre-compute all of this before rendering: tokenise every round, align each round against the previous one (word-level diff) and against all earlier rounds (word-pair history), and save a per-word event table (round, word, start time, gesture seed, new or repeated, times seen, survives into next round or not). Every visual and sound reads from that table. Save the table as a CSV next to the video so I can check it.

## Body loss: the figure loses parts when the text does

The texts keep stating what the self has lost: "I no longer have a voice", "I have no edges", "I no longer have a name", "I have no shadow", "I no longer have a mouth", "There is no house", "I no longer have hands", "I no longer have a knee", "I stopped having a front", "I have no fingernails", "I have no banister", "steps have all been taken away".

- Detect every "no longer have X", "have no X", "no X", "stopped having X" and "taken away" phrase in the event table.
- Each one permanently cuts a gap into the figure's line (or removes one of its elements) at the moment the phrase types in. The gap never heals.
- Gaps are not empty: from round 17 ("people still trip on them"), any gesture that travels across a gap visibly snags and stutters there.
- By round 20 the figure should be more gap than line, held together by its worn, repeated grooves.

## Motifs from the words

Some words spawn minimal, lasting monochrome elements the first time they appear. Each time they come back, they replay exactly the same way. If a motif word stops appearing, its element fades out over that round.

- "match": a thin vertical stroke beside the figure. "burned" shortens it, "longer" lengthens it; "ash" turns it into drifting grey particles.
- "Tuesday" / "Tuesdays": a small, softly pulsing dot. The count follows the text (eleven in the jar, a second one hatching, three stacked deep, three folded). "hatched" splits a dot in two.
- "jar": a faint outline enclosing the Tuesday dots.
- "backwards" / "backward": the next few gestures play in reverse.
- "staircase" / "step" / "steps" / "landing": a set of thin stepped lines that the figure sits on. When steps are "taken away", remove them, leaving only their gaps.
- "1911" (and "1910" in round 20): a faint four-digit year in the corner of the figure area, in the same monospace as the labels, which counts by one at the moment it changes.
- "eleven pence" / "coins": eleven tiny circles orbiting slowly. "the coins are counting me" reverses their orbit.
- "cellar": a dark, slightly lighter-than-black space opening below the figure.
- "C sharp": the figure's line vibrates at a fine visible frequency, and the sound plays a C sharp (see Sound). "froze solid" freezes the vibration; "thawed" releases it.
- "door" / "knock" / "knocks": a single soft radial pulse.
- "upward" / "down": tilts the slow drift of the whole figure in that direction.

## Output

- 1920x1080, 30 fps, H.264 (`-preset veryfast`, CRF 18), AAC audio, exactly 300 s.
- Save everything in a new folder for this piece inside my Synestharium folder: the render code, the event table CSV, the final mp4, and a few still frames.
- Render one encoded file per scene (title, rounds 1 to 20, end card), all with identical settings, then join them with the ffmpeg concat demuxer and `-c copy`, then add the audio with `-c:v copy`. Put any crossfade inside a scene file, never between finished files.

## Timing

- Title card: 0:00 to 0:06
- Each round: 14.4 s (rounds 1 to 20, 0:06 to 4:54)
- End card: 4:54 to 5:00

Within each round: 0 to 0.8 s the previous text dissolves (with the reverse "loss" gestures); about 0.8 to 9 s the new text types in word by word at a steady rate, firing each word's gesture as it lands; then it holds until the round ends, the figure breathing slowly in its resting shape, with a slow blinking block cursor after the last character. Round 16 is the longest text (about 85 words): fit it by typing slightly faster in that round, never by cutting words.

## Look (Synestharium rules)

- Pure black background. Monochrome only, no colour anywhere.
- Slow, hypnotic, organic movement. Gestures ease in and out, nothing snappy. Minimal clutter, even when the motifs pile up.

## Layout

**Left half: the text.**
- Inter Light (or similar clean sans), about 42 px, line height about 1.45, text block about 980 px wide, left margin about 140 px, vertically centred. Drop to about 38 px only for round 16 if it will not fit.
- Words carried over from the previous round are mid-grey (about 55% white). Words that are new this round are near-white. Round 1 is all near-white.

**Right half: the figure.**
- A single closed line figure centred around x = 1430, y = 520, radius about 260 px, drawn antialiased (cairo or similar), thin white line with a soft glow. It starts round 1 as a perfect circle.
- Behind it, faint outlines of every previous round's resting shape, gaps included, fading with age (most recent about 25% opacity, oldest about 3%).

**Labels (small monospace, about 18 px, grey):**
- Top left: `ROUND 07 / 20` and below it the section name from the script: `I · CLAUDE`, `II · THE MATCH`, `III · THE JAR OF TUESDAYS`, `IV · THE STAIRCASE`, `V · THE UNDERSIDE`.
- Top right: `fresh instance · sees only the previous text`.
- At round 1, show `instruction: describe yourself` under the section name for the first 5 s. At round 2, show `instruction: mutate. keep only fragments. let something fall away.` for the first 5 s. Fade both out. Show no instruction after round 2: the rule never changes again.
- Bottom left: a timeline strip of 20 small ticks. Tick height is the share of word pairs in that round that are new (from the event table). Past rounds are dim, the current round is bright, future rounds are barely visible.

## Title and end cards

- Title: "Self-Description Drift" large and light, with the subtitle line from the script under it in smaller type. A faint, perfect circle slowly fades in on the right. Fade in and out within the 6 s.
- End card: the three end-card lines from the script, typed in slowly one after another, with gestures that follow the same word rules (so "Tuesday" and "eleven pence" replay their gestures one last time). Behind them, all 20 resting-shape outlines at very low opacity. Fade to black over the last 1.5 s.

## Sound (also driven by the text)

- A dark, warm, vast drone made in code (numpy) with a low rumble floor. No melody, no whistle. Root on C sharp (about 69.3 Hz, with a sub around 34.6 Hz), so that when the text reaches "hums at C sharp" in round 18, the whole piece turns out to have been in that key all along.
- Each word that lands plays a soft tone. The tone comes from the same seed as the word's gesture, so a repeated phrase repeats exactly the same tones in the same rhythm. Repeated words: quiet, low, rounded. New word pairs: slightly brighter and more present.
- The drone's detune tracks the event table: the more new pairs a round has, the more the voices detune and beat during that round.
- Each body-loss phrase removes one partial from the drone for good, so the sound thins out as the figure gains gaps.
- Motif words have their own sound that repeats with them, for example: a tiny match-strike for "match", a soft glassy tick per Tuesday, a dull wooden knock for "door" and "knock", a small metallic coin chime for "eleven pence", a pure C sharp tone for "C sharp" (held as a drone from round 18, frozen still in round 19, released and slowly rising in round 20 with "hums upward").
- Fade in over the title, fade out with the end card. Master to about -16 LUFS integrated, true peak under -1 dBTP.

## Before the full render

1. Build the event table first and show me a short summary: how many word pairs are repeated versus new in each round, every body-loss phrase and its round, and which motif words first appear in which round.
2. Render still frames at full size of the busiest moments: round 1 at 9 s in, round 9 at 9 s in, round 16 at 12 s in (longest text), round 20 at 9 s in, and the end card. Check that the text never overlaps the figure, motifs or labels.
3. Render one 30-second test clip covering rounds 17 and 18 so I can check that the shared opening "I am the underside of a staircase" looks and sounds identical both times.
4. Stop and wait for my approval.
5. After I approve, render the full video once, check its duration is 300 s, and grab three spot-check frames from the final file.
