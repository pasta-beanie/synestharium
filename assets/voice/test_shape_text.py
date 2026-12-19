"""shape_text keeps the direction of comparisons and the degree unit when it prepares speech."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import speak  # noqa: E402

CARD = speak.load_card(speak.DEFAULT_CARD)


def test_comparisons_and_degrees_are_spoken():
    out = speak.shape_text("The effect was real (p < 0.05) and the gain was > 2 times. It reached 37°C.", CARD)
    assert out == [["The effect was real (p less than 0.05) and the gain was more than 2 times.", "It reached 37 degrees C."]]


def test_comparisons_next_to_letters_keep_direction():
    out = speak.shape_text("Check x>2 and a<b, p>0.05 here.", CARD)
    assert out == [["Check x more than 2 and a less than b, p more than 0.05 here."]]


def test_arrows_and_tags_are_not_comparisons():
    out = speak.shape_text("Score 3 -> 4 ok. Use <br> tag. A <-> B.", CARD)
    assert out == [["Score 3 to 4 ok.", "Use br tag.", "A to B."]]
