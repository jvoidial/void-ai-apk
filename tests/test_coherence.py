"""Bounded coherence atlas and all-mode persona integration."""

import json
import os
import unittest

from voidai import coherence, phb, symbolic_terms

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(relative):
    with open(os.path.join(ROOT, relative), encoding="utf-8") as handle:
        return handle.read()


class CoherenceAtlasTests(unittest.TestCase):
    def test_atlas_audit_passes(self):
        report = coherence.audit()
        self.assertTrue(report["ok"], report["invalid"])
        self.assertGreaterEqual(report["counts"]["domains"], 15)
        self.assertGreaterEqual(report["counts"]["discoveries"], 15)

    def test_snapshot_joins_academic_and_symbolic_layers(self):
        data = coherence.snapshot()
        self.assertTrue(data["ok"])
        self.assertGreaterEqual(len(data["domains"]), 15)
        self.assertGreaterEqual(len(data["timeline"]), 15)
        self.assertGreaterEqual(len(data["geometry"]["links"]), 6)
        self.assertGreaterEqual(len(data["boundaries"]), 5)
        self.assertGreater(data["counts"]["knowledge_entries"], 0)
        self.assertGreater(data["counts"]["geometry_shapes"], 0)
        self.assertIn("coherence", data["live"])
        self.assertIn("persistence_energy", data["live"])
        self.assertIn("voxels", data["live"])
        self.assertEqual(data["thresholds"]["veil"], 0.58)
        self.assertEqual(data["thresholds"]["energy"], 0.34)
        self.assertEqual(data["thresholds"]["decay"], 0.82)

    def test_prompt_context_is_bounded_and_complete(self):
        text = coherence.prompt_context()
        for token in (
            "COHERENCE ATLAS",
            "Mathematics",
            "Physics",
            "Chemistry",
            "Biology",
            "Medicine and NHS",
            "Computer science",
            "Alchemy and hermeticism",
            "Magic, jinn, and portals",
            "point=zero baseline",
            "cube=voxel",
            "lattice=persistence",
            "not proof",
            "Do not claim omniscience",
            "medical diagnosis",
            "physical portal",
            "measured jinn",
        ):
            self.assertIn(token, text)

    def test_text_is_valid_json(self):
        payload = json.loads(coherence.text())
        self.assertEqual(payload["version"], coherence.VERSION)
        self.assertTrue(payload["ok"])

    def test_every_phb_mode_gets_the_atlas(self):
        for mode in phb.MODES:
            prompt = phb.system_prompt(mode)
            self.assertIn("COHERENCE ATLAS (bounded map, not proof):", prompt, mode)
            self.assertIn("Medicine and NHS", prompt, mode)
            self.assertIn("Do not claim omniscience", prompt, mode)
            self.assertIn("Magic, jinn, and portals", prompt, mode)

    def test_symbolic_vocabulary_covers_magic_jinn_portals_alchemy(self):
        for term in ("magic", "jinn", "portals", "alchemy"):
            self.assertIn("not", symbolic_terms.text(term).lower(), term)
        self.assertIn("not a measurable entity", symbolic_terms.text("jinn"))
        self.assertIn("not a physical wormhole", symbolic_terms.text("portals"))
        self.assertIn("not a validated transmutation", symbolic_terms.text("alchemy"))
        self.assertIn("not a physics mechanism", symbolic_terms.text("magic"))

    def test_local_context_returns_bounded_matches(self):
        text = coherence.local_context("photosynthesis")
        self.assertIn("[LOCAL COHERENCE LINKS]", text)
        self.assertIn("Photosynthesis", text)
        self.assertIn("not proof", text)
        self.assertEqual(coherence.local_context("qwertyuiop"), "")

    def test_connections_span_local_catalogs(self):
        geometry = coherence.connections("geometry")
        self.assertTrue(geometry["ok"])
        self.assertTrue(geometry["connections"])
        self.assertTrue(geometry["geometry"])
        self.assertIn("not proof", geometry["boundary"])

        quantum = coherence.connections("quantum")
        self.assertTrue(quantum["connections"])
        self.assertTrue(quantum["timeline"])
        self.assertIn("physics", quantum["domains"])

        jinn = coherence.connections("jinn")
        self.assertTrue(jinn["symbolic"])
        self.assertIn("folklore", jinn["symbolic"][0]["status"])
        self.assertIn("not a measurable entity", jinn["symbolic"][0]["boundary"])

        vaccine = coherence.connections("vaccine")
        self.assertTrue(vaccine["connections"])
        self.assertTrue(vaccine["timeline"])

    def test_cli_command_reports_the_atlas(self):
        import contextlib
        import io

        from voidai import commands

        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = commands.cmd_coherence(["--audit", "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(buffer.getvalue())
        self.assertTrue(payload["ok"])
        self.assertEqual(payload["counts"]["domains"], len(coherence.DOMAINS))

    def test_worker_prompt_has_the_atlas(self):
        worker = read("cloudflare-worker/worker.js")
        self.assertIn("COHERENCE ATLAS (bounded map, not proof):", worker)
        self.assertIn("Magic, jinn, portals, alchemy", worker)
        self.assertIn("Do not claim omniscience", worker)
        self.assertIn("cube=voxel", worker)

    def test_hosted_worker_prompt_has_the_atlas(self):
        worker = read("cloudflare-worker/voidai-gpt-worker.js")
        self.assertIn("Coherence atlas:", worker)
        self.assertIn("medicine/NHS", worker)
        self.assertIn("magic/jinn/portals", worker)
        self.assertIn("Do not claim omniscience", worker)


if __name__ == "__main__":
    unittest.main()
