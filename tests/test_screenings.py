
import tempfile
import unittest
from pathlib import Path

from tracker.database import Database
from tracker.movies import MovieManager
from tracker.cinemas import CinemaManager
from tracker.screenings import ScreeningManager


class ScreeningManagerTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self.temp_dir.name) / "screenings_test.db"

        self.database = Database(db_path)
        self.database.initialise()

        self.movies = MovieManager(self.database)
        self.cinemas = CinemaManager(self.database)
        self.screenings = ScreeningManager(self.database)

        self.movie_id = self.movies.add_movie(
            title="King",
            release_date="2026-12-24",
            language="Hindi"
        )

        self.cinema_id = self.cinemas.add_cinema(
            name="Test Cinema",
            city="Birmingham"
        )

        self.screen_id = self.cinemas.add_screen(
            self.cinema_id,
            "Screen 1",
            capacity=150
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_add_screening(self):
        screening_id = self.screenings.add_screening(
            movie_id=self.movie_id,
            cinema_id=self.cinema_id,
            screen_id=self.screen_id,
            screening_date="2026-12-24",
            start_time="19:00",
            language="Hindi"
        )

        screening = self.screenings.get_screening(screening_id)

        self.assertEqual(screening["movie_title"], "King")
        self.assertEqual(screening["cinema_name"], "Test Cinema")
        self.assertEqual(screening["start_time"], "19:00")

    def test_add_screening_without_screen(self):
        screening_id = self.screenings.add_screening(
            self.movie_id,
            self.cinema_id,
            "2026-12-24",
            "19:00"
        )

        self.assertIsNotNone(
            self.screenings.get_screening(screening_id)
        )

    def test_invalid_date_rejected(self):
        with self.assertRaises(ValueError):
            self.screenings.add_screening(
                self.movie_id,
                self.cinema_id,
                "24-12-2026",
                "19:00"
            )

    def test_invalid_time_rejected(self):
        with self.assertRaises(ValueError):
            self.screenings.add_screening(
                self.movie_id,
                self.cinema_id,
                "2026-12-24",
                "25:90"
            )

    def test_wrong_screen_cinema_rejected(self):
        another_cinema = self.cinemas.add_cinema(
            name="Another Cinema"
        )

        with self.assertRaises(ValueError):
            self.screenings.add_screening(
                self.movie_id,
                self.cinema_id,
                "2026-12-24",
                "19:00",
                screen_id=self.cinemas.add_screen(
                    another_cinema,
                    "Screen 1",
                    capacity=100
                )
            )

    def test_link_operator_screening_source(self):
        screening_id = self.screenings.add_screening(
            self.movie_id,
            self.cinema_id,
            "2026-12-24",
            "19:00"
        )

        self.screenings.link_source(
            screening_id,
            "cineworld",
            "CW-SHOW-001"
        )

        screening = self.screenings.get_screening(screening_id)

        self.assertEqual(len(screening["sources"]), 1)
        self.assertEqual(
            screening["sources"][0]["operator_code"],
            "cineworld"
        )

    def test_find_screenings_by_movie_and_date(self):
        self.screenings.add_screening(
            self.movie_id,
            self.cinema_id,
            "2026-12-24",
            "19:00"
        )

        results = self.screenings.find_screenings(
            movie_id=self.movie_id,
            screening_date="2026-12-24"
        )

        self.assertEqual(len(results), 1)

    def test_unknown_movie_rejected(self):
        with self.assertRaises(ValueError):
            self.screenings.add_screening(
                99999,
                self.cinema_id,
                "2026-12-24",
                "19:00"
            )


if __name__ == "__main__":
    unittest.main()
