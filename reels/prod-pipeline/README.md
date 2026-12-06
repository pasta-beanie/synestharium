# Synestharium production pipeline

## The one command

In Claude Code, from the `synestharium` folder:

```
/reel 4                     # topic 4 in the Obsidian vault
/reel Emergence Already Lost Once
/reel <any new topic>
/reel continue 18           # pick up a half-made reel
/reel-stats                 # how every reel is performing (from Buffer)
```

Topic ideas live in the Obsidian vault (`obsidian/`), as `## <number>. <Title>` entries
in `topics.md` (or any other note), in the format shown at the top of that file. A finished
reel gets a **Made:** line under its entry, and a `made.txt` in its own folder (the folder
copy is the lasting record, so made entries can be cleaned out of the vault).

1. Makes the next numbered folder in `reels/`.
2. Copies your script from the entry's `### Narration` section in topics.md into `script.txt`
   word for word (you write every script; Claude never does), reports its length, and
   proposes the on-screen hook title. **Stops for your approval.**
3. Narrates it with your local voice (dry).
4. Writes the captions and works out the timing.
5. Visual: if there's a TouchDesigner render in `assets/td-inbox/`, it takes the oldest one
   and moves it into the reel folder. If the inbox is empty, Claude Code builds the visual
   in code (reel 21 is the reference, kept in `reference/reel21/`), and **stops for your approval** of a low-res preview.
6. Renders a preview (hook title, Ethereal voice, ducked music with beat tones, word-by-word
   captions, loop ending) and drafts the post caption (`post.txt`). **Stops for your approval.**
7. Renders the final and a short visual-only loop to `reels/<N>/out/`, checks both
   (`reel.py check`), and marks the reel made (`reel.py made`, which also records it in
   `reels/catalog.json` for `/reel-stats`).

The command itself is `.claude/commands/reel.md` (the only copy). The fixed steps are in
`reel.py`, `assemble.py` and `render_visual.py`, and you can run them by hand too.

## Long-form YouTube videos

```
/youtube The Architecture of Madness     # a '# ' heading in youtube-videos/topics.md
```

Each video is a `# <Title>` entry in `youtube-videos/topics.md`, and its `## ` headings are
its chapters. The command copies the script verbatim, narrates it, builds a code-generated
visual chapter by chapter (16:9, 1920×1080 at 30 fps, crossfading between chapters), and adds
your title, word-by-word captions, chapter cards, the ducked music bed with beat tones (at
−14 LUFS), a thumbnail and a description with chapter timestamps. It **stops once**, at a
960×540 preview, then renders the final unattended (about 1.4 min per minute of video).
Videos live in `youtube-videos/<N>/` and are never pruned.

The command is `.claude/commands/youtube.md`; the steps are `youtube.py` (its docstring
lists every subcommand and what a chapter visual defines), with settings in `youtube.toml`
layered over `defaults.toml`, and the visual brief template in `youtube-visual-brief.md`.
Chapter renders are cached: changing one chapter redraws only it and the crossfade into the
next. The audio is mixed in blocks, so a 30-minute mix fits in this Mac's memory.

## The scripts

Run from the `synestharium` folder. A reel can be given as `reels/17` or just `17`.

| command | what |
|---|---|
| `reel.py init "<title>" --entry 29` | new numbered reel folder, linked to its topics.md entry |
| `reel.py script reels/17 [--entry 29]` | your script: the topic entry's `### Narration` → `script.txt`, verbatim |
| `reel.py narrate reels/17` | `script.txt` → `narration.wav` (dry voice) |
| `reel.py visual reels/17` | take the oldest TouchDesigner render from the inbox, if any |
| `reel.py status [reels/17]` | which stage each reel has reached, what's next, what's out of date |
| `reel.py check reels/17` | QA the final render, captions and `post.txt` (exit code 1 on a FAIL) |
| `reel.py made reels/17` | write `made.txt`, the vault's Made line and the catalog entry |
| `reel.py catalog` | record every made reel that still has a folder in `reels/catalog.json` |
| `reel.py stats [--import <file>] [--platform instagram]` | performance per reel from Buffer metrics (`/reel-stats` fetches them) |
| `assemble.py reels/17 --captions` | captions and `_build/timing.json` only |
| `assemble.py reels/17 --preview` | 540×960 preview |
| `assemble.py reels/17` | final, 1080×1920 at 60 fps |
| `assemble.py reels/17 --cutdown` | ~11 s seamless visual-only loop with music and tones, for a separate post |
| `render_visual.py reels/17 [--preview \| --contact \| --stills 12,30]` | render a code-built visual from `visual/sim.py` |
| `reel.py prune [--days 7] [--dry-run]` | **permanently** delete reel folders untouched for that long (runs daily) |

All of these are `python3 reels/prod-pipeline/<script> ...`.

