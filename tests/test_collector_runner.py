
import tempfile
import unittest
from pathlib import Path

from collectors.base import (
    CinemaVenue,
    MovieShow,
    CollectionResult,
)
from tracker.collector_runner import CollectorRunner
from tracker.database import Database
from tracker.movies import MovieManager


class FakeCollector:

    operator_code = "cineworld"

    def __init__(self, result):
        self.result = result
        self.closed = False

    def collect(self, movie_title, start_date, end_date):
        return self.result

    def close(self):
        self.closed = True


class CollectorRunnerTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self.temp_dir.name) / "test_tracker.db"

        self.database = Database(db_path)
        self.database.initialise()

        self.movie_id = MovieManager(
            self.database
        ).add_movie("King", release_date="2026-12-24")

        self.runner = CollectorRunner(self.database)

    def tearDown(self):
        self.temp_dir.cleanup()

    def make_result(self):
        venue = CinemaVenue(
            source_venue_id="044",
            name="Broad Street",
            city="Birmingham",
        )

        show = MovieShow(
            source_screening_id="SHOW-001",
            source_venue_id="044",
            movie_title="King",
            screening_date="2026-12-24",
            start_time="19:00",
            format="2D",
            language="Hindi",
            booking_url="https://example.com/booking",
        )

        return CollectionResult(
            operator_code="cineworld",
            success=True,
            venues=[venue],
            screenings=[show],
            errors=[],
        )

    def count_rows(self, table):
        with self.database.session() as connection:
            return connection.execute(
                f"SELECT COUNT(*) FROM {table}"
            ).fetchone()[0]

    def test_successful_collection_saves_venue_and_screening(self):
        collector = FakeCollector(self.make_result())

        result = self.runner.run(
            collector,
            self.movie_id,
            "2026-12-24",
            "2026-12-24",
        )

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["venues_processed"], 1)
        self.assertEqual(result["screenings_added"], 1)
        self.assertTrue(collector.closed)

        self.assertEqual(self.count_rows("cinemas"), 1)
        self.assertEqual(self.count_rows("screenings"), 1)
        self.assertEqual(self.count_rows("screening_sources"), 1)

    def test_second_run_does_not_duplicate_screening(self):
        first_collector = FakeCollector(self.make_result())

        self.runner.run(
            first_collector,
            self.movie_id,
            "2026-12-24",
            "2026-12-24",
        )

        second_collector = FakeCollector(self.make_result())

        second_result = self.runner.run(
            second_collector,
            self.movie_id,
            "2026-12-24",
            "2026-12-24",
        )

        self.assertEqual(second_result["status"], "completed")
        self.assertEqual(second_result["screenings_added"], 0)

        self.assertEqual(self.count_rows("cinemas"), 1)
        self.assertEqual(self.count_rows("screenings"), 1)
        self.assertEqual(self.count_rows("screening_sources"), 1)

    def test_failed_collection_is_recorded(self):
        failed_result = CollectionResult(
            operator_code="cineworld",
            success=False,
            venues=[],
            screenings=[],
            errors=["Test collection failure"],
        )

        collector = FakeCollector(failed_result)

        result = self.runner.run(
            collector,
            self.movie_id,
            "2026-12-24",
            "2026-12-24",
        )

        self.assertEqual(result["status"], "failed")
        self.assertEqual(
            result["errors"],
            ["Test collection failure"],
        )

        with self.database.session() as connection:
            row = connection.execute(
                "SELECT status FROM tracking_runs WHERE id = ?",
                (result["run_id"],),
            ).fetchone()

        self.assertEqual(row["status"], "failed")

    def test_partial_collection_is_recorded(self):
        partial_result = self.make_result()
        partial_result.success = False
        partial_result.errors = ["One venue could not be collected"]

        collector = FakeCollector(partial_result)

        result = self.runner.run(
            collector,
            self.movie_id,
            "2026-12-24",
            "2026-12-24",
        )

        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["screenings_added"], 1)

    def test_unknown_movie_is_rejected(self):
        collector = FakeCollector(self.make_result())

        with self.assertRaises(ValueError):
            self.runner.run(
                collector,
                99999,
                "2026-12-24",
                "2026-12-24",
            )


if __name__ == "__main__":
    unittest.main()
