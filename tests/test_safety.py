"""Regression tests for transport and credential safety gates."""

import importlib.util
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import config, netsec, persona_bridge, server


def _load_backend_engine():
    spec = importlib.util.spec_from_file_location("voidai_backend_engine", ROOT / "voidai-backend" / "engine.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class NetSecTests(unittest.TestCase):
    def test_https_and_loopback_are_allowed(self):
        self.assertEqual(netsec.validate_base_url("https://api.example.com/v1"), "https://api.example.com/v1")
        self.assertEqual(netsec.validate_base_url("http://127.0.0.1:8000"), "http://127.0.0.1:8000")
        self.assertEqual(netsec.validate_base_url("http://localhost:8000"), "http://localhost:8000")

    def test_remote_plain_http_and_credentials_are_rejected(self):
        for value in (
            "http://api.example.com/v1",
            "https://user:pass@api.example.com/v1",
            "https://api.example.com/v1?key=secret",
            "https://api.example.com/v1#fragment",
            "ftp://api.example.com/v1",
        ):
            with self.subTest(value=value):
                with self.assertRaises(ValueError):
                    netsec.validate_base_url(value)


class ServerUrlTests(unittest.TestCase):
    def test_bind_all_is_not_treated_as_loopback(self):
        self.assertIsNone(server.safe_base_url("http://0.0.0.0:8000/v1"))


class PersonaBridgeTests(unittest.TestCase):
    def test_unsafe_persona_url_is_refused_without_network(self):
        original = persona_bridge.PHB_URL
        try:
            persona_bridge.PHB_URL = "http://persona.example.com"
            self.assertEqual(persona_bridge._endpoint(), "")
            reply = persona_bridge.call_phb_persona("session", "hello", timeout=0.01)
            self.assertIn("must use HTTPS or loopback HTTP", reply)
        finally:
            persona_bridge.PHB_URL = original

    def test_https_persona_url_is_accepted(self):
        original = persona_bridge.PHB_URL
        try:
            persona_bridge.PHB_URL = "https://persona.example.com"
            self.assertEqual(persona_bridge._endpoint(), "https://persona.example.com")
        finally:
            persona_bridge.PHB_URL = original


class BackendSafetyTests(unittest.TestCase):
    def test_backend_rejects_remote_plain_http_and_credentials(self):
        engine = _load_backend_engine()
        self.assertTrue(engine._safe_endpoint("https://api.example.com/v1/chat/completions"))
        self.assertTrue(engine._safe_endpoint("http://127.0.0.1:8000/v1/chat/completions"))
        self.assertFalse(engine._safe_endpoint("http://api.example.com/v1/chat/completions"))
        self.assertFalse(engine._safe_endpoint("https://user:pass@api.example.com/v1/chat/completions"))
        self.assertFalse(engine._safe_endpoint("https://api.example.com/v1/chat/completions?key=x"))


class RedactionTests(unittest.TestCase):
    def test_cloud_and_supabase_prefixes_are_redacted(self):
        for value in ("sbp_" + "a" * 24, "cf_" + "b" * 24, "dop_v1_" + "c" * 24):
            with self.subTest(value=value):
                self.assertIn("[redacted-key]", config.redact(value))


if __name__ == "__main__":
    unittest.main()
