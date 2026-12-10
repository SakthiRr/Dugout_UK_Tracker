
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from tracker.cli import main


class CLITests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = str(
            Path(self.temp_dir.name) / "test_tracker.db"
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def run_cli(self, *args):
        return main([
            "--database",
            self.db_path,
            *args,
        ])

    def test_initialise_database(self):
        result = self.run_cli("init")

        self.assertEqual(result, 0)
        self.assertTrue(Path(self.db_path).exists())

    def test_add_movie(self):
        result = self.run_cli(
            "add-movie",
            "--title", "King",
            "--release-date", "2026-12-24",
        )

        self.assertEqual(result, 0)

    def test_duplicate_movie_is_rejected(self):
        self.run_cli(
            "add-movie",
            "--title", "King",
        )

        result = self.run_cli(
            "add-movie",
            "--title", "King",
        )

        self.assertEqual(result, 1)

    def test_list_movies(self):
        self.run_cli(
            "add-movie",
            "--title", "King",
        )

        result = self.run_cli("movies")

        self.assertEqual(result, 0)

    def test_list_empty_movies(self):
        result = self.run_cli("movies")

        self.assertEqual(result, 0)

    def test_list_operators(self):
        result = self.run_cli("operators")

        self.assertEqual(result, 0)

    def test_invalid_date_is_rejected(self):
        with self.assertRaises(SystemExit):
            self.run_cli(
                "add-movie",
                "--title", "King",
                "--release-date", "24-12-2026",
            )

    def test_end_date_before_start_date_is_rejected(self):
        with self.assertRaises(SystemExit):
            self.run_cli(
                "run",
                "--operator", "cineworld",
                "--movie", "King",
                "--start-date", "2026-12-24",
                "--end-date", "2026-12-20",
            )

    def test_run_requires_registered_movie(self):
        result = self.run_cli(
            "run",
            "--operator", "cineworld",
            "--movie", "Unknown Movie",
            "--start-date", "2026-12-20",
            "--end-date", "2026-12-24",
        )

        self.assertEqual(result, 1)

    def test_run_uses_collector_runner(self):
        self.run_cli(
            "add-movie",
            "--title", "King",
        )

        expected_result = {
            "run_id": 1,
            "operator": "cineworld",
            "status": "completed",
            "venues_processed": 10,
            "screenings_added": 25,
            "errors": [],
        }

        with patch(
            "tracker.cli.CollectorRunner"
        ) as runner_class:
            runner_class.return_value.run_operator.return_value = (
                expected_result
            )

            result = self.run_cli(
                "run",
                "--operator", "cineworld",
                "--movie", "King",
                "--start-date", "2026-12-20",
                "--end-date", "2026-12-24",
            )

        self.assertEqual(result, 0)
        runner_class.return_value.run_operator.assert_called_once()

    def test_unimplemented_operator_is_rejected_without_network_access(self):
        self.run_cli(
            "add-movie",
            "--title", "King",
        )

        result = self.run_cli(
            "run",
            "--operator", "vue",
            "--movie", "King",
            "--start-date", "2026-12-20",
            "--end-date", "2026-12-24",
        )

        self.assertEqual(result, 1)


if __name__ == "__main__":
    unittest.main()
