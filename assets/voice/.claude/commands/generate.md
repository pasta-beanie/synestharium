---
description: Render a script to a .wav in the Claude voice, dry (no reverb)
argument-hint: <script file path, or the script text itself>
allowed-tools: Bash(.venv/bin/python speak.py:*), Bash(ls:*), Read, Write
---

Render this script with the audio generator, with no reverb:

$ARGUMENTS

Steps:

1. Work out the script:
   - If the argument is a path to an existing file, use that file as the script.
   - Otherwise treat the argument as the script text itself. Pick a short snake_case name from its content and save it as `renders/<name>.txt`.
   - If no argument was given, ask which script to render and stop.
2. The output goes next to the script in `renders/` as `renders/<name>.wav`, where `<name>` is the script's file name without its extension. If that .wav already exists, add `_v2`, `_v3`, … instead of overwriting.
3. Run, from the project root, using the dry voice card (identical to the main card with `[post.reverb]` disabled):

   ```
   .venv/bin/python speak.py --card voice_card_dry.toml --out renders/<name>.wav < <script file>
   ```

   Do not use `swell.py`: it adds reverb swells.
4. Reply with the path to the .wav (as a clickable link) and its duration, in one or two lines. If the command fails, show the error.
