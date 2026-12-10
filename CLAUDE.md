# CLAUDE.md: Synestharium

Ben's faceless neuroscience and philosophy channel: short vertical reels and long-form YouTube videos, narrated in a local synthetic voice over code-built or TouchDesigner visuals.
Full pipeline documentation: `reels/prod-pipeline/README.md`. Read it before changing the pipeline.

## The one rule that matters most

**Ben writes every script. Claude never writes, drafts, rewrites, tightens or suggests wording for one.**
Scripts live in the topic's entry under `### Narration` and are copied verbatim. If an entry has no script, say so and stop.
Everything else (narration, visual, edit, captions, post text, QA, stats) is Claude's job.
The on-screen title is the topic title Ben gives, used verbatim. Never propose another.
The one exception is `/reverse-reel`, where Ben has asked Claude to propose three titles and write the script for the one he picks. It covers that reel only.

## How work starts

- `/reel <topic number or title>`: a reel from `obsidian/topics.md`. It stops for approval at the script, at the visual preview and at the final preview.
- `/reel continue <N>`: pick up a half-made reel.
- `/reverse-reel [file]`: a reel that starts from a render in `assets/td-inbox/`. Claude analyses it, researches it, offers three titles, writes the script for the chosen one, then follows `/reel`. It stops at the titles, at the script and at the final preview.
- `/youtube <title>`: a long-form video from `youtube-videos/topics.md`. It stops once, at the 960×540 preview.
- `/daily-engine [pillars]`: the daily run. Reads recent reels in Buffer, picks 2 of the 5 pillars, makes a 60 s clip for each with `td/engine.toe` into the inbox, then runs `/reverse-reel` on each. Ben uploads to Buffer himself.
- `/reel-stats`: performance per reel, pulled from Buffer.

The commands live in `.claude/commands/`. The fixed steps are the scripts in `reels/prod-pipeline/` (`reel.py`, `assemble.py`, `render_visual.py`, `youtube.py`). Run everything from this folder as `python3 reels/prod-pipeline/<script> ...`.

## Layout

- `obsidian/`: Obsidian vault of topic ideas and scripts (`topics.md` and other notes).
- `reels/<N>/`: one folder per reel (script, narration, captions, visual, `edit.toml`, `post.txt`, `out/`).
- `reels/prod-pipeline/`: the pipeline code, configs (`defaults.toml`, `youtube.toml`), visual briefs and fonts. `reference/reel21/` is the visual reference.
- `reels/catalog.json`: the record of every made reel.
- `youtube-videos/`: `topics.md` plus one folder per video. Never pruned.
- `assets/voice/`: offline Kokoro voice (`voice_card.toml`). `assets/td-inbox/`: TouchDesigner renders waiting to be used, oldest first.
- `td/`: TouchDesigner scenes for the channel. `td/engine.toe` makes fresh visuals for the five pillars and exports them to the inbox: read `td/engine/README.md` before using or changing it.
- `setup-windows.md`: setup for the Windows PC. Its `~/Documents` paths are on that machine. Leave them.

## Python here is different

This project does not use a `.venv` in its folder. The pipeline and the voice have their own venvs in `~/.venvs/`, kept out of Dropbox on purpose:
- `~/.venvs/synestharium-pipeline`: Python 3.14. `_venv.py` restarts the scripts in it automatically, so plain `python3` is correct here.
- `~/.venvs/synestharium-voice`: Python 3.12 (Kokoro doesn't run on 3.13 or later).

## Visual standards (short version)

- Crisp, ordered geometry with lots of black space around a compact figure. Reel 21 is the bar.
- The visual should show the reel's process ("depth" means conceptual, not 3D). Fill in `visual-brief.md` before writing render code, then show a low-res preview.
- Self-built visuals default to SCALE 0.64. Keep the opening clear of the title (`reel.py check` fails on overlap).
- Captions small and light.

## Careful

- **Reel folders are temporary.** A daily scheduled task (`prune-old-reels`) permanently deletes numbered reel folders untouched for 7 days. Git keeps scripts, captions, post text and visual code.
- **Media stays out of git** (`.gitignore`): audio, video, images, `_build/`, `out/`. Dropbox backs those up.
- Always commit and push your own work when a task is done, without asking (Ben, 2026-12-10). If there are uncommitted changes that aren't from this session (often vault notes, or reel files deleted by `prune-old-reels`), report them and leave them out of the commit.
- Remote: `pasta-beanie/synestharium`.
