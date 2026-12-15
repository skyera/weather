"""Tests that history is recorded in the background, once per interval.

Run with: python3 -m unittest discover -s tests
"""
import os
import sqlite3
import threading
import types
import unittest
from unittest import mock

from support import load_temporary_app


class StopAfterOneSample:
    """Stands in for threading.Event: stops the loop at its first wait."""

    def __init__(self):
        self.waited_seconds = []

    def is_set(self):
        return bool(self.waited_seconds)

    def wait(self, seconds):
        self.waited_seconds.append(seconds)


class SamplerTest(unittest.TestCase):
    def setUp(self):
        self.app = load_temporary_app(self)
        self.app.bme = types.SimpleNamespace(
            readBME280ID=lambda: (96, 0),
            readBME280All=lambda: (18.0, 1011.33, 42.8),
        )

    def query(self, sql, parameters=()):
        connection = sqlite3.connect(str(self.app.DB_PATH))
        try:
            with connection:
                return connection.execute(sql, parameters).fetchall()
        finally:
            connection.close()

    def count_readings(self):
        return self.query("SELECT count(*) FROM temperature_readings")[0][0]

    def add_reading(self, age_seconds):
        self.query(
            "INSERT INTO temperature_readings "
            "(timestamp, temperature, pressure) "
            "VALUES (datetime('now', ?), 20, 1000)",
            ("-{} seconds".format(age_seconds),),
        )

    def test_sampler_records_without_any_request(self):
        stop_event = StopAfterOneSample()

        self.app.sample_sensor_forever(stop_event)

        self.assertEqual(self.count_readings(), 1)
        self.assertEqual(stop_event.waited_seconds, [300])

    def test_sampler_survives_an_unexpected_error(self):
        stop_event = StopAfterOneSample()
        broken = mock.patch.object(
            self.app, "get_sensor_data", side_effect=RuntimeError("boom")
        )

        with broken, self.assertLogs(self.app.app.logger, "ERROR") as logs:
            self.app.sample_sensor_forever(stop_event)

        self.assertIn("boom", logs.output[0])

    def test_sampler_can_be_turned_off(self):
        with mock.patch.dict(os.environ, {"WEATHER_SAMPLER": "0"}):
            self.assertIsNone(self.app.start_sampler())

    def test_sampler_starts_as_a_daemon_by_default(self):
        started = threading.Event()

        with mock.patch.dict(os.environ, {"WEATHER_SAMPLER": "1"}):
            with mock.patch.object(self.app, "sample_sensor_forever",
                                   lambda stop_event: started.set()):
                thread = self.app.start_sampler()

        self.assertTrue(thread.daemon)
        self.assertTrue(started.wait(5))

    def test_second_write_within_the_interval_is_skipped(self):
        self.app.record_temperature(18.0, 1011.0, 42.0)
        self.app.record_temperature(18.0, 1011.0, 42.0)

        self.assertEqual(self.count_readings(), 1)

    def test_a_write_after_the_interval_is_stored(self):
        self.add_reading(age_seconds=300)

        self.app.record_temperature(18.0, 1011.0, 42.0)

        self.assertEqual(self.count_readings(), 2)

    def test_old_reading_does_not_give_a_pressure_trend(self):
        self.add_reading(age_seconds=60 * 60 * 60)

        trend = self.app.get_barometer_trend(1010.0)

        self.assertEqual(trend["text"], "Not enough history")
        self.assertEqual(trend["diff"], "--")


if __name__ == "__main__":
    unittest.main()
