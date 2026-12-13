import unittest

from scripts.reconcile_cineworld_listings import reconcile


class CineworldReconciliationTests(unittest.TestCase):
    def setUp(self):
        self.diagnostics = {
            "venue_diagnostics": [
                {
                    "venue_name": "Wembley",
                    "business_date": "2026-12-23",
                    "related_films": [{"title": "Dada (2026) (Telugu)"}],
                    "candidate_showtimes": [{
                        "showtime_id": "082-174905",
                        "movie_title": "Dada (2026) (Telugu)",
                        "screening_date": "2026-12-23",
                        "start_time": "19:40",
                    }],
                },
                {
                    "venue_name": "Feltham",
                    "business_date": "2026-12-23",
                    "related_films": [{"title": "Another Film"}],
                    "candidate_showtimes": [],
                },
            ]
        }

    def test_official_match(self):
        report = reconcile(self.diagnostics, [{
            "movie_title": "Dada",
            "venue": "Wembley",
            "date": "2026-12-23",
            "time": "19:42",
            "source": "Example",
            "source_url": "https://example.test",
        }])
        self.assertEqual(report["results"][0]["status"], "OFFICIAL_API_MATCH")
        self.assertEqual(report["results"][0]["official_match"]["showtime_id"], "082-174905")

    def test_missing_film_metadata_is_not_confirmed(self):
        report = reconcile(self.diagnostics, [{
            "movie_title": "Dada",
            "venue": "Feltham",
            "date": "2026-12-23",
            "time": "19:40",
            "source": "Example",
            "source_url": "https://example.test",
        }])
        self.assertEqual(report["results"][0]["status"], "API_MISSING_FILM_METADATA")
        self.assertEqual(report["results"][0]["sales_database_action"], "NONE - audit only")

    def test_film_metadata_without_session(self):
        diagnostics = {"venue_diagnostics": [{
            "venue_name": "Feltham",
            "business_date": "2026-12-23",
            "related_films": [{"title": "Dada (2026) (Telugu)"}],
            "candidate_showtimes": [],
        }]}
        report = reconcile(diagnostics, [{
            "movie_title": "Dada", "venue": "Feltham",
            "date": "2026-12-23", "time": "19:40",
        }])
        self.assertEqual(report["results"][0]["status"], "API_FILM_METADATA_WITHOUT_SHOWTIME")

    def test_time_mismatch(self):
        diagnostics = {"venue_diagnostics": [{
            "venue_name": "Wembley", "business_date": "2026-12-23",
            "related_films": [{"title": "Dada"}],
            "candidate_showtimes": [{
                "showtime_id": "x", "movie_title": "Dada",
                "screening_date": "2026-12-23", "start_time": "21:00",
            }],
        }]}
        report = reconcile(diagnostics, [{
            "movie_title": "Dada", "venue": "Wembley",
            "date": "2026-12-23", "time": "19:40",
        }])
        self.assertEqual(report["results"][0]["status"], "OFFICIAL_TIME_MISMATCH")


if __name__ == "__main__":
    unittest.main()
