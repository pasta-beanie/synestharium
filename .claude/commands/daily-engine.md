---
description: The daily run. Read recent reels in Buffer, pick 3 of the 5 pillars, make a 60 s clip for each with the TouchDesigner engine into td-inbox, then run /reverse-reel on each clip
argument-hint: [optional: pillars to use instead of choosing, e.g. "digital soul, inner universe, human condition"]
allowed-tools: Bash(python3 reels/:*), Bash(ffmpeg:*), Bash(ffprobe:*), Bash(ls:*), Bash(open:*), Bash(sleep:*), Bash(rm assets/td-inbox/synestharium_*:*), Read, Write, Edit, Glob, Grep, WebSearch, WebFetch
---

Ben's daily run: **$ARGUMENTS**

Three new TouchDesigner clips, one per chosen pillar, each turned into a reel with
`/reverse-reel`. Ben uploads the finished reels to Buffer himself. **Never post, schedule,
edit or delete anything in Buffer.**

Run every command from the synestharium folder. Before touching the engine, read
`td/engine/README.md` (how the engine works, how to drive it from the TouchDesigner MCP,
the checks).

Stops for Ben: none until the first `/reverse-reel` checkpoint. From there, each of the
three runs keeps its own three checkpoints (titles, script, final preview).

## 1. What has been posted lately (Buffer)

1. Buffer's `get_account`; use the organization it returns.
2. `list_posts` with `status: ["sent"]`, `includeMetrics: true`, `first: 100`,
   `sort: [{field: "dueAt", direction: "desc"}]`. Then the same with
   `status: ["scheduled"]` (already queued counts as posted for balance). The results are
   large and saved to files; read them with short `python3 -c` snippets.
3. Keep the last 7 days of sent posts plus everything scheduled. Each reel appears once
   per platform: group posts by title so each reel counts once.
4. Give each reel its pillar. Match its title against the `## <number>. <title>` headings
   in the five pillar notes in `obsidian/` (`Beyond the Self.md`, `Patterns of Existence.md`,
   `The Digital Soul.md`, `The Human Condition.md`, `The Inner Universe.md`); titles also
   map to reels through `reels/catalog.json`. A post you can't place (visual-only loops,
   unmatched titles) is left out: say how many.
5. Per pillar, note: reels in the last 7 days and scheduled, days since the last one,
   and average views and share watched where Buffer has metrics (only compare reels of a
   similar age; a handful of posts is noise).

## 2. Choose three pillars

With an argument, use the pillars Ben named (any wording that clearly means a pillar) and
skip the choosing.

Otherwise pick three of the five, in this order of reasons:

1. **Balance first.** Prefer the pillars with the fewest reels over the last 7 days and
   scheduled, then the ones longest since their last reel.
2. **Then what is working.** Between pillars that are level on balance, prefer the one
   whose recent reels kept people watching (share watched first, then views).
3. **Not the same three as the last run.** If `td/engine/exports.csv` shows the previous
   daily run used exactly these three, swap the weakest choice for the next in line.

Tell Ben in a short table: each pillar, reels last 7 days plus scheduled, days since the
last, its numbers, and **chosen** or not, with one line on why. Then carry on without
waiting (he can stop the run if he disagrees).

## 3. Open the engine

Call the TouchDesigner MCP's `project_info`.

- **It answers with `engine.toe`:** go on.
- **It answers with another project:** stop and ask Ben to save it and open
  `td/engine.toe` (never close or save his other project yourself).
- **No answer:** TouchDesigner isn't running. Run `open td/engine.toe`. The engine's own
  MCP server (`/project1/tdmcp`, port 13316) starts with it. Retry `project_info` every
  ~10 s for up to 2 minutes (`sleep 10` between tries). If it still doesn't answer, ask
  Ben to check TouchDesigner opened and that the MCP is connected, and stop.

Then check the engine is healthy: `get_errors` on `/project1/engine` is clean, and
`op('/project1/engine').par.Status` is not mid-export.

## 4. Make the three clips

List `assets/td-inbox/` first and note what is already there: those files are not part
of this run.

For each chosen pillar, one at a time, with `execute_code`:

```python
e = op('/project1/engine')
e.par.Pillar = '<slug>'          # beyond_the_self, patterns_of_existence, digital_soul,
e.SelectPillar()                 # human_condition, inner_universe
e.NewVariation()                 # a fresh random seed
e.par.Duration = 60
e.par.Testexport = False         # this export goes to the inbox
e.Export()
```

`Export()` runs in the background (about 1 to 2 minutes). Wait with `sleep 20` between
checks of `e.par.Status` until it starts with `exported`; it names the file. Only start
the next export once the last has finished. After the last one set
`e.par.Testexport = True` again.

Check each clip as soon as it lands:

- `ffprobe`: H.264, 1080 x 1920, 60 fps, exactly 3600 frames.
- The pipeline's own checks, from `reels/prod-pipeline` with the pipeline python: call
  `reel.opening_metrics(path)` (passes at more than 2.5% lit or more than 0.8 motion) and
  `reel.title_clearance(path)` (band peak must be 0). Look up their exact signatures in
  `reel.py` before calling.
- A contact sheet of 12 frames across the clip, read it, and judge it against the
  README's standard: something must happen (the pillar's turn is visible), the figure is
  compact and crisp, nothing strobes.

If a clip fails a check or is plainly weak, delete that file from the inbox (only one
this run made), remove its row from `td/engine/exports.csv`, and export again with a new
variation. At most two retries per pillar; then tell Ben and use the best one.

Report the three clips in a short table: file, pillar, seed, the two opening numbers, and
one line on what the take does. The seed is in the file name and `exports.csv`, so any
take can be remade.

## 5. Three reverse reels

Run `/reverse-reel` once per clip made in step 4, oldest first, **passing the file name**
as its argument so it never picks up an older file waiting in the inbox. Read
`.claude/commands/reverse-reel.md` and follow it in full for each, with its checkpoints:
three titles, the script, the final preview. Finish one reel (to `reel.py made`) before
starting the next.

Notes for these runs:

- The render's pillar is known. Offer titles from that pillar first; the other pillars
  are allowed only if the visual clearly fits them better, and say so.
- The engine already keeps the title band dark for the first 3.3 s and places the figure
  above the captions, so the framing checks should pass. If one fails, that's a finding
  about the engine: tell Ben.
- Three narrated reels in one day exceeds `[posting] max_per_day = 2` in
  `reels/prod-pipeline/defaults.toml`. In each run's posting slot, spread them so no
  channel gets more than two a day (the third goes to the next day).

## 6. Wrap up

Tell Ben in a few lines: the three pillars and why, the three reels (number, title, length,
`out/` file, suggested posting slot), and anything that needs his eye. Then he uploads to
Buffer.

If Ben stops partway, say where things stand: which clips are in the inbox, which reels
are made, and which are half made (`/reel continue <N>` picks those up; an unused clip
stays in the inbox for a later `/reverse-reel`).
