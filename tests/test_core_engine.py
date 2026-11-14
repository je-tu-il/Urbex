# -*- coding: utf-8 -*-
import unittest
import core_engine

class TestUrbexEngine(unittest.TestCase):
    def test_load_spots(self):
        spots = core_engine.load_spots()
        self.assertEqual(len(spots), 59)
        self.assertIn("name", spots[0])
        self.assertIn("score_20", spots[0])
        self.assertIn("lat", spots[0])
        self.assertIn("lon", spots[0])
        self.assertTrue(all(47.0 <= s["lat"] <= 51.0 for s in spots))
        self.assertTrue(all(3.0 <= s["lon"] <= 9.0 for s in spots))

    def test_all_grand_est_departments_represented(self):
        spots = core_engine.load_spots()
        depts = {s["department"] for s in spots}
        expected_depts = {"08", "10", "51", "52", "54", "55", "57", "67", "68", "88"}
        self.assertEqual(depts, expected_depts)

    def test_haversine_distance(self):
        # Florange (49.3247, 6.0842) to Metz (49.1193, 6.1757) ~ 24 km
        dist = core_engine.calculate_distance_km((49.3247, 6.0842), (49.1193, 6.1757))
        self.assertGreater(dist, 18.0)
        self.assertLess(dist, 32.0)

    def test_filtering(self):
        spots = core_engine.load_spots()
        filtered_57 = core_engine.filter_spots(spots, department="57")
        self.assertTrue(all(s["department"] == "57" for s in filtered_57))
        
        filtered_score = core_engine.filter_spots(spots, min_score=18.0)
        self.assertTrue(all(s["score_20"] >= 18.0 for s in filtered_score))

    def test_gpx_generation(self):
        spots = core_engine.load_spots()[:3]
        gpx = core_engine.generate_gpx_export(spots)
        self.assertIn('<?xml version="1.0"', gpx)
        self.assertIn('<gpx version="1.1"', gpx)
        self.assertIn('<wpt lat=', gpx)

if __name__ == "__main__":
    unittest.main()
