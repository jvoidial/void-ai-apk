import unittest

from voidai import health


class HealthIndexTests(unittest.TestCase):
    def test_coverage(self):
        data = health.coverage()
        self.assertGreaterEqual(data["medical_topics"], 20)
        self.assertGreaterEqual(data["disability_topics"], 20)
        self.assertGreaterEqual(data["treatment_modalities"], 20)
        self.assertGreaterEqual(data["science_frontiers"], 20)
        self.assertGreaterEqual(data["unknown_fields"], 10)
        self.assertIn("Not medical advice", data["boundary"])

    def test_diabetes_lookup(self):
        data = health.lookup("diabetes")
        names = [item["name"] for item in data["medical"]]
        self.assertIn("Diabetes", names)
        self.assertTrue(any("diabetes" in item["known"].lower() or "diabetes" in item["care"].lower() for item in data["medical"]))

    def test_disability_lookup(self):
        data = health.lookup("disability")
        self.assertTrue(data["disability"])
        self.assertTrue(any("disability" in item["name"].lower() or "disability" in item["boundary"].lower() for item in data["disability"]))

    def test_cancer_lookup_connects_treatments(self):
        data = health.lookup("cancer")
        self.assertIn("Cancer", [item["name"] for item in data["medical"]])
        treatments = [item["name"] for item in data["treatments"]]
        self.assertIn("Radiation therapy", treatments)
        self.assertIn("Immunotherapy", treatments)

    def test_frontier_lookup(self):
        data = health.lookup("quantum gravity")
        self.assertIn("Quantum gravity", [item["name"] for item in data["frontiers"]])

    def test_context_for_chat(self):
        block = health.context("what is diabetes")
        self.assertIn("[HEALTH AND SCIENCE INDEX]", block)
        self.assertIn("Diabetes", block)
        self.assertIn("Never diagnose", block)

    def test_unknown_field_is_labelled(self):
        data = health.lookup("UAP")
        self.assertIn("UAP studies", [item["name"] for item in data["unknown"]])
        self.assertEqual(data["unknown"][0]["status"], "contested")


if __name__ == "__main__":
    unittest.main()
