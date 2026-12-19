"""Geometric mode: deterministic figures, state gates, unlocks, and the mode table."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import engine, geometric, phb  # noqa: E402

USER = "geometric-test"


def base_state():
    return engine.snapshot(tick=3)


class SpecTests(unittest.TestCase):
    def test_figure_is_deterministic_for_a_seed_and_state(self):
        state = base_state()
        first = geometric.spec("rosette", 11, state, {"symmetry_bias": 0, "ratio_bias": 0.0})
        second = geometric.spec("rosette", 11, state, {"symmetry_bias": 0, "ratio_bias": 0.0})
        self.assertEqual(json.dumps(first, sort_keys=True), json.dumps(second, sort_keys=True))

    def test_seeds_and_families_differ(self):
        state = base_state()
        model = {"symmetry_bias": 0, "ratio_bias": 0.0}
        self.assertNotEqual(geometric.spec("cymatic", 1, state, model)["points"],
                            geometric.spec("cymatic", 2, state, model)["points"])
        self.assertNotEqual(geometric.spec("spiral", 1, state, model)["points"],
                            geometric.spec("lattice", 1, state, model)["points"])

    def test_every_family_is_bounded(self):
        state = base_state()
        for family in geometric.FAMILIES:
            figure = geometric.spec(family, 3, state, {"symmetry_bias": 0, "ratio_bias": 0.0})
            self.assertGreaterEqual(len(figure["points"]), 3)
            self.assertLessEqual(len(figure["points"]), geometric.MAX_POINTS)
            self.assertTrue(3 <= figure["symmetry"] <= 24)
            self.assertTrue(1.0 <= figure["ratio"] <= 2.7)
            for x, y in figure["points"]:
                self.assertLessEqual(abs(x), 1.5)
                self.assertLessEqual(abs(y), 1.5)

    def test_unknown_family_falls_back_to_polygon(self):
        self.assertEqual(geometric.spec("nonesuch", 0, base_state(), {})["family"], "polygon")


class RenderTests(unittest.TestCase):
    def test_svg_is_self_contained(self):
        svg = geometric.render_svg(geometric.spec("cymatic", 0, base_state(), {}))
        self.assertTrue(svg.startswith("<svg"))
        self.assertIn("viewBox", svg)
        self.assertNotIn("<script", svg)
        self.assertNotIn("http://", svg.replace('xmlns="http://www.w3.org/2000/svg"', ""))
        self.assertLess(len(svg), 20000)

    def test_ascii_view_is_bounded(self):
        art = geometric.render_ascii(geometric.spec("spiral", 0, base_state(), {}), width=31, height=11)
        lines = art.split("\n")
        self.assertEqual(len(lines), 11)
        self.assertTrue(all(len(line) <= 31 for line in lines))
        self.assertIn("*", art)


class GateTests(unittest.TestCase):
    def test_polygon_is_always_available(self):
        self.assertTrue(geometric.gate_ok("polygon", base_state()))

    def test_gates_follow_the_engine_state(self):
        state = base_state()
        state["veil"]["phase"] = "TRANSLUCENT"
        self.assertFalse(geometric.gate_ok("rosette", state))
        state["veil"]["phase"] = "THIN"
        self.assertTrue(geometric.gate_ok("rosette", state))

        state["energy"]["magnitude"] = 0.1
        self.assertFalse(geometric.gate_ok("cymatic", state))
        state["energy"]["magnitude"] = 0.9
        self.assertTrue(geometric.gate_ok("cymatic", state))

        state["resonance"]["signal"] = -0.4
        self.assertFalse(geometric.gate_ok("spiral", state))
        state["resonance"]["signal"] = 0.4
        self.assertTrue(geometric.gate_ok("spiral", state))

        state["stability"] = 0.9
        self.assertFalse(geometric.gate_ok("lattice", state))
        state["stability"] = 1.2
        self.assertTrue(geometric.gate_ok("lattice", state))


class UnlockTests(unittest.TestCase):
    def setUp(self):
        geometric.command("reset", user=USER)

    def test_unlock_is_recorded_once(self):
        state = base_state()
        figure = geometric.spec("polygon", 5, state, {"symmetry_bias": 0, "ratio_bias": 0.0})
        unlocked, newly, key = geometric.unlock(figure, state, USER)
        self.assertTrue(unlocked)
        self.assertTrue(newly)
        self.assertIn(key, geometric.load_unlocks(USER)["shapes"])
        unlocked, newly, again = geometric.unlock(figure, state, USER)
        self.assertTrue(unlocked)
        self.assertFalse(newly)
        self.assertEqual(key, again)
        self.assertEqual(len(geometric.load_unlocks(USER)["shapes"]), 1)

    def test_closed_gate_does_not_unlock(self):
        state = base_state()
        state["veil"]["phase"] = "OPAQUE"
        figure = geometric.spec("rosette", 2, state, {"symmetry_bias": 0, "ratio_bias": 0.0})
        unlocked, newly, key = geometric.unlock(figure, state, USER)
        self.assertFalse(unlocked)
        self.assertFalse(newly)
        self.assertNotIn(key, geometric.load_unlocks(USER)["shapes"])

    def test_unlocks_are_per_user(self):
        state = base_state()
        figure = geometric.spec("polygon", 9, state, {})
        geometric.unlock(figure, state, USER)
        self.assertEqual(len(geometric.load_unlocks("geometric-other")["shapes"]), 0)


class ModelTests(unittest.TestCase):
    def setUp(self):
        geometric.command("reset", user=USER)

    def test_snapshot_updates_the_model(self):
        before = geometric.load_model(USER)
        packet = geometric.snapshot(USER, family="rosette", seed=4)
        after = packet["model"]
        self.assertEqual(after["shapes"], before["shapes"] + 1)
        self.assertEqual(after["families"]["rosette"], 1)
        self.assertLessEqual(abs(after["symmetry_bias"]), 3)
        self.assertLessEqual(abs(after["ratio_bias"]), 0.25)

    def test_packet_carries_state_and_disclosure(self):
        packet = geometric.snapshot(USER, family="cymatic", seed=1)
        self.assertEqual(packet["state"]["coherence"], round(packet["state"]["coherence"], 4))
        self.assertIn("not a claim", packet["disclosure"])
        self.assertIn("gate", packet["figure"])


class SearchTests(unittest.TestCase):
    def test_find_respects_the_target_family_and_stays_bounded(self):
        found = geometric.find("rosette 7-fold", user=USER)
        self.assertEqual(found["figure"]["family"], "rosette")
        self.assertLessEqual(found["tried"], geometric.MAX_SEARCH)
        self.assertGreater(found["score"], 0.5)

    def test_find_prefers_a_matching_symmetry(self):
        found = geometric.find("polygon 9", user=USER)
        self.assertEqual(found["figure"]["family"], "polygon")
        self.assertLessEqual(abs(found["figure"]["symmetry"] - 9), 3)

    def test_find_handles_an_empty_target(self):
        found = geometric.find("", user=USER)
        self.assertIsNotNone(found["figure"])
        self.assertLessEqual(found["tried"], geometric.MAX_SEARCH)


class AdaptTests(unittest.TestCase):
    def test_adapt_moves_the_ratio_toward_golden(self):
        state = base_state()
        figure = geometric.spec("polygon", 0, state, {"symmetry_bias": 0, "ratio_bias": 0.2})
        adapted = geometric.adapt(figure, state, rate=0.5)
        self.assertLess(abs(adapted["ratio"] - geometric.PHI), abs(figure["ratio"] - geometric.PHI))

    def test_adapt_changes_symmetry_by_one_step(self):
        state = base_state()
        figure = geometric.spec("rosette", 0, state, {"symmetry_bias": 0, "ratio_bias": 0.0})
        adapted = geometric.adapt(figure, state, rate=0.2)
        self.assertLessEqual(abs(adapted["symmetry"] - figure["symmetry"]), 1)
        self.assertEqual(len(adapted["points"]), len(adapted["points"]))


class CommandTests(unittest.TestCase):
    def setUp(self):
        geometric.command("reset", user=USER)

    def test_status_shows_a_figure(self):
        reply = geometric.command("status rosette", user=USER)
        self.assertIn("GEOMETRIC MODE", reply)
        self.assertIn("family: rosette", reply)
        self.assertIn("*", reply)

    def test_explain_lists_the_gates(self):
        reply = geometric.command("explain", user=USER)
        for family in geometric.FAMILIES:
            self.assertIn(family, reply)
        self.assertIn("stability >= 1.0", reply)

    def test_unlocks_lists_recorded_shapes(self):
        geometric.command("status polygon", user=USER)
        reply = geometric.command("unlocks", user=USER)
        self.assertIn("UNLOCKED GEOMETRY", reply)

    def test_find_reports_a_score(self):
        reply = geometric.command("find golden spiral", user=USER)
        self.assertIn("score=", reply)

    def test_unknown_action_is_explained(self):
        self.assertIn("Unknown geometry command", geometric.command("nonesuch", user=USER))


class ModeWiringTests(unittest.TestCase):
    def test_geometric_is_a_real_mode(self):
        self.assertIn("geometric", phb.MODES)
        self.assertEqual(set(phb.MODES), set(phb.MODE_CIRCUITS))
        self.assertEqual(phb.normalize_mode("geometry"), "geometric")

    def test_mode_audit_passes(self):
        import importlib.util

        path = ROOT / "scripts" / "eval_modes.py"
        spec = importlib.util.spec_from_file_location("eval_modes_geo", path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        data = module.evaluate()
        self.assertTrue(data["passed"])
        self.assertEqual(data["total"], len(phb.MODES))
        self.assertEqual(data["complete"], len(phb.MODES))
        self.assertEqual(data["missing_worker_instructions"], [])
        self.assertEqual(data["missing_worker_circuits"], [])

    def test_cli_json_emits_a_packet(self):
        env = dict(os.environ)
        env["PYTHONPATH"] = str(ROOT / "python-src")
        result = subprocess.run(
            [sys.executable, "-m", "voidai.cli", "geometric", "status", "cymatic", "--json",
             "-u", "geometric-cli"],
            cwd=str(ROOT), capture_output=True, text=True, env=env, timeout=90,
        )
        self.assertEqual(result.returncode, 0, result.stderr[-400:])
        payload = json.loads(result.stdout)
        self.assertEqual(payload["packet"]["figure"]["family"], "cymatic")
        self.assertIn("metrics", payload["packet"])


class PolyAndLabyrinthTests(unittest.TestCase):
    def test_poly_is_deterministic_and_rotates_with_the_tick(self):
        model = {"symmetry_bias": 0, "ratio_bias": 0.0}
        first = geometric.spec("poly", 0, engine.snapshot(tick=2), model)
        again = geometric.spec("poly", 0, engine.snapshot(tick=2), model)
        later = geometric.spec("poly", 0, engine.snapshot(tick=3), model)
        self.assertEqual(first["points"], again["points"])
        self.assertNotEqual(first["points"], later["points"])
        self.assertIn(len(first["points"]), (4, 6, 8, 12, 20))

    def test_labyrinth_is_deterministic_per_seed(self):
        model = {"symmetry_bias": 0, "ratio_bias": 0.0}
        first = geometric.spec("labyrinth", 4, engine.snapshot(tick=1), model)
        again = geometric.spec("labyrinth", 4, engine.snapshot(tick=1), model)
        other = geometric.spec("labyrinth", 5, engine.snapshot(tick=1), model)
        self.assertEqual(first["points"], again["points"])
        self.assertNotEqual(first["points"], other["points"])

    def test_labyrinth_path_runs_corner_to_corner(self):
        figure = geometric.spec("labyrinth", 2, engine.snapshot(tick=1), {})
        self.assertEqual(figure["points"][0], (-1.0, -1.0))
        self.assertEqual(figure["points"][-1], (1.0, 1.0))
        for x, y in figure["points"]:
            self.assertLessEqual(abs(x), 1.0)
            self.assertLessEqual(abs(y), 1.0)

    def test_metrics_measure_a_unit_square(self):
        square = {"family": "polygon", "symmetry": 4, "ratio": 1.0, "closure": 0.0,
                  "points": [(0.0, 0.0), (1.0, 0.0), (1.0, 1.0), (0.0, 1.0)]}
        measured = geometric.metrics(square, engine.snapshot(tick=0))
        self.assertAlmostEqual(measured["shoelace_area"], 1.0, places=6)
        self.assertAlmostEqual(measured["path_length"], 4.0, places=6)


class TimeIndexedTests(unittest.TestCase):
    """Every tick has a state and every state has a figure."""

    def setUp(self):
        geometric.command("reset", user=USER)

    def test_at_is_deterministic_and_tick_indexed(self):
        first = geometric.at(USER, tick=4, family="cymatic")
        second = geometric.at(USER, tick=4, family="cymatic")
        self.assertEqual(first["key"], second["key"])
        self.assertEqual(first["state"]["tick"], 4)
        self.assertEqual(first["source"], "reconstructed")
        self.assertNotEqual(first["key"], geometric.at(USER, tick=5, family="cymatic")["key"])

    def test_timeline_is_ordered_and_ends_now(self):
        data = geometric.timeline(USER, span=6)
        ticks = [frame["tick"] for frame in data["frames"]]
        self.assertEqual(ticks, sorted(ticks))
        self.assertEqual(ticks[-1], data["now"])
        for frame in data["frames"]:
            self.assertIn("coherence", frame)
            self.assertIn("open", frame)
            self.assertIn(frame["source"], ("recorded", "reconstructed"))

    def test_timeline_prefers_recorded_frames(self):
        packet = geometric.snapshot(USER, family="polygon", seed=0)
        data = geometric.timeline(USER, span=4)
        self.assertEqual(data["frames"][-1]["tick"], packet["tick"])
        self.assertEqual(data["frames"][-1]["source"], "recorded")

    def test_window_agrees_with_the_gate(self):
        data = geometric.window(USER, family="cymatic")
        for tick in data["open_ticks"]:
            self.assertTrue(geometric.gate_ok("cymatic", engine.snapshot(USER, tick=tick)))
        self.assertEqual(data["open"] + data["closed"], data["end"] - data["start"] + 1)

    def test_predict_names_a_tick_that_opens(self):
        data = geometric.predict(USER, family="lattice")
        self.assertIsNotNone(data["opens_at"])
        self.assertGreaterEqual(data["opens_at"], engine.snapshot(USER)["tick"])
        self.assertTrue(geometric.gate_ok("lattice", engine.snapshot(USER, tick=data["opens_at"])))

    def test_scrub_covers_a_forward_range_and_is_bounded(self):
        data = geometric.scrub(USER, family="spiral", start=0, end=8)
        self.assertEqual([frame["tick"] for frame in data["frames"]], list(range(9)))
        far = geometric.scrub(USER, family="spiral", start=0, end=10 ** 6)
        self.assertLessEqual(len(far["frames"]), geometric.MAX_FRAMES)

    def test_replay_rebuilds_the_recorded_figure(self):
        packet = geometric.snapshot(USER, family="polygon", seed=3)
        result = geometric.replay(USER, packet["key"])
        self.assertTrue(result["ok"])
        self.assertTrue(result["matches"])
        self.assertEqual(result["tick"], packet["tick"])

    def test_replay_rejects_an_unknown_key(self):
        self.assertFalse(geometric.replay(USER, "nope")["ok"])

    def test_unlock_records_the_tick_and_biases(self):
        packet = geometric.snapshot(USER, family="polygon", seed=5)
        entry = geometric.load_unlocks(USER)["shapes"][packet["key"]]
        self.assertEqual(entry["tick"], packet["tick"])
        self.assertIn("model", entry)

    def test_history_is_capped(self):
        state = engine.snapshot(tick=0)
        for tick in range(geometric.MAX_HISTORY + 40):
            state["tick"] = tick
            geometric.record(USER, state)
        self.assertEqual(len(geometric.load_history(USER)), geometric.MAX_HISTORY)

    def test_reset_clears_the_history(self):
        geometric.snapshot(USER, family="polygon", seed=0)
        self.assertTrue(geometric.load_history(USER))
        geometric.command("reset", user=USER)
        self.assertEqual(geometric.load_history(USER), [])


if __name__ == "__main__":
    unittest.main()
