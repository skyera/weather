"""Tests for parsing and storing speed test results.

Run with: python3 -m unittest discover -s tests
"""
import types
import unittest
from unittest import mock

from support import load_temporary_app


class SpeedtestTaskTest(unittest.TestCase):
    def setUp(self):
        self.app = load_temporary_app(self)

    def run_with_output(self, csv_text):
        """Run the task as if the speedtest command printed `csv_text`."""
        result = types.SimpleNamespace(
            returncode=0, stdout=csv_text, stderr=""
        )
        with mock.patch.object(
            self.app.subprocess, "run", return_value=result
        ):
            self.app.run_speedtest_task()

    def test_bytes_per_second_are_stored_as_megabits(self):
        self.run_with_output(
            '"idle latency","download","upload"\n'
            '"13.32","12500000","2500000"\n'
        )

        latest = self.app.get_latest_speedtest()

        self.assertEqual(latest["download"], 100.0)
        self.assertEqual(latest["upload"], 20.0)
        self.assertEqual(latest["ping"], 13.3)

    def test_missing_column_is_reported_and_not_stored(self):
        with self.assertLogs(self.app.app.logger, "ERROR") as logs:
            self.run_with_output(
                '"idle latency","upload"\n'
                '"13.32","2500000"\n'
            )

        self.assertIn("'download'", "\n".join(logs.output))
        self.assertIsNone(self.app.get_latest_speedtest())


if __name__ == "__main__":
    unittest.main()
