
import tempfile
import unittest
from pathlib import Path

from tracker.database import Database
from tracker.cinemas import CinemaManager


class CinemaManagerTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self.temp_dir.name) / "cinemas_test.db"

        database = Database(db_path)
        database.initialise()

        self.cinemas = CinemaManager(database)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_add_cinema(self):
        cinema_id = self.cinemas.add_cinema(
            name="Test Cinema",
            city="Birmingham",
            postcode="B1 1AA"
        )

        cinema = self.cinemas.get_cinema(cinema_id)

        self.assertEqual(cinema["name"], "Test Cinema")
        self.assertEqual(cinema["city"], "Birmingham")

    def test_link_operator_venue(self):
        cinema_id = self.cinemas.add_cinema(
            name="Test Cinema",
            city="Birmingham"
        )

        self.cinemas.link_operator_venue(
            cinema_id,
            "cineworld",
            "TEST001"
        )

        cinema = self.cinemas.get_cinema(cinema_id)

        self.assertEqual(len(cinema["sources"]), 1)
        self.assertEqual(
            cinema["sources"][0]["operator_code"],
            "cineworld"
        )

    def test_same_cinema_can_have_multiple_operator_sources(self):
        cinema_id = self.cinemas.add_cinema(
            name="Shared Cinema",
            city="London"
        )

        self.cinemas.link_operator_venue(
            cinema_id, "cineworld", "CW001"
        )

        self.cinemas.link_operator_venue(
            cinema_id, "odeon", "OD001"
        )

        cinema = self.cinemas.get_cinema(cinema_id)

        self.assertEqual(len(cinema["sources"]), 2)

    def test_add_screen(self):
        cinema_id = self.cinemas.add_cinema(
            name="Test Cinema"
        )

        screen_id = self.cinemas.add_screen(
            cinema_id,
            "Screen 1",
            capacity=150,
            screen_format="IMAX"
        )

        cinema = self.cinemas.get_cinema(cinema_id)

        self.assertEqual(cinema["screens"][0]["id"], screen_id)
        self.assertEqual(cinema["screens"][0]["capacity"], 150)
        self.assertEqual(cinema["screens"][0]["format"], "IMAX")

    def test_invalid_coordinates_rejected(self):
        with self.assertRaises(ValueError):
            self.cinemas.add_cinema(
                name="Invalid Cinema",
                latitude=100
            )

    def test_invalid_screen_capacity_rejected(self):
        cinema_id = self.cinemas.add_cinema(
            name="Test Cinema"
        )

        with self.assertRaises(ValueError):
            self.cinemas.add_screen(
                cinema_id,
                "Screen 1",
                capacity=0
            )

    def test_unknown_operator_rejected(self):
        cinema_id = self.cinemas.add_cinema(
            name="Test Cinema"
        )

        with self.assertRaises(ValueError):
            self.cinemas.link_operator_venue(
                cinema_id,
                "unknown_operator",
                "TEST001"
            )


if __name__ == "__main__":
    unittest.main()
