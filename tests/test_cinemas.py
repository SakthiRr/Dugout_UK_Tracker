
import tempfile
import unittest
from pathlib import Path

from tracker.database import Database
from tracker.cinemas import CinemaManager
from collectors.base import CinemaVenue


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



    def test_sync_operator_venues_creates_and_updates_without_duplicates(self):
        venues = [
            CinemaVenue(
                source_venue_id="finchley-road",
                name="Vue Finchley Road",
                city="London",
                postcode="NW3 6LU",
                address="O2 Centre, Finchley Road",
            )
        ]

        def source_url(venue):
            return f"https://www.myvue.com/cinema/{venue.source_venue_id}/whats-on"

        first = self.cinemas.sync_operator_venues(
            venues, "vue", source_url_builder=source_url
        )
        second = self.cinemas.sync_operator_venues(
            venues, "vue", source_url_builder=source_url
        )

        self.assertEqual(first, {
            "operator_code": "vue", "synced": 1, "created": 1, "updated": 0
        })
        self.assertEqual(second, {
            "operator_code": "vue", "synced": 1, "created": 0, "updated": 1
        })

        with self.cinemas.database.session() as connection:
            cinema_count = connection.execute(
                "SELECT COUNT(*) FROM cinemas WHERE name = 'Vue Finchley Road'"
            ).fetchone()[0]
            source = connection.execute(
                """
                SELECT cs.source_url, o.code
                FROM cinema_sources cs
                JOIN operators o ON o.id = cs.operator_id
                WHERE cs.source_venue_id = 'finchley-road'
                """
            ).fetchone()

        self.assertEqual(cinema_count, 1)
        self.assertEqual(source["code"], "vue")
        self.assertEqual(
            source["source_url"],
            "https://www.myvue.com/cinema/finchley-road/whats-on",
        )
