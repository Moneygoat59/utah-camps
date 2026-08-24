import unittest
from datetime import datetime, timezone
from utah_camps.catalog import load_catalog, filter_campgrounds, get_regions, haversine_miles, resolve_location
from utah_camps.date_utils import parse_target_dates, calculate_weekend_dates
from utah_camps.formatter import format_badge, export_json, export_csv
from utah_camps.models import Campground, Campsite, CampgroundAvailability

class TestUtahCamps(unittest.TestCase):
    def test_catalog_load(self):
        catalog = load_catalog()
        self.assertGreater(len(catalog), 300)
        regions = get_regions(catalog)
        self.assertIn("High Uintas", regions)
        self.assertIn("Moab / Arches / Canyonlands", regions)

    def test_haversine(self):
        # SLC to Provo is approx 38-42 miles
        slc = (40.7608, -111.8910)
        provo = (40.2338, -111.6585)
        dist = haversine_miles(slc[0], slc[1], provo[0], provo[1])
        self.assertTrue(35 < dist < 45)

    def test_resolve_location(self):
        res = resolve_location("provo")
        self.assertIsNotNone(res)
        self.assertEqual(res[2], "Provo")

        coords = resolve_location("40.5,-111.5")
        self.assertIsNotNone(coords)
        self.assertEqual(coords[0], 40.5)
        self.assertEqual(coords[1], -111.5)

    def test_filter_campgrounds(self):
        catalog = load_catalog()
        # Filter by region alias
        uintas, _ = filter_campgrounds(catalog, region="uintas")
        self.assertGreater(len(uintas), 50)
        for c in uintas:
            self.assertEqual(c.region, "High Uintas")

        # Proximity filter
        provo_camps, label = filter_campgrounds(catalog, near="provo", max_radius_miles=20.0)
        self.assertEqual(label, "Provo")
        self.assertGreater(len(provo_camps), 0)
        for c in provo_camps:
            self.assertLessEqual(c.distance_miles, 20.0)

    def test_date_parser_shortcuts(self):
        label, iso_keys, month_starts = parse_target_dates(weekend_str="next", nights=2)
        self.assertEqual(len(iso_keys), 2)
        self.assertIn("2 nights", label)
        self.assertGreaterEqual(len(month_starts), 1)

    def test_date_parser_custom(self):
        label, iso_keys, month_starts = parse_target_dates(date_str="2026-09-18", nights=3)
        self.assertEqual(len(iso_keys), 3)
        self.assertEqual(iso_keys[0], "2026-09-18T00:00:00Z")
        self.assertEqual(iso_keys[1], "2026-09-19T00:00:00Z")
        self.assertEqual(iso_keys[2], "2026-09-20T00:00:00Z")
        self.assertEqual(month_starts, {"2026-09-01T00:00:00.000Z"})

    def test_formatter_badge(self):
        b1 = format_badge(5, 20)
        self.assertIn("5 AVAILABLE", b1)
        b2 = format_badge(0, 20, fcfs_count=3)
        self.assertIn("3 FCFS", b2)
        b3 = format_badge(0, 20, fcfs_count=0)
        self.assertIn("FULL", b3)

if __name__ == "__main__":
    unittest.main()
