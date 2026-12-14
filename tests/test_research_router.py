import unittest

from voidai import research_router


class ResearchRouterTests(unittest.TestCase):
    def test_audit_covers_every_ledger_entry_without_claiming_unlock(self):
        data = research_router.audit()
        self.assertTrue(data["ok"])
        self.assertEqual(data["total"], 141)
        self.assertEqual(data["researchable"], 141)
        self.assertEqual(data["unlockable"], 0)
        self.assertIn("crossref", data["by_provider"])
        self.assertIn("pubmed", data["by_provider"])
        self.assertIn("arxiv", data["by_provider"])
        self.assertEqual(sum(data["by_route"].values()), 141)

    def test_route_returns_providers_evidence_and_boundary(self):
        data = research_router.route("life elsewhere", limit=3)
        self.assertTrue(data["ok"])
        self.assertGreaterEqual(data["total"], 1)
        entry = data["entries"][0]
        route = entry["route"]
        self.assertIn("crossref", route["providers"])
        self.assertIn("pubmed", route["providers"])
        self.assertTrue(route["evidence_standard"])
        self.assertTrue(route["boundary"])
        self.assertFalse(route["unlock"])

    def test_math_route_uses_arxiv(self):
        data = research_router.route("twin primes", limit=3)
        self.assertTrue(data["ok"])
        self.assertGreaterEqual(data["total"], 1)
        route = data["entries"][0]["route"]
        self.assertIn("arxiv", route["providers"])
        self.assertEqual(route["answer_type"], "proof")

    def test_any_topic_gets_a_bounded_route_and_all_modes(self):
        data = research_router.route("magic science maths predict anything", limit=2)
        self.assertTrue(data["ok"])
        self.assertIn("magic", data["topic"]["topics"])
        self.assertIn("mathematics", data["topic"]["topics"])
        self.assertIn("science", data["topic"]["topics"])
        self.assertEqual(data["primary_mode"], "predict")
        self.assertEqual(len(data["mode_plan"]["all"]), 11)
        self.assertFalse(data["unlock"])
        self.assertTrue(data["answer_contract"]["always_respond"])

    def test_unrouted_topic_gets_a_synthetic_route(self):
        data = research_router.route("how to build a perpetual motion machine", limit=2)
        self.assertTrue(data["ok"])
        self.assertEqual(data["matched"], "topic")
        self.assertEqual(data["total"], 1)
        self.assertIn("crossref", data["entries"][0]["route"]["providers"])
        self.assertFalse(data["entries"][0]["route"]["unlock"])

    def test_local_catalogs_are_attached(self):
        data = research_router.route("fusion", limit=2)
        self.assertIn("local_matches", data)
        self.assertGreaterEqual(data["local_matches"]["discovery"]["count"], 1)

    def test_prediction_topic_includes_a_template(self):
        data = research_router.route("will commercial fusion arrive by 2040", limit=1)
        self.assertEqual(data["primary_mode"], "predict")
        self.assertIn("forecast_template", data)
        self.assertIsNotNone(data["forecast_template"])
        self.assertEqual(data["forecast_template"]["horizon"], "90 days")

    def test_mode_override_is_applied(self):
        data = research_router.route("twin primes", limit=1, mode="predict")
        self.assertEqual(data["primary_mode"], "predict")
        self.assertEqual(data["mode_plan"]["requested"], "predict")

    def test_magic_is_symbolic_not_a_real_unlock(self):
        data = research_router.route("ritual magic portal", limit=2)
        self.assertEqual(data["topic"]["primary"], "magic")
        self.assertIn("symbolic", data["topic"]["treatment"].lower())
        self.assertIn("No real spell", data["topic"]["boundary"])
        self.assertFalse(data["unlock"])

    def test_audit_reports_topic_coverage(self):
        data = research_router.audit()
        self.assertIn("by_topic", data)
        self.assertEqual(sum(data["by_topic"].values()), 141)
        self.assertEqual(len(data["all_modes"]), 11)

    def test_text_states_the_boundary(self):
        text = research_router.text(research_router.audit())
        self.assertIn("unlockable: 0", text)
        self.assertIn("does not unlock", text)


if __name__ == "__main__":
    unittest.main()
