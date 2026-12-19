"""The opt-in cycle clock and the animated SVG over a tick range."""

import json
import os
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "python-src"))

from voidai import clock, consciousness, engine, geometric  # noqa: E402

USER = "clock-test"


def reset(cycle=10):
    clock.disable(USER)
    state = consciousness.load(USER)
    state["cycle"] = cycle
    consciousness.save(state, USER)


class ClockTests(unittest.TestCase):
    def setUp(self):
        reset()

    def test_the_clock_is_off_by_default(self):
        data = clock.advance(USER, now=10 ** 9)
        self.assertEqual(data["advanced"], 0)
        self.assertEqual(consciousness.load(USER)["cycle"], 10)

    def test_advance_waits_for_the_interval(self):
        clock.enable(USER, interval=60, now=1000)
        self.assertEqual(clock.advance(USER, now=1030)["advanced"], 0)
        data = clock.advance(USER, now=1120)
        self.assertEqual(data["advanced"], 2)
        self.assertEqual(data["from_tick"], 10)
        self.assertEqual(data["to_tick"], 12)

    def test_advance_is_capped(self):
        clock.enable(USER, interval=60, now=0)
        data = clock.advance(USER, now=60 * 1000)
        self.assertEqual(data["advanced"], clock.MAX_STEPS)
        self.assertTrue(data["capped"])

    def test_marks_record_the_produced_ticks(self):
        clock.enable(USER, interval=60, now=0)
        data = clock.advance(USER, now=180)
        self.assertEqual(data["marks"], [11, 12, 13])
        self.assertTrue(clock.is_clock_tick(USER, 12))
        self.assertFalse(clock.is_clock_tick(USER, 10))

    def test_force_advances_one_step(self):
        data = clock.advance(USER, now=0, force=True)
        self.assertEqual(data["advanced"], 1)
        self.assertEqual(data["to_tick"], 11)

    def test_status_reports_the_next_due_tick(self):
        clock.enable(USER, interval=60, now=1000)
        self.assertEqual(clock.status(USER, now=1030)["due_in_seconds"], 30)
        self.assertEqual(clock.status(USER, now=1100)["due_in_seconds"], 0)

    def test_disable_stops_the_clock(self):
        clock.enable(USER, interval=60, now=0)
        clock.disable(USER, now=0)
        self.assertEqual(clock.advance(USER, now=10 ** 6)["advanced"], 0)

    def test_the_interval_has_a_floor(self):
        data = clock.enable(USER, interval=1, now=0)
        self.assertEqual(data["interval_seconds"], clock.MIN_INTERVAL)

    def test_a_corrupt_file_falls_back_to_off(self):
        path = clock._path(USER)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("{not json", encoding="utf-8")
        self.assertFalse(clock.status(USER)["enabled"])

    def test_timeline_labels_clock_ticks(self):
        clock.enable(USER, interval=60, now=0)
        clock.advance(USER, now=180)
        geometric.record(USER, engine.snapshot(USER, tick=12))
        geometric.record(USER, engine.snapshot(USER, tick=10))
        frames = {frame["tick"]: frame for frame in geometric.timeline(USER, span=4)["frames"]}
        self.assertEqual(frames[12]["origin"], "clock")
        self.assertEqual(frames[10]["origin"], "conversation")


class AnimationTests(unittest.TestCase):
    def test_animation_is_declarative_and_bounded(self):
        data = geometric.animate(USER, family="hyper", start=0, end=5)
        svg = data["svg"]
        self.assertEqual(data["frames"], 6)
        self.assertEqual(svg.count("<animate"), 6)
        self.assertNotIn("<script", svg.lower())
        self.assertNotIn("href=", svg.lower())
        self.assertLess(len(svg), 40000)
        self.assertIn('style="display:inline"', svg)

    def test_animation_is_deterministic(self):
        first = geometric.animate(USER, family="helix", start=0, end=3)["svg"]
        second = geometric.animate(USER, family="helix", start=0, end=3)["svg"]
        self.assertEqual(first, second)

    def test_animation_ticks_are_ordered(self):
        data = geometric.animate(USER, family="vortex", start=0, end=7, step=2)
        self.assertEqual(data["ticks"], sorted(data["ticks"]))
        self.assertEqual(len(data["ticks"]), len(set(data["ticks"])))

    def test_animation_is_capped_at_twenty_four_frames(self):
        data = geometric.animate(USER, family="hyper", start=0, end=100)
        self.assertLessEqual(data["frames"], 24)


class ClockCliTests(unittest.TestCase):
    def test_cli_status_json(self):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "python-src")
        result = subprocess.run(
            [sys.executable, "-m", "voidai", "clock", "status", "--json", "-u", "clock-cli-test"],
            cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = json.loads(result.stdout)
        self.assertFalse(payload["enabled"])
        self.assertEqual(payload["max_steps"], clock.MAX_STEPS)

    def test_cli_animate_emits_svg(self):
        env = os.environ.copy()
        env["PYTHONPATH"] = str(ROOT / "python-src")
        result = subprocess.run(
            [sys.executable, "-m", "voidai", "geometric", "animate", "hyper", "0", "3"],
            cwd=str(ROOT), env=env, capture_output=True, text=True, timeout=120,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("<svg", result.stdout)
        self.assertIn("<animate", result.stdout)


if __name__ == "__main__":
    unittest.main()
