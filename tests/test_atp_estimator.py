import unittest

from tracker.collector_runner import CollectorRunner


class EqualWeightATPTests(unittest.TestCase):

    def test_equal_weight_average_of_eligible_categories(self):
        result = CollectorRunner._calculate_equal_weight_atp({
            "success": True,
            "ticket_prices": [
                {
                    "ticket_type_id": "adult",
                    "name": "Adult",
                    "price_including_tax": 12.99,
                },
                {
                    "ticket_type_id": "child",
                    "name": "Child",
                    "price_including_tax": 8.99,
                },
                {
                    "ticket_type_id": "senior",
                    "name": "Senior",
                    "price_including_tax": 9.99,
                },
            ],
        })

        self.assertEqual(result["category_count"], 3)
        self.assertAlmostEqual(float(result["atp_pence"]), 1065.6666667, places=5)

    def test_duplicate_area_rows_are_counted_once(self):
        result = CollectorRunner._calculate_equal_weight_atp({
            "success": True,
            "ticket_prices": [
                {
                    "ticket_type_id": "adult",
                    "name": "Adult",
                    "price_including_tax": 12.99,
                    "area_category_id": "standard",
                },
                {
                    "ticket_type_id": "adult",
                    "name": "Adult",
                    "price_including_tax": 12.99,
                    "area_category_id": "premium",
                },
                {
                    "ticket_type_id": "child",
                    "name": "Child",
                    "price_including_tax": 8.99,
                },
            ],
        })

        self.assertEqual(result["category_count"], 2)
        self.assertEqual(result["atp_pence"], 1099)

    def test_different_area_prices_remain_distinct_options(self):
        result = CollectorRunner._calculate_equal_weight_atp({
            "success": True,
            "ticket_prices": [
                {
                    "ticket_type_id": "adult",
                    "name": "Adult",
                    "price_including_tax": 12.99,
                    "area_category_id": "standard",
                },
                {
                    "ticket_type_id": "adult",
                    "name": "Adult",
                    "price_including_tax": 14.99,
                    "area_category_id": "premium",
                },
            ],
        })

        self.assertEqual(result["category_count"], 2)
        self.assertEqual(result["atp_pence"], 1399)

    def test_restricted_voucher_and_discount_prices_are_excluded(self):
        result = CollectorRunner._calculate_equal_weight_atp({
            "success": True,
            "ticket_prices": [
                {
                    "ticket_type_id": "adult",
                    "name": "Adult",
                    "price_including_tax": 10.00,
                },
                {
                    "ticket_type_id": "member",
                    "name": "Member Adult",
                    "price_including_tax": 5.00,
                },
                {
                    "ticket_type_id": "voucher",
                    "name": "Voucher",
                    "price_including_tax": 1.00,
                    "voucher_type_codes": ["VOUCHER"],
                },
                {
                    "ticket_type_id": "discount",
                    "name": "Discount Adult",
                    "price_including_tax": 2.00,
                    "discount_id": "DISC1",
                },
                {
                    "ticket_type_id": "restricted",
                    "name": "Restricted Adult",
                    "price_including_tax": 3.00,
                    "restrictions": ["restricted"],
                },
            ],
        })

        self.assertEqual(result["category_count"], 1)
        self.assertEqual(result["atp_pence"], 1000)


    def test_odeon_atp_uses_adult_prices_only_and_keeps_area_prices(self):
        result = CollectorRunner._calculate_equal_weight_atp({
            "success": True,
            "ticket_prices": [
                {
                    "ticket_type_id": "adult",
                    "name": "Adult",
                    "area_category_id": "standard",
                    "price_including_tax": 12.99,
                    "booking_fee_including_tax": 1.00,
                },
                {
                    "ticket_type_id": "adult",
                    "name": "Adult",
                    "area_category_id": "standard",
                    "price_including_tax": 12.99,
                },
                {
                    "ticket_type_id": "adult",
                    "name": "Adult",
                    "area_category_id": "premium",
                    "price_including_tax": 14.99,
                },
                {
                    "ticket_type_id": "adult-superscreen",
                    "name": "Adult Superscreen",
                    "area_category_id": "superscreen",
                    "price_including_tax": 16.99,
                },
                {
                    "ticket_type_id": "child",
                    "name": "Child",
                    "price_including_tax": 7.99,
                },
                {
                    "ticket_type_id": "senior",
                    "name": "Senior",
                    "price_including_tax": 8.99,
                },
                {
                    "ticket_type_id": "member-adult",
                    "name": "Adult Member",
                    "price_including_tax": 5.99,
                },
            ],
        }, operator_code="odeon")

        self.assertEqual(result["category_count"], 3)
        self.assertEqual(result["atp_pence"], 1499)
        self.assertEqual(
            [row["price_pence"] for row in result["categories"]],
            [1299, 1499, 1699],
        )

    def test_odeon_atp_fails_when_no_eligible_adult_price_exists(self):
        result = CollectorRunner._calculate_equal_weight_atp({
            "success": True,
            "ticket_prices": [
                {
                    "ticket_type_id": "child",
                    "name": "Child",
                    "price_including_tax": 8.99,
                },
                {
                    "ticket_type_id": "member-adult",
                    "name": "Adult Member",
                    "price_including_tax": 5.99,
                },
            ],
        }, operator_code="odeon")

        self.assertIsNone(result)

    def test_failed_or_empty_price_capture_has_no_atp(self):
        self.assertIsNone(
            CollectorRunner._calculate_equal_weight_atp({
                "success": False,
                "ticket_prices": [],
            })
        )
        self.assertIsNone(
            CollectorRunner._calculate_equal_weight_atp({
                "success": True,
                "ticket_prices": [],
            })
        )

    def test_example_gross_uses_atp_in_pence(self):
        atp = CollectorRunner._calculate_equal_weight_atp({
            "success": True,
            "ticket_prices": [
                {
                    "ticket_type_id": "adult",
                    "name": "Adult",
                    "price_including_tax": 12.99,
                },
                {
                    "ticket_type_id": "child",
                    "name": "Child",
                    "price_including_tax": 8.99,
                },
                {
                    "ticket_type_id": "senior",
                    "name": "Senior",
                    "price_including_tax": 9.99,
                },
            ],
        })

        self.assertEqual(round(60 * atp["atp_pence"]), 63940)


if __name__ == "__main__":
    unittest.main()
