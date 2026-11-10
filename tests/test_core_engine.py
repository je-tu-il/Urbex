# -*- coding: utf-8 -*-
import unittest
import core_engine

class TestUrbexEngine(unittest.TestCase):
    def test_load_spots(self):
        spots = core_engine.load_spots()
        self.assertGreaterEqual(len(spots), 15)
        self.assertIn("name", spots[0])
        self.assertIn("score_20", spots[0])
        self.assertIn("lat", spots[0])
        self.assertIn("lon", spots[0])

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
