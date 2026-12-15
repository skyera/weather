"""Tests that stored UTC times work in a non-UTC time zone.

Run with: python3 -m unittest discover -s tests
"""
import os
import sqlite3
import time
import unittest
from unittest import mock

from support import load_temporary_app


class TimezoneTest(unittest.TestCase):
    def setUp(self):
        # Cleanups run in reverse: restore TZ first, then re-read it.
        self.addCleanup(time.tzset)
        zone = mock.patch.dict(os.environ, {"TZ": "America/Los_Angeles"})
        zone.start()
        self.addCleanup(zone.stop)
        time.tzset()
        self.app = load_temporary_app(self)

    def query(self, sql, parameters=()):
        connection = sqlite3.connect(str(self.app.DB_PATH))
        try:
            with connection:
                return connection.execute(sql, parameters).fetchall()
        finally:
            connection.close()

    def add_reading(self, age_minutes, pressure=1000.0):
        """Store a reading the way CURRENT_TIMESTAMP does, in UTC."""
        self.query(
            "INSERT INTO temperature_readings "
            "(timestamp, temperature, pressure) "
            "VALUES (datetime('now', ?), 20, ?)",
            ("-{} minutes".format(age_minutes), pressure),
        )

    def test_history_covers_only_the_requested_hours(self):
        for age_hours in range(1, 31):
            self.add_reading(age_hours * 60 - 30)

        self.assertEqual(len(self.app.get_temperature_history(24)), 24)

    def test_pressure_trend_compares_with_three_hours_ago(self):
        self.add_reading(2 * 60, pressure=1002.0)
        self.add_reading(4 * 60, pressure=1004.0)
        self.add_reading(12 * 60, pressure=1012.0)

        self.assertEqual(self.app.get_barometer_trend(1000.0)["diff"], "-4.0")

    def test_cleanup_removes_readings_older_than_seven_days(self):
        week_minutes = 7 * 24 * 60
        self.add_reading(week_minutes + 60, pressure=1.0)
        self.add_reading(week_minutes - 60, pressure=2.0)

        self.app.record_temperature(20.0, 3.0, 40.0)

        rows = self.query(
            "SELECT pressure FROM temperature_readings ORDER BY pressure"
        )
        self.assertEqual(rows, [(2.0,), (3.0,)])

    def test_api_times_are_marked_as_utc(self):
        self.add_reading(5)
        self.query(
            "INSERT INTO speed_tests (timestamp, download, upload, ping) "
            "VALUES ('2026-12-15 05:26:21', 1, 1, 1)"
        )

        history_time = self.app.get_temperature_history(1)[0]["timestamp"]

        self.assertRegex(history_time, r"^\d{4}-\d\d-\d\dT[\d:]{8}Z$")
        self.assertEqual(
            self.app.get_latest_speedtest()["timestamp"],
            "2026-12-15T05:26:21Z",
        )

    def test_displayed_time_is_local_and_names_the_zone(self):
        self.assertEqual(
            self.app.format_local_time("2026-12-15T05:26:21Z"),
            "2026-12-14 21:26 PST",
        )


if __name__ == "__main__":
    unittest.main()
