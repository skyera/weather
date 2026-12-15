"""Tests that placeholder content is retried soon and history follows the date.

Run with: python3 -m unittest discover -s tests
"""
import datetime
import unittest
from unittest import mock

import requests

from support import load_temporary_app

NOW = 1000000.0


def fake_get(url, *args, **kwargs):
    """Answer like each real source, with the text 'real' in the content."""
    bodies = {
        "bible-api": {"reference": "R", "text": "real"},
        "zenquotes": [{"q": "real", "a": "A"}],
        "random-word-api": ["apple"],
        "dictionaryapi": [
            {"meanings": [{"definitions": [{"definition": "real"}]}]}
        ],
        "picsum": [{"id": "1", "author": "real"}],
        "muffinlabs": {"data": {"Events": [{"year": "1", "text": "real"}]}},
    }
    body = next(value for name, value in bodies.items() if name in url)
    return mock.Mock(status_code=200, json=lambda: body)


class CacheTest(unittest.TestCase):
    def setUp(self):
        self.app = load_temporary_app(self)
        self.sources = {
            "verse": lambda: self.app.get_bible_verse()["text"],
            "quote": lambda: self.app.get_famous_quote()["text"],
            "word": lambda: self.app.get_random_word()["definition"],
            "photo": lambda: self.app.get_random_nature_photo()["author"],
            "history": lambda: (
                self.app.get_this_day_in_history()["events"][0]["text"]
            ),
        }

    def read_at(self, seconds, read, get):
        """Read a source `seconds` after NOW, using `get` as the network."""
        with mock.patch.object(self.app.time, "time",
                               return_value=NOW + seconds):
            with mock.patch.object(requests, "get", side_effect=get) as called:
                return read(), called.call_count

    def test_placeholders_are_retried_after_a_minute(self):
        offline = requests.ConnectionError("offline")

        for name, read in self.sources.items():
            with self.subTest(name):
                placeholder, _ = self.read_at(0, read, offline)
                early, early_calls = self.read_at(30, read, fake_get)
                later, _ = self.read_at(61, read, fake_get)

                self.assertEqual((early, early_calls), (placeholder, 0))
                self.assertEqual(later, "real")

    def test_real_content_stays_cached(self):
        for name, read in self.sources.items():
            with self.subTest(name):
                self.read_at(0, read, fake_get)
                value, calls = self.read_at(61, read, fake_get)

                self.assertEqual((value, calls), ("real", 0))

    def test_history_is_fetched_again_on_a_new_date(self):
        read = self.app.get_this_day_in_history
        days = [datetime.date(2026, 12, 14), datetime.date(2026, 12, 15)]
        seen = []

        for seconds, day in enumerate(days):
            with mock.patch.object(self.app, "date", create=True) as clock:
                clock.today.return_value = day
                with mock.patch.object(self.app, "datetime") as old_clock:
                    old_clock.now.return_value = datetime.datetime(
                        day.year, day.month, day.day
                    )
                    history, _ = self.read_at(seconds, read, fake_get)
            seen.append(history["date"])

        self.assertEqual(seen, ["December 14", "December 15"])


if __name__ == "__main__":
    unittest.main()
