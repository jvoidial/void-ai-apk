"""Tests for the bounded symbolic geometry and Schumann catalog."""

import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import geometry, scan


class GeometryTests(unittest.TestCase):
    def test_geometry_catalog_and_scan_map(self):
        data = geometry.scan()
        self.assertTrue(data["ok"])
        self.assertEqual(data["count"], 24)
        self.assertEqual(len(data["scan_geometries"]), 18)
        ids = {item["id"] for item in data["geometries"]}
        self.assertIn("tesseract", ids)
        self.assertIn("penteract", ids)
        self.assertIn("triangle", ids)
        for row in data["scan_geometries"]:
            self.assertTrue(row["geometry"], row["scan"])
            for item in row["geometry"]:
                self.assertIn(item["id"], ids)

    def test_shadow_triangle_and_light_ratio_are_bounded(self):
        sample = geometry.shadow_triangle(0.58, 0.34, 0.58, 0.82, 3)
        self.assertEqual(sample["shadows"], {"coherence": 0.42, "energy": 0.66, "veil": 0.42})
        self.assertGreaterEqual(sample["triangle_area"], 0.0)
        self.assertLessEqual(sample["triangle_area"], 1.0)
        self.assertGreaterEqual(sample["light_ratio"], 0.0)
        self.assertLessEqual(sample["light_ratio"], 1.0)
        self.assertLessEqual(sample["light_ratio_decay"], sample["light_ratio"])
        self.assertEqual(sample["cycles"], 3)
        self.assertEqual(sample["decay"], 0.82)

    def test_schumann_reference_is_physical_and_bounded(self):
        data = geometry.schumann()
        self.assertEqual(data["fundamental_hz"], 7.83)
        self.assertEqual([item["hz"] for item in data["modes"]], [7.83, 14.3, 20.8, 27.3, 33.8])
        self.assertIn("not brainwaves", data["disclosure"])
        self.assertIn("not consciousness", data["disclosure"])

    def test_geometry_audit_passes(self):
        report = geometry.audit()
        self.assertTrue(report["ok"], report)
        self.assertEqual(report["invalid"], [])
        self.assertEqual(report["geometries"], 24)
        self.assertEqual(report["scans"], 18)

    def test_aggregate_scan_includes_geometry_and_schumann(self):
        data = scan.scan()
        self.assertEqual(data["geometry"]["count"], 24)
        self.assertEqual(data["geometry"]["scans"], 18)
        self.assertEqual(data["schumann"]["fundamental_hz"], 7.83)
        self.assertIn("light_ratio_decay", data["shadow_triangle"])
        self.assertIn("geometry", scan.context("scan all geometries and schumann"))
        self.assertIn("Schumann", scan.context("scan schumann"))


if __name__ == "__main__":
    unittest.main()
