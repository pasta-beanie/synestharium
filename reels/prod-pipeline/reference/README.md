# References

Material the pipeline relies on, kept here because reel folders are pruned after a week
(`reel.py prune`). Nothing in `/reel` should point at a numbered `reels/<N>` folder.

## reel21: the visual standard

Reel 21 ("Right Now I Am Thinking With Thousands of You"), the kaleidoscope visual Ben
approved as the standard for code-built visuals: multiple scenes, a small consistent visual
vocabulary, cause and effect legible with the sound off.

| file | what |
|---|---|
| `visual/sim.py` | the sim: read the docstring and the `dots(t)` interface only |
| `visual/brief.md` | its visual brief (skim the scene table at most) |
| `_build/timing.json`, `_build/words.json` | what `sim.py` loads, so it still renders |
| `script.txt`, `post.txt` | the script and post caption |
| `out/reel21_final.mp4`, `out/reel21_contact_sheet.png` | the approved result (media: on disk, not in git) |

Render it like any reel:

    python3 reels/prod-pipeline/render_visual.py reels/prod-pipeline/reference/reel21 --contact

## top: the best-performing scripts

`top/observer_inside_experiment.txt` (about 101,000 Instagram views, 1,940 shares, 2,843
saves; posted 2026-11-25) and `top/personality_attractor.txt` (about 7,000 views). The
script brief explains what to learn from them. `/reel-stats` has the current numbers.
