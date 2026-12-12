import json
import tempfile
import unittest
from pathlib import Path

from api.service import DugoutAPI
from scripts.export_api_data import export_api
from tracker.database import Database


class DugoutAPITests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        root = Path(self.temp_dir.name)
        self.database = Database(root / "tracker.db")
        self.database.initialise()
        self.output_dir = root / "api"

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_health_reports_database_ok(self):
        result = DugoutAPI(self.database).health()
        self.assertEqual(result["service"], "DUGOUT UK API")
        self.assertEqual(result["status"], "ok")
        self.assertEqual(result["database_integrity"], "ok")

    def test_operator_endpoint_lists_all_chains(self):
        result = DugoutAPI(self.database).operators()
        codes = {item["code"] for item in result["operators"]}
        self.assertEqual(codes, {
            "cineworld", "odeon", "vue", "showcase",
            "the_light", "arc", "omniplex",
        })

    def test_dashboard_counts_are_zero_on_empty_database(self):
        result = DugoutAPI(self.database).dashboard()
        self.assertEqual(result["counts"]["screenings"], 0)
        self.assertEqual(len(result["operators"]), 7)
        self.assertIn("Only explicit seat status 'sold'", result["sales_note"])

    def test_screening_filters_validate_operator_and_pagination(self):
        api = DugoutAPI(self.database)
        with self.assertRaises(ValueError):
            api.screenings(operator_code="unknown")
        with self.assertRaises(ValueError):
            api.screenings(limit=0)
        with self.assertRaises(ValueError):
            api.screenings(offset=-1)

    def test_export_writes_valid_json_documents(self):
        exported = export_api(self.output_dir, database=self.database)
        self.assertEqual(set(exported), {
            "health.json", "operators.json", "dashboard.json", "screenings.json"
        })
        for filename in exported:
            path = self.output_dir / filename
            with path.open(encoding="utf-8") as handle:
                json.load(handle)
            self.assertTrue(path.read_bytes().endswith(b"\n"))


if __name__ == "__main__":
    unittest.main()
