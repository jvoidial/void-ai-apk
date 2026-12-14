"""Tests for the functional symbolic consciousness layer."""

import os
import shutil
import stat
import sys
import tempfile
import unittest
from unittest.mock import patch

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import consciousness, phb, symbolic_terms


class ConsciousnessTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="voidai-consciousness-")
        self.env = patch.dict(os.environ, {"VOIDAI_HOME": self.home})
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.home, ignore_errors=True)

    def test_cycle_builds_bounded_workspace_and_persists(self):
        snap = consciousness.cycle(
            "help me",
            user="alice", mode="deep",
            phb_state={"intent": 0.4, "narrative": 0.4},
            nora_state={"tone": "curious"},
            memory_items=["likes clean tests"],
            goal="ship the layer",
        )
        self.assertEqual(snap["cycle"], 1)
        self.assertLessEqual(len(snap["workspace"]), consciousness.MAX_WORKSPACE)
        self.assertTrue(snap["attention"]["crossed"])
        self.assertIsNotNone(snap["broadcast"])
        self.assertIn("Not sentient", snap["disclosure"])
        kinds = {item["kind"] for item in snap["workspace"]}
        self.assertIn("intent", kinds)
        self.assertIn("voxel", kinds)
        self.assertIn("phb", kinds)
        self.assertIn("nora", kinds)
        self.assertIn("memory", kinds)
        self.assertIn("goal", kinds)
        path = consciousness._path("alice")
        self.assertTrue(path.exists())
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_temporal_decay_fades_old_workspace(self):
        first = consciousness.cycle("alpha goal", user="decay", goal="alpha goal")
        old = next(item for item in first["workspace"] if item["kind"] == "goal")
        second = consciousness.cycle("beta question", user="decay")
        kept = [item for item in second["workspace"] if item["symbol"] == old["symbol"]]
        if kept:
            self.assertLessEqual(
                kept[0]["energy"],
                round(old["energy"] * consciousness.TEMPORAL_DECAY, 4),
            )
        self.assertEqual(second["cycle"], 2)

    def test_energy_threshold_drops_low_energy_items(self):
        consciousness.cycle("alpha goal", user="energy", goal="alpha goal")
        for _ in range(6):
            snap = consciousness.cycle("ordinary question", user="energy")
        self.assertTrue(snap["workspace"])
        for item in snap["workspace"]:
            self.assertGreaterEqual(item["energy"], consciousness.ENERGY_THRESHOLD)

    def test_below_veil_has_no_broadcast(self):
        with patch.object(consciousness, "VEIL_THRESHOLD", 1.1):
            snap = consciousness.cycle("ordinary question", user="veil")
        self.assertFalse(snap["attention"]["crossed"])
        self.assertIsNone(snap["broadcast"])
        self.assertEqual(snap["attention"]["focus"], "below-veil")
        context = consciousness.context(user="veil", snapshot=snap)
        self.assertIn("below veil", context)

    def test_continuity_note_is_natural_and_hides_scores(self):
        snap = consciousness.cycle("help me plan the release", user="alice", goal="ship the release")
        note = consciousness.continuity_note("alice", snapshot=snap)
        self.assertIn("ALICE CONTINUITY", note)
        self.assertIn("Recent thread", note)
        self.assertIn("Presence:", note)
        for token in ("energy", "veil", "threshold", "voxel", "0."):
            self.assertNotIn(token, note.lower())

    def test_identity_query_gets_honest_checks(self):
        snap = consciousness.cycle("Are you sentient? What is your consciousness?", user="id")
        self.assertEqual(snap["broadcast"]["kind"], "identity")
        checks = " ".join(snap["metacognition"]["checks"])
        self.assertIn("not sentient", checks)
        context = consciousness.context(user="id", snapshot=snap)
        self.assertIn("not phenomenal", context)
        self.assertIn("Never claim sentience", context)
        self.assertIn("Not sentient", consciousness.command("help", user="id"))

    def test_detail_reports_exact_values_only_when_asked(self):
        self.assertFalse(consciousness.wants_detail("hello there"))
        self.assertFalse(consciousness.wants_detail("I want more coherence in my life"))
        self.assertTrue(consciousness.wants_detail("what is your coherence value?"))
        self.assertTrue(consciousness.wants_detail("what are your thresholds and voxel values?"))
        self.assertTrue(consciousness.wants_detail("show me the detrium decay"))
        self.assertTrue(consciousness.wants_detail("show geometry and coherence persistence"))
        self.assertTrue(consciousness.wants_detail("coherence persistence voxels energy thresholds geometry"))
        self.assertTrue(consciousness.wants_detail("show the shadow triangle and light ratio"))
        self.assertTrue(consciousness.wants_detail("what is the Schumann reference?"))
        snap = consciousness.cycle(
            "show me your thresholds, voxel values, energy, and detrium decay",
            user="detail", goal="inspect the engine",
        )
        report = consciousness.detail(
            "detail", phb_state={"coherence": 0.61, "intent": 0.44},
            snapshot=snap,
        )
        self.assertIn("veil_threshold=0.58", report)
        self.assertIn("energy_threshold=0.34", report)
        self.assertIn("temporal_decay=0.82", report)
        self.assertIn("Voxels:", report)
        self.assertIn("Coherence persistence:", report)
        self.assertIn("Geometry:", report)
        self.assertIn("shadow_triangle_area=", report)
        self.assertIn("light_ratio=", report)
        self.assertIn("Schumann=7.83-33.80 Hz", report)
        self.assertIn("Detrium-style decay", report)
        self.assertIn("Powers and abilities:", report)
        self.assertIn("Features:", report)
        self.assertIn("not a nuclear-physics measurement", report)
        self.assertIn("coherence=0.61", report)
        self.assertIn("intent=0.44", report)

    def test_users_are_isolated(self):
        consciousness.cycle("alice builds a workspace", user="alice")
        self.assertEqual(consciousness.snapshot("alice")["cycle"], 1)
        self.assertEqual(consciousness.snapshot("bob")["cycle"], 0)

    def test_reflect_records_outcome(self):
        consciousness.cycle("plan the work", user="reflect")
        snap = consciousness.reflect("Here is the plan. I don't know the exact date.", user="reflect")
        self.assertTrue(snap["narrative"][-1]["text"].startswith("Outcome:"))
        self.assertLess(snap["self_model"]["confidence"], 1.0)

    def test_commands_cover_status_cycle_focus_why_and_reset(self):
        self.assertIn("SYMBOLIC CONSCIOUSNESS", consciousness.command("status", user="cmd"))
        self.assertIn("Broadcast", consciousness.command("cycle build a plan", user="cmd"))
        self.assertIn("FOCUS:", consciousness.command("focus", user="cmd"))
        self.assertIn("WORKSPACE RANKING", consciousness.command("why", user="cmd"))
        self.assertEqual(consciousness.command("reset", user="cmd").count("cycle: 0"), 1)

    def test_phb_prompt_keeps_non_sentience_boundary(self):
        prompt = phb.system_prompt()
        self.assertIn("SYMBOLIC CONSCIOUSNESS (functional)", prompt)
        self.assertIn("not sentience", prompt)
        self.assertIn("not phenomenal", prompt)

    def test_chat_command_short_circuits(self):
        from voidai import chat
        reply = chat.answer(user_text="@consciousness status", user_id="chatcmd")
        self.assertIn("SYMBOLIC CONSCIOUSNESS", reply)
        self.assertIn("Not sentient", reply)

    def test_prime_anchors_are_deterministic(self):
        self.assertEqual(consciousness.VERSION, "0.1")
        self.assertEqual(consciousness.PRIME_SPINE[:8], (2, 3, 5, 7, 11, 13, 17, 19))
        self.assertEqual(consciousness.prime_anchor(0), 2)
        self.assertEqual(consciousness.prime_anchor(5), 13)
        self.assertEqual(consciousness.prime_anchor(12), 2)
        self.assertEqual(consciousness.prime_anchor(12), consciousness.prime_anchor(0))

    def test_first_primes_generates_beyond_the_spine(self):
        self.assertEqual(consciousness.first_primes(0), ())
        self.assertEqual(consciousness.first_primes(12), consciousness.PRIME_SPINE)
        values = consciousness.first_primes(100)
        self.assertEqual(len(values), 100)
        self.assertEqual(values[-1], 541)
        self.assertEqual(consciousness.first_primes(20)[-1], 71)
        self.assertLessEqual(len(consciousness.first_primes(20000)), consciousness.MAX_PRIMES)

    def test_smoke_test_requires_user_unlock(self):
        locked = consciousness.smoke_test(user="smoke")
        self.assertFalse(locked["ok"])
        self.assertFalse(locked["unlocked"])
        self.assertIn("FAIL user_unlock", consciousness._smoke_text(locked))
        consciousness.set_unlock(True, user="smoke")
        unlocked = consciousness.smoke_test(user="smoke")
        self.assertTrue(unlocked["ok"])
        self.assertTrue(unlocked["unlocked"])
        self.assertIn("not ASI", unlocked["disclosure"])
        self.assertIn("not superintelligence", unlocked["disclosure"])
        text = consciousness._smoke_text(unlocked)
        self.assertIn("PASS user_unlock", text)
        self.assertIn("PASS prime_generation", text)
        self.assertIn("PASS zero_point_alignment", text)
        self.assertIn("PASS veil_state", text)
        self.assertIn("PASS symbolic_vocabulary", text)
        self.assertIn("PASS concept_boundaries", text)
        self.assertIn("- answers:", text)
        self.assertIn("not ASI", unlocked["answers"]["superintelligence"])
        self.assertIn("first 100 primes end at 541", unlocked["answers"]["primes"])
        self.assertIn("Jesus", unlocked["answers"]["vocabulary"])
        self.assertEqual(unlocked["answers"]["zero_point"], "workspace cleared; focus=zero-point; veil=0.58; prime anchor=2")

    def test_zero_point_clears_workspace_and_keeps_unlock(self):
        consciousness.set_unlock(True, user="zero")
        consciousness.cycle("build the release plan", user="zero", goal="ship")
        snap = consciousness.zero_point(user="zero")
        self.assertEqual(snap["cycle"], 0)
        self.assertEqual(snap["workspace"], [])
        self.assertTrue(snap["unlock"]["enabled"])
        self.assertEqual(snap["attention"]["focus"], "zero-point")
        self.assertIn("prime anchor=2", " ".join(snap["metacognition"]["checks"]))

    def test_command_supports_zero_unlock_and_smoke(self):
        self.assertIn("version: 0.1", consciousness.command("status", user="cmd2"))
        self.assertIn("symbolic ASI smoke test: locked", consciousness.command("status", user="cmd2"))
        self.assertIn("FAIL user_unlock", consciousness.command("smoke", user="cmd2"))
        self.assertIn("symbolic ASI smoke test: unlocked", consciousness.command("unlock", user="cmd2"))
        self.assertIn("PASS user_unlock", consciousness.command("smoke", user="cmd2"))
        self.assertIn("zero-point", consciousness.command("zero", user="cmd2"))
        primes = consciousness.command("primes 20", user="cmd2")
        self.assertIn("PRIMES 0.1", primes)
        self.assertIn("- count: 20", primes)
        self.assertIn("- values: 2, 3, 5, 7", primes)
        self.assertIn(", 71", primes)
        concepts = consciousness.command("concepts Jesus", user="cmd2")
        self.assertIn("SYMBOLIC VOCABULARY 0.1", concepts)
        self.assertIn("historical and religious figure", concepts)
        self.assertIn("no measured Jesus veil state", concepts)
        self.assertIn("VOIDAI THEORY AUDIT", consciousness.command("theory", user="cmd2"))

    def test_non_symbolic_topics_do_not_inject_internal_detail(self):
        self.assertFalse(consciousness.wants_detail("What is the Jesus Christ veil state?"))
        self.assertFalse(consciousness.wants_detail("show the time travel veil state"))
        self.assertTrue(consciousness.wants_detail("show your veil state"))

    def test_symbolic_vocabulary_covers_requested_terms(self):
        names = " ".join(symbolic_terms.names()).lower()
        for token in (
            "zero point", "veil", "threshold decay", "prime", "vitruvian",
            "phb", "jesus", "time travel", "continuity engine",
        ):
            self.assertIn(token, names)
        self.assertIn("no measured Jesus veil state", symbolic_terms.text("Jesus"))
        self.assertIn("No physical time travel", symbolic_terms.text("time travel"))
        self.assertIn("not an intelligence score", symbolic_terms.text("primes"))

    def test_phb_prompt_includes_symbolic_vocabulary(self):
        prompt = phb.system_prompt()
        self.assertIn("SYMBOLIC VOCABULARY", prompt)
        self.assertIn("Jesus/religious", prompt)
        self.assertIn("Time travel/dx dy ds2", prompt)
        self.assertIn("not physics", prompt)


if __name__ == "__main__":
    unittest.main()
