
import tempfile
import unittest
from pathlib import Path

from collectors.base import CollectionResult
from tracker.collector_runner import CollectorRunner
from tracker.database import Database
from tracker.movies import MovieManager
from tracker.operator_registry import OperatorRegistry


class FakeCineworldCollector:
    operator_code = "cineworld"

    def __init__(self):
        self.closed = False
        self.received_arguments = None

    def collect(self, movie_title, start_date, end_date):
        self.received_arguments = (
            movie_title,
            start_date,
            end_date,
        )

        return CollectionResult(
            operator_code="cineworld",
            success=True,
            venues=[],
            screenings=[],
            errors=[],
        )

    def close(self):
        self.closed = True


class CollectorRunnerRegistryTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self.temp_dir.name) / "test_tracker.db"

        self.database = Database(db_path)
        self.database.initialise()

        self.movie_id = MovieManager(
            self.database
        ).add_movie("King", release_date="2026-12-24")

        self.collector = FakeCineworldCollector()

        self.registry = OperatorRegistry()
        self.registry.register(
            "cineworld",
            lambda: self.collector,
        )

        self.runner = CollectorRunner(
            database=self.database,
            registry=self.registry,
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_run_operator_uses_registered_collector(self):
        result = self.runner.run_operator(
            "cineworld",
            self.movie_id,
            "2026-12-20",
            "2026-12-24",
        )

        self.assertEqual(result["status"], "completed")
        self.assertEqual(result["operator"], "cineworld")
        self.assertEqual(
            self.collector.received_arguments,
            ("King", "2026-12-20", "2026-12-24"),
        )
        self.assertTrue(self.collector.closed)

    def test_unknown_operator_is_rejected(self):
        with self.assertRaises(KeyError):
            self.runner.run_operator(
                "unknown",
                self.movie_id,
                "2026-12-20",
                "2026-12-24",
            )

    def test_registered_operators_returns_available_collectors(self):
        self.assertEqual(
            self.runner.registered_operators(),
            ["cineworld"],
        )


if __name__ == "__main__":
    unittest.main()
