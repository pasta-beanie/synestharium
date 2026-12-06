---
description: Pull post performance from Buffer and show how each Synestharium reel is doing
allowed-tools: Bash(python3 reels/:*), Read
---

Show Ben how the reels are performing, using the Buffer connector.

Run commands from the synestharium folder.

1. Call Buffer's `get_account` and use the organization it returns (tell Ben its name).
2. Call `list_posts` with `status: ["sent"]`, `includeMetrics: true`, `first: 100` and
   `sort: [{field: "dueAt", direction: "desc"}]`. The result is large, so it's saved to a
   file; note the file's path. If `pageInfo.hasNextPage` is true, call it again with
   `after` set to `pageInfo.endCursor` (read it from the file with a short `python3 -c`),
   until there are no more pages or the posts are older than 60 days.
3. Import every page:

   ```
   python3 reels/prod-pipeline/reel.py stats --import <file> [<file> ...]
   ```

   It matches posts to reels by title (`reels/catalog.json`), keeps the latest metrics per
   post in `reels/stats.json`, and prints a table per reel and platform: views, average
   watch time, share of the reel watched, saves, shares, reach. Add `--platform instagram`
   for one platform.
4. Summarise for Ben in a few lines:
   - the best and worst reels this period by views and by share watched;
   - pipeline v1 vs v2 averages once there are v2 reels (v2: hook title, loop ending,
     word-by-word captions, ducked music with beat tones, shorter scripts);
   - how the visual-only posts (the "Other posts" list, including `--cutdown` loops) compare;
   - posting cadence: the "Views by gap" table, and whether recent posts broke the
     `[posting]` rule in `defaults.toml` (say how many);
   - anything that suggests a change to the brief, with how sure you are. A handful of
     posts is noise: say so rather than over-reading it.

Metrics refresh about daily and recent posts are still climbing, so compare reels at a
similar age. Don't post, edit or delete anything in Buffer.
