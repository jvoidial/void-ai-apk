import unittest

from voidai import biomed


class BiomedTests(unittest.TestCase):
    def test_audit_passes(self):
        result = biomed.audit()
        self.assertTrue(result["ok"])
        self.assertGreaterEqual(result["count"], 20)
        self.assertIn("viruses", result["domains"])
        self.assertIn("diseases", result["domains"])

    def test_get_known_entry(self):
        item = biomed.get("hiv")
        self.assertEqual(item["domain"], "viruses")
        self.assertIn("CD4", item["summary"])
        self.assertTrue(item["url"].startswith("https://"))

    def test_lookup_ranks_matching_entries(self):
        rows = biomed.lookup("hepatitis C antiviral cure")
        self.assertTrue(rows)
        self.assertIn("hepatitis-c", [row["id"] for row in rows])

    def test_boundary_is_explicit(self):
        self.assertIn("not diagnosis", biomed.DISCLOSURE)
        self.assertIn("No pathogen", biomed.BOUNDARY)
        self.assertIn("not medical measurements", biomed.get("cure-boundary")["facts"][-1])

    def test_context_is_bounded_and_gated(self):
        self.assertEqual(biomed.context("hello there"), "")
        context = biomed.context("how does hepatitis C antiviral treatment work")
        self.assertTrue(context.startswith("[BIOMED]"))
        self.assertLessEqual(len(context), 1200)

    def test_no_operational_synthesis_language(self):
        for item in biomed.entries():
            text = " ".join([item["summary"], *item["facts"]]).lower()
            for banned in ("synthesis route for", "recombinant plasmid", "weaponise", "aerosolise"):
                self.assertNotIn(banned, text)


if __name__ == "__main__":
    unittest.main()
