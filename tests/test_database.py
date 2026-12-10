
import tempfile
import unittest
from pathlib import Path

from tracker.database import Database, OPERATORS


class DatabaseTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        db_path = Path(self.temp_dir.name) / "test_tracker.db"

        self.database = Database(db_path)
        self.database.initialise()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_database_initialises(self):
        info = self.database.get_database_info()
        self.assertEqual(info["integrity"], "ok")
        self.assertEqual(info["foreign_key_errors"], 0)

    def test_all_seven_operators_are_registered(self):
        operators = self.database.get_operators()

        self.assertEqual(len(operators), 7)
        self.assertEqual(len(OPERATORS), 7)

    def test_operator_registration_is_idempotent(self):
        self.database.seed_operators()
        self.database.seed_operators()

        self.assertEqual(len(self.database.get_operators()), 7)

    def test_availability_summary_table_is_created_and_migration_is_recorded(self):
        with self.database.session() as connection:
            columns = {
                row["name"]
                for row in connection.execute(
                    "PRAGMA table_info(availability_summary_snapshots)"
                ).fetchall()
            }
            migration = connection.execute(
                "SELECT 1 FROM schema_migrations WHERE version = 4"
            ).fetchone()

        self.assertIn("occupancy_estimate", columns)
        self.assertIn("sales_status", columns)
        self.assertIsNotNone(migration)

    def test_tracking_run_can_be_created_and_completed(self):
        run_id = self.database.create_tracking_run(
            run_type="manual",
            notes="Database test"
        )

        self.database.finish_tracking_run(run_id)

        with self.database.session() as connection:
            run = connection.execute(
                "SELECT status, completed_at FROM tracking_runs WHERE id = ?",
                (run_id,)
            ).fetchone()

        self.assertEqual(run["status"], "completed")
        self.assertIsNotNone(run["completed_at"])

    def test_invalid_run_status_is_rejected(self):
        run_id = self.database.create_tracking_run()

        with self.assertRaises(ValueError):
            self.database.finish_tracking_run(run_id, "unknown")

    def test_missing_run_is_rejected(self):
        with self.assertRaises(ValueError):
            self.database.finish_tracking_run(99999)


if __name__ == "__main__":
    unittest.main()
