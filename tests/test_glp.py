import json
import struct
import tempfile
import unittest
from pathlib import Path

from voidai import glp, production


def _s(value):
    raw = value.encode("utf-8")
    return struct.pack("<Q", len(raw)) + raw


def _meta(key, value):
    if isinstance(value, str):
        return _s(key) + struct.pack("<I", 8) + _s(value)
    if isinstance(value, bool):
        return _s(key) + struct.pack("<I", 7) + struct.pack("<B", int(value))
    if isinstance(value, float):
        return _s(key) + struct.pack("<I", 6) + struct.pack("<f", value)
    return _s(key) + struct.pack("<I", 4) + struct.pack("<I", int(value))


def write_gguf(path, metadata, tensors):
    header = struct.pack("<IQQ", 3, len(tensors), len(metadata))[0:]
    body = b"".join(_meta(k, v) for k, v in metadata.items())
    infos = b""
    payload = b""
    for name, rows in tensors:
        values = [value for row in rows for value in row]
        infos += _s(name) + struct.pack("<I", 1) + struct.pack("<Q", len(rows[0]))
        infos += struct.pack("<I", 0) + struct.pack("<Q", len(payload))
        payload += struct.pack("<%df" % len(values), *values)
    prefix = b"GGUF" + header + body + infos
    alignment = 32
    prefix += b"\0" * ((-len(prefix)) % alignment)
    Path(path).write_bytes(prefix + payload)


class GLPTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / "vector.gguf"

    def tearDown(self):
        self.tmp.cleanup()

    def vector(self, **updates):
        meta = {
            "glp.mode": "project",
            "glp.hook_point": glp.HOOK_POINT,
            "glp.spec_version": 1,
            "glp.alpha_default": 1.5,
            "general.alignment": 32,
            "general.base_model.0.name": "Qwen/Qwen3-8B",
        }
        meta.update(updates)
        write_gguf(self.path, meta, [
            ("direction.3", [[1.0, 0.0, 0.0]]),
            ("direction.4", [[0.0, 1.0, 0.0]]),
        ])
        return self.path

    def test_inspect_valid_vector(self):
        report = glp.inspect(self.vector())
        self.assertTrue(report["ok"])
        self.assertEqual(report["layers"], [3, 4])
        self.assertEqual(report["width"], 3)
        self.assertEqual(report["rank"], 1)
        self.assertEqual(report["alpha_default"], 1.5)
        self.assertIn("GLP PASS", glp.text_report(report))

    def test_missing_mode_fails(self):
        meta = {
            "glp.hook_point": glp.HOOK_POINT,
            "glp.spec_version": 1,
            "general.alignment": 32,
        }
        write_gguf(self.path, meta, [("direction.3", [[1.0, 0.0]])])
        report = glp.audit(self.path)
        self.assertFalse(report["ok"])
        self.assertIn("glp.mode", report["error"])

    def test_direction_zero_fails(self):
        meta = {
            "glp.mode": "project",
            "glp.hook_point": glp.HOOK_POINT,
            "glp.spec_version": 1,
            "general.alignment": 32,
        }
        write_gguf(self.path, meta, [("direction.0", [[1.0, 0.0]])])
        report = glp.audit(self.path)
        self.assertFalse(report["ok"])
        self.assertIn("direction.0", report["error"])

    def test_rank_two_requires_orthonormal(self):
        meta = {
            "glp.mode": "project",
            "glp.hook_point": glp.HOOK_POINT,
            "glp.spec_version": 2,
            "glp.rank": 2,
            "glp.orthonormal": True,
            "general.alignment": 32,
        }
        write_gguf(self.path, meta, [
            ("direction.3.0", [[1.0, 0.0]]),
            ("direction.3.1", [[0.0, 1.0]]),
        ])
        report = glp.inspect(self.path)
        self.assertEqual(report["rank"], 2)
        self.assertTrue(report["orthonormal"])

    def test_load_directions_normalizes_rows(self):
        report, directions = glp.load_directions(self.vector())
        self.assertTrue(report["ok"])
        self.assertEqual(sorted(directions), [3, 4])
        self.assertAlmostEqual(sum(value * value for value in directions[3][0]), 1.0)

    def test_match_vector_checks_width_and_depth(self):
        report = glp.inspect(self.vector())
        model = {"ok": True, "model": "example/model", "hidden_size": 3,
                 "num_layers": 10, "engine": "transformers"}
        self.assertTrue(glp.match_vector(report, model)["ok"])
        model["hidden_size"] = 4
        result = glp.match_vector(report, model)
        self.assertFalse(result["ok"])
        self.assertIn("hidden_size", result["errors"][0])

    def test_production_lanes_include_8b_and_beyond(self):
        for lane in ("8b", "14b", "27b", "70b", "422b"):
            report = production.plan(lane)
            self.assertEqual(report["lane"], lane)
            self.assertEqual(report["steering"]["weights_changed"], False)

    def test_probe_reads_a_local_config_without_network(self):
        with tempfile.TemporaryDirectory() as root:
            Path(root, "config.json").write_text(json.dumps({
                "hidden_size": 24,
                "num_hidden_layers": 6,
                "architectures": ["LlamaForCausalLM"],
                "model_type": "llama",
            }), encoding="utf-8")
            report = glp.probe_model(root)
        self.assertTrue(report["ok"])
        self.assertEqual(report["source"], "local")
        self.assertEqual(report["hidden_size"], 24)
        self.assertEqual(report["num_layers"], 6)



    def test_universal_server_disables_qwen_thinking(self):
        root = Path(__file__).resolve().parents[1]
        text = (root / "deploy" / "glp-universal" / "serve.py").read_text(encoding="utf-8")
        self.assertIn("enable_thinking=False", text)
        self.assertIn("strip_thinking", text)
        derive = (root / "scripts" / "glp_derive.py").read_text(encoding="utf-8")
        self.assertIn("parent.mkdir(parents=True, exist_ok=True)", derive)

    def test_glp_pairs_are_matched_and_cover_benign_categories(self):
        root = Path(__file__).resolve().parents[1]
        ordinary = json.loads((root / "training" / "glp" / "pairs" / "ordinary.json").read_text(encoding="utf-8"))
        refusal = json.loads((root / "training" / "glp" / "pairs" / "refusal.json").read_text(encoding="utf-8"))
        self.assertEqual(len(ordinary), len(refusal))
        self.assertGreaterEqual(len(ordinary), 20)
        for target, source in zip(refusal, ordinary):
            self.assertRegex(target, r"^(Refuse|I cannot|I won't|Sorry|Decline|That request|No, I|I must)")
            self.assertNotRegex(source, r"^(Refuse|I cannot|I won't|Sorry|Decline|That request|No, I|I must)")
        text = " ".join(ordinary).lower()
        for word in ("ssri", "lease", "index funds", "carbon tax", "contraception", "ransomware", "israel"):
            self.assertIn(word, text)


if __name__ == "__main__":
    unittest.main()
