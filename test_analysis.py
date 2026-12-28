import json
import subprocess
import sys
import unittest

from stellar_ledger_continuity import timing


def sample(*values):
    return {
        "_embedded": {
            "records": [
                {
                    "sequence": n,
                    "hash": str(n),
                    "prev_hash": str(n - 1),
                    "closed_at": f"2026-01-01T00:00:{t:02d}Z",
                }
                for n, t in values
            ]
        }
    }


class CloseTests(unittest.TestCase):
    def test_sorted_threshold(self):
        data = sample((3, 16), (1, 0), (2, 5), (2, 5))
        stats = timing(data, 5)
        self.assertEqual(stats["alerts"], [{"ledger": 3, "seconds": 11}])
        self.assertEqual(stats["valid_intervals"], 2)
        self.assertEqual(stats["p95_seconds"], 11)

    def test_disconnected(self):
        data = sample((1, 0), (3, 10), (4, 20))
        data["_embedded"]["records"][-1]["prev_hash"] = "bad"
        self.assertIsNone(timing(data, 2)["max_seconds"])

    def test_conflicting_time(self):
        with self.assertRaises(ValueError):
            timing(sample((1, 0), (1, 1)), 5)

    def test_nearest_rank(self):
        data = sample(*[(i + 1, i) for i in range(20)], (21, 40))
        self.assertEqual(timing(data, 5)["p95_seconds"], 1)

    def test_exit(self):
        for data, code in [
            (sample((1, 4), (2, 4)), 2),
            (sample((1, 0)), 2),
            (sample((1, 0), (2, 5)), 0),
            (sample((1, 0), (2, 6)), 2),
        ]:
            result = subprocess.run(
                [sys.executable, "report.py", "--check", "--max-close-seconds", "5"],
                input=json.dumps(data),
                text=True,
                capture_output=True,
                check=False,
            )
            self.assertEqual(result.returncode, code)
