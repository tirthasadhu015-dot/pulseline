import unittest

from backend.services.routing import haversine_km, rank_facilities


class RoutingTests(unittest.TestCase):
    def setUp(self):
        self.facilities = [
            {"name": "Near affordable", "tier": "affordable", "latitude": 23.70, "longitude": 87.20},
            {"name": "Far affordable", "tier": "affordable", "latitude": 23.80, "longitude": 87.30},
            {"name": "Near government", "tier": "government", "latitude": 23.701, "longitude": 87.201},
            {"name": "Near private", "tier": "private", "latitude": 23.702, "longitude": 87.202},
        ]
        self.origin = (23.70, 87.20)

    def test_preferred_tier_is_ranked_by_distance_first(self):
        result = rank_facilities(self.facilities, self.origin, "government")
        self.assertEqual(result[0]["name"], "Near government")
        self.assertEqual(
            [item["tier"] for item in result],
            ["government", "affordable", "affordable", "private"],
        )
        self.assertLess(result[1]["distance_km"], result[2]["distance_km"])

    def test_empty_preference_uses_default_tier_fallback(self):
        result = rank_facilities(self.facilities, self.origin, "  ")
        self.assertEqual(
            [item["tier"] for item in result],
            ["affordable", "affordable", "government", "private"],
        )
        self.assertEqual(result[0]["name"], "Near affordable")

    def test_none_preference_uses_default_tier_fallback(self):
        result = rank_facilities(self.facilities, self.origin, None)
        self.assertEqual(result[0]["tier"], "affordable")

    def test_haversine_identical_points_is_zero(self):
        self.assertAlmostEqual(haversine_km(*self.origin, *self.origin), 0.0)


if __name__ == "__main__":
    unittest.main()
