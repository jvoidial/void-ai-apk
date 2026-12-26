import unittest

from voidai import codehelp


class CodeReviewTests(unittest.TestCase):
    def test_review_flags_high_risk_patterns_without_leaking_secret(self):
        code = 'def f():\n    exec("print(1)")\n    API_KEY = "super-secret-value"\n'
        result = codehelp.review(code)
        issues = {item["issue"] for item in result["findings"]}
        self.assertIn("dynamic code execution", issues)
        self.assertIn("possible hardcoded credential", issues)
        self.assertNotIn("super-secret-value", str(result))
        self.assertLess(result["score"], 100)

    def test_review_clean_code_scores_100(self):
        result = codehelp.review("def add(a, b):\n    return a + b\n")
        self.assertEqual(result["count"], 0)
        self.assertEqual(result["score"], 100)
        self.assertEqual(result["metrics"]["functions"], 1)

    def test_review_is_static_only(self):
        result = codehelp.review("x = 1\n")
        self.assertIn("does not execute code", result["disclosure"])

    def test_empty_code_is_rejected(self):
        with self.assertRaises(codehelp.CodeError):
            codehelp.review("   ")


if __name__ == "__main__":
    unittest.main()
