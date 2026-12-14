import contextlib
import io
import json
import os
import stat
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import continuity


def capture_stdout():
    stream = io.StringIO()
    return contextlib.redirect_stdout(stream), stream


class ContinuityTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.old_home = os.environ.get("VOIDAI_HOME")
        os.environ["VOIDAI_HOME"] = self.tmp.name

    def tearDown(self):
        if self.old_home is None:
            os.environ.pop("VOIDAI_HOME", None)
        else:
            os.environ["VOIDAI_HOME"] = self.old_home
        self.tmp.cleanup()

    def test_tick_and_persistence(self):
        snap = continuity.tick(
            user="alice",
            text="My name is Jacob. Remember the plan: build the continuity engine.",
            reply="I will keep the thread.",
        )
        self.assertEqual(snap["turns"], 1)
        self.assertGreaterEqual(snap["continuity"], 0.0)
        self.assertLessEqual(snap["continuity"], 1.0)
        self.assertTrue(snap["voxels"])
        self.assertEqual(set(snap["phb"]), {"coherence", "reflex", "working", "circuit", "intent", "narrative"})
        self.assertEqual(snap["thresholds"]["veil"], 0.58)
        self.assertEqual(snap["thresholds"]["decay"], 0.82)
        self.assertEqual(snap["nora"]["name"], "Jacob")
        self.assertEqual(continuity.load("alice")["turns"], 1)
        path = continuity._path("alice")
        if os.name != "nt":
            self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)

    def test_context_is_gated_and_bounded(self):
        continuity.tick(
            user="alice",
            text="Remember the plan: keep the continuity thread.",
            reply="I will.",
        )
        self.assertEqual(continuity.context("alice", "what is the weather?"), "")
        block = continuity.context("alice", "what do you remember?")
        self.assertIn("CONTINUITY ENGINE 0.1", block)
        self.assertIn("not consciousness", block)
        self.assertIn("10%", block)
        self.assertLessEqual(len(block), 1200)

    def test_detail_keeps_boundaries(self):
        continuity.tick(user="alice", text="Remember the thread.", reply="I will.")
        report = continuity.detail("alice")
        self.assertFalse(report["sentience"]["claim"])
        self.assertTrue(report["brain"]["ten_percent_myth"])
        self.assertIn("superintelligence", report["disclosure"])

    def test_reset(self):
        continuity.tick(user="alice", text="Remember the thread.", reply="I will.")
        continuity.reset("alice")
        self.assertEqual(continuity.load("alice")["turns"], 0)

    def test_cli(self):
        from voidai.commands import cmd_continuity

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_continuity(["tick", "Remember", "the", "thread", "-u", "alice"])
        self.assertEqual(code, 0)
        self.assertIn("CONTINUITY ENGINE 0.1", stream.getvalue())

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_continuity(["-u", "alice", "--json"])
        self.assertEqual(code, 0)
        data = json.loads(stream.getvalue())
        self.assertEqual(data["turns"], 1)
        self.assertEqual(data["engine"], "0.1")

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_continuity(["context", "what", "do", "you", "remember?", "-u", "alice"])
        self.assertEqual(code, 0)
        self.assertIn("CONTINUITY ENGINE 0.1", stream.getvalue())

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_continuity(["reset", "-u", "alice"])
        self.assertEqual(code, 0)

    def test_sdk_resource(self):
        from voidai import VoidAIClient

        client = VoidAIClient()
        snap = client.continuity.tick("Remember the thread.", reply="I will.", user="bob")
        self.assertEqual(snap["turns"], 1)
        self.assertEqual(client.continuity.status("bob")["turns"], 1)
        self.assertTrue(client.continuity.context("what do you remember?", user="bob"))
        self.assertEqual(client.continuity.detail("bob")["engine"], "0.1")
        client.continuity.reset("bob")
        self.assertEqual(client.continuity.status("bob")["turns"], 0)


if __name__ == "__main__":
    unittest.main()
