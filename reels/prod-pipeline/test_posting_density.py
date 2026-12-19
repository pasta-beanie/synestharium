"""A post whose Buffer metrics are still empty is left out of the views medians, not counted as 0."""
import contextlib
import io
import os
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

os.environ["SYNESTHARIUM_NO_VENV"] = "1"   # or importing reel restarts the test run in the pipeline venv (_venv.py)
import reel  # noqa: E402


def post(i, when, views):
    return {"id": i, "service": "youtube", "channel": "ch1", "sent": when, "due": when,
            "title": i, "metrics": {"views": views} if views is not None else {}, "metrics_at": None}


class PostingDensity(unittest.TestCase):
    def test_unfilled_metrics_are_not_counted_as_zero(self):
        posts = [
            post("a", "2020-12-10T00:00:00Z", 100),
            post("b", "2020-12-10T05:00:00Z", 200),     # 5 h after a: 4 to 8 h bucket
            post("c", "2020-12-10T09:00:00Z", None),    # 4 h after b: same bucket, metrics not filled yet
        ]
        with contextlib.redirect_stdout(io.StringIO()) as out:
            reel.posting_density(posts)
        self.assertIn("4 to 8 h: n=1 median 200", out.getvalue())


if __name__ == "__main__":
    unittest.main()
