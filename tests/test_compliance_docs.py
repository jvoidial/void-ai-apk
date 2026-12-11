import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class ComplianceDocsTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / name).read_text(encoding="utf-8")

    def test_required_documents_exist(self):
        for name in (
            "docs/COMPLIANCE.md",
            "docs/PRIVACY.md",
            "docs/TERMS.md",
            "SECURITY.md",
            "CONTRIBUTING.md",
            "CODE_OF_CONDUCT.md",
        ):
            with self.subTest(name=name):
                self.assertTrue((ROOT / name).is_file(), name)

    def test_compliance_matrix_covers_providers_and_terms(self):
        text = self.read("docs/COMPLIANCE.md")
        for marker in (
            "Groq",
            "OpenRouter",
            "Google Gemini API",
            "Cloudflare",
            "Supabase",
            "GitHub",
            "Hugging Face",
            "Tavily",
            "Serper",
            "DuckDuckGo",
            "Pollinations",
            "ESM Atlas",
            "Open-Meteo",
            "Wikimedia",
            "jsDelivr",
            "Apple",
            "https://groq.com/terms-of-use/",
            "https://openrouter.ai/data-processing-agreement",
            "https://supabase.com/legal/dpa",
            "https://huggingface.co/content-policy",
            "https://open-meteo.com/en/licence",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, text)

    def test_compliance_does_not_claim_certification(self):
        text = " ".join(self.read("docs/COMPLIANCE.md").split())
        self.assertIn("No SOC 2, ISO 27001, HIPAA, GDPR, CCPA, or PCI certification is claimed.", text)
        self.assertIn("not legal advice", text)
        self.assertIn("not a certification", text)

    def test_operator_hardening_gaps_are_documented(self):
        text = self.read("docs/COMPLIANCE.md")
        for marker in (
            "Enable Supabase RLS",
            "account-deletion path",
            "age gate",
            "retention policy",
            "Open-Meteo",
            "Apple App Store",
            "require-all",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, text)

    def test_privacy_notice_has_required_sections(self):
        text = self.read("docs/PRIVACY.md")
        for marker in (
            "What VOIDAI collects",
            "Who receives data",
            "Retention",
            "Your choices and rights",
            "Children",
            "International transfers",
            "[CONTACT EMAIL]",
            "does not sell personal data",
            "Account deletion is not automated",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, text)

    def test_terms_template_has_required_sections(self):
        text = self.read("docs/TERMS.md")
        for marker in (
            "Acceptable use",
            "AI output",
            "Your content",
            "Third-party services",
            "Open-source software",
            "Disclaimers",
            "Limitation of liability",
            "GPL-2.0-or-later",
            "not legal advice",
            "[JURISDICTION]",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, text)

    def test_security_policy_has_reporting_and_scope(self):
        text = self.read("SECURITY.md")
        for marker in (
            "Report a vulnerability",
            "Supported versions",
            "Safe harbour",
            "In scope",
            "Out of scope",
            "Do not include real provider keys",
            "[SECURITY EMAIL]",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, text)

    def test_readme_links_the_compliance_surface(self):
        text = self.read("README.md")
        for marker in (
            "docs/COMPLIANCE.md",
            "docs/PRIVACY.md",
            "docs/TERMS.md",
            "SECURITY.md",
            "CONTRIBUTING.md",
            "CODE_OF_CONDUCT.md",
        ):
            with self.subTest(marker=marker):
                self.assertIn(marker, text)

    def test_hugging_face_policy_link_is_current(self):
        for name in (
            "docs/HUGGING_FACE.md",
            "docs/ASTRA.md",
            "docs/FULL_RELEASE.md",
        ):
            with self.subTest(name=name):
                text = self.read(name)
                self.assertIn("https://huggingface.co/content-policy", text)
                self.assertNotIn("huggingface.co/acceptable-use-policy", text)


if __name__ == "__main__":
    unittest.main()