### Files in a reel folder

| file | what |
|---|---|
| `script.txt` | the approved script |
| `narration.wav` | dry narration |
| `captions.srt` | captions: edit freely, your edits are kept |
| `visual_td.mov` or `visual.mp4` | TouchDesigner render, or Claude's render (its `sim.py` is in `visual/`) |
| `edit.toml` | this reel's overrides (caption size, music, ...) |
| `post.txt` | the post caption: title, background, 5 hashtags |
| `made.txt` | written by `reel.py made` when the reel is finished |
| `out/` | preview, final and the short loop (`_loop.mp4`) |
| `visual/beats.json` | the visual's beats (from `sim.BEATS`), which become tones in the mix |
| `_build/` | working files: Whisper words, timing, and a record of what each render was made from |

## Safety nets

- **Reel folders are temporary.** A daily scheduled task (`prune-old-reels`) runs
  `reel.py prune`, which permanently deletes any numbered reel folder nobody has touched for
  7 days: finals included, so download or upload what you need within the week. Git history
  keeps each reel's script, captions, post text and visual code. `reels/last_reel.txt` keeps
  reel numbers counting up, deletions are logged in `reels/prune.log`, and everything the
  pipeline relies on lives in `prod-pipeline/` (see `reference/README.md`).

- **Git.** The `synestharium` folder is a git repository. Pipeline code, configs, briefs, reel scripts,
  captions and post text are tracked; media and build output aren't (see `.gitignore`;
  Dropbox still backs those up). Commit after changing the pipeline, so any change can be
  undone with `git diff` / `git checkout`.
- **Out-of-date inputs stop the assembler.** `assemble.py` stops if `script.txt` changed
  after the narration, if `captions.srt` is older than the narration, if captions run past
  the end of the narration, or if a code-built `visual.mp4` is shorter than the narration
  needs. `--force` carries on anyway.
- **Render records.** Each preview and final writes `_build/render_preview.json` or
  `render_final.json` (input fingerprints plus the full settings). `status` and `check` use
  them to tell when a render no longer matches its inputs.
- **`check`** catches a wrong size, fps or pixel format, a wrong length (override with
  `[check] length_s` in `edit.toml`, as reel 23 does), missing audio, loudness away from
  `[mix] target_lufs` (±1), a stale final, a loop seam that doesn't match, captions over 2
  lines, and a malformed `post.txt` (it warns when `#synestharium` is missing, the caption
  opens with a date, or there's an em dash). It also warns about a weak opening (too dark or too
  still in the first 1.5 s), a script over 110 words, a missing short loop and missing beats.

## Stats

