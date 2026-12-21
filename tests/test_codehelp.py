import contextlib
import io
import os
import sys
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import codehelp


def capture_stdout():
    stream = io.StringIO()
    return contextlib.redirect_stdout(stream), stream


class CodeHelpTests(unittest.TestCase):
    def test_outline_python(self):
        code = "def alpha(x):\n    return x\n\nclass Beta:\n    def gamma(self):\n        pass\n"
        result = codehelp.outline(code, "python")
        names = {(item["kind"], item["name"]) for item in result["items"]}
        self.assertIn(("function", "alpha"), names)
        self.assertIn(("class", "Beta"), names)
        self.assertIn(("function", "gamma"), names)

    def test_outline_javascript(self):
        code = "function alpha(x) { return x; }\nclass Beta {}\nconst gamma = (x) => x;\n"
        result = codehelp.outline(code, "javascript")
        names = {(item["kind"], item["name"]) for item in result["items"]}
        self.assertIn(("function", "alpha"), names)
        self.assertIn(("class", "Beta"), names)
        self.assertIn(("function", "gamma"), names)

    def test_lint(self):
        self.assertTrue(codehelp.lint_python("x = 1\n")["ok"])
        bad = codehelp.lint_python("def broken(:\n    pass\n")
        self.assertFalse(bad["ok"])
        self.assertIn("line", bad["error"])

    def test_scaffolds(self):
        python = codehelp.scaffold_python("my_tool", "A tool.", "module")
        self.assertIn("def main", python["code"])
        self.assertEqual(python["filename"], "my_tool.py")
        cls = codehelp.scaffold_python("my_tool", "A tool.", "class")
        self.assertIn("class MyTool", cls["code"])
        js = codehelp.scaffold_js("myTool", "A tool.")
        self.assertIn("export function myTool", js["code"])

    def test_explain_error(self):
        trace = 'Traceback (most recent call last):\n  File "app.py", line 7, in main\n    run()\nValueError: bad value\n'
        result = codehelp.explain_error(trace)
        self.assertEqual(result["exception"]["type"], "ValueError")
        self.assertEqual(result["exception"]["message"], "bad value")
        self.assertEqual(result["frames"][0]["line"], 7)

    def test_format_json(self):
        result = codehelp.format_json('{"b": 2, "a": 1}')
        self.assertTrue(result["ok"])
        self.assertIn('"a": 1', result["json"])
        bad = codehelp.format_json("{bad}")
        self.assertFalse(bad["ok"])
        self.assertIn("line", bad["error"])

    def test_regex(self):
        result = codehelp.regex_test(r"a+", "baa baaa")
        self.assertEqual(result["count"], 2)
        self.assertEqual(result["matches"][0]["match"], "aa")
        bad = codehelp.regex_test("(", "x")
        self.assertFalse(bad["ok"])

    def test_holyc_reference_is_bounded(self):
        data = codehelp.holyc_reference()
        self.assertEqual(data["language"], "HolyC")
        self.assertIn("TempleOS", data["origin"])
        self.assertIn("U0 Main()", data["example"])
        self.assertIn("not executed", data["status"])
        self.assertIn("does not ship TempleOS", data["boundary"])
        self.assertIn("HOLYC / TEMPLEOS", codehelp.holyc_text())

    def test_holyc_cli(self):
        from voidai.commands import cmd_code

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_code(["holyc"])
        self.assertEqual(code, 0)
        self.assertIn("HOLYC / TEMPLEOS", stream.getvalue())

    def test_cli_and_sdk(self):
        from voidai.commands import cmd_code

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_code(["scaffold", "demo", "--description", "Demo module."])
        self.assertEqual(code, 0)
        self.assertIn("def main", stream.getvalue())

        redirect, stream = capture_stdout()
        with redirect:
            code = cmd_code(["outline", "def alpha(x): pass", "--language", "python"])
        self.assertEqual(code, 0)
        self.assertIn("alpha", stream.getvalue())

        from voidai.sdk import VoidAIClient

        client = VoidAIClient()
        self.assertTrue(client.code.lint_python("x = 1\n")["ok"])
        self.assertIn("def main", client.code.scaffold_python("demo")["code"])
        self.assertEqual(client.code.regex_test("a+", "baa")["count"], 1)


if __name__ == "__main__":
    unittest.main()
