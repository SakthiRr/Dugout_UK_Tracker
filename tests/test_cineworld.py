
import unittest
from unittest.mock import Mock, patch

from collectors.base import CinemaVenue
from collectors.cineworld import CineworldCollector


class CineworldCollectorTests(unittest.TestCase):

    def setUp(self):
        self.collector = CineworldCollector()

        self.collector.headers = {
            "Authorization": "Bearer test-token"
        }

        self.collector._venues = [
            CinemaVenue(
                source_venue_id="044",
                name="Broad Street"
            )
        ]

        self.collector.session.close()

    def tearDown(self):
        self.collector.close()

    def test_discover_venues(self):
        self.collector.session = Mock()

        response = Mock()
        response.json.return_value = {
            "sites": [
                {
                    "id": "044",
                    "name": {"text": "Broad Street"}
                },
                {
                    "id": "030",
                    "name": {"text": "Birmingham"}
                }
            ]
        }

        self.collector.session.get.return_value = response

        venues = self.collector.discover_venues()

        self.assertEqual(len(venues), 2)
        self.assertEqual(venues[0].source_venue_id, "044")
        self.assertEqual(venues[0].name, "Broad Street")

    @patch("time.sleep")
    def test_discover_matching_showtime(self, mock_sleep):
        self.collector.session = Mock()

        response = Mock()
        response.status_code = 200
        response.json.return_value = {
            "relatedData": {
                "films": [
                    {
                        "id": "FILM-001",
                        "title": {"text": "King"}
                    },
                    {
                        "id": "FILM-002",
                        "title": {"text": "Another Movie"}
                    }
                ]
            },
            "showtimes": [
                {
                    "id": "SHOW-001",
                    "filmId": "FILM-001",
                    "schedule": {
                        "startsAt": "2026-12-24T19:00:00Z"
                    }
                },
                {
                    "id": "SHOW-002",
                    "filmId": "FILM-002",
                    "schedule": {
                        "startsAt": "2026-12-24T20:00:00Z"
                    }
                }
            ]
        }

        self.collector.session.get.return_value = response

        shows = self.collector.discover_showtimes(
            "King",
            "2026-12-24",
            "2026-12-24"
        )

        self.assertEqual(len(shows), 1)
        self.assertEqual(
            shows[0].source_screening_id,
            "SHOW-001"
        )
        self.assertEqual(
            shows[0].source_venue_id,
            "044"
        )
        self.assertEqual(shows[0].movie_title, "King")
        self.assertEqual(
            shows[0].screening_date,
            "2026-12-24"
        )
        self.assertEqual(shows[0].start_time, "19:00")

        self.assertEqual(
            self.collector.diagnostics["requests_attempted"], 1
        )
        self.assertEqual(
            self.collector.diagnostics["requests_successful"], 1
        )
        self.assertEqual(
            self.collector.diagnostics["requests_failed"], 0
        )
        self.assertEqual(
            self.collector.diagnostics["showtimes_returned"], 2
        )
        self.assertEqual(
            self.collector.diagnostics["matching_showtimes"], 1
        )
        self.assertIn(
            "King",
            self.collector.diagnostics["film_titles"]
        )

    @patch("time.sleep")
    def test_no_matching_movie_returns_empty_list(self, mock_sleep):
        self.collector.session = Mock()

        response = Mock()
        response.status_code = 200
        response.json.return_value = {
            "relatedData": {
                "films": [
                    {
                        "id": "FILM-001",
                        "title": {"text": "Another Movie"}
                    }
                ]
            },
            "showtimes": [
                {
                    "id": "SHOW-001",
                    "filmId": "FILM-001",
                    "schedule": {
                        "startsAt": "2026-12-24T19:00:00Z"
                    }
                }
            ]
        }

        self.collector.session.get.return_value = response

        shows = self.collector.discover_showtimes(
            "King",
            "2026-12-24",
            "2026-12-24"
        )

        self.assertEqual(shows, [])
        self.assertEqual(
            self.collector.diagnostics["showtimes_returned"], 1
        )
        self.assertEqual(
            self.collector.diagnostics["matching_showtimes"], 0
        )
        self.assertIn(
            "Another Movie",
            self.collector.diagnostics["film_titles"]
        )

    @patch("time.sleep")
    def test_failed_http_request_is_recorded(self, mock_sleep):
        self.collector.session = Mock()

        response = Mock()
        response.status_code = 503

        self.collector.session.get.return_value = response

        shows = self.collector.discover_showtimes(
            "King",
            "2026-12-24",
            "2026-12-24"
        )

        self.assertEqual(shows, [])
        self.assertEqual(
            self.collector.diagnostics["requests_attempted"], 1
        )
        self.assertEqual(
            self.collector.diagnostics["requests_successful"], 0
        )
        self.assertEqual(
            self.collector.diagnostics["requests_failed"], 1
        )
        self.assertTrue(
            any(
                "HTTP 503" in error
                for error in self.collector.diagnostics["errors"]
            )
        )

    @patch("time.sleep")
    def test_request_exception_is_recorded(self, mock_sleep):
        self.collector.session = Mock()
        self.collector.session.get.side_effect = TimeoutError(
            "Connection timed out"
        )

        shows = self.collector.discover_showtimes(
            "King",
            "2026-12-24",
            "2026-12-24"
        )

        self.assertEqual(shows, [])
        self.assertEqual(
            self.collector.diagnostics["requests_failed"], 1
        )
        self.assertTrue(
            any(
                "Connection timed out" in error
                for error in self.collector.diagnostics["errors"]
            )
        )

    def test_invalid_date_range_is_rejected(self):
        with self.assertRaises(ValueError):
            self.collector.discover_showtimes(
                "King",
                "2026-12-25",
                "2026-12-24"
            )

    def test_blank_movie_title_is_rejected(self):
        with self.assertRaises(ValueError):
            self.collector.discover_showtimes(
                " ",
                "2026-12-24",
                "2026-12-24"
            )


if __name__ == "__main__":
    unittest.main()
