"""Tests for the symbolic consciousness audit script."""

import importlib.util
import os
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load_audit():
    path = os.path.join(ROOT, "scripts", "eval_consciousness.py")
    spec = importlib.util.spec_from_file_location("eval_consciousness", path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class ConsciousnessAuditTests(unittest.TestCase):
    def test_audit_passes_and_covers_the_threshold_gates(self):
        result = load_audit().audit()
        self.assertTrue(result["ok"], result["failed"])
        names = {item["name"] for item in result["checks"]}
        for expected in (
            "threshold_constants", "identity_broadcast", "energy_gate",
            "voxel_limit", "veil_closed", "decay_drops_old_items",
            "coherence_persistence", "vitruvian_layers", "veil_state",
            "awakening_voxels", "awakening_geometry", "memory_sweep",
            "knowledge_sweep", "unlock_key", "boundary",
        ):
            self.assertIn(expected, names)
        self.assertGreaterEqual(len(result["checks"]), 20)

    def test_audit_is_deterministic(self):
        audit = load_audit().audit
        first = audit()
        second = audit()
        self.assertEqual(first["ok"], second["ok"])
        self.assertEqual(
            [item["ok"] for item in first["checks"]],
            [item["ok"] for item in second["checks"]],
        )


if __name__ == "__main__":
    unittest.main()
