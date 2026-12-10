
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
from tracker.screenings import ScreeningManager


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
        ).add_movie(
            "King",
            release_date="2026-12-24",
        )

        self.runner = CollectorRunner(self.database)
        self.screenings = ScreeningManager(self.database)

    def tearDown(self):
        self.temp_dir.cleanup()

    def make_result(
        self,
        booking_url=None,
        language="Hindi",
        source_film_id="FILM-001",
        source_movie_title="King (Hindi)",
    ):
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
            language=language,
            booking_url=(
                booking_url or "https://example.com/booking"
            ),
            source_film_id=source_film_id,
            source_movie_title=source_movie_title,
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

    def get_screening_source(self):
        with self.database.session() as connection:
            row = connection.execute(
                """
                SELECT
                    ss.first_seen_at,
                    ss.last_seen_at,
                    ss.source_url,
                    ss.source_film_id,
                    ss.source_movie_title,
                    ss.screening_id
                FROM screening_sources ss
                JOIN operators o ON o.id = ss.operator_id
                WHERE o.code = 'cineworld'
                  AND ss.source_screening_id = 'SHOW-001'
                """
            ).fetchone()

            return dict(row) if row else None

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

        source = self.get_screening_source()
        self.assertEqual(source["source_film_id"], "FILM-001")
        self.assertEqual(
            source["source_movie_title"],
            "King (Hindi)",
        )

        screening = self.screenings.get_screening(
            source["screening_id"]
        )

        self.assertEqual(screening["language"], "Hindi")
        self.assertEqual(
            screening["sources"][0]["source_film_id"],
            "FILM-001",
        )
        self.assertEqual(
            screening["sources"][0]["source_movie_title"],
            "King (Hindi)",
        )

    def test_second_run_does_not_duplicate_screening(self):
        self.runner.run(
            FakeCollector(self.make_result()),
            self.movie_id,
            "2026-12-24",
            "2026-12-24",
        )

        second_result = self.runner.run(
            FakeCollector(self.make_result()),
            self.movie_id,
            "2026-12-24",
            "2026-12-24",
        )

        self.assertEqual(second_result["status"], "completed")
        self.assertEqual(second_result["screenings_added"], 0)

        self.assertEqual(self.count_rows("cinemas"), 1)
        self.assertEqual(self.count_rows("screenings"), 1)
        self.assertEqual(self.count_rows("screening_sources"), 1)

    def test_existing_listing_updates_language_metadata(self):
        self.runner.run(
            FakeCollector(self.make_result()),
            self.movie_id,
            "2026-12-24",
            "2026-12-24",
        )

        second_result = self.runner.run(
            FakeCollector(
                self.make_result(
                    language="Korean",
                    source_film_id="FILM-KR",
                    source_movie_title="King (Korean)",
                )
            ),
            self.movie_id,
            "2026-12-24",
            "2026-12-24",
        )

        self.assertEqual(second_result["screenings_added"], 0)

        source = self.get_screening_source()

        self.assertEqual(source["source_film_id"], "FILM-KR")
        self.assertEqual(
            source["source_movie_title"],
            "King (Korean)",
        )

        self.assertEqual(self.count_rows("screenings"), 1)

    def test_existing_listing_preserves_first_seen_and_updates_last_seen(self):
        self.runner.run(
            FakeCollector(self.make_result()),
            self.movie_id,
            "2026-12-24",
            "2026-12-24",
        )

        original = self.get_screening_source()
        historical_first_seen = "2020-01-01 00:00:00"
        historical_last_seen = "2020-01-02 00:00:00"

        with self.database.session() as connection:
            connection.execute(
                """
                UPDATE screening_sources
                SET first_seen_at = ?,
                    last_seen_at = ?
                WHERE screening_id = ?
                """,
                (
                    historical_first_seen,
                    historical_last_seen,
                    original["screening_id"],
                ),
            )

        result = self.runner.run(
            FakeCollector(
                self.make_result(
                    booking_url="https://example.com/updated-booking"
                )
            ),
            self.movie_id,
            "2026-12-24",
            "2026-12-24",
        )

        updated = self.get_screening_source()

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["screenings_added"], 0)
        self.assertEqual(
            updated["first_seen_at"],
            historical_first_seen,
        )
        self.assertNotEqual(
            updated["last_seen_at"],
            historical_last_seen,
        )
        self.assertEqual(
            updated["source_url"],
            "https://example.com/updated-booking",
        )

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
        partial_result.errors = [
            "One venue could not be collected"
        ]

        result = self.runner.run(
            FakeCollector(partial_result),
            self.movie_id,
            "2026-12-24",
            "2026-12-24",
        )

        self.assertEqual(result["status"], "partial")
        self.assertEqual(result["screenings_added"], 1)

    def test_availability_summary_is_saved_separately_from_sales(self):
        run_id = self.database.create_tracking_run(
            run_type="manual",
            notes="ODEON availability fallback test",
        )
        venue = CinemaVenue(
            source_venue_id="001",
            name="ODEON Test",
            city="London",
        )
        cinema_id = self.runner._get_or_create_cinema("odeon", venue)
        show = MovieShow(
            source_screening_id="ODEON-SHOW-1",
            source_venue_id="001",
            movie_title="King",
            screening_date="2026-12-24",
            start_time="19:00",
        )
        screening_id, _ = self.runner._save_screening(
            self.movie_id, "odeon", show, cinema_id
        )

        saved = self.runner._save_availability_summary(
            screening_id,
            run_id,
            {
                "success": True,
                "captured_at": "2026-12-10T12:00:00+00:00",
                "total_seats": 100,
                "available_seats": 60,
                "unavailable_seats": 40,
                "occupancy_estimate": 40.0,
                "is_sold_out": False,
                "calculation_basis": "overall_seat_summary",
                "sales_status": "AVAILABILITY_DERIVED_ESTIMATE_NOT_CONFIRMED_SALES",
                "source_url": "https://example.test/availability",
                "raw_payload": {"seatSummary": {"totalCount": 100, "availableCount": 60}},
            },
            operator_code="odeon",
        )

        self.assertTrue(saved)
        self.assertEqual(self.count_rows("availability_summary_snapshots"), 1)
        self.assertEqual(self.count_rows("seat_snapshots"), 0)
        self.assertEqual(self.count_rows("screening_observations"), 0)
        self.assertEqual(self.count_rows("gross_estimates"), 0)

        with self.database.session() as connection:
            row = connection.execute(
                """
                SELECT unavailable_seats, occupancy_estimate, sales_status
                FROM availability_summary_snapshots
                WHERE run_id = ?
                """,
                (run_id,),
            ).fetchone()

        self.assertEqual(row["unavailable_seats"], 40)
        self.assertEqual(row["occupancy_estimate"], 40.0)
        self.assertEqual(
            row["sales_status"],
            "AVAILABILITY_DERIVED_ESTIMATE_NOT_CONFIRMED_SALES",
        )

    def test_unknown_movie_is_rejected(self):
        with self.assertRaises(ValueError):
            self.runner.run(
                FakeCollector(self.make_result()),
                99999,
                "2026-12-24",
                "2026-12-24",
            )


if __name__ == "__main__":
    unittest.main()
