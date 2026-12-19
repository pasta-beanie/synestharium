"""Markdown is stripped from script text before it becomes narration and caption words."""
import os
import sys
import types
from argparse import Namespace
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

os.environ["SYNESTHARIUM_NO_VENV"] = "1"   # or importing reel restarts the test run in the pipeline venv (_venv.py)
import reel  # noqa: E402


@pytest.fixture
def youtube(monkeypatch, tmp_path):
    pytest.importorskip("PIL")   # youtube.py needs the pipeline packages; without them this test is skipped
    # youtube.py imports the GPU renderer, contact sheets and the caption module at import time;
    # stub them so only the script step runs.
    monkeypatch.setitem(sys.modules, "render_visual", types.ModuleType("render_visual"))
    monkeypatch.setitem(sys.modules, "contact_sheet", types.ModuleType("contact_sheet"))
    assemble = types.ModuleType("assemble")
    assemble.SR = 24000
    monkeypatch.setitem(sys.modules, "assemble", assemble)
    sys.modules.pop("youtube", None)
    import youtube as Y
    monkeypatch.setattr(Y, "video_dir", lambda arg: tmp_path)
    yield Y
    sys.modules.pop("youtube", None)


def test_reel_entry_script_drops_bullets_and_markup():
    lines = ["## Entry", "### Script", "- Your brain is **fast**.", "- It also forgets.", "> Quoted line."]
    assert reel.entry_script(lines, 0, len(lines)) == "Your brain is fast.\nIt also forgets.\nQuoted line.\n"


def test_youtube_script_drops_bold_quotes_and_bullets(youtube, tmp_path):
    src = tmp_path / "source.md"
    src.write_text("**Round 1** got no previous text.\n\n> A quoted line here.\n\n"
                   "- **Rounds 2 to 20** each got the previous description.\n", encoding="utf-8")
    youtube.cmd_script(Namespace(video="x", source=str(src), chapters=False))
    assert (tmp_path / "script.txt").read_text(encoding="utf-8") == (
        "Round 1 got no previous text.\n\nA quoted line here.\n\nRounds 2 to 20 each got the previous description.\n")
