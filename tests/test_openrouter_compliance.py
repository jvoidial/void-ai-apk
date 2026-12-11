"""OpenRouter residency and data-policy controls."""

import os
import sys
import unittest
from contextlib import contextmanager
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
PY_SRC = ROOT / "python-src"
sys.path.insert(0, str(PY_SRC))

from voidai import config  # noqa: E402
from voidai.llm import _chat_payload  # noqa: E402


@contextmanager
def patched_env(**values):
    saved = {}
    for key, value in values.items():
        saved[key] = os.environ.get(key)
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
    try:
        yield
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


class OpenRouterConfigTests(unittest.TestCase):
    def test_default_region_is_global(self):
        with patched_env(OPENROUTER_REGION=None, OPENROUTER_BASE_URL=None):
            self.assertEqual(config.openrouter_region(), "global")
            self.assertEqual(config.openrouter_base_url(), "https://openrouter.ai/api/v1")

    def test_eu_region_uses_eu_endpoint(self):
        with patched_env(OPENROUTER_REGION="eu", OPENROUTER_EU_BASE_URL=None):
            self.assertEqual(config.openrouter_base_url(), "https://eu.openrouter.ai/api/v1")
            self.assertTrue(config.is_openrouter_url(config.openrouter_base_url()))

    def test_us_region_uses_us_endpoint(self):
        with patched_env(OPENROUTER_REGION="us", OPENROUTER_US_BASE_URL=None):
            self.assertEqual(config.openrouter_base_url(), "https://us.openrouter.ai/api/v1")

    def test_region_override_is_supported(self):
        with patched_env(OPENROUTER_REGION="eu", OPENROUTER_EU_BASE_URL="https://eu.example.test/v1"):
            self.assertEqual(config.openrouter_base_url(), "https://eu.example.test/v1")

    def test_invalid_region_falls_back_to_global(self):
        with patched_env(OPENROUTER_REGION="moon", OPENROUTER_BASE_URL=None):
            self.assertEqual(config.openrouter_region(), "global")

    def test_base_url_uses_regional_endpoint_for_openrouter_key(self):
        with patched_env(
            OPENAI_API_KEY=None,
            OPENAI_BASE_URL=None,
            VOIDAI_BASE_URL=None,
            OPENROUTER_API_KEY="or-key",
            OPENROUTER_REGION="eu",
            OPENROUTER_EU_BASE_URL=None,
        ):
            self.assertEqual(config.base_url(), "https://eu.openrouter.ai/api/v1")


class OpenRouterPolicyTests(unittest.TestCase):
    def test_policy_defaults_to_deny_and_zdr(self):
        with patched_env(OPENROUTER_DATA_COLLECTION=None, OPENROUTER_ZDR=None):
            self.assertEqual(
                config.openrouter_provider_policy(),
                {"data_collection": "deny", "zdr": True},
            )

    def test_policy_can_be_relaxed_for_public_workloads(self):
        with patched_env(OPENROUTER_DATA_COLLECTION="allow", OPENROUTER_ZDR="off"):
            self.assertEqual(
                config.openrouter_provider_policy(),
                {"data_collection": "allow"},
            )

    def test_chat_payload_includes_provider_policy(self):
        payload = _chat_payload(
            "openai/gpt-4o-mini",
            [{"role": "user", "content": "hello"}],
            128,
            0.2,
            provider={"data_collection": "deny", "zdr": True},
        )
        self.assertEqual(payload["provider"], {"data_collection": "deny", "zdr": True})

    def test_chat_payload_omits_provider_when_not_requested(self):
        payload = _chat_payload(
            "openai/gpt-4o-mini",
            [{"role": "user", "content": "hello"}],
            128,
            0.2,
        )
        self.assertNotIn("provider", payload)


class OpenRouterSourceTests(unittest.TestCase):
    def test_worker_has_residency_and_policy_controls(self):
        worker = (ROOT / "cloudflare-worker" / "worker.js").read_text(encoding="utf-8")
        for marker in (
            "OPENROUTER_EU_BASE_URL",
            "https://eu.openrouter.ai/api/v1",
            "OPENROUTER_EU_COUNTRIES",
            "openRouterRegion(env, request)",
            "openRouterBaseUrl(env, request)",
            "openRouterProviderPolicy(env)",
            "data_collection: data === 'allow' ? 'allow' : 'deny'",
            "policy.zdr = true",
            "openRouterBaseUrl: openRouterBase",
        ):
            self.assertIn(marker, worker)

    def test_worker_defaults_to_global_for_worldwide_availability(self):
        worker = (ROOT / "cloudflare-worker" / "worker.js").read_text(encoding="utf-8")
        self.assertIn("(env && env.OPENROUTER_REGION) || 'global'", worker)
        self.assertNotIn("(env && env.OPENROUTER_REGION) || 'auto'", worker)
        self.assertIn("if (configured !== 'auto') return 'global';", worker)

    def test_backend_has_regional_endpoint_and_policy(self):
        engine = (ROOT / "voidai-backend" / "engine.py").read_text(encoding="utf-8")
        for marker in (
            "_openrouter_endpoint",
            "eu.openrouter.ai",
            "_openrouter_provider_policy",
            'payload["provider"]',
        ):
            self.assertIn(marker, engine)

    def test_server_allows_regional_openrouter_hosts(self):
        server = (ROOT / "python-src" / "voidai" / "server.py").read_text(encoding="utf-8")
        self.assertIn('"eu.openrouter.ai"', server)
        self.assertIn('"us.openrouter.ai"', server)

    def test_sdk_adds_provider_policy_for_openrouter(self):
        sdk = (ROOT / "python-src" / "voidai" / "sdk.py").read_text(encoding="utf-8")
        self.assertIn("config.openrouter_provider_policy()", sdk)
        self.assertIn("provider=provider", sdk)


if __name__ == "__main__":
    unittest.main()
