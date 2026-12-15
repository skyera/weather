"""Tests for parsing and storing speed test results.

Run with: python3 -m unittest discover -s tests
"""
import importlib.util
import os
import shutil
import sys
import tempfile
import types
import unittest
from pathlib import Path
from unittest import mock

REPO_DIR = Path(__file__).resolve().parent.parent


def load_app(work_dir):
    """Import a copy of app.py so no real database or sensor is touched."""
    app_copy = Path(work_dir) / "app.py"
    shutil.copy(str(REPO_DIR / "app.py"), str(app_copy))

    spec = importlib.util.spec_from_file_location("app_copy", str(app_copy))
    module = importlib.util.module_from_spec(spec)

    stubs = {"bme280": types.ModuleType("bme280")}
    with mock.patch.dict(sys.modules, stubs):
        with mock.patch.dict(os.environ, {"HOME": str(work_dir)}):
            spec.loader.exec_module(module)

    return module


class SpeedtestTaskTest(unittest.TestCase):
    def setUp(self):
        sys.dont_write_bytecode = True
        work_dir = tempfile.TemporaryDirectory()
        self.addCleanup(work_dir.cleanup)
        self.app = load_app(work_dir.name)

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
