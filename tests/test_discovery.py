"""Bounded discovery ledger, periodic table, and mode integration."""

import contextlib
import io
import json
import os
import unittest

from voidai import coherence, commands, discovery, phb, science

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(relative):
    with open(os.path.join(ROOT, relative), encoding="utf-8") as handle:
        return handle.read()


class DiscoveryLedgerTests(unittest.TestCase):
    def test_periodic_table_has_all_118_elements(self):
        self.assertEqual(len(science.PERIODIC_TABLE), 118)
        self.assertEqual(science.PERIODIC_TABLE[0]["symbol"], "H")
        self.assertEqual(science.PERIODIC_TABLE[-1]["symbol"], "Og")
        self.assertEqual(science.element("Og")["element"]["number"], 118)
        self.assertEqual(science.element("gold")["element"]["symbol"], "Au")
        self.assertEqual(science.periodic_table("noble gas")["count"], 7)
        self.assertGreater(science.molar_mass("C6H12O6")["molar_mass_g_mol"], 180)

    def test_audit_passes(self):
        report = discovery.audit()
        self.assertTrue(report["ok"], report["invalid"])
        self.assertEqual(report["counts"]["open_questions"], len(discovery.OPEN_QUESTIONS))
        self.assertEqual(report["counts"]["periodic_elements"], 118)
        self.assertGreaterEqual(report["counts"]["energy_forms"], 20)
        self.assertGreaterEqual(report["counts"]["pathogens"], 20)
        self.assertGreaterEqual(report["counts"]["cure_stages"], 8)

    def test_open_questions_cover_pythagorean_and_frontier_problems(self):
        questions = " ".join(
            item["question"] + " " + item["domain"] for item in discovery.OPEN_QUESTIONS
        ).lower()
        for token in (
            "perfect numbers",
            "twin primes",
            "collatz",
            "riemann",
            "p equal np",
            "navier-stokes",
            "quantum gravity",
            "dark matter",
            "fusion",
            "how did life begin",
            "consciousness",
            "elsewhere in the universe",
        ):
            self.assertIn(token, questions, token)

    def test_energy_and_fusion_entries_are_bounded(self):
        energy = {item["id"]: item for item in discovery.ENERGY_FORMS}
        self.assertIn("fusion", energy)
        self.assertIn("zero-point", energy)
        self.assertEqual(energy["magic"]["status"], "symbolic")
        self.assertIn("not a free-energy source", energy["zero-point"]["note"])
        self.assertIn("not a physical energy form", energy["magic"]["note"])

        fusion = {item["id"]: item for item in discovery.FUSION_REACTIONS}
        self.assertAlmostEqual(fusion["d-t"]["energy_mev"], 17.6)
        self.assertIn("Helium-4", fusion["d-t"]["products"])
        self.assertIn("Boron-11", fusion["p-b11"]["fuel"])

    def test_space_life_and_quantum_control_cover_the_request(self):
        space = " ".join(item["topic"] for item in discovery.SPACE_LIFE).lower()
        for token in ("habitable", "biosignature", "extremophile", "silicon", "interstellar", "fermi"):
            self.assertIn(token, space, token)
        quantum = " ".join(item["topic"] for item in discovery.QUANTUM_CONTROL).lower()
        for token in ("qubit", "decoherence", "error correction", "calibration", "surface code"):
            self.assertIn(token, quantum, token)

    def test_molecules_and_symbolic_links(self):
        molecules = {item["formula"]: item for item in discovery.MOLECULES}
        self.assertIn("H2O", molecules)
        self.assertIn("C6H12O6", molecules)
        self.assertIn("C10H16N5O13P3", molecules)
        symbolic = {item["term"]: item for item in discovery.SYMBOLIC_LINKS}
        self.assertIn("Pythagoras", symbolic)
        self.assertIn("Da Vinci", symbolic)
        self.assertIn("Jesus", symbolic)
        self.assertIn("Houdini", symbolic)
        self.assertIn("summons", symbolic)
        self.assertIn("not a jinn", symbolic["summons"]["boundary"])

    def test_pathogens_and_cure_pipeline_are_bounded(self):
        pathogens = {item["name"]: item for item in discovery.PATHOGENS}
        for name in ("Influenza", "HIV", "Mycobacterium tuberculosis", "Plasmodium", "Candida auris", "Prion (CJD)"):
            self.assertIn(name, pathogens)
        self.assertEqual({item["type"] for item in discovery.PATHOGENS}, {"virus", "bacterium", "parasite", "fungus", "prion"})
        for item in discovery.PATHOGENS:
            self.assertIn("not a diagnosis", item["boundary"])
        stages = {item["stage"] for item in discovery.CURE_PIPELINE}
        self.assertIn("phase III trial", stages)
        self.assertIn("regulatory review", stages)
        self.assertIn("post-market surveillance", stages)
        hiv = discovery.context("HIV")
        self.assertIn("no general cure", hiv)
        self.assertIn("not a diagnosis", hiv)
        cure = discovery.context("cure")
        self.assertIn("not a cure", cure)

    def test_council_plan_is_bounded(self):
        plan = discovery.council_plan("HIV")
        self.assertFalse(plan["live"])
        self.assertGreaterEqual(len(plan["roles"]), 6)
        self.assertTrue(plan["candidates"])
        self.assertIn("not proof", plan["boundary"])
        text = discovery.council_text(plan)
        self.assertIn("VOIDAI DISCOVERY COUNCIL", text)
        self.assertIn("Council lenses", text)
        fusion = discovery.council_plan("fusion")
        directions = " ".join(item["direction"] for item in fusion["candidates"]).lower()
        self.assertIn("tokamak", directions)

    def test_council_cli(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = commands.cmd_discovery(["council", "HIV", "--json"])
        self.assertEqual(code, 0)
        payload = json.loads(buffer.getvalue())
        self.assertFalse(payload["live"])
        self.assertGreaterEqual(len(payload["roles"]), 6)
        self.assertTrue(payload["candidates"])

    def test_coherence_connections_include_the_ledger(self):
        links = coherence.connections("HIV")
        self.assertTrue(links["discovery"])
        titles = " ".join(item["title"] for item in links["discovery"])
        self.assertIn("HIV", titles)

    def test_context_returns_bounded_entries(self):
        fusion = discovery.context("fusion")
        self.assertIn("[DISCOVERY LEDGER]", fusion)
        self.assertIn("Fusion", fusion)
        self.assertIn("not commercial fusion", fusion)
        pythagoras = discovery.context("Pythagoras")
        self.assertIn("Pythagoras", pythagoras)
        self.assertIn("no hidden mystical code", pythagoras)
        space = discovery.context("life in space")
        self.assertIn("[DISCOVERY LEDGER]", space)
        self.assertEqual(discovery.context("qwertyuiop"), "")

    def test_coherence_and_every_mode_include_the_ledger(self):
        snapshot = coherence.snapshot()
        self.assertEqual(snapshot["discovery"]["counts"]["periodic_elements"], 118)
        self.assertEqual(snapshot["discovery"]["counts"]["open_questions"], len(discovery.OPEN_QUESTIONS))
        prompt = coherence.prompt_context()
        self.assertIn("Discovery ledger", prompt)
        self.assertIn("Open problems stay open", prompt)
        self.assertIn("Biomedical ledger", prompt)
        self.assertIn("no diagnosis", prompt)
        self.assertIn("Discovery council", prompt)
        self.assertIn("Answer atlas", prompt)
        self.assertIn("Health index", prompt)
        self.assertIn("Quest planner", prompt)
        self.assertIn("Millennium Prize problems", prompt)
        self.assertIn("Cross-domain matrix", prompt)
        self.assertIn("Open-question ledger", prompt)
        self.assertIn("Live retrieval", prompt)
        self.assertIn("DOI verification", prompt)
        self.assertIn("Recent evidence", prompt)
        for mode in phb.MODES:
            self.assertIn("Discovery ledger", phb.system_prompt(mode), mode)

    def test_cli_command(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = commands.cmd_discovery(["--json"])
        self.assertEqual(code, 0)
        payload = json.loads(buffer.getvalue())
        self.assertEqual(payload["counts"]["periodic_elements"], 118)

        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = commands.cmd_discovery(["audit", "--json"])
        self.assertEqual(code, 0)
        report = json.loads(buffer.getvalue())
        self.assertTrue(report["ok"])

    def test_worker_prompts_include_the_ledger(self):
        for path in ("cloudflare-worker/worker.js", "cloudflare-worker/voidai-gpt-worker.js"):
            source = read(path)
            self.assertIn("Discovery ledger", source, path)
            self.assertIn("118 elements", source, path)
            self.assertIn("17.6 MeV", source, path)
            self.assertIn("Biomedical ledger", source, path)
            self.assertIn("no diagnosis", source, path)
            self.assertIn("Discovery council", source, path)
            self.assertIn("Answer atlas", source, path)
            self.assertIn("Health index", source, path)
            self.assertIn("Quest planner", source, path)
            self.assertIn("Millennium list", source, path)
            self.assertIn("Cross-domain matrix", source, path)
            self.assertIn("Open-question ledger", source, path)
            self.assertIn("Live retrieval", source, path)
            self.assertIn("DOI verification", source, path)
            self.assertIn("Recent evidence", source, path)


if __name__ == "__main__":
    unittest.main()
