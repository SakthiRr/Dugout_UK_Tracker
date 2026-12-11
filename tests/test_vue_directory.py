import tempfile
import unittest
from pathlib import Path

from tracker.database import Database
from tracker.vue_directory import sync_vue_public_directory


class VueDirectoryIngestionTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.database = Database(Path(self.temp_dir.name) / "vue_test.db")
        self.database.initialise()

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_directory_is_parsed_and_synced_to_sqlite(self):
        html = """
        <a href="/cinema/finchley-road/whats-on">Vue Finchley Road</a>
        <a href="/cinema/glasgow-fort/whats-on">Vue Glasgow Fort</a>
        """
        result = sync_vue_public_directory(html, self.database)

        self.assertEqual(result["operator_code"], "vue")
        self.assertEqual(result["synced"], 2)
        self.assertEqual(result["created"], 2)
        self.assertEqual(result["updated"], 0)
        self.assertEqual(result["parser"], "public_accessibility_venue_index")

        with self.database.session() as connection:
            rows = connection.execute(
                """
                SELECT c.name, cs.source_venue_id, cs.source_url, o.code
                FROM cinemas c
                JOIN cinema_sources cs ON cs.cinema_id = c.id
                JOIN operators o ON o.id = cs.operator_id
                WHERE o.code = 'vue'
                ORDER BY cs.source_venue_id
                """
            ).fetchall()

        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["source_venue_id"], "finchley-road")
        self.assertEqual(rows[0]["source_url"],
            "https://www.myvue.com/cinema/finchley-road/whats-on")
        self.assertEqual(rows[0]["code"], "vue")

    def test_unrecognised_page_fails_without_database_changes(self):
        with self.assertRaisesRegex(ValueError, "No Vue cinema links found"):
            sync_vue_public_directory(
                "<html><body>Access denied</body></html>",
                self.database,
            )

        with self.database.session() as connection:
            count = connection.execute(
                """
                SELECT COUNT(*)
                FROM cinema_sources cs
                JOIN operators o ON o.id = cs.operator_id
                WHERE o.code = 'vue'
                """
            ).fetchone()[0]
        self.assertEqual(count, 0)

    def test_repeated_directory_sync_does_not_duplicate_venues(self):
        html = '<a href="/cinema/finchley-road/whats-on">Vue Finchley Road</a>'
        first = sync_vue_public_directory(html, self.database)
        second = sync_vue_public_directory(html, self.database)
        self.assertEqual(first["created"], 1)
        self.assertEqual(second["created"], 0)
        self.assertEqual(second["updated"], 1)


if __name__ == "__main__":
    unittest.main()
