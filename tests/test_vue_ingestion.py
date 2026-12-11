import tempfile
import unittest
from pathlib import Path

from collectors.vue_ingestion import build_vue_collection_result
from tracker.collector_runner import CollectorRunner
from tracker.database import Database
from tracker.movies import MovieManager


class VueFixtureCollector:
    operator_code = "vue"

    def __init__(self, result):
        self.result = result

    def collect(self, movie_title, start_date, end_date, aliases=None):
        return self.result

    def close(self):
        pass


class VueIngestionIntegrationTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "vue.db")
        self.database.initialise()
        self.movie_id = MovieManager(self.database).add_movie("Example Movie")

    def tearDown(self):
        self.temp_dir.cleanup()

    def fixtures(self):
        cinemas = {"result": {"cinemas": {"items": [
            {"cinemaId": "10051", "cinemaName": "Accrington",
             "venueCurrency": "GBP", "city": "Accrington"},
            {"cinemaId": "20001", "cinemaName": "Dublin",
             "venueCurrency": "EUR", "city": "Dublin"},
        ]}}}
        films = {
            "10051": {"result": {"films": {"items": [
                {"filmId": "F1", "filmTitle": "Example Movie",
                 "hasSessions": True},
                {"filmId": "F2", "filmTitle": "Other Movie",
                 "hasSessions": True},
            ]}}},
        }
        groups = {
            ("10051", "F1"): {"result": {"showingGroups": {"items": [
                {"sessions": [
                    {"sessionId": "VUE-S1",
                     "startTime": "2026-12-20T19:30:00",
                     "screenName": "Screen 1",
                     "bookingUrl": "/book-tickets/example"},
                    {"sessionId": "VUE-S2",
                     "startTime": "2026-12-23T20:00:00",
                     "screenName": "Screen 2"},
                ]}
            ]}}},
        }
        return cinemas, films, groups

    def test_payloads_build_runner_result_and_persist_selected_movie_shows(self):
        result = build_vue_collection_result(
            *self.fixtures(),
            movie_title="Example Movie",
            start_date="2026-12-20",
            end_date="2026-12-22",
        )
        self.assertTrue(result.success)
        self.assertEqual([v.source_venue_id for v in result.venues], ["10051"])
        self.assertEqual([s.source_screening_id for s in result.screenings], ["VUE-S1"])

        runner = CollectorRunner(database=self.database)
        saved = runner.run(
            VueFixtureCollector(result),
            self.movie_id,
            "2026-12-20",
            "2026-12-22",
        )
        self.assertEqual(saved["operator"], "vue")
        self.assertEqual(saved["status"], "completed")
        self.assertEqual(saved["venues_processed"], 1)
        self.assertEqual(saved["screenings_added"], 1)
        self.assertEqual(saved["seat_snapshots_saved"], 0)
        self.assertEqual(saved["gross_estimates_saved"], 0)

        with self.database.session() as connection:
            rows = connection.execute("""
                SELECT m.canonical_title, c.name, s.screening_date,
                       s.start_time, ss.source_screening_id
                FROM screenings s
                JOIN movies m ON m.id = s.movie_id
                JOIN cinemas c ON c.id = s.cinema_id
                JOIN screening_sources ss ON ss.screening_id = s.id
                JOIN operators o ON o.id = ss.operator_id
                WHERE o.code = 'vue'
            """).fetchall()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["source_screening_id"], "VUE-S1")
        self.assertEqual(rows[0]["screening_date"], "2026-12-20")

    def test_missing_venue_payload_marks_result_partial(self):
        cinemas, films, groups = self.fixtures()
        result = build_vue_collection_result(
            cinemas, {}, groups, "Example Movie",
            "2026-12-20", "2026-12-22",
        )
        self.assertFalse(result.success)
        self.assertEqual(result.screenings, [])
        self.assertTrue(any("payload missing" in e for e in result.errors))

    def test_no_matching_movie_is_valid_empty_result(self):
        cinemas, films, groups = self.fixtures()
        films["10051"] = {"result": {"films": {"items": [
            {"filmId": "F2", "filmTitle": "Other Movie",
             "hasSessions": True}
        ]}}}
        result = build_vue_collection_result(
            cinemas, films, groups, "Example Movie",
            "2026-12-20", "2026-12-22",
        )
        self.assertTrue(result.success)
        self.assertEqual(result.screenings, [])


if __name__ == "__main__":
    unittest.main()
