"""swell._wrap leaves a single long word alone instead of crashing when it has nothing to split."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import swell  # noqa: E402


def test_single_long_word_is_returned_unchanged():
    url = "https://example.com/a/very/long/path/with/no/spaces/at/all/anywhere/x"
    assert len(url) > 42
    assert swell._wrap(url) == url


def test_a_long_sentence_whose_only_comma_is_in_a_number_stays_one_cue():
    s = "The town grew from 1,000 people to many more over the years and nobody who lived there ever expected it."
    words = [(w, i, i + 0.5) for i, w in enumerate(s.split())]
    assert len(s) > 84 and swell.split_cue(s, words) == [(0, words[-1][2], s)]