`reel.py stats` reads only the Buffer channels listed in `[stats] channels` in
`defaults.toml` (Synestharium's Instagram, TikTok and YouTube; @bnsh_av shares the Buffer
organisation and is left out). It keeps one post per reel and platform (the most viewed,
so a failed post and its re-post don't count twice), matches TikTok posts by title prefix
(Buffer returns TikTok captions on one line), shows YouTube watch time as `-` (Buffer
doesn't report it), and compares pipeline reels with the hand-made posts.

## Posting cadence

From Buffer data (posts 17 November to 5 December 2026): TikTok and YouTube Shorts hold
back posts that follow the same channel's last post within a few hours. On TikTok a post
8 h or more after the previous one had a median of ~220 views; under 4 h, ~18. The 1 to 4
December run (5 to 12 posts a day) took TikTok from ~600 to ~15 views a post; two posts on
5 December brought it back. Instagram barely changed. The rule lives in `[posting]` in
`defaults.toml` (2 narrated reels a channel a day, 8 h apart); `/reel` ends by suggesting
a slot that keeps it, and `reel.py stats` prints views by gap so the effect stays visible.

## Pipeline v2 (from reel 42)

Built from the Instagram numbers for reels 17 to 41: people watched 11 to 24 s of ~65 s
reels, and visual-only posts seemed to reach 2 to 5 times more people (that figure turned
out to be @bnsh_av's posts mixed into the stats; on Synestharium alone visual-only and
narrated posts get about the same views, see "Stats" below). `reel.py catalog` records
which version made each reel, so `/reel-stats` can compare them.

| | v1 (reels 17-41) | v2 |
|---|---|---|
| Opening | visual only, often near-black | hook title on screen from frame one; the visual brief and `check` require a bright, moving frame one |
| Length | 135-145 words, ~65 s | a suggestion for your scripts: 80-110 words, 35-50 s (a target to test, not a law) |
| Ending | 2 s settle, then 3 s logo card | dissolves back into frame one so it loops; small logo watermark |
| Captions | Italic 44 px, whole phrase | Medium 32 px spaced capitals with a faint glow; phrase shown dim, each word brightens as it's spoken |
| Sound | music at a constant level | music dips under the voice; soft tones on the visual's beats; mix set to −15 LUFS |
| Renderer | glowing dots | adds lines, bloom and motion blur |
| Reach | one post | plus a ~11 s seamless visual-only loop (`--cutdown`) |

Everything is a setting: an older reel's look comes back with `[ending] mode = "logo"`,
`[captions] reveal = "phrase"`, `[tones] enabled = false`, `[music] duck_db = 0`, and
`BLOOM = 0`, `MOTION_BLUR = 1` in `sim.py`.

---

# The assembler

The CapCut edit for TouchDesigner reels, as one command.

## What it does

| Step | Here (settings in `defaults.toml`) |
|---|---|
| Trim the visual | Narration length + 2 s (`[timing]`) |
| Hook title | `[title]`: cinematic (Medium 38 px, spaced capitals, faint glow, hairline rule), on screen from frame one for 2.8 s, then fades. Text from `[title] text`, else `post.txt`'s first line. Font, size, case and tracking can be set per line for a two-tier title |
| Ethereal voice filter, dialled back | A bright, airy stereo reverb (wet 0.22, 2.0 s tail) blended with the dry voice (approximation, tunable in `[ethereal]`) |
| Music | `waves.mp3` at −12.5 dB, dipping 5 dB under the voice (`duck_db`), short fades. Set `[music] file = ""` for none |
| Tones | `[tones]`: a soft bell on each visual beat (`visual/beats.json` or `[tones] times`), A minor pentatonic, with reverb |
| Loudness | `[mix] target_lufs`: the whole mix is set to −15 LUFS, then peak-limited |
| Captions | `[captions]`: cinematic (Public Sans Medium 32 px, spaced capitals, faint glow), mid-bottom; the phrase shows dim and each word brightens as it's spoken (`reveal = "phrase"` for v1; `case`, `tracking`, `glow` to change the look) |
| Ending | `[ending] mode = "loop"`: the last 1.4 s dissolve into frame one, plus a small logo watermark (`[watermark]`). `"logo"` gives v1's blink into the Seed of Life card |
| Short loop | `--cutdown`, `[cutdown]`: ~11 s of the busiest stretch, end crossfaded into its start, music and tones only |

Full-range TouchDesigner renders (MJPEG `.mov`, `yuvj420p`) are converted to standard
limited-range `yuv420p`.

## One-time setup (Mac)

```bash
brew install ffmpeg
/Library/Frameworks/Python.framework/Versions/3.14/bin/python3 -m venv ~/.venvs/synestharium-pipeline
~/.venvs/synestharium-pipeline/bin/python -m pip install -r reels/prod-pipeline/requirements.lock.txt
```

The scripts restart themselves inside `~/.venvs/synestharium-pipeline` when it exists
(see `_venv.py`), so you still run them as `python3 reels/prod-pipeline/...`. The venv lives
outside Dropbox on purpose. `requirements.txt` holds the pins that matter;
`requirements.lock.txt` is the exact set. To upgrade, change a pin, reinstall, re-assemble a
finished reel into a scratch folder and run `reel.py check` on it before making new reels.
`SYNESTHARIUM_NO_VENV=1` bypasses the venv. The narration voice has its own venv (see
`assets/voice/README.md`).

The first caption run downloads the Whisper model once.

## By hand, for any folder

1. Put in a folder: the visual (`.mov` or `.mp4`), the narration `.wav`, and the script
   `.txt` (optional, but it makes caption spelling exact).
2. Write the captions and check them:
   ```bash
   python3 reels/prod-pipeline/assemble.py path/to/folder --captions
   ```
   Open `captions.srt` and fix any word, line break or timing by hand. Your edits are kept
   on every later run.
3. Quick preview (540×960): `assemble.py path/to/folder --preview`
4. Final (1080×1920, 60 fps): `assemble.py path/to/folder`

Output goes to `out/` in the folder. Working files go to `_build/`.

## Per-reel changes

`edit.toml` in the reel folder holds only the lines you want to change, such as caption
size, a different music bed, or the trim in-point (see `edit.example.toml`). Everything else
comes from `defaults.toml`.

## Notes

- If a TouchDesigner render is shorter than it needs to be, it loops, and the script tells
  you. A code-built `visual.mp4` that's too short stops the assembler instead.
- `--recaption` regenerates `captions.srt` from scratch (your edits are overwritten).
- The logo's Y follows CapCut's convention: pixels up from the centre of the frame.
- The Ethereal filter is a recreation, since CapCut's filter isn't available outside
  CapCut. If it doesn't sound right, export a short line from CapCut with the filter on
  and compare: `wet`, `decay_s` and `wet_lowpass_hz` make the biggest difference.
- Public Sans is included in `fonts/` (SIL Open Font License, see `fonts/OFL.txt`).
