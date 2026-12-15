"""Tests for the optional password and the cross-site request check.

Run with: python3 -m unittest discover -s tests
"""
import base64
import os
import unittest
from unittest import mock

from support import load_temporary_app

PASSWORD = "correct horse"


def basic_login(password, user="anyone"):
    token = base64.b64encode("{}:{}".format(user, password).encode())
    return {"Authorization": "Basic " + token.decode()}


class AccessTest(unittest.TestCase):
    def setUp(self):
        self.app = load_temporary_app(self)
        self.client = self.app.app.test_client()

    def set_password(self, password=PASSWORD):
        patcher = mock.patch.dict(os.environ, {"WEATHER_PASSWORD": password})
        patcher.start()
        self.addCleanup(patcher.stop)

    def post_speedtest(self, headers=None):
        with mock.patch.object(self.app, "run_speedtest_task") as task:
            response = self.client.post("/api/speedtest", headers=headers)
        return response, task

    def test_without_a_password_the_app_is_open(self):
        self.assertEqual(self.client.get("/api/hardware").status_code, 200)

    def test_a_password_is_required_when_set(self):
        self.set_password()

        response = self.client.get("/api/hardware")

        self.assertEqual(response.status_code, 401)
        self.assertIn("Basic", response.headers["WWW-Authenticate"])
        self.assertIn("WEATHER_PASSWORD", response.get_data(as_text=True))

    def test_the_right_password_is_accepted_with_any_user_name(self):
        self.set_password()

        for user in ("anyone", "", "pi"):
            response = self.client.get(
                "/api/hardware", headers=basic_login(PASSWORD, user)
            )
            self.assertEqual(response.status_code, 200, user)

    def test_wrong_or_unusable_logins_are_refused(self):
        self.set_password()
        bearer = {"Authorization": "Bearer abc"}

        for headers in (basic_login("wrong"), basic_login(""), bearer):
            response = self.client.get("/api/hardware", headers=headers)
            self.assertEqual(response.status_code, 401)

    def test_the_photo_needs_the_password_too(self):
        self.set_password()

        response = self.client.get("/static/image.jpg")

        self.assertEqual(response.status_code, 401)

    def test_post_from_another_site_is_blocked_and_does_nothing(self):
        response, task = self.post_speedtest({"Origin": "http://evil.example"})

        self.assertEqual(response.status_code, 403)
        message = response.get_data(as_text=True)
        self.assertIn("http://evil.example", message)
        self.assertIn("localhost", message)
        task.assert_not_called()

    def test_post_from_the_same_site_or_without_origin_works(self):
        for headers in ({"Origin": "http://localhost"}, {}):
            response, task = self.post_speedtest(headers)
            self.assertEqual(response.status_code, 200, headers)

    def test_post_needs_the_password_as_well(self):
        self.set_password()

        refused, task = self.post_speedtest({"Origin": "http://localhost"})
        accepted, _ = self.post_speedtest(
            dict(basic_login(PASSWORD), Origin="http://localhost")
        )

        self.assertEqual(refused.status_code, 401)
        task.assert_not_called()
        self.assertEqual(accepted.status_code, 200)

    def test_startup_warns_when_there_is_no_password(self):
        with self.assertLogs(self.app.app.logger, "WARNING") as logs:
            self.app.warn_if_open_to_everyone()

        self.assertIn("WEATHER_PASSWORD", logs.output[0])


if __name__ == "__main__":
    unittest.main()
