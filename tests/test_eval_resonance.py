import json
import os
import subprocess
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class EvalResonanceTests(unittest.TestCase):
    def test_eval_script_passes(self):
        proc = subprocess.run(
            [sys.executable, os.path.join(ROOT, "scripts", "eval_resonance.py")],
            cwd=ROOT,
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(proc.returncode, 0, proc.stderr)
        report = json.loads(proc.stdout)
        self.assertTrue(report["ok"])
        self.assertGreater(report["final"]["score"], report["initial"]["score"])
        self.assertEqual(report["failed"], [])


if __name__ == "__main__":
    unittest.main()
