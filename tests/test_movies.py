
import tempfile
import unittest
from pathlib import Path

from tracker.database import Database
from tracker.movies import MovieManager, normalize_title


class MovieManagerTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self.temp_dir.name) / "movies_test.db"

        database = Database(db_path)
        database.initialise()

        self.movies = MovieManager(database)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_title_normalization(self):
        self.assertEqual(
            normalize_title("JANA NAYAGAN!"),
            "jana nayagan"
        )

    def test_register_movie(self):
        movie_id = self.movies.add_movie(
            title="King",
            release_date="2026-12-24",
            language="Hindi",
            country="India"
        )

        movie = self.movies.get_movie(movie_id)

        self.assertEqual(movie["canonical_title"], "King")
        self.assertEqual(movie["language"], "Hindi")

    def test_alias_matching(self):
        movie_id = self.movies.add_movie(
            title="Jana Nayagan",
            aliases=["Thalapathy 69"]
        )

        matches = self.movies.find_exact_matches(
            "Thalapathy 69"
        )

        self.assertEqual(len(matches), 1)
        self.assertEqual(matches[0]["id"], movie_id)

    def test_same_title_different_movies(self):
        first = self.movies.add_movie(
            title="King",
            release_year=2026,
            language="Hindi"
        )

        second = self.movies.add_movie(
            title="King",
            release_year=1999,
            language="English"
        )

        self.assertNotEqual(first, second)
        self.assertEqual(
            len(self.movies.find_exact_matches("King")),
            2
        )

    def test_external_id_updates_existing_movie(self):
        first = self.movies.add_movie(
            title="Example Movie",
            external_id="TEST-123"
        )

        second = self.movies.add_movie(
            title="Updated Example Movie",
            external_id="TEST-123"
        )

        self.assertEqual(first, second)

        movie = self.movies.get_movie(first)
        self.assertEqual(
            movie["canonical_title"],
            "Updated Example Movie"
        )

    def test_blank_title_is_rejected(self):
        with self.assertRaises(ValueError):
            self.movies.add_movie(title=" ")

    def test_fuzzy_matching_returns_suggestions(self):
        self.movies.add_movie(title="Jana Nayagan")

        suggestions = self.movies.suggest_similar_movies(
            "Jana Nayagan Movie"
        )

        self.assertTrue(len(suggestions) > 0)
        self.assertGreaterEqual(
            suggestions[0]["similarity"],
            0.65
        )


if __name__ == "__main__":
    unittest.main()
