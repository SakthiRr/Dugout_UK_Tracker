
import unittest
from unittest.mock import Mock, patch

from collectors.base import CinemaVenue
from collectors.cineworld import (
    CineworldCollector,
    identify_movie_version,
    extract_api_language,
)


class MovieVersionMatchingTests(unittest.TestCase):

    def test_exact_title_matches(self):
        result = identify_movie_version("King", "King")
        self.assertIsNotNone(result)

    def test_unseen_language_label_matches(self):
        result = identify_movie_version(
            "King (Korean)",
            "King",
        )
        self.assertIsNotNone(result)
        self.assertEqual(result["language"], "Korean")

    def test_multiple_language_labels_match(self):
        languages = [
            "Hindi",
            "Tamil",
            "Telugu",
            "Malayalam",
            "Japanese",
            "Korean",
            "Kannada",
            "A New Language",
        ]

        for language in languages:
            with self.subTest(language=language):
                result = identify_movie_version(
                    f"King ({language})",
                    "King",
                )
                self.assertIsNotNone(result)
                self.assertEqual(result["language"], language)

    def test_square_bracket_language_matches(self):
        result = identify_movie_version(
            "King [Tamil]",
            "King",
        )
        self.assertIsNotNone(result)
        self.assertEqual(result["language"], "Tamil")

    def test_year_and_language_suffixes_match(self):
        result = identify_movie_version(
            "Dada (2026) (Telugu)",
            "Dada",
        )
        self.assertIsNotNone(result)
        self.assertEqual(result["language"], "Telugu")

    def test_year_suffix_is_not_reported_as_language(self):
        result = identify_movie_version(
            "Dada (2026)",
            "Dada",
        )
        self.assertIsNotNone(result)
        self.assertIsNone(result["language"])

    def test_square_bracket_year_and_language_suffixes_match(self):
        result = identify_movie_version(
            "Dada [2026] [Tamil]",
            "Dada",
        )
        self.assertIsNotNone(result)
        self.assertEqual(result["language"], "Tamil")

    def test_api_language_takes_precedence(self):
        result = identify_movie_version(
            "King (Hindi)",
            "King",
            source_language="Tamil",
        )
        self.assertEqual(result["language"], "Tamil")

    def test_unrelated_titles_do_not_match(self):
        unrelated_titles = [
            "Kingdom",
            "The Lion King",
            "King Kong",
            "Another Movie",
        ]

        for title in unrelated_titles:
            with self.subTest(title=title):
                self.assertIsNone(
                    identify_movie_version(title, "King")
                )

    def test_unknown_unbracketed_suffix_does_not_match(self):
        self.assertIsNone(
            identify_movie_version(
                "King Korean",
                "King",
            )
        )

    def test_different_requested_title_does_not_match(self):
        self.assertIsNone(
            identify_movie_version(
                "Another Movie (Hindi)",
                "King",
            )
        )

    def test_api_language_string_is_extracted(self):
        language = extract_api_language(
            {"language": "Tamil"}
        )
        self.assertEqual(language, "Tamil")

    def test_api_language_object_is_extracted(self):
        language = extract_api_language(
            {"language": {"text": "Telugu"}}
        )
        self.assertEqual(language, "Telugu")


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
        self.assertEqual(shows[0].source_screening_id, "SHOW-001")
        self.assertEqual(shows[0].source_venue_id, "044")
        self.assertEqual(shows[0].movie_title, "King")
        self.assertEqual(shows[0].screening_date, "2026-12-24")
        self.assertEqual(shows[0].start_time, "19:00")
        self.assertEqual(shows[0].source_film_id, "FILM-001")
        self.assertEqual(shows[0].source_movie_title, "King")
        venue_trace = self.collector.diagnostics["venue_diagnostics"][0]
        self.assertEqual(
            venue_trace["related_films"][0]["title"],
            "King",
        )
        self.assertEqual(
            venue_trace["related_films"][1]["title"],
            "Another Movie",
        )

    @patch("time.sleep")
    def test_discovers_unseen_language_version(self, mock_sleep):
        self.collector.session = Mock()

        response = Mock()
        response.status_code = 200
        response.json.return_value = {
            "relatedData": {
                "films": [
                    {
                        "id": "FILM-KR",
                        "title": {"text": "King (Korean)"}
                    }
                ]
            },
            "showtimes": [
                {
                    "id": "SHOW-KR",
                    "filmId": "FILM-KR",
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

        self.assertEqual(len(shows), 1)
        self.assertEqual(shows[0].language, "Korean")
        self.assertEqual(shows[0].source_film_id, "FILM-KR")
        self.assertEqual(
            shows[0].source_movie_title,
            "King (Korean)",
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
            self.collector.diagnostics["requests_failed"], 1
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
