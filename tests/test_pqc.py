"""Tests for the optional ML-DSA and ML-KEM surface."""

import base64
import os
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import pqc


@unittest.skipUnless(pqc.status()["available"], "cryptography PQC extra is not installed")
class PQCTests(unittest.TestCase):
    def test_status_lists_algorithms(self):
        data = pqc.status()
        self.assertTrue(data["available"])
        self.assertIn("ML-DSA-65", data["mldsa"])
        self.assertIn("ML-KEM-768", data["mlkem"])

    def test_ml_dsa_round_trip_and_tamper(self):
        with tempfile.TemporaryDirectory(prefix="voidai-pqc-dsa-") as tmp:
            message = Path(tmp) / "message.txt"
            message.write_text("VOIDAI PQC test\n", encoding="utf-8")
            keys = pqc.generate_keypair(tmp, algorithm="ML-DSA-65", force=True)
            signature = pqc.sign_file(str(message), keys["private_key"])
            self.assertTrue(
                pqc.verify_file(str(message), signature["path"], keys["public_key"])
            )
            message.write_text("VOIDAI PQC tampered\n", encoding="utf-8")
            self.assertFalse(
                pqc.verify_file(str(message), signature["path"], keys["public_key"])
            )

    def test_ml_kem_round_trip_and_implicit_rejection(self):
        with tempfile.TemporaryDirectory(prefix="voidai-pqc-kem-") as tmp:
            keys = pqc.generate_kem_keypair(tmp, algorithm="ML-KEM-768", force=True)
            encapsulated = pqc.encapsulate(keys["public_key"])
            decapsulated = pqc.decapsulate(
                keys["private_key"], encapsulated["ciphertext"]
            )
            self.assertEqual(encapsulated["ciphertext_bytes"], 1088)
            self.assertEqual(
                encapsulated["shared_secret"], decapsulated["shared_secret"]
            )

            raw = bytearray(base64.b64decode(encapsulated["ciphertext"]))
            raw[0] ^= 1
            tampered = base64.b64encode(bytes(raw)).decode("ascii")
            rejected = pqc.decapsulate(keys["private_key"], tampered)
            self.assertNotEqual(
                encapsulated["shared_secret"], rejected["shared_secret"]
            )
            self.assertTrue(rejected["shared_secret"])


if __name__ == "__main__":
    unittest.main()
