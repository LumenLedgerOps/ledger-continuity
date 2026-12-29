import json
import subprocess
import sys
import unittest
from pathlib import Path

import report


class WorkflowTests(unittest.TestCase):
    def setUp(self):
        self.data = json.loads(Path("example.json").read_text())
        self.rows = self.data.get("_embedded", {}).get("records", [])

    def cli(self, *args):
        return subprocess.run(
            [sys.executable, "report.py", *args],
            check=False,
            input=json.dumps(self.data),
            text=True,
            capture_output=True,
        )

    def test_invalid_input_writes_no_report(self):
        self.data = {}
        result = self.cli()
        self.assertEqual(result.returncode, 1)
        self.assertFalse(result.stdout)
        self.assertNotIn("Traceback", result.stderr)

    def test_cursor_escaping_and_empty_page(self):
        calls = []

        def fetch(url):
            calls.append(url)
            return {
                "_embedded": {
                    "records": [{"paging_token": "a&b"}] if len(calls) == 1 else []
                }
            }

        result = report.fetch_pages(3, fetch)
        self.assertEqual(len(report.records(result)), 1)
        self.assertEqual(calls, [report.URL, report.URL + "&cursor=a%26b"])

    def test_stalled_cursor(self):
        with self.assertRaisesRegex(ValueError, "stalled"):
            report.fetch_pages(
                3, lambda url: {"_embedded": {"records": [{"paging_token": "a"}]}}
            )

    def test_offline_pagination_rejected(self):
        self.assertEqual(self.cli("--pages", "2").returncode, 2)

    def test_conflicting_parent(self):
        self.rows[-1]["prev_hash"] = "different"
        with self.assertRaisesRegex(ValueError, "conflicting ledger"):
            report.analyze(self.data)

    def test_check_exit_codes(self):
        self.assertEqual(self.cli("--check").returncode, 2)
        self.rows.clear()
        self.assertEqual(self.cli("--check").returncode, 2)
        empty_checkpoint = self.cli("--checkpoint", "2:2", "--check")
        self.assertEqual(empty_checkpoint.returncode, 2)
        self.assertEqual(
            json.loads(empty_checkpoint.stdout)["checkpoint"]["status"], "missing"
        )
        self.data = json.loads(Path("workflow.json").read_text())
        self.assertEqual(self.cli("--check").returncode, 0)

    def test_checkpoint_match_mismatch_and_missing(self):
        self.data = json.loads(Path("workflow.json").read_text())
        match = self.cli("--checkpoint", "2:2", "--check")
        self.assertEqual(match.returncode, 0)
        self.assertEqual(
            json.loads(match.stdout)["checkpoint"],
            {
                "sequence": 2,
                "expected_hash": "2",
                "observed_hash": "2",
                "status": "match",
            },
        )

        mismatch = self.cli("--checkpoint", "2:wrong", "--check")
        self.assertEqual(mismatch.returncode, 2)
        self.assertEqual(
            json.loads(mismatch.stdout)["checkpoint"]["observed_hash"], "2"
        )
        self.assertEqual(
            json.loads(mismatch.stdout)["checkpoint"]["status"], "mismatch"
        )

        missing = self.cli("--checkpoint", "4:4", "--check")
        self.assertEqual(missing.returncode, 2)
        self.assertIsNone(
            json.loads(missing.stdout)["checkpoint"]["observed_hash"]
        )
        self.assertEqual(json.loads(missing.stdout)["checkpoint"]["status"], "missing")

    def test_checkpoint_does_not_clear_continuity_failures(self):
        match = self.cli("--checkpoint", "2:2", "--check")
        self.assertEqual(match.returncode, 2)
        self.assertEqual(json.loads(match.stdout)["checkpoint"]["status"], "match")

    def test_checkpoint_conflicting_duplicate_rejected(self):
        self.data = json.loads(Path("workflow.json").read_text())
        self.rows = self.data["_embedded"]["records"]
        duplicate = dict(self.rows[0])
        duplicate["hash"] = "conflict"
        self.rows.append(duplicate)
        result = self.cli("--checkpoint", "2:2", "--check")
        self.assertEqual(result.returncode, 1)
        self.assertFalse(result.stdout)
        self.assertIn("conflicting ledger", result.stderr)

    def test_checkpoint_validation_precedes_network_access(self):
        for value in ("0:hash", "2:", "invalid"):
            result = self.cli("--testnet", "--checkpoint", value)
            with self.subTest(value=value):
                self.assertEqual(result.returncode, 2)
                self.assertFalse(result.stdout)

    def test_order_independent(self):
        before = report.analyze(self.data)
        self.rows.reverse()
        self.assertEqual(report.analyze(self.data), before)

    def test_expected_range_boundaries_and_extra_records(self):
        self.data = json.loads(Path("expected-range.json").read_text())
        result = self.cli(
            "--first-sequence", "100", "--last-sequence", "105", "--check"
        )
        self.assertEqual(result.returncode, 2)
        output = json.loads(result.stdout)
        self.assertEqual(output["gaps"], [])
        self.assertEqual(
            output["expected_range"],
            {
                "expected_first": 100,
                "expected_last": 105,
                "missing_prefix": [100, 101],
                "missing_suffix": [105, 105],
                "extra": [[99, 99], [106, 106]],
            },
        )

    def test_expected_range_empty_export(self):
        self.data = {"_embedded": {"records": []}}
        result = self.cli(
            "--check", "--first-sequence", "10", "--last-sequence", "12"
        )
        self.assertEqual(result.returncode, 2)
        self.assertEqual(
            json.loads(result.stdout)["expected_range"],
            {
                "expected_first": 10,
                "expected_last": 12,
                "missing_prefix": [10, 12],
                "missing_suffix": [10, 12],
                "extra": [],
            },
        )

    def test_expected_range_singleton(self):
        self.data = {
            "_embedded": {
                "records": [
                    {"sequence": 7, "hash": "7", "prev_hash": "6"}
                ]
            }
        }
        result = self.cli(
            "--check", "--first-sequence", "7", "--last-sequence", "7"
        )
        self.assertEqual(result.returncode, 0)
        expected_range = json.loads(result.stdout)["expected_range"]
        self.assertIsNone(expected_range["missing_prefix"])
        self.assertIsNone(expected_range["missing_suffix"])

    def test_expected_range_accepts_one_bound_at_a_time(self):
        self.data = {
            "_embedded": {
                "records": [
                    {"sequence": 6, "hash": "6", "prev_hash": "5"}
                ]
            }
        }
        first = json.loads(self.cli("--first-sequence", "5").stdout)
        self.assertEqual(first["expected_range"]["missing_prefix"], [5, 5])
        self.assertIsNone(first["expected_range"]["expected_last"])

        last = json.loads(self.cli("--last-sequence", "7").stdout)
        self.assertEqual(last["expected_range"]["missing_suffix"], [7, 7])
        self.assertIsNone(last["expected_range"]["expected_first"])

    def test_inverted_expected_range_rejected(self):
        result = self.cli("--first-sequence", "5", "--last-sequence", "4")
        self.assertEqual(result.returncode, 2)
        self.assertFalse(result.stdout)
        with self.assertRaisesRegex(ValueError, "must not exceed"):
            report.analyze(self.data, 5, 4)
        result = self.cli("--first-sequence", "0")
        self.assertEqual(result.returncode, 2)
