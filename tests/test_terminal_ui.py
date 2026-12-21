"""The shared mobile terminal console is an app surface, not a device shell."""

import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
INDEX = os.path.join(ROOT, "android-app", "app", "src", "main", "assets", "index.html")


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


class TerminalUiTests(unittest.TestCase):
    def setUp(self):
        self.html = read(INDEX)

    def test_toolbar_and_bridge_are_present(self):
        self.assertIn('data-va-tool="terminal"', self.html)
        self.assertIn("window.voidaiOpenTerminal", self.html)
        self.assertIn("window.voidaiCloseTerminal", self.html)
        self.assertIn("voidai-terminal-modal", self.html)

    def test_terminal_uses_the_omp_cloud_console_layout(self):
        self.assertIn("vt-brand", self.html)
        self.assertIn("CLOUD GITHUB ACTIONS", self.html)
        self.assertIn("LOCAL 0 CPU", self.html)
        self.assertIn("GPU 0", self.html)

    def test_terminal_exposes_cloud_build_commands(self):
        block = self._terminal_block()
        for command in ("cloud", "build", "doctor", "model", "glp", "phreak", "ship", "agent", "connect"):
            with self.subTest(command=command):
                self.assertRegex(block, r"cmd === '" + re.escape(command) + r"'")
        self.assertIn("window.voidaiWorkerFetch", block)
        self.assertNotIn("fetch(", block)

    def test_terminal_editions_launch_from_a_flag(self):
        self.assertIn("window.voidaiLaunchTerminal", self.html)
        self.assertIn("query.get('terminal') === '1'", self.html)
        self.assertIn("window.location.hash === '#terminal'", self.html)

    def test_terminal_is_labelled_as_an_app_console(self):
        self.assertIn("APP CONSOLE", self.html)
        self.assertIn("not an OS shell", self.html)
        self.assertIn("No root, no device filesystem", self.html)

    def test_terminal_uses_the_existing_chat_and_mode_bridges(self):
        block = self._terminal_block()
        self.assertIn("app.sendText", block)
        self.assertIn("window.voidaiSetMode", block)
        self.assertIn("voidaiOpenQuantum", block)
        self.assertIn("voidaiOpenBotOps", block)
        self.assertIn("/connections/status", block)
        self.assertIn("/connections/probe", block)
        self.assertIn("/connections/link", block)
        self.assertIn("linkAccount", block)

    def test_terminal_does_not_spawn_a_shell_or_open_a_socket(self):
        block = self._terminal_block()
        forbidden = (
            "child_process",
            "exec(",
            "execSync",
            "spawn(",
            "require(",
            "XMLHttpRequest",
            "fetch(",
            "WebSocket",
            "localStorage",
        )
        for token in forbidden:
            with self.subTest(token=token):
                self.assertNotIn(token, block)

    def test_terminal_shows_github_as_primary_identity(self):
        block = self._terminal_block()
        self.assertIn("GITHUB SIGN-IN", block)
        self.assertIn("connect github", block)
        self.assertIn("connect hf", block)
        self.assertIn("connect allhands", block)

    def test_terminal_documents_the_holyc_boundary(self):
        block = self._terminal_block()
        self.assertIn("holyc", block)
        self.assertIn("templeos", block)
        self.assertIn("does not run HolyC", block)

    def test_terminal_command_surface_is_bounded(self):
        block = self._terminal_block()
        for command in ("help", "modes", "mode", "ask", "research", "predict", "coder", "geometric", "state", "scan"):
            with self.subTest(command=command):
                self.assertRegex(block, r"cmd === '" + re.escape(command) + r"'")

    def _terminal_block(self):
        start = self.html.index("/* VOIDAI TERMINAL")
        start = self.html.rindex("<script>", 0, start)
        end = self.html.index("</script>", start)
        return self.html[start:end]


if __name__ == "__main__":
    unittest.main()
