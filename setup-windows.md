# Setting up Synestharium on the Windows PC

A one-time checklist so `/reel` and `/youtube` run on the PC (RTX 4070) the same way they
run on the Mac. Do the steps in order. Each one is small.

## 0. On the Mac, before you start

- [ ] Push everything: `git push` (the PC gets the project through GitHub only).
- [ ] Put these on a USB stick or in Dropbox. Git ignores media, so the clone won't have them:
  - `assets/waves.mp3`, `assets/cora_zea_wave.MP3`, `assets/place_of_light_wave.MP3` (music beds)
  - `assets/seed-of-life.mp4` (logo ending)
  - `reels/prod-pipeline/reference/reel21/out/` (the reel 21 contact sheet and final, which `/reel` looks at)

## 1. Install the tools

- [ ] **Git for Windows** (includes Git Bash, which Claude Code uses for shell commands).
- [ ] **Python 3.12** from python.org. Tick "Add python.exe to PATH". Not 3.13: the voice model doesn't support it yet.
- [ ] **ffmpeg** (with ffprobe), for example `winget install Gyan.FFmpeg`. Check in a new terminal: `ffmpeg -version`.
- [ ] **espeak-ng**: the `.msi` from the espeak-ng GitHub releases page (the voice needs it).
- [ ] **Claude Code**, signed in.

## 2. Stop `python3` opening the Microsoft Store

- [ ] Settings → Apps → Advanced app settings → App execution aliases → turn off both
  "python.exe" and "python3.exe" App Installer entries.

## 3. Get the project

- [ ] In Git Bash:
  ```bash
  cd ~/Documents
  git clone https://github.com/pasta-beanie/synestharium.git
  ```
- [ ] Copy the media files from step 0 into the same paths inside the clone.

## 4. Pipeline environment

```bash
py -3.12 -m venv ~/.venvs/synestharium-pipeline
~/.venvs/synestharium-pipeline/Scripts/pip install -r ~/Documents/synestharium/reels/prod-pipeline/requirements.txt
cp ~/.venvs/synestharium-pipeline/Scripts/python.exe ~/.venvs/synestharium-pipeline/Scripts/python3.exe
```

Then add this line to `~/.bashrc` (create it if it doesn't exist) so every Git Bash, including
Claude Code's, starts inside the pipeline environment:

```bash
source ~/.venvs/synestharium-pipeline/Scripts/activate
```

Why: the scripts normally restart themselves inside this environment (`_venv.py`). On
Windows that restart can hand control back to the shell before the script has finished,
so Claude Code may think a step is done while it is still running. Starting inside the
environment (and giving it a `python3.exe`) means the restart never happens.

## 5. Voice environment (GPU)

```bash
py -3.12 -m venv ~/.venvs/synestharium-voice
~/.venvs/synestharium-voice/Scripts/pip install torch --index-url https://download.pytorch.org/whl/cu124
~/.venvs/synestharium-voice/Scripts/pip install -r ~/Documents/synestharium/assets/voice/requirements.txt
```

- [ ] To use the 4070, set `device = "cuda"` in the `[model]` section (line 16) of both
  `assets/voice/voice_card.toml` and `assets/voice/voice_card_dry.toml`. Leave the
  audio `device = ""` near the bottom alone. Don't commit this change if the Mac still
  uses the same files with `cpu`; or keep it and set it back on the Mac.
- [ ] The first narration downloads the model (about 330 MB). After that it runs offline.

## 6. Check it works

In Git Bash, from `~/Documents/synestharium`:

- [ ] `which python3` points into `.venvs/synestharium-pipeline`
- [ ] `python3 reels/prod-pipeline/reel.py status` prints your reels
- [ ] `python3 reels/prod-pipeline/youtube.py status` prints your videos
- [ ] Open Claude Code in the folder and type `/`: `reel`, `youtube` and `reel-stats` are listed

If all four pass, try a real reel end to end.

## Working on both machines

- Pull before you start, push when you finish. Only one machine should work on a given
  reel or video at a time.
- Media (narration, renders, finals) stays on the machine that made it. Copy finished
  files over by hand if you need them on the other one.
- TouchDesigner renders go in `assets/td-inbox/` on whichever machine is making the reel.
