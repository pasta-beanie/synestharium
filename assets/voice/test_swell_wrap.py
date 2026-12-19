"""swell._wrap leaves a single long word alone instead of crashing when it has nothing to split."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import swell  # noqa: E402


def test_single_long_word_is_returned_unchanged():
    url = "https://example.com/a/very/long/path/with/no/spaces/at/all/anywhere/x"
    assert len(url) > 42
    assert swell._wrap(url) == url
