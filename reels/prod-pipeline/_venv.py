"""Run the pipeline scripts inside their own pinned venv, whatever `python3` started them.

Imported first by reel.py, assemble.py and render_visual.py. If the pipeline venv exists
and we're not already in it, the script restarts itself with the venv's Python, so the
/reel commands stay `python3 reels/prod-pipeline/...` and still get pinned packages.

    venv:      ~/.venvs/synestharium-pipeline  (override: SYNESTHARIUM_PIPELINE_VENV)
    set up:    see "One-time setup" in README.md (requirements.txt lists the pins)
    bypass:    SYNESTHARIUM_NO_VENV=1

The venv lives outside Dropbox on purpose: online-only files make imports crawl.
"""
import os
import sys
from pathlib import Path


def venv_dir():
    env = os.environ.get("SYNESTHARIUM_PIPELINE_VENV")
    return Path(env).expanduser() if env else Path.home() / ".venvs" / "synestharium-pipeline"


def ensure():
    if os.environ.get("SYNESTHARIUM_NO_VENV"):
        return
    venv = venv_dir()
    py = venv / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if not py.exists():
        return                                  # no venv yet: use whatever python3 this is
    if Path(sys.prefix).resolve() == venv.resolve():
        return                                  # already inside it
    script = os.path.abspath(sys.argv[0])
    os.execv(str(py), [str(py), script, *sys.argv[1:]])


ensure()
