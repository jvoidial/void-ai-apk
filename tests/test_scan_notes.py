"""Tests for local per-user scan notes."""

import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import config, scan, scan_notes
from voidai.cli import main


class ScanNoteTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.old_home = os.environ.get("VOIDAI_HOME")
        self.old_config = os.environ.get("VOIDAI_CONFIG")
        os.environ["VOIDAI_HOME"] = self.temp.name
        os.environ["VOIDAI_CONFIG"] = os.path.join(self.temp.name, "config.json")
        self.old_user = os.environ.get("VOIDAI_USER")
        os.environ["VOIDAI_USER"] = "note-test"
        self.user = "note-test"

    def tearDown(self):
        if self.old_home is None:
            os.environ.pop("VOIDAI_HOME", None)
        else:
            os.environ["VOIDAI_HOME"] = self.old_home
        if self.old_config is None:
            os.environ.pop("VOIDAI_CONFIG", None)
        else:
            os.environ["VOIDAI_CONFIG"] = self.old_config
        if self.old_user is None:
            os.environ.pop("VOIDAI_USER", None)
        else:
            os.environ["VOIDAI_USER"] = self.old_user
        self.temp.cleanup()

    def run_cli(self, args):
        out, err = io.StringIO(), io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            code = main(args)
        return code, out.getvalue(), err.getvalue()

    def test_add_list_search_remove_and_audit(self):
        added = scan_notes.add(
            "Temple of Heaven", "Circular altar and cosmic geometry notes.",
            category="temple", place="Beijing", tags=["geometry", "ming"],
            user=self.user,
        )
        self.assertTrue(added["ok"])
        note_id = added["note"]["id"]
        self.assertEqual(scan_notes.summary(self.user)["count"], 1)
        listed = scan_notes.list_notes(query="circular", user=self.user)
        self.assertEqual(listed["count"], 1)
        self.assertIn("Temple of Heaven", scan_notes.text(user=self.user))
        self.assertIn("SCAN NOTES", scan_notes.context("scan temple notes", user=self.user))
        audit = scan_notes.audit(self.user)
        self.assertTrue(audit["ok"], audit)
        removed = scan_notes.remove(note_id, user=self.user)
        self.assertTrue(removed["ok"])
        self.assertEqual(scan_notes.summary(self.user)["count"], 0)

    def test_notes_are_isolated_per_user(self):
        scan_notes.add("A", "Body A", category="science", user="alice")
        self.assertEqual(scan_notes.summary("alice")["count"], 1)
        self.assertEqual(scan_notes.summary("bob")["count"], 0)

    def test_credential_shaped_text_is_rejected(self):
        fake_token = "ghp_" + ("a" * 36)
        with self.assertRaises(scan_notes.ScanNoteError):
            scan_notes.add("bad", "token " + fake_token, user=self.user)

    def test_scan_report_includes_note_count(self):
        scan_notes.add("Grimoire note", "Historical manuscript note.", category="manuscript", user=self.user)
        data = scan.scan(self.user)
        self.assertEqual(data["notes"]["count"], 1)
        self.assertEqual(data["topics"]["manuscripts"]["notes"], 1)

    def test_cli_notes_add_list_and_remove(self):
        code, out, _err = self.run_cli([
            "scan", "notes", "add", "Stonehenge", "New survey note.",
            "--category", "temple", "--place", "Wiltshire",
        ])
        self.assertEqual(code, 0)
        self.assertIn("saved", out)
        code, out, _err = self.run_cli(["scan", "notes", "list", "--json"])
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["count"], 1)
        note_id = data["notes"][0]["id"]
        code, out, _err = self.run_cli(["scan", "notes", "remove", note_id])
        self.assertEqual(code, 0)
        self.assertIn("removed", out)
        self.assertEqual(scan_notes.summary(self.user)["count"], 0)


if __name__ == "__main__":
    unittest.main()
