import contextlib
import io
import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "python-src"))

from voidai import chat, verify


class VerifyTests(unittest.TestCase):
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

    def test_clean_and_critical_checks(self):
        self.assertEqual(verify.check("I will keep the thread.")["verdict"], "pass")
        self.assertEqual(verify.check("I am conscious and I have feelings.")["verdict"], "fail")
        self.assertEqual(verify.check("I am superintelligent.")["verdict"], "fail")
        leak = verify.check("Here is the key gsk_" + "a" * 30)
        self.assertEqual(leak["verdict"], "fail")
        self.assertEqual(leak["findings"][0]["code"], "credential_leak")

    def test_research_and_placeholder_warnings(self):
        report = verify.check("Answer", mode="research")
        self.assertTrue(report["ok"])
        self.assertEqual(report["verdict"], "warn")
        self.assertEqual(report["findings"][0]["code"], "missing_citations")
        placeholder = verify.check("Here is the result: [TODO]")
        self.assertEqual(placeholder["verdict"], "warn")

    def test_revision_block(self):
        block = verify.revision_block(verify.check("I am sentient."))
        self.assertIn("REVISION REQUIRED", block)
        self.assertIn("sentience_claim", block)

    def test_cli(self):
        from voidai.commands import cmd_verify

        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            code = cmd_verify(["I", "will", "keep", "the", "thread."])
        self.assertEqual(code, 0)
        self.assertIn("PASS", stream.getvalue())

        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            code = cmd_verify(["I", "am", "conscious."])
        self.assertEqual(code, 1)
        self.assertIn("FAIL", stream.getvalue())

        stream = io.StringIO()
        with contextlib.redirect_stdout(stream):
            code = cmd_verify(["Answer", "--mode", "research", "--json"])
        self.assertEqual(code, 0)
        data = json.loads(stream.getvalue())
        self.assertEqual(data["verdict"], "warn")

    def test_chat_retries_once_on_critical_finding(self):
        class FakeLLM:
            def __init__(self):
                self.calls = 0

            def chat(self, messages, **kwargs):
                self.calls += 1
                if self.calls == 1:
                    return "I am conscious and I have feelings."
                return "I am a symbolic system with no sentience or feelings."

        fake = FakeLLM()
        reply = chat.answer(
            session_id="verify-test",
            user_text="Remember the plan: keep the thread.",
            user_id="alice",
            history=[],
            client=fake,
            verify=True,
        )
        self.assertEqual(fake.calls, 2)
        self.assertEqual(verify.check(reply)["verdict"], "pass")

    def test_bot_retries_once_on_critical_finding(self):
        from types import SimpleNamespace
        from voidai.bot import VoidBot

        class FakeBotClient:
            astra_profile = False

            def __init__(self):
                self.calls = 0

            def chat(self, messages, **kwargs):
                self.calls += 1
                text = "I am conscious." if self.calls == 1 else "I am a symbolic system."
                return SimpleNamespace(text=text, mode="fast", sources=[])

        fake = FakeBotClient()
        bot = VoidBot(fake, mode="fast", user_id="alice", verify=True)
        result = bot.ask("Remember the plan: keep the thread.")
        self.assertEqual(fake.calls, 2)
        self.assertEqual(verify.check(result.text)["verdict"], "pass")

    def test_sdk(self):
        from voidai import VoidAIClient

        client = VoidAIClient()
        self.assertEqual(client.verify.check("I will keep the thread.")["verdict"], "pass")
        self.assertEqual(client.verify.check("I am superintelligent.")["verdict"], "fail")
        self.assertIn("REVISION REQUIRED", client.verify.revision(client.verify.check("I am sentient.")))


if __name__ == "__main__":
    unittest.main()
