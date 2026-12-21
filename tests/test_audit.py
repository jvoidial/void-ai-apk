"""The formulas and drawings recomputed from their own claims."""

import json
import math
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import audit, engine, geometric, godcode_vortex, mindstate, sdk  # noqa: E402

PHI = (1.0 + math.sqrt(5.0)) / 2.0


class AuditTests(unittest.TestCase):
    def setUp(self):
        self.data = audit.audit()

    def test_every_check_passes(self):
        failed = [item for item in self.data["checks"] if not item["ok"]]
        self.assertEqual(failed, [], "failed: %s" % ", ".join(i["name"] for i in failed))
        self.assertTrue(self.data["consistent"])

    def test_all_sections_run(self):
        self.assertEqual(
            set(self.data["counts"]),
            {"math", "geometry", "svg", "vitruvian", "modes", "vortex", "mindstate", "sdk", "pqc"},
        )
        self.assertGreaterEqual(len(self.data["checks"]), 57)


class FormulaTests(unittest.TestCase):
    def test_coherence_starts_at_0_48_and_approaches_one(self):
        self.assertAlmostEqual(godcode_vortex.coherence(0), 0.48, places=9)
        self.assertLess(godcode_vortex.coherence(500), 1.0)

    def test_golden_drift_uses_the_golden_ratio(self):
        self.assertAlmostEqual(godcode_vortex.golden_drift(0), 0.1618, places=9)
        self.assertAlmostEqual(godcode_vortex.golden_drift(60), 0.1618 * PHI, places=9)

    def test_logistic_is_odd_symmetric(self):
        for x in (0.5, 1.5, 3.0):
            self.assertAlmostEqual(
                godcode_vortex.logistic(-x) + godcode_vortex.logistic(x), 1.0, places=9
            )

    def test_veil_boundaries_are_strict(self):
        self.assertEqual(godcode_vortex.veil(1.0, 1.0)["phase"], "THIN")
        self.assertEqual(godcode_vortex.veil(0.4, 0.4)["phase"], "TRANSLUCENT")
        self.assertEqual(godcode_vortex.veil(0.0, 0.0)["phase"], "OPAQUE")
        # The phase is chosen from the rounded thickness, so the payload cannot
        # report thickness 0.3 with a TRANSLUCENT phase.
        block = godcode_vortex.veil(0.4, 1.0)
        self.assertEqual(block["thickness"], 0.3)
        self.assertEqual(block["phase"], "THIN")

    def test_portal_labels_change_at_the_documented_scores(self):
        self.assertEqual(godcode_vortex.portal(0.6, 0.6), "VEIL-DOOR: THRESHOLD MIST")
        self.assertEqual(godcode_vortex.portal(0.7, 0.7), "PORTAL: RESONANCE ARCH")
        self.assertEqual(godcode_vortex.portal(0.9, 0.9), "GATE: VITRUVIAN SPHERE")

    def test_vitruvian_gate_boundary(self):
        self.assertTrue(godcode_vortex.vitruvian_threshold(0.93, 0.80))
        self.assertFalse(godcode_vortex.vitruvian_threshold(0.929, 0.80))
        self.assertFalse(godcode_vortex.vitruvian_threshold(0.93, 0.799))

    def test_energy_bands_switch_at_half_and_one(self):
        self.assertEqual(godcode_vortex.energy(0.49, 0.0)["band"], "LOW")
        self.assertEqual(godcode_vortex.energy(0.5, 0.0)["band"], "MID")
        self.assertEqual(godcode_vortex.energy(1.0, 0.0)["band"], "HIGH")


class DrawingTests(unittest.TestCase):
    def test_path_length_is_a_closed_traversal(self):
        figure = geometric.spec("polygon", seed=1, state=0.5)
        points = figure["points"]
        closed = points + points[:1]
        expected = sum(
            math.dist(a, b) for a, b in zip(closed, closed[1:])
        )
        self.assertAlmostEqual(geometric.metrics(figure, 0.5)["path_length"], expected, places=3)

    def test_shoelace_matches_the_recomputed_area(self):
        figure = geometric.spec("labyrinth", seed=2, state=0.5)
        points = figure["points"]
        signed = 0.5 * sum(
            a[0] * b[1] - b[0] * a[1] for a, b in zip(points, points[1:] + points[:1])
        )
        self.assertAlmostEqual(geometric.metrics(figure, 0.5)["shoelace_area"], abs(signed), places=3)

    def test_golden_deviation_is_the_distance_from_phi(self):
        for family in geometric.FAMILIES:
            figure = geometric.spec(family, seed=6, state=0.5)
            measured = geometric.metrics(figure, 0.5)
            self.assertAlmostEqual(measured["golden_deviation"], abs(measured["ratio"] - PHI), places=3)

    def test_svg_coordinates_stay_inside_the_viewbox(self):
        for family in geometric.FAMILIES:
            svg = geometric.render_svg(geometric.spec(family, seed=4, state=0.5), 240)
            for chunk in __import__("re").findall(r'points="([^"]+)"', svg):
                for pair in chunk.split():
                    x, y = (float(part) for part in pair.split(","))
                    self.assertTrue(0.0 <= x <= 240 and 0.0 <= y <= 240, family)


