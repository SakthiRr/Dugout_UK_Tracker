import unittest
from types import MethodType

from collectors.odeon import OdeonCollector
from collectors.odeon_sales import OdeonSalesCollector


class OdeonSalesCaptureTests(unittest.TestCase):

    def make_collector(self, payloads):
        collector = OdeonSalesCollector.__new__(OdeonSalesCollector)
        collector._layout_by_showtime = {"show-1": "layout-1"}
        collector.api_base = "https://odeon.test/ocapi/v1/"

        def fake_get(self, path, params=None):
            if path not in payloads:
                raise AssertionError(f"Unexpected ODEON path: {path}")
            return payloads[path]

        collector._get = MethodType(fake_get, collector)
        return collector

    def test_availability_summary_calculates_estimate_and_labels_it(self):
        collector = self.make_collector({
            "showtimes/show-1/availability": {
                "showtimeId": "show-1",
                "isSoldOut": False,
                "seatSummary": {"totalCount": 100, "availableCount": 60},
                "areaCategorySeatSummaries": [
                    {"areaCategoryId": "standard", "totalCount": 80, "availableCount": 50},
                    {"areaCategoryId": "premium", "totalCount": 20, "availableCount": 10},
                ],
            },
        })
        result = collector.capture_availability_summary("show-1")
        self.assertTrue(result["success"])
        self.assertEqual(result["total_seats"], 100)
        self.assertEqual(result["available_seats"], 60)
        self.assertEqual(result["unavailable_seats"], 40)
        self.assertEqual(result["occupancy_estimate"], 40.0)
        self.assertEqual(result["calculation_basis"], "area_category_summaries")
        self.assertEqual(result["sales_status"], "AVAILABILITY_DERIVED_ESTIMATE_NOT_CONFIRMED_SALES")

    def test_availability_summary_falls_back_to_overall_counts(self):
        collector = self.make_collector({
            "showtimes/show-1/availability": {
                "isSoldOut": False,
                "seatSummary": {"totalCount": 50, "availableCount": 25},
            },
        })
        result = collector.capture_availability_summary("show-1")
        self.assertTrue(result["success"])
        self.assertEqual(result["occupancy_estimate"], 50.0)
        self.assertEqual(result["calculation_basis"], "overall_seat_summary")

    def test_invalid_availability_counts_fail_closed(self):
        collector = self.make_collector({
            "showtimes/show-1/availability": {
                "seatSummary": {"totalCount": 10, "availableCount": 11},
            },
        })
        result = collector.capture_availability_summary("show-1")
        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "AVAILABILITY_COUNTS_MISSING_OR_INVALID")

    def test_seat_capture_joins_layout_and_preserves_unknown(self):
        collector = self.make_collector({
            "seat-layouts/layout-1": {
                "seatLayout": {
                    "areas": [{
                        "id": "area-1",
                        "name": "Standard",
                        "rows": [{
                            "label": "A",
                            "seats": [
                                {"id": "s1", "label": "1"},
                                {"id": "s2", "label": "2"},
                                {"id": "s3", "label": "3"},
                                {"id": "s4", "label": "4"},
                                {"id": "s5", "label": "5"},
                                {"id": "s6", "label": "6"},
                            ],
                        }],
                    }],
                },
            },
            "showtimes/show-1/seat-availability": {
                "seatAvailabilities": [
                    {"seatId": "s1", "status": "Available"},
                    {"seatId": "s2", "status": "Sold"},
                    {"seatId": "s3", "status": "Held"},
                    {"seatId": "s4", "status": "House"},
                    {"seatId": "s5", "status": "Broken"},
                    {"seatId": "s6", "status": "Pending"},
                ],
            },
        })

        result = collector.capture_seat_map("show-1")

        self.assertTrue(result["success"])
        self.assertEqual(result["total_seats"], 6)
        self.assertEqual(result["sold_seats"], 1)
        self.assertEqual(result["available_seats"], 1)
        self.assertEqual(result["held_seats"], 1)
        self.assertEqual(result["house_seats"], 1)
        self.assertEqual(result["blocked_seats"], 1)
        self.assertEqual(result["unknown_seats"], 1)
        self.assertEqual(result["seat_statuses"]["s6"], "unknown")
        self.assertEqual(result["occupancy"], 50.0)

    def test_missing_layout_id_fails_closed(self):
        collector = self.make_collector({})
        collector._layout_by_showtime.clear()

        result = collector.capture_seat_map("show-1")

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "SEAT_LAYOUT_ID_NOT_FOUND")

    def test_ticket_prices_join_ticket_type_metadata(self):
        collector = self.make_collector({
            "showtimes/show-1/ticket-prices": {
                "relatedData": {
                    "ticketTypes": [
                        {
                            "id": "adult-id",
                            "description": "Adult",
                            "isMemberOnly": False,
                        },
                        {
                            "id": "member-id",
                            "description": "Member Adult",
                            "isMemberOnly": True,
                            "subscriptionId": "membership-1",
                        },
                    ],
                },
                "ticketPrices": [
                    {
                        "ticketTypeId": "adult-id",
                        "areaCategoryId": "standard",
                        "price": {
                            "valueIncludingTax": 12.99,
                            "valueExcludingTax": 10.83,
                            "tax": 2.16,
                        },
                        "bookingFee": {"amountIncludingTax": 1.00},
                        "isDefault": True,
                    },
                    {
                        "ticketTypeId": "member-id",
                        "price": {"valueIncludingTax": 5.00},
                    },
                ],
            },
        })

        result = collector.capture_ticket_prices("show-1")

        self.assertTrue(result["success"])
        self.assertEqual(len(result["ticket_prices"]), 2)
        adult, member = result["ticket_prices"]
        self.assertEqual(adult["name"], "Adult")
        self.assertEqual(adult["price_including_tax"], 12.99)
        self.assertEqual(adult["booking_fee_including_tax"], 1.00)
        self.assertEqual(adult["area_category_id"], "standard")
        self.assertFalse(adult["restricted_to_members"])
        self.assertTrue(member["restricted_to_members"])
        self.assertEqual(
            member["third_party_member_scheme_id"],
            "membership-1",
        )

    def test_no_prices_returns_failure(self):
        collector = self.make_collector({
            "showtimes/show-1/ticket-prices": {
                "relatedData": {"ticketTypes": []},
                "ticketPrices": [],
            },
        })

        result = collector.capture_ticket_prices("show-1")

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "NO_TICKET_PRICES")



    def test_malformed_seat_layout_fails_closed(self):
        collector = self.make_collector({
            "seat-layouts/layout-1": {
                "seatLayout": {"areas": "not-a-list"},
            },
            "showtimes/show-1/seat-availability": {
                "seatAvailabilities": [],
            },
        })

        result = collector.capture_seat_map("show-1")

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "NO_SEAT_LAYOUT_AREAS")

    def test_invalid_ticket_prices_are_not_used(self):
        collector = self.make_collector({
            "showtimes/show-1/ticket-prices": {
                "relatedData": {
                    "ticketTypes": [
                        {"id": "adult", "description": "Adult"},
                    ],
                },
                "ticketPrices": [
                    {
                        "ticketTypeId": "adult",
                        "price": {"valueIncludingTax": -1},
                    },
                    {
                        "ticketTypeId": "adult",
                        "price": {"valueIncludingTax": "not-a-price"},
                    },
                ],
            },
        })

        result = collector.capture_ticket_prices("show-1")

        self.assertFalse(result["success"])
        self.assertEqual(result["reason"], "NO_TICKET_PRICES")

    def test_showtime_response_caches_layout_ids_without_live_requests(self):
        collector = OdeonSalesCollector.__new__(OdeonSalesCollector)
        collector._layout_by_showtime = {}
        responses = {
            "showtimes/by-business-date/2026-12-24": {
                "showtimes": [
                    {"id": "show-1", "seatLayoutId": "layout-1"},
                    {"id": "show-2", "layoutId": "layout-2"},
                    {"id": "show-3"},
                ],
            },
        }

        original_get = OdeonCollector._get

        def fake_get(self, path, params=None):
            if path not in responses:
                raise AssertionError(
                    f"Unexpected request in offline test: {path}"
                )
            return responses[path]

        OdeonCollector._get = fake_get
        try:
            payload = collector._get(
                "showtimes/by-business-date/2026-12-24"
            )
        finally:
            OdeonCollector._get = original_get

        self.assertEqual(payload, responses[
            "showtimes/by-business-date/2026-12-24"
        ])
        self.assertEqual(
            collector._layout_by_showtime,
            {
                "show-1": "layout-1",
                "show-2": "layout-2",
            },
        )


if __name__ == "__main__":
    unittest.main()
