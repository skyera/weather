"""Tests that a failed sensor never produces made-up readings.

Run with: python3 -m unittest discover -s tests
"""
import sqlite3
import types
import unittest
from unittest import mock

import requests

from support import REPO_DIR, load_temporary_app


def working_sensor():
    return types.SimpleNamespace(
        readBME280ID=lambda: (96, 0),
        readBME280All=lambda: (18.0, 1011.33, 42.8),
    )


def failing_sensor():
    def fail():
        raise OSError("Remote I/O error")

    return types.SimpleNamespace(readBME280ID=fail, readBME280All=fail)


class SensorTest(unittest.TestCase):
    def setUp(self):
        self.app = load_temporary_app(self)

    def use_sensor(self, sensor):
        self.app.bme = sensor

    def count_stored_readings(self):
        connection = sqlite3.connect(str(self.app.DB_PATH))
        try:
            return connection.execute(
                "SELECT count(*) FROM temperature_readings"
            ).fetchone()[0]
        finally:
            connection.close()

    def assert_unavailable(self, data, reason):
        self.assertFalse(data["sensor_available"])
        for name in ("temperature", "humidity", "pressure", "altitude"):
            self.assertIsNone(data[name], name)
        self.assertIn(reason, data["error"])
        self.assertEqual(self.count_stored_readings(), 0)

    def render_home_page(self):
        self.app.app.template_folder = str(REPO_DIR / "templates")
        offline = requests.ConnectionError("offline")
        with mock.patch.object(requests, "get", side_effect=offline):
            response = self.app.app.test_client().get("/")

        self.assertEqual(response.status_code, 200)
        return response.get_data(as_text=True)

    def test_working_sensor_is_recorded(self):
        self.use_sensor(working_sensor())

        data = self.app.get_sensor_data()

        self.assertTrue(data["sensor_available"])
        self.assertEqual(data["temperature"], 18.0)
        self.assertEqual(self.count_stored_readings(), 1)

    def test_failed_read_returns_no_values_and_stores_nothing(self):
        self.use_sensor(failing_sensor())

        data = self.app.get_sensor_data()

        self.assert_unavailable(data, "Remote I/O error")

    def test_missing_driver_returns_no_values_and_stores_nothing(self):
        self.app.BME280_AVAILABLE = False
        self.app.BME280_IMPORT_ERROR = "No module named 'smbus'"

        data = self.app.get_sensor_data()

        self.assert_unavailable(data, "No module named 'smbus'")

    def test_home_page_explains_a_failed_sensor(self):
        self.use_sensor(failing_sensor())

        page = self.render_home_page()

        self.assertIn("Check the wiring", page)
        self.assertIn("--°C", page)
        self.assertNotIn("None", page.split("Atmospheric Metrics")[1][:3000])
        self.assertNotIn("Steady", page)

    def test_home_page_shows_a_working_sensor(self):
        self.use_sensor(working_sensor())

        page = self.render_home_page()

        self.assertIn("18.0°C", page)
        self.assertNotIn("Check the wiring", page)


if __name__ == "__main__":
    unittest.main()