class MindstateTests(unittest.TestCase):
    def test_alice_block_is_present_and_bounded(self):
        block = mindstate.symbolic_snapshot("test-alice")["alice"]
        self.assertEqual(set(block), {"name", "tone", "checkins"})
        self.assertLessEqual(len(block["name"]), 60)
        self.assertLessEqual(len(block["tone"]), 40)
        self.assertIsInstance(block["checkins"], int)
        self.assertGreaterEqual(block["checkins"], 0)

    def test_report_digest_is_stable(self):
        first = mindstate.deterministic_report("test-digest")
        second = mindstate.deterministic_report("test-digest")
        self.assertEqual(first["digest"], second["digest"])


class SdkTests(unittest.TestCase):
    def test_client_constructs_offline(self):
        client = sdk.VoidAIClient(base_url="https://example.com", api_key="k")
        self.assertEqual(client.protocol, "openai")
        self.assertIsInstance(client.chat, sdk._Resource)

    def test_credentialed_and_cross_origin_urls_are_rejected(self):
        client = sdk.VoidAIClient(base_url="https://example.com", api_key="k")
        with self.assertRaises(sdk.VoidAIError):
            client.request("https://user:pw@example.com/x")
        with self.assertRaises(sdk.VoidAIError):
            client.request("https://evil.example.org/x")

    def test_gate_key_selects_the_worker_protocol(self):
        client = sdk.VoidAIClient(base_url="https://example.workers.dev", gate_key="g")
        self.assertEqual(client.protocol, "worker")


class PqcTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        try:
            from cryptography.hazmat.primitives.asymmetric import mldsa, mlkem
        except Exception:
            raise unittest.SkipTest("pqc extra is not installed")
        cls.mldsa, cls.mlkem = mldsa, mlkem

    def test_ml_kem_768_sizes(self):
        key = self.mlkem.MLKEM768PrivateKey.generate()
        public = key.public_key()
        secret, ciphertext = public.encapsulate()
        self.assertEqual(len(public.public_bytes_raw()), 1184)
        self.assertEqual(len(ciphertext), 1088)
        self.assertEqual(len(secret), 32)
        self.assertEqual(key.decapsulate(ciphertext), secret)

    def test_ml_dsa_65_sizes(self):
        key = self.mldsa.MLDSA65PrivateKey.generate()
        self.assertEqual(len(key.public_key().public_bytes_raw()), 1952)
        self.assertEqual(len(key.sign(b"x")), 3309)

    def test_private_keys_are_fips_seeds(self):
        kem = self.mlkem.MLKEM768PrivateKey.generate()
        dsa = self.mldsa.MLDSA65PrivateKey.generate()
        self.assertEqual(len(kem.private_bytes_raw()), 64)
        self.assertEqual(len(dsa.private_bytes_raw()), 32)

    def test_tampered_ciphertext_does_not_open(self):
        key = self.mlkem.MLKEM768PrivateKey.generate()
        secret, ciphertext = key.public_key().encapsulate()
        broken = bytearray(ciphertext)
        broken[0] ^= 0x01
        try:
            recovered = key.decapsulate(bytes(broken))
        except Exception:
            recovered = None
        self.assertNotEqual(recovered, secret)

    def test_audit_reports_twelve_pqc_checks(self):
        checks = [item for item in audit.audit()["checks"] if item["section"] == "pqc"]
        self.assertEqual(len(checks), 12)
        self.assertEqual([item for item in checks if not item["ok"]], [])


class AuditStateIndependenceTests(unittest.TestCase):
    def test_audit_does_not_depend_on_the_default_user_state(self):
        from voidai import phb

        with tempfile.TemporaryDirectory() as home:
            previous = os.environ.get("VOIDAI_HOME")
            os.environ["VOIDAI_HOME"] = home
            try:
                phb.save_state({name: 0.2 for name in phb.LAYERS}, user=None)
                data = audit.audit()
            finally:
                if previous is None:
                    os.environ.pop("VOIDAI_HOME", None)
                else:
                    os.environ["VOIDAI_HOME"] = previous
        failed = [item for item in data["checks"] if not item["ok"]]
        self.assertEqual(failed, [], "failed: %s" % ", ".join(item["name"] for item in failed))
        self.assertTrue(data["consistent"])


class AuditCliTests(unittest.TestCase):
    def test_cli_json_exits_zero(self):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "python-src")
        env["VOIDAI_HOME"] = tempfile.mkdtemp(prefix="voidai-audit-cli-")
        result = subprocess.run(
            [sys.executable, "-m", "voidai", "audit", "--json"],
            cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=180,
        )
        self.assertEqual(result.returncode, 0, result.stdout[-500:] + result.stderr[-500:])
        self.assertTrue(json.loads(result.stdout)["consistent"])


if __name__ == "__main__":
    unittest.main()
