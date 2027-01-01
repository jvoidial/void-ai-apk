"""End-to-end tests for the VOIDAI CLI, HTTP server and backend.

The tests run the real code against a local OpenAI-compatible HTTP server.
Nothing under test is mocked.
"""

import ast
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
import urllib.error
import urllib.request
from contextlib import contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PY_SRC = os.path.join(ROOT, "python-src")
BACKEND = os.path.join(ROOT, "voidai-backend")
sys.path.insert(0, PY_SRC)


class FakeOpenAI(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    requests = []
    auth_headers = []

    def log_message(self, *args):
        pass

    def do_POST(self):
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8")
        try:
            payload = json.loads(raw)
        except ValueError:
            payload = {}
        FakeOpenAI.requests.append(payload)
        FakeOpenAI.auth_headers.append(self.headers.get("Authorization"))
        model = payload.get("model")
        if model == "empty-model":
            self.send_response(204)
            self.send_header("Content-Length", "0")
            self.end_headers()
            return
        if model == "error-model":
            body = json.dumps({"error": {"message": "boom"}}).encode()
            self.send_response(400)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if model == "list-content-model":
            body = json.dumps({"choices": [{"message": {"content": [
                {"type": "text", "text": "part one"},
                {"type": "text", "text": "part two"},
            ]}}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if model == "dict-content-model":
            body = json.dumps({"choices": [{"message": {"content": {"text": "dict text"}}}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if model == "legacy-model":
            body = json.dumps({"choices": [{"text": "legacy text"}]}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        if model == "responses-model":
            body = json.dumps({"output_text": "responses text"}).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)
            return
        last_user = ""
        for message in reversed(payload.get("messages") or []):
            if message.get("role") == "user":
                last_user = message.get("content") or ""
                break
        body = json.dumps({
            "choices": [{"message": {"role": "assistant", "content": "ECHO: " + last_user}}]
        }).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def start_fake_openai():
    server = ThreadingHTTPServer(("127.0.0.1", 0), FakeOpenAI)
    server.daemon_threads = True
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    return server, "http://127.0.0.1:%d/v1" % server.server_address[1]


@contextmanager
def patched_env(**values):
    saved = {}
    for key, value in values.items():
        saved[key] = os.environ.get(key)
        if value is None:
            os.environ.pop(key, None)
        else:
            os.environ[key] = value
    try:
        yield
    finally:
        for key, value in saved.items():
            if value is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = value


class BaseCase(unittest.TestCase):
    server = None
    base_url = None
    home = None

    @classmethod
    def setUpClass(cls):
        cls.server, cls.base_url = start_fake_openai()
        cls.home = tempfile.mkdtemp(prefix="voidai-test-")

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()
        shutil.rmtree(cls.home, ignore_errors=True)

    def cli(self, *args, env=None, input_text=None):
        full_env = {
            "PATH": os.environ.get("PATH", ""),
            "PYTHONPATH": PY_SRC,
            "VOIDAI_HOME": self.home,
            "OPENAI_BASE_URL": self.base_url,
            "OPENAI_API_KEY": "test-key",
        }
        full_env.update(env or {})
        full_env = {k: v for k, v in full_env.items() if v is not None}
        return subprocess.run(
            [sys.executable, "-m", "voidai"] + list(args),
            env=full_env,
            capture_output=True,
            text=True,
            timeout=60,
            input=input_text,
        )


class LLMClientTests(BaseCase):
    def test_retry_after_seconds_is_bounded(self):
        from voidai.llm import _retry_after_seconds
        self.assertEqual(_retry_after_seconds({"Retry-After": "2"}), 2.0)
        self.assertEqual(_retry_after_seconds({"Retry-After": "999"}), 5.0)
        self.assertEqual(_retry_after_seconds({}), 0.0)

    def test_success(self):
        from voidai.llm import LLMClient
        with patched_env(OPENAI_API_KEY="k", OPENAI_BASE_URL=self.base_url):
            reply = LLMClient().chat([{"role": "user", "content": "hi"}])
        self.assertEqual(reply, "ECHO: hi")

    def test_empty_204_retries_then_raises(self):
        from voidai.llm import LLMClient, LLMError
        before = len(FakeOpenAI.requests)
        with patched_env(OPENAI_API_KEY="k", OPENAI_BASE_URL=self.base_url):
            with self.assertRaises(LLMError) as caught:
                LLMClient(max_retries=1).chat(
                    [{"role": "user", "content": "hi"}], model="empty-model"
                )
        self.assertIn("Empty response", str(caught.exception))
        self.assertEqual(caught.exception.status, 204)
        self.assertEqual(len(FakeOpenAI.requests) - before, 2)

    def test_reasoning_model_uses_completion_token_field(self):
        from voidai.llm import LLMClient
        with patched_env(OPENAI_API_KEY="k", OPENAI_BASE_URL=self.base_url):
            reply = LLMClient().chat([{"role": "user", "content": "hi"}],
                                     model="gpt-5-test", max_tokens=321)
        self.assertEqual(reply, "ECHO: hi")
        payload = FakeOpenAI.requests[-1]
        self.assertEqual(payload["max_completion_tokens"], 321)
        self.assertNotIn("max_tokens", payload)
        self.assertNotIn("temperature", payload)

    def test_content_part_list_is_joined(self):
        from voidai.llm import LLMClient
        with patched_env(OPENAI_API_KEY="k", OPENAI_BASE_URL=self.base_url):
            reply = LLMClient().chat([{"role": "user", "content": "hi"}],
                                     model="list-content-model")
        self.assertEqual(reply, "part one\npart two")

    def test_dict_content_text_is_supported(self):
        from voidai.llm import LLMClient
        with patched_env(OPENAI_API_KEY="k", OPENAI_BASE_URL=self.base_url):
            reply = LLMClient().chat([{"role": "user", "content": "hi"}],
                                     model="dict-content-model")
        self.assertEqual(reply, "dict text")

    def test_legacy_completion_text_is_supported(self):
        from voidai.llm import LLMClient
        with patched_env(OPENAI_API_KEY="k", OPENAI_BASE_URL=self.base_url):
            reply = LLMClient().chat([{"role": "user", "content": "hi"}],
                                     model="legacy-model")
        self.assertEqual(reply, "legacy text")

    def test_responses_output_text_is_supported(self):
        from voidai.llm import LLMClient
        with patched_env(OPENAI_API_KEY="k", OPENAI_BASE_URL=self.base_url):
            reply = LLMClient().chat([{"role": "user", "content": "hi"}],
                                     model="responses-model")
        self.assertEqual(reply, "responses text")

    def test_http_error_raises(self):
        from voidai.llm import LLMClient, LLMError
        with patched_env(OPENAI_API_KEY="k", OPENAI_BASE_URL=self.base_url):
            with self.assertRaises(LLMError) as caught:
                LLMClient(max_retries=0).chat([{"role": "user", "content": "hi"}], model="error-model")
        self.assertEqual(caught.exception.status, 400)
        self.assertIn("boom", str(caught.exception))

    def test_missing_key(self):
        from voidai.llm import LLMClient, LLMError
        with patched_env(OPENAI_API_KEY=None, VOIDAI_GPT_KEY=None, VOIDAI_API_KEY=None,
                         OPENROUTER_API_KEY=None, OPENAI_BASE_URL="https://api.openai.com/v1"):
            with self.assertRaises(LLMError):
                LLMClient().chat([{"role": "user", "content": "hi"}])

    def test_local_endpoint_without_key(self):
        from voidai.llm import LLMClient
        with patched_env(OPENAI_API_KEY=None, OPENAI_BASE_URL=self.base_url):
            self.assertEqual(LLMClient().chat([{"role": "user", "content": "local"}]),
                             "ECHO: local")

    def test_rejects_bad_messages(self):
        from voidai.llm import LLMClient
        with patched_env(OPENAI_API_KEY="k", OPENAI_BASE_URL=self.base_url):
            with self.assertRaises(ValueError):
                LLMClient().chat([{"role": "tool", "content": "x"}])

    def test_rejects_plaintext_remote_base_url(self):
        from voidai.llm import LLMClient, LLMError
        with patched_env(OPENAI_API_KEY="k", OPENAI_BASE_URL="http://example.com/v1"):
            with self.assertRaises(LLMError):
                LLMClient()


class PHBTests(BaseCase):
    def test_mode_normalizer_accepts_aliases_and_rejects_unknown(self):
        from voidai import phb
        self.assertEqual(phb.normalize_mode("THINK"), "deep")
        self.assertEqual(phb.normalize_mode("sim"), "builder")
        self.assertEqual(phb.normalize_mode("builder/sim"), "builder")
        self.assertEqual(phb.normalize_mode(None), "fast")
        with self.assertRaises(ValueError):
            phb.normalize_mode("not-a-mode")
        with self.assertRaises(ValueError):
            phb.normalize_mode(3)

    def test_prompt_contains_basis(self):
        from voidai import phb
        prompt = phb.system_prompt("deep")
        for token in ("PHB BASIS", "phb-human-agent-v2", "PHB LAYERS",
                      "ALICE PRESENCE", "Your name is Alice", "Current style:",
                      "REASONING CIRCUITS", "coherence", "reflex", "working",
                      "circuit", "intent", "narrative", "SYMBOLIC VOCABULARY",
                      "not a physiological or medical measurement", "built by Jacob"):
            self.assertIn(token, prompt)
        self.assertIn("step by step", prompt)

    def test_prompt_does_not_expose_internal_telemetry(self):
        from voidai import phb
        prompt = phb.system_prompt("deep")
        for token in ("veil threshold", "temporal energy decay", "0.0-1.0",
                      "coherence is below reflex", "intent is low"):
            self.assertNotIn(token, prompt)

    def test_nudge_moves_layers_and_clamps(self):
        from voidai import phb
        state = phb.nudge(phb.DEFAULT_STATE, "debug this function and prove the algorithm")
        self.assertGreater(state["working"], phb.DEFAULT_STATE["working"])
        self.assertGreater(state["intent"], phb.DEFAULT_STATE["intent"])
        self.assertGreater(state["narrative"], phb.DEFAULT_STATE["narrative"])
        extreme = {name: 1.0 for name in phb.LAYERS}
        again = phb.nudge(extreme, "why? what if? code")
        self.assertTrue(all(0.0 <= value <= 1.0 for value in again.values()))

    def test_modes_include_compact_and_github(self):
        from voidai import phb
        for mode in ("ultra", "mini", "github", "predict", "protein"):
            self.assertIn(mode, phb.MODES)
            self.assertIn("CIRCUIT EMPHASIS", phb.system_prompt(mode))
        self.assertIn("curiosity + openness", phb.system_prompt("fast"))
        self.assertIn("rigor + focus", phb.system_prompt("coder"))
        self.assertIn("PREDICTION MODE", phb.system_prompt("predict"))
        self.assertIn("rigor + curiosity", phb.system_prompt("predict"))
        self.assertIn("PROTEIN MODE", phb.system_prompt("protein"))
        self.assertIn("CPU design mode", phb.system_prompt("protein"))
        self.assertIn("GPT-6.2", phb.system_prompt("protein"))
        self.assertIn("rigor + curiosity", phb.system_prompt("protein"))

    def test_every_mode_has_core_reference_rules(self):
        from voidai import phb
        for mode in phb.MODES:
            prompt = phb.system_prompt(mode)
            self.assertIn("CORE REFERENCE RULES (all modes)", prompt, mode)
            self.assertIn("Math and equations", prompt, mode)
            self.assertIn("DNA and genetics", prompt, mode)
            self.assertIn("Markov chains", prompt, mode)

    def test_gates_follow_state(self):
        from voidai import phb
        low = {name: 0.2 for name in phb.LAYERS}
        low["reflex"] = 0.6
        prompt = phb.system_prompt("fast", state=low)
        for token in ("INTENT GATE", "NARRATIVE GATE", "PACING NOTE"):
            self.assertIn(token, prompt)
        high = {name: 0.9 for name in phb.LAYERS}
        prompt = phb.system_prompt("fast", state=high)
        for token in ("INTENT GATE", "NARRATIVE GATE", "PACING NOTE"):
            self.assertNotIn(token, prompt)

    def test_reflect_raises_narrative_and_rebalances(self):
        from voidai import phb
        base = {name: 0.3 for name in phb.LAYERS}
        base["reflex"] = 0.6
        state = phb.reflect(base, "hello", "A long answer. " * 100)
        self.assertGreater(state["narrative"], 0.3)
        self.assertGreater(state["intent"], 0.3)
        self.assertGreater(state["coherence"], 0.3)
        self.assertTrue(all(0.0 <= value <= 1.0 for value in state.values()))

    def test_sync_moves_toward_targets(self):
        from voidai import phb
        state = phb.sync({name: 0.2 for name in phb.LAYERS})
        self.assertTrue(all(state[name] > 0.2 for name in phb.LAYERS))
        self.assertTrue(all(state[name] <= phb.DEFAULT_TARGETS[name] for name in phb.LAYERS))

    def test_state_roundtrip_per_user(self):
        from voidai import phb
        with patched_env(VOIDAI_HOME=self.home):
            phb.save_state({"intent": 0.9}, "state-user")
            self.assertAlmostEqual(phb.load_state("state-user")["intent"], 0.9)
            self.assertAlmostEqual(phb.load_state("other-user")["intent"], 0.7)


class ChatCommandTests(BaseCase):
    def test_sync_and_recap(self):
        from voidai import chat

        class Stub:
            model = "stub"
            def chat(self, messages, **kwargs):
                return "First sentence. Second sentence."

        with patched_env(VOIDAI_HOME=self.home):
            reply = chat.answer(user_id="recap-user", user_text="hello", client=Stub())
            self.assertIn("First sentence", reply)
            self.assertEqual(
                chat.answer(user_id="recap-user", user_text="@recap", client=Stub()),
                "Recap: First sentence.",
            )
            sync_reply = chat.answer(user_id="recap-user", user_text="@sync", client=Stub())
            self.assertIn("Synced.", sync_reply)
            self.assertNotIn("coherence", sync_reply.lower())
            from voidai import phb
            self.assertGreater(
                phb.load_state("recap-user")["narrative"],
                phb.DEFAULT_STATE["narrative"],
            )

    def test_state_detail_is_injected_only_on_explicit_query(self):
        from voidai import chat

        class Capture:
            model = "stub"
            def __init__(self):
                self.messages = []
            def chat(self, messages, **kwargs):
                self.messages = messages
                return "ok"

        with patched_env(VOIDAI_HOME=self.home):
            normal = Capture()
            chat.answer(user_id="detail-chat", user_text="hello", client=normal)
            normal_text = "\n".join(str(m.get("content", "")) for m in normal.messages)
            self.assertNotIn("ALICE INTERNAL STATE", normal_text)

            capture = Capture()
            chat.answer(
                user_id="detail-chat",
                user_text="what are your thresholds, voxel values, and detrium decay?",
                client=capture,
            )
            combined = "\n".join(str(m.get("content", "")) for m in capture.messages)
            self.assertIn("ALICE INTERNAL STATE", combined)
            self.assertIn("veil_threshold=0.58", combined)
            self.assertIn("temporal_decay=0.82", combined)
            self.assertIn("Detrium-style decay", combined)
            self.assertIn("Voxels:", combined)
            self.assertIn("Coherence persistence:", combined)

    def test_predict_command_uses_prediction_mode(self):
        from voidai import chat

        class RecordingStub:
            model = "stub"
            def __init__(self):
                self.calls = []
            def chat(self, messages, **kwargs):
                self.calls.append(messages)
                return "Forecast."

        with patched_env(VOIDAI_HOME=self.home):
            stub = RecordingStub()
            self.assertEqual(
                chat.answer(user_id="future-user", user_text="@future", client=stub),
                "Forecast.",
            )
            self.assertIn("PREDICTION MODE", stub.calls[0][0]["content"])
            self.assertIn("Forecast: the future of AI", stub.calls[0][-1]["content"])

            stub2 = RecordingStub()
            chat.answer(user_id="future-user", user_text="@predict quantum computing", client=stub2)
            self.assertIn("Forecast: quantum computing", stub2.calls[0][-1]["content"])


class ConfigTests(BaseCase):
    def test_sanitize_user(self):
        from voidai import config
        self.assertEqual(config.sanitize_user("../../etc/passwd"), "etc-passwd")
        fallback = config.sanitize_user("")
        self.assertTrue(fallback)
        self.assertNotIn("/", fallback)
        self.assertNotIn("..", fallback)

    def test_openrouter_default_model_is_namespaced(self):
        from voidai import config
        with patched_env(
            OPENAI_API_KEY=None, OPENROUTER_API_KEY="or-key",
            OPENAI_BASE_URL=None, VOIDAI_BASE_URL=None,
            OPENAI_MODEL=None, VOIDAI_MODEL=None,
            VOIDAI_CONFIG=os.path.join(self.home, "missing-config.json"),
        ):
            self.assertEqual(config.base_url(), "https://openrouter.ai/api/v1")
            self.assertEqual(config.model(), "openai/gpt-4o-mini")

    def test_redacts_provider_key_shapes(self):
        from voidai import config
        text = config.redact(
            "gsk_" + "a" * 24 + " hf_" + "b" * 24 + " github_pat_" + "c" * 30
        )
        self.assertNotIn("gsk_aaaaaaaa", text)
        self.assertNotIn("hf_bbbbbbbb", text)
        self.assertNotIn("github_pat_cccc", text)
        self.assertIn("[redacted", text)

    def test_redacts_secret_values_and_urls(self):
        from voidai import config
        with patched_env(OPENAI_API_KEY="unit-test-key-123456789"):
            text = config.redact(
                "key unit-test-key-123456789 at https://example.test?key=abc123456789 "
                "Bearer abcdefghijklmnop"
            )
        self.assertNotIn("unit-test-key-123456789", text)
        self.assertNotIn("abc123456789", text)
        self.assertNotIn("abcdefghijklmnop", text)
        self.assertGreaterEqual(text.count("[redacted]"), 3)

    def test_memory_is_per_user(self):
        from voidai import memory_mesh
        with patched_env(VOIDAI_HOME=self.home):
            memory_mesh.store_fragment("code", "alice snippet", user="alice")
            memory_mesh.store_fragment("code", "bob snippet", user="bob")
            self.assertEqual([f["text"] for f in memory_mesh.recall("code", user="alice")], ["alice snippet"])
            self.assertEqual([f["text"] for f in memory_mesh.recall("code", user="bob")], ["bob snippet"])


class CLITests(BaseCase):
    def test_one_shot(self):
        result = self.cli("--user", "oneshot", "hello there")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "ECHO: hello there")

    def test_json_output(self):
        result = self.cli("--user", "jsonuser", "--json", "hi")
        self.assertEqual(result.returncode, 0, result.stderr)
        data = json.loads(result.stdout)
        self.assertEqual(data["reply"], "ECHO: hi")
        self.assertEqual(data["user"], "jsonuser")
        self.assertEqual(data["mode"], "fast")

    def test_local_command_without_key(self):
        result = self.cli("--user", "nokey", "@help", env={"OPENAI_API_KEY": None})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("VOIDAI help", result.stdout)

    def test_local_endpoint_without_key(self):
        result = self.cli("--user", "localmodel", "hello local", env={"OPENAI_API_KEY": None})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "ECHO: hello local")

    def test_missing_key_fails_cleanly(self):
        result = self.cli("--user", "nokey", "hi",
                          env={"OPENAI_API_KEY": None,
                               "OPENAI_BASE_URL": "https://api.openai.com/v1"})
        self.assertEqual(result.returncode, 3)
        self.assertIn("No API key", result.stderr)

    def test_print_system_without_key(self):
        result = self.cli("--print-system", env={"OPENAI_API_KEY": None})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PHB BASIS", result.stdout)

    def test_predict_system_prompt(self):
        result = self.cli("--mode", "predict", "--print-system",
                          env={"OPENAI_API_KEY": None})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PREDICTION MODE", result.stdout)
        self.assertIn("rigor + curiosity", result.stdout)

    def test_protein_system_prompt(self):
        result = self.cli("--mode", "protein", "--print-system",
                          env={"OPENAI_API_KEY": None})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PROTEIN MODE", result.stdout)
        self.assertIn("benign, non-pathogenic", result.stdout)
        self.assertIn("rigor + curiosity", result.stdout)

    def test_message_too_long(self):
        result = self.cli("--user", "longuser", "x" * 33000)
        self.assertEqual(result.returncode, 2)
        self.assertIn("too long", result.stderr)

    def test_user_isolation(self):
        self.assertEqual(self.cli("--user", "alice", "remember this").returncode, 0)
        alice = self.cli("--user", "alice", "@memory")
        bob = self.cli("--user", "bob", "@memory")
        self.assertIn("Memory for alice", alice.stdout)
        self.assertIn("general", alice.stdout)
        self.assertIn("No memory stored yet", bob.stdout)

    def test_phb_prompt_and_history_are_sent(self):
        marker = "history-marker-12345"
        self.assertEqual(self.cli("--user", "histuser", "first turn").returncode, 0)
        result = self.cli("--user", "histuser", marker)
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = FakeOpenAI.requests[-1]
        self.assertEqual(payload["max_tokens"], 4096)
        self.assertIn("PHB BASIS", payload["messages"][0]["content"])
        roles = [m["role"] for m in payload["messages"]]
        self.assertEqual(roles[:2], ["system", "system"])
        self.assertEqual(roles[-2:], ["assistant", "user"])
        self.assertEqual(payload["messages"][-2]["content"], "ECHO: first turn")
        self.assertEqual(payload["messages"][-1]["content"], marker)

    def test_no_memory_flag(self):
        self.assertEqual(self.cli("--user", "nomem", "alpha").returncode, 0)
        result = self.cli("--user", "nomem", "--no-memory", "beta")
        self.assertEqual(result.returncode, 0, result.stderr)
        payload = FakeOpenAI.requests[-1]
        self.assertEqual(payload["messages"][-1]["content"], "beta")
        self.assertEqual([m["role"] for m in payload["messages"][:2]], ["system", "system"])

    def test_repl_local_commands_and_history(self):
        script = "\n".join([
            "@help",
            "@state",
            "@memory",
            "@mode builder",
            "hello from repl",
            "@history",
            "@quit",
            "",
        ])
        result = self.cli("--user", "repluser", input_text=script)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("VOIDAI help", result.stdout)
        self.assertIn("PHB layers", result.stdout)
        self.assertIn("mode set to builder", result.stdout)
        self.assertIn("ECHO: hello from repl", result.stdout)
        self.assertIn("assistant: ECHO: hello from repl", result.stdout)
        path = os.path.join(self.home, "users", "repluser", "history.json")
        with open(path, "r", encoding="utf-8") as handle:
            saved = json.load(handle)
        self.assertEqual(saved[-2]["content"], "hello from repl")
        self.assertEqual(saved[-1]["content"], "ECHO: hello from repl")
        if os.name != "nt":
            self.assertEqual(os.stat(path).st_mode & 0o777, 0o600)
            self.assertEqual(os.stat(os.path.dirname(path)).st_mode & 0o777, 0o700)

    def test_phb_state_tolerates_malformed_values(self):
        from tempfile import TemporaryDirectory
        from voidai import config, phb
        with TemporaryDirectory() as directory:
            old_home = os.environ.get("VOIDAI_HOME")
            os.environ["VOIDAI_HOME"] = directory
            try:
                path = config.state_path("tester")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text('{"coherence": null, "intent": "bad"}', encoding="utf-8")
                state = phb.load_state("tester")
            finally:
                if old_home is None:
                    os.environ.pop("VOIDAI_HOME", None)
                else:
                    os.environ["VOIDAI_HOME"] = old_home
        self.assertEqual(state["coherence"], phb.DEFAULT_STATE["coherence"])
        self.assertEqual(state["intent"], phb.DEFAULT_STATE["intent"])

    def test_memory_state_tolerates_malformed_integers(self):
        from tempfile import TemporaryDirectory
        from voidai import consciousness, nora
        with TemporaryDirectory() as directory:
            old_home = os.environ.get("VOIDAI_HOME")
            os.environ["VOIDAI_HOME"] = directory
            try:
                nora_path = nora._path("tester")
                nora_path.parent.mkdir(parents=True, exist_ok=True)
                nora_path.write_text(
                    '{"checkins": [], "tone_history": [{"tone": "warm", "ts": []}]}',
                    encoding="utf-8",
                )
                c_path = consciousness._path("tester")
                c_path.parent.mkdir(parents=True, exist_ok=True)
                c_path.write_text(
                    '{"cycle": [], "narrative": [{"cycle": [], "text": "x", "ts": []}]}',
                    encoding="utf-8",
                )
                nora_state = nora.load("tester")
                c_state = consciousness.load("tester")
            finally:
                if old_home is None:
                    os.environ.pop("VOIDAI_HOME", None)
                else:
                    os.environ["VOIDAI_HOME"] = old_home
        self.assertEqual(nora_state["checkins"], 0)
        self.assertEqual(nora_state["tone_history"][0]["ts"], 0)
        self.assertEqual(c_state["cycle"], 0)
        self.assertEqual(c_state["narrative"][0]["ts"], 0)

    def test_loaded_history_redacts_known_secret(self):
        directory = os.path.join(self.home, "users", "legacyhist")
        os.makedirs(directory, exist_ok=True)
        path = os.path.join(directory, "history.json")
        with open(path, "w", encoding="utf-8") as handle:
            json.dump([
                {"role": "user", "content": "token stt-secret-12345"},
                {"role": "assistant", "content": "ack"},
            ], handle)
        result = self.cli("--user", "legacyhist", input_text="@history\n@quit\n",
                          env={"VOIDAI_STT_TOKEN": "stt-secret-12345"})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("stt-secret-12345", result.stdout)
        self.assertIn("[redacted]", result.stdout)

    def test_builder_mode_alias(self):
        result = self.cli("--user", "builderalias", "@builder build a bounded wave")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), "ECHO: build a bounded wave")
        payload = FakeOpenAI.requests[-1]
        self.assertIn("BUILDER MODE", payload["messages"][0]["content"])
        self.assertEqual(payload["messages"][-1]["content"], "build a bounded wave")

    def test_help_lists_builder(self):
        result = self.cli("--user", "helpbuilder", "@help", env={"OPENAI_API_KEY": None})
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("builder", result.stdout)
        self.assertIn("@history", result.stdout)


class ServerTests(BaseCase):
    def setUp(self):
        from voidai.server import create_server
        self.env = patched_env(
            VOIDAI_HOME=self.home,
            OPENAI_API_KEY="k",
            OPENAI_BASE_URL=self.base_url,
        )
        self.env.__enter__()
        self.srv = create_server("127.0.0.1", 0)
        self.port = self.srv.server_address[1]
        self.thread = threading.Thread(target=self.srv.serve_forever, daemon=True)
        self.thread.start()

    def tearDown(self):
        self.srv.shutdown()
        self.srv.server_close()
        self.env.__exit__(None, None, None)

    def call(self, method, path, body=None, raw=None, headers=None):
        data = raw if raw is not None else (json.dumps(body).encode() if body is not None else None)
        request = urllib.request.Request(
            "http://127.0.0.1:%d%s" % (self.port, path),
            data=data,
            method=method,
            headers={"Content-Type": "application/json", **(headers or {})},
        )
        try:
            with urllib.request.urlopen(request, timeout=15) as response:
                return response.status, dict(response.headers), response.read().decode()
        except urllib.error.HTTPError as exc:
            return exc.code, dict(exc.headers), exc.read().decode()

    def test_health(self):
        status, headers, body = self.call("GET", "/health")
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), "*")
        data = json.loads(body)
        self.assertEqual(data["persona"], "phb-human-agent-v2")
        self.assertTrue(data["llm"]["key_set"])

    def test_agents(self):
        status, _, body = self.call("GET", "/api/agents")
        self.assertEqual(status, 200)
        self.assertEqual(sorted(json.loads(body)["agents"]),
                         ["phb-sync", "void-builder", "void-identity", "void-research"])

    def test_chat_and_memory(self):
        history = [{"role": "user", "content": "earlier"}, {"role": "assistant", "content": "ECHO: earlier"}]
        status, headers, body = self.call("POST", "/api/chat",
                                          {"message": "server hello", "user_id": "carol",
                                           "history": history})
        self.assertEqual(status, 200)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), "*")
        data = json.loads(body)
        self.assertEqual(data["response"], "ECHO: server hello")
        self.assertEqual(data["user_id"], "carol")
        self.assertEqual(data["history"][-1]["content"], "ECHO: server hello")
        self.assertEqual(data["history"][-2]["content"], "server hello")
        status, _, body = self.call("GET", "/api/memory?user=carol")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["memory"].get("general"), 1)
        status, _, body = self.call("GET", "/api/history?user=ghost")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["history"], [])

    def test_agent_chat(self):
        status, _, body = self.call("POST", "/api/chat",
                                    {"message": "agent hello", "agent_id": "void-builder"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["response"], "ECHO: agent hello")
        payload = FakeOpenAI.requests[-1]
        self.assertIn("technical build agent", payload["messages"][0]["content"])

    def test_validation(self):
        self.assertEqual(self.call("POST", "/api/chat", {"message": ""})[0], 400)
        self.assertEqual(self.call("POST", "/api/chat", {"message": "x", "mode": "nope"})[0], 400)
        self.assertEqual(self.call("POST", "/api/chat", raw=b"{bad json")[0], 400)
        self.assertEqual(self.call("POST", "/api/chat", {"message": "x", "agent_id": "nope"})[0], 404)
        self.assertEqual(self.call("POST", "/api/chat", {"message": "x", "model": "error-model"})[0], 502)
        self.assertEqual(self.call("POST", "/api/chat",
                                    {"message": "x", "base_url": "https://evil.example/v1"})[0], 400)
        self.assertEqual(self.call("GET", "/nope")[0], 404)

    def test_options(self):
        status, headers, _ = self.call("OPTIONS", "/api/chat")
        self.assertEqual(status, 204)
        self.assertEqual(headers.get("Access-Control-Allow-Origin"), "*")

    def test_scan_and_scan_notes(self):
        status, _, body = self.call("GET", "/scan?topic=geometry")
        self.assertEqual(status, 200)
        data = json.loads(body)
        self.assertEqual(data["scan"]["geometry"]["count"], 24)
        self.assertEqual(data["scan"]["schumann"]["fundamental_hz"], 7.83)
        self.assertIn("geometry", data["context"])

        headers = {"X-VOIDAI-USER": "scan-server"}
        status, _, body = self.call("POST", "/scan/notes", {
            "action": "add", "title": "Server note", "body": "A bounded local note.",
            "category": "science", "user_id": "scan-server",
        })
        self.assertEqual(status, 200, body)
        note = json.loads(body)["note"]
        status, _, body = self.call("GET", "/scan/notes?query=Server", headers=headers)
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["count"], 1)
        status, _, body = self.call("POST", "/scan/notes", {
            "action": "remove", "id": note["id"], "user_id": "scan-server",
        })
        self.assertEqual(status, 200)
        self.assertTrue(json.loads(body)["ok"])

    def test_tool(self):
        status, _, body = self.call("POST", "/api/tool",
                                    {"tool_name": "run_router", "args": {"mode": "sync"}})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(body)["result"]["status"], "online")
        status, _, body = self.call("POST", "/api/tool", {"tool_name": "../etc/passwd"})
        self.assertEqual(status, 200)
        self.assertIn("invalid tool name", json.loads(body)["result"]["error"])

    def test_optional_token(self):
        with patched_env(VOIDAI_SERVER_TOKEN="secret"):
            self.assertEqual(self.call("GET", "/api/agents")[0], 401)
            self.assertEqual(self.call("GET", "/api/agents",
                                       headers={"Authorization": "Bearer wrong"})[0], 401)
            self.assertEqual(self.call("POST", "/api/chat", {"message": "x"})[0], 401)
            self.assertEqual(self.call("GET", "/health")[0], 200)
            status, _, _ = self.call("GET", "/api/agents",
                                     headers={"Authorization": "Bearer secret"})
            self.assertEqual(status, 200)
            status, _, _ = self.call("POST", "/api/chat", {"message": "token hello"},
                                     headers={"X-VOIDAI-TOKEN": "secret"})
            self.assertEqual(status, 200)

            status, _, _ = self.call("POST", "/api/chat", {"message": "bearer hello"},
                                     headers={"Authorization": "Bearer secret"})
            self.assertEqual(status, 200)
            self.assertEqual(FakeOpenAI.auth_headers[-1], "Bearer k")


class MemoryIdentityTests(unittest.TestCase):
    """Guard the client identity and restore paths that keep memory per user."""

    def test_worker_scopes_phb_memory_to_authenticated_user(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("const memoryEnabled = !!authUser;", worker)
        self.assertIn("const memoryUserId = memoryEnabled ? authUser.id : 'guest';", worker)
        self.assertIn("const memoryEnv = memoryEnabled ? requestEnv : env;", worker)
        self.assertIn("runReflectionPass(userText, assistantText, memoryUserId, memoryEnv", worker)
        self.assertIn("saveMindState(updated, memoryEnv, memoryUserId)", worker)
        self.assertNotIn("safeUserId(body.user_id", worker)
        for hardcoded in ("loadMindState(env, 'jacob')", "loadRecentReflections(env, 'jacob')",
                          "loadIntentState('jacob', env)", "loadSelfNarrative(env, 'jacob')",
                          "loadWorkingMemory(env, 'jacob')"):
            self.assertNotIn(hardcoded, worker)

    def test_worker_uses_constant_time_gate_comparison(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("function timingSafeEqual(a, b)", worker)
        self.assertIn("function keyConfigured(configured)", worker)
        self.assertIn("keyConfigured(env.VOIDAI) && timingSafeEqual(key, env.VOIDAI)", worker)
        self.assertNotIn("key === env.VOIDAI", worker)
        self.assertNotIn("!== env.VOIDAI", worker)

    def test_worker_validates_supabase_jwt_and_ignores_body_identity(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("async function authenticateUser(request, env)", worker)
        self.assertIn("/auth/v1/user", worker)
        self.assertIn("SUPABASE_TOKEN", worker)
        for route in ("/conversations/list", "/conversations/save",
                      "/conversations/save-all", "/conversations/delete"):
            self.assertIn(route, worker)
        self.assertNotIn("const uid = safeUserId(cbody && cbody.user_id);", worker)
        self.assertIn("const uid = authUser.id;", worker)

    def test_web_client_sends_user_and_restores_session(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        self.assertIn("user_id: currentUserId()", html)
        self.assertIn("window.voidaiAdoptAccount", html)
        self.assertIn("voidaiWorkerHeaders", html)
        self.assertIn("voidaiAccessToken", html)
        android = open(os.path.join(ROOT, "android-app", "app", "src", "main", "java",
                                    "com", "voidai", "app", "MainActivity.kt"),
                       encoding="utf-8").read()
        self.assertIn("private fun restoreSignedInState()", android)
        self.assertIn("override fun onResume()", android)
        self.assertIn("fun getAccessToken(): String", android)
        self.assertIn("currentSessionOrNull()?.accessToken", android)

    def test_ios_keeps_session_and_web_storage(self):
        root = os.path.join(ROOT, "ios-app", "VOIDAI")
        auth = open(os.path.join(root, "AuthManager.swift"), encoding="utf-8").read()
        view = open(os.path.join(root, "ViewController.swift"), encoding="utf-8").read()
        self.assertIn("grant_type=pkce", auth)
        self.assertIn("kSecClassGenericPassword", auth)
        self.assertIn("refreshIfNeeded", auth)
        self.assertIn("grant_type=refresh_token", auth)
        self.assertIn("config.websiteDataStore = .default()", view)
        self.assertIn("appDidBecomeActive", view)
        self.assertIn("window.voidaiAccessToken", view)


class ConversationHistorySyncTests(unittest.TestCase):
    """Guard long history and signed-in cross-device thread storage."""

    def test_worker_accepts_longer_chat_context(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("const MAX_MESSAGES = 2000;", worker)
        self.assertIn("const MAX_CHARS = 2000000;", worker)
        self.assertIn("const MAX_TOTAL_CHARS = 60000;", worker)
        self.assertIn("const VOIDAI_CHUNK_THRESHOLD = 50000;", worker)
        self.assertIn("const VOIDAI_CHUNK_MAX = 380000;", worker)
        self.assertIn("fallback_chunks", worker)
        self.assertIn("function extractiveChunkSummary", worker)
        self.assertNotIn("local extractive summary", worker)
        self.assertIn("Answer naturally, as a normal assistant", worker)
        self.assertIn("Never output part headers", worker)
        self.assertNotIn("could not be summarized", worker)

    def test_worker_has_openrouter_fallback_for_all_modes(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("callOpenRouterFallback", worker)
        self.assertIn("OPENROUTER_FALLBACK_MODEL", worker)
        self.assertIn("nvidia/nemotron-3.5-lightning:free", worker)

    def test_phb_core_is_uplinked_to_all_surfaces(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        app = open(os.path.join(ROOT, "android-app", "app", "src", "main", "assets", "index.html"),
                   encoding="utf-8").read()
        phb = open(os.path.join(ROOT, "python-src", "voidai", "phb.py"),
                   encoding="utf-8").read()
        for text in (worker, app, phb):
            self.assertIn("PHB CORE", text)
            self.assertIn("Vortex", text)
        self.assertIn("function botSystem(b)", app)
        self.assertIn("PHB CORE", app[app.index("function botSystem(b)"):app.index("function postJson", app.index("function botSystem(b)"))])
        self.assertIn("vortexPromptBlock(userText", worker)

    def test_worker_has_live_model_fallback_and_forecast_fallback(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertNotIn("llama-3.3-70b-versatile", worker)
        self.assertIn("localForecastResult", worker)
        self.assertIn("predictBrief", worker)
        self.assertIn("VOIDAI structured forecast", worker)
        self.assertIn("Math.min(deadline, Date.now() + 12000)", worker)

    def test_worker_has_local_chat_fallback_and_provider_probe(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        app = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                "assets", "index.html"), encoding="utf-8").read()
        self.assertIn("localChatFallbackResult", worker)
        self.assertIn("leanGroqResult", worker)
        self.assertIn("LEAN_MODE_UNTIL", worker)
        self.assertIn("voidai-local", worker)
        self.assertIn("provider: 'local-fallback'", worker)
        self.assertIn("alive|life", worker)
        self.assertIn("/diagnose/providers", worker)
        self.assertIn("probeWorkersModels", worker)
        self.assertNotIn("llama-3.1-8b-instant", worker)
        self.assertIn("network error — the Worker did not answer", app)
        self.assertIn("local PHB tools still work", app)

    def test_worker_keyless_search_and_own_model_are_enabled(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("function searchProviders(env)", worker)
        self.assertIn("search_providers: searchProviders(env)", worker)
        self.assertIn("} else if (liveRe.test(userText)) {", worker)
        self.assertNotIn("liveRe.test(userText) && env.TAVILY_API_KEY", worker)
        self.assertIn("headers['X-VOID-KEY'] = env.OWN_MODEL_KEY", worker)

    def test_worker_has_physics_and_medical_routes(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("pathname === '/physics'", worker)
        self.assertIn("pathname === '/medical/triage'", worker)
        self.assertIn("function solvePhysics(", worker)
        self.assertIn("function triageMedical(", worker)
        self.assertIn("Not medical advice or diagnosis", worker)
        self.assertIn("physics: true", worker)
        self.assertIn("medical: 'triage_only'", worker)

    def test_mobile_ui_has_full_power_control(self):
        app = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                "assets", "index.html"), encoding="utf-8").read()
        self.assertIn('data-va-action="fullpower"', app)
        self.assertIn("function toggleFullPower(", app)
        self.assertIn("window.voidaiLiveVoice = on", app)

    def test_worker_health_route_has_cors(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("pathname === '/health'", worker)
        self.assertIn("return json({\n        status: 'ok'", worker)
        self.assertNotIn("return Response.json({\n        status: 'ok'", worker)

    def test_client_has_xhr_fallback_and_network_retry(self):
        app = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                "assets", "index.html"), encoding="utf-8").read()
        self.assertIn("function xhrPost(", app)
        self.assertIn("function xhrRequest(", app)
        self.assertIn("function voidaiWorkerFetch(", app)
        self.assertIn("window.voidaiWorkerFetch = voidaiWorkerFetch", app)
        self.assertIn("function sendChatRequest(", app)
        self.assertIn("xhr.open('POST', url, true)", app)
        self.assertIn("xhr.onerror = function() { reject(new TypeError('Failed to fetch')); }", app)
        self.assertIn("xhr.responseType = responseType", app)
        self.assertIn("return xhrRequest(url, opts, timeoutMs, responseKind);", app)
        self.assertIn("network blip · retrying…", app)
        self.assertIn("var MAX_REQUEST_CHARS = 500000;", app)
        self.assertIn("body = JSON.stringify({", app)

    def test_astra_package_and_supabase_sync(self):
        astra = os.path.join(ROOT, "astra")
        self.assertTrue(os.path.isdir(astra))
        modelfile = open(os.path.join(astra, "Modelfile"), encoding="utf-8").read()
        self.assertIn("FROM qwen3:8b", modelfile)
        self.assertIn("VOIDAI Astra", modelfile)
        readme = open(os.path.join(astra, "README.md"), encoding="utf-8").read()
        self.assertIn("not a copy of GPT-6 Astra", readme)
        self.assertIn("Qwen/Qwen3-8B", readme)
        schema = open(os.path.join(ROOT, "supabase", "schema.sql"), encoding="utf-8").read()
        self.assertIn("create table if not exists public.voidai_reflections", schema)
        self.assertIn("create table if not exists public.voidai_models", schema)
        self.assertIn("voidai-astra", schema)
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"), encoding="utf-8").read()
        self.assertIn("loadModelRegistry", worker)
        self.assertIn("resolveOwnModel", worker)
        self.assertIn("/sync/status", worker)
        self.assertIn("WORKER_VERSION = '3.8.50'", worker)
        self.assertIn('/cloud/status', worker)
        self.assertIn('/cloud/build', worker)
        self.assertIn('/connections/status', worker)
        self.assertIn('/connections/probe', worker)
        self.assertIn('/connections/link', worker)
        self.assertIn("model: 'build-astra.yml'", worker)
        self.assertIn("cloudModelConfigured", worker)
        self.assertIn("CLOUD_MODEL_BUILD", worker)

    def test_shared_ui_has_offline_local_mode(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        self.assertIn("function localOfflineAnswer(", html)
        self.assertIn("VOIDAI offline local mode", html)
        self.assertIn("var offline = localOfflineAnswer(naturalText, requestedMode);", html)
        self.assertIn("status('local mode')", html)

    def test_worker_supports_own_openai_compatible_model(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("async function callOwnModel(", worker)
        self.assertIn("env.OWN_MODEL_URL", worker)
        self.assertIn("env.OWN_MODEL_KEY", worker)
        self.assertIn("out.push('voidai-own')", worker)
        self.assertIn("env.OWN_MODEL_PRIMARY === '1'", worker)
        self.assertIn("/v1/chat/completions", worker)
        self.assertIn("'OWN_MODEL_KEY'", worker)

    def test_own_model_plan_and_training_scaffold_exist(self):
        plan = open(os.path.join(ROOT, "docs", "OWN_MODEL.md"),
                    encoding="utf-8").read()
        self.assertIn("Qwen3-8B", plan)
        self.assertIn("LiteRT-LM", plan)
        self.assertIn("Gemma 4 E2B", plan)
        self.assertIn("QLoRA", plan)
        for name in ("build_dataset.py", "train_qlora.py", "eval_local.py",
                     "eval_prompts.jsonl", "README.md"):
            self.assertTrue(os.path.exists(os.path.join(ROOT, "training", name)), name)

    def test_worker_has_pollinations_last_resort_and_local_small_talk(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("async function callPollinationsText(", worker)
        self.assertIn("https://text.pollinations.ai/openai", worker)
        self.assertIn("POLLINATIONS_API_KEY", worker)
        self.assertIn("out.push('pollinations')", worker)
        self.assertIn("function localSmallTalkAnswer(", worker)
        self.assertIn("I’m running steady.", worker)
        self.assertIn("const math = t.match(", worker)

    def test_worker_answers_self_model_questions_deterministically(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("wantsSelfModel", worker)
        self.assertIn("function userIntentText(", worker)
        self.assertIn("const userText = userIntentText(lastUser", worker)
        self.assertIn("I do not have consciousness or feelings", worker)
        self.assertIn("phase ← (phase + frequency × dt) mod 1", worker)
        self.assertIn("Thickness = max", worker.replace("thickness = max", "Thickness = max"))
        self.assertIn("Voxels", worker)

    def test_worker_and_client_use_grok_style_voice(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        client = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                   "assets", "index.html"), encoding="utf-8").read()
        self.assertIn("GROK-LIKE STYLE", worker)
        self.assertIn("Never use canned refusals", worker)
        self.assertIn("Logic-first voice", client)
        self.assertIn("LOGIC-style VOIDAI BOT teammate", client)
        self.assertIn("Answer first", client)

    def test_worker_allows_benign_religious_and_metaphysical_questions(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("RELIGION, METAPHYSICS, AND UNVERIFIABLE QUESTIONS", worker)
        self.assertIn("Do not answer these topics with a canned refusal.", worker)
        self.assertIn("no empirical method can locate him", worker)
        self.assertIn("MEDICAL, DISEASE, AND TREATMENT QUESTIONS", worker)
        self.assertIn("Multiple sclerosis has no established cure", worker)
        self.assertIn("symbolic software metrics", worker)

    def test_worker_compacts_groq_requests_to_tpm_budget(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("const GROQ_TPM_LIMITS", worker)
        self.assertIn("'openai/gpt-oss-20b': 8000", worker)
        self.assertIn("function compactMessagesForTokens", worker)
        self.assertIn("function prepareGroqRequest", worker)
        self.assertIn("function isTokenLimitError", worker)
        self.assertIn("if (!result || result.ok !== false) return false;", worker)
        self.assertIn("!resultHasContent && result && (result.status === 413", worker)
        self.assertIn("compactRatio: 0.5", worker)
        self.assertIn("request_too_large", worker)

    def test_worker_forgets_unresolved_questions_on_request(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("function wantsUnresolvedForgotten", worker)
        self.assertIn("function stripUnresolvedQuestions", worker)
        self.assertIn("FORGET UNRESOLVED QUESTIONS", worker)
        self.assertIn("Omit every unresolved, open, pending, or outstanding question.", worker)
        start = worker.index("function userIntentText(")
        end = worker.index("function compressHistory(messages, budget)", start)
        harness = worker[start:end] + r"""
var stripped = stripUnresolvedQuestions(
  "Intro\nUnresolved question: revisit item 3?\ncontinuation\n\nNext section"
);
var out = {
  direct: wantsUnresolvedForgotten([{role: 'user', content: 'forget unresolved questions'}]),
  longAgo: wantsUnresolvedForgotten([{role: 'user', content: 'stop asking questions'}, {role: 'assistant', content: 'ok'}, {role: 'user', content: 'now do something else'}]),
  ordinary: wantsUnresolvedForgotten([{role: 'user', content: 'what is the weather'}]),
  stripped: stripped
};
process.stdout.write(JSON.stringify(out));
"""
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
            fh.write(harness)
            path = fh.name
        try:
            result = subprocess.run([node, path], check=True, text=True,
                                    capture_output=True)
            data = json.loads(result.stdout)
        finally:
            os.unlink(path)
        self.assertTrue(data["direct"])
        self.assertTrue(data["longAgo"])
        self.assertFalse(data["ordinary"])
        self.assertNotIn("Unresolved", data["stripped"])
        self.assertNotIn("continuation", data["stripped"])
        self.assertIn("Next section", data["stripped"])

    def test_worker_has_scoped_conversation_archive(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        for route in ("/conversations/list", "/conversations/save",
                      "/conversations/save-all", "/conversations/delete"):
            self.assertIn(route, worker)
        self.assertIn("conversationArchiveScope", worker)
        self.assertIn("CONVERSATION_KIND_PREFIX", worker)
        self.assertIn("normalizeArchivedConversation", worker)
        self.assertIn("listArchivedConversations", worker)
        self.assertIn("deleteArchivedConversation", worker)
        self.assertIn("conversation_sync: true", worker)

    def test_client_restores_and_syncs_full_threads(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        self.assertIn("var HISTORY_TURNS = 1000;", html)
        self.assertIn("var MAX_RESTORE_MSGS = 1000;", html)
        self.assertIn("window.voidaiPullCloud", html)
        self.assertIn("voidaiCloudQueue", html)
        self.assertIn("voidaiMergeCloud", html)
        self.assertIn("voidaiMergeCloud(remote)", html)
        self.assertIn("/conversations/save-all", html)
        self.assertIn("voidai-sync-status", html)
        self.assertIn("voidaiCloudDelete", html)
        self.assertIn("voidai_deleted_convs", html)
        self.assertIn("currentUserId: currentUserId", html)
        self.assertIn("window.voidaiPullCloud();", html)
        self.assertIn("var previous = 'guest';", html)
        self.assertIn("localStorage.setItem('voidai_owner', 'guest')", html)
        self.assertIn("var MAX_SEND_CHARS = 200000;", html)
        self.assertIn("var MAX_REQUEST_CHARS = 500000;", html)
        self.assertIn("fitWireMessages(history.filter", html)
        self.assertIn("if (res.status === 204 || res.status === 205) return { ok: true, empty: true };", html)

    def test_archive_storage_is_bounded_and_deletes_are_batched(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        self.assertIn("pruneArchivedConversations", worker)
        self.assertIn("weight=is.null", worker)
        self.assertIn("bulkInsertArchivedConversations", worker)
        self.assertIn("deleteArchivedConversations", worker)
        self.assertIn("ids: voidaiDeleted.slice(0, 200)", html)
        self.assertIn("delete voidaiCloudDirty[id]", html)
        self.assertIn("AbortController", html)
        self.assertIn("voidaiCloudDelete(clearedId)", html)
        self.assertIn("slice(-100).map", html)
        self.assertIn("compactSource = snapshot.slice(0, 20)", html)
        self.assertIn("compactSource.push(active)", html)


class SecurityHardeningTests(unittest.TestCase):
    """Regression guards for the security review surfaces."""

    def test_android_blocks_remote_pages_and_backup(self):
        root = os.path.join(ROOT, "android-app", "app", "src", "main")
        manifest = open(os.path.join(root, "AndroidManifest.xml"), encoding="utf-8").read()
        activity = open(os.path.join(root, "java", "com", "voidai", "app", "MainActivity.kt"),
                        encoding="utf-8").read()
        self.assertIn('android:allowBackup="false"', manifest)
        self.assertIn("allowUniversalAccessFromFileURLs = false", activity)
        self.assertIn("allowFileAccessFromFileURLs = false", activity)
        self.assertIn("shouldOverrideUrlLoading", activity)
        self.assertIn("WebResourceRequest", activity)
        self.assertIn("flowType = FlowType.PKCE", activity)
        self.assertIn('if (scheme == "blob") return false', activity)
        self.assertIn("SAFE_DATA_IMAGE", activity)
        self.assertNotIn("allowUniversalAccessFromFileURLs = true", activity)
        self.assertNotIn("sessionFromUrl", activity)

    def test_ios_rejects_unsigned_callbacks_and_remote_navigation(self):
        root = os.path.join(ROOT, "ios-app", "VOIDAI")
        auth = open(os.path.join(root, "AuthManager.swift"), encoding="utf-8").read()
        view = open(os.path.join(root, "ViewController.swift"), encoding="utf-8").read()
        self.assertIn('params["state"] == expected', auth)
        self.assertIn('params["code"]', auth)
        self.assertNotIn("importSession(params", auth)
        self.assertIn("decidePolicyFor navigationAction", view)
        self.assertIn("UIApplication.shared.open", view)
        self.assertIn("shouldPerformDownload", view)
        self.assertIn("data:image/png", view)

    def test_worker_provider_resilience_covers_all_modes(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        for marker in (
            "fetchWithTimeout", "Retry-After", "RETRYABLE_PROVIDER_STATUS",
            "providerFallbacks", "FAST_MODEL", "openai/gpt-oss-120b",
            "mode:protein", "mode:builder", "X-VOIDAI-Provider",
            "const defaultModel = mode === 'fast' ? fastModel : DEFAULT_MODEL;",
            "if (liveRe.test(userText) && !weatherRe.test(userText)) return 'research';",
        ):
            self.assertIn(marker, worker)
        self.assertIn("fallback: providerFallbacks(env).join(', ') || 'none'", worker)
        self.assertNotIn("cohere/north-mini-code:free", worker)
        self.assertIn("OPENROUTER_CODER_MODEL", worker)
        self.assertIn("source_route: !!(env.CF_ACCOUNT_ID && env.CF_SOURCE_TOKEN)", worker)

    def test_worker_has_no_hardcoded_identity_fallback(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertNotIn("|| 'jacob'", worker)
        self.assertNotIn("return 'jacob'", worker)
        self.assertNotIn("user_id: 'jacob'", worker)
        self.assertIn("|| 'guest'", worker)

    def test_cdn_assets_use_subresource_integrity(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        self.assertEqual(html.count('integrity="sha384-'), 5)
        self.assertEqual(html.count('crossorigin="anonymous"'), 5)

    def test_feature_surfaces_remain_wired(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        modes = ["fast", "deep", "research", "companion", "ultra", "coder",
                 "mini", "github", "predict", "protein", "builder", "geometric"]
        for mode in modes:
            self.assertIn("'%s'" % mode, worker)
        self.assertIn("Modes (13)", worker)
        self.assertIn("MODE: Builder", worker)
        self.assertIn("X-Image-Fallback", worker)
        self.assertIn("useWorkersFlux", worker)
        for marker in ["voidaiOpenBuilder", "voidaiOpenLive", "voidaiOpenImage",
                       "voidaiOpenProtein", "voidaiGenerateProtein",
                       "voidaiGenerateWebGLScene", "downloadImageMaker",
                       "voidaiToggleMic", "voidaiToggleListen", "voidaiReadLast",
                       "voidaiCaptureCamera", "voidaiCaptureScreen",
                       "voidaiShowCapabilities"]:
            self.assertIn(marker, html)
        for route in ["/image", "/vision", "/protein/fold", "/protein/design",
                      "/protein/design-llm", "/brain", "/capabilities", "/diagnose"]:
            self.assertIn("pathname === '%s'" % route, worker)
        self.assertIn("const MAX_TOTAL_CHARS = 60000;", worker)
        self.assertIn("function compressHistory", worker)
        self.assertIn("EARLIER CONVERSATION SUMMARY", worker)
        self.assertIn("code: 'empty_upstream'", worker)

    def test_voidai_bot_is_exposed_in_mobile_web_ui(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        self.assertIn('data-va-tool="bot"', html)
        self.assertIn("function toggleBot()", html)
        self.assertIn("VOIDAI BOT online.", html)
        self.assertIn("localStorage.setItem('voidai_bot'", html)
        self.assertIn("window.voidaiSetBot = setBot;", html)
        self.assertIn("var researchCmd = text.match", html)
        self.assertIn("requestedMode = 'research'", html)
        self.assertIn("botParam = new URLSearchParams", html)
        for marker in ("va-bot-logic-hero", "va-bot-attach", "va-bot-mic",
                       "Ask VOIDASI LOGIC anything",
                       '<span class="va-logic-kicker">VOIDASI</span><span class="va-logic-word">LOGIC</span>',
                       '<div class="logic-word">LOGIC</div>'):
            self.assertIn(marker, html)

    def test_frontend_chat_has_timeout_and_retry_after(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        for marker in ("REQUEST_TIMEOUT_MS", "AbortController", "error.retryAfter",
                       "HTTP 408", "HTTP 529"):
            self.assertIn(marker, html)

    def test_helper_scopes_share_worker_headers_and_timeouts(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        self.assertIn("window.voidaiWorkerHeaders = voidaiWorkerHeaders;", html)
        self.assertIn("workerHeaders: voidaiWorkerHeaders", html)
        self.assertIn("function glFetch(url, opts, timeoutMs)", html)
        self.assertIn("function pfetch(url, opts, timeoutMs)", html)
        self.assertIn("protein request timed out", html)
        self.assertIn("builder request timed out", html)
        self.assertIn("return pfetch(app.PROXY_URL + '/protein/design-llm'", html)
        self.assertIn("glFetch(app.PROXY_URL", html)
        for marker in (
            "window.voidaiWorkerFetch(PROXY_URL + '/protein/fold'",
            "window.voidaiWorkerFetch(PROXY_URL + '/protein/design'",
            "window.voidaiWorkerFetch(PROXY_URL + '/image'",
            "window.voidaiWorkerFetch(app.PROXY_URL + '/image'",
            "window.voidaiWorkerFetch(app.PROXY_URL + '/vision'",
            "responseType: 'blob'",
        ):
            self.assertIn(marker, html)

    def test_bot_ops_surface_is_wired_in_both_bot_packages(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        self.assertIn('data-va-tool="botops"', html)
        self.assertIn("BOT OPS", html)
        self.assertIn("voidai_botops_v1", html)
        self.assertIn("window.voidaiOpenBotOps = open;", html)
        self.assertIn("window.voidaiBotOps = {", html)
        self.assertIn("var botOpsCmd = text.match", html)
        self.assertIn("var botOpsTab", html)
        for marker in ("ADD TEAMMATE", "QUEUE TASK", "ADD ROUTINE",
                       "SAVE SKILL", "APPROVE + RUN", "PERSISTENT RUNNER"):
            self.assertIn(marker, html)
        self.assertIn("state.runnerUrl", html)
        self.assertIn("tickRoutines", html)

    def test_standalone_bot_packages_are_separate(self):
        gradle = open(os.path.join(ROOT, "android-app", "bot-app", "build.gradle"),
                      encoding="utf-8").read()
        manifest = open(os.path.join(ROOT, "android-app", "bot-app", "src", "main",
                                     "AndroidManifest.xml"), encoding="utf-8").read()
        with open(os.path.join(ROOT, "ios-app", "project.yml"), encoding="utf-8") as handle:
            project = handle.read()
        build_script = open(os.path.join(ROOT, "scripts", "build_desktop.py"),
                            encoding="utf-8").read()
        bot_entry = open(os.path.join(ROOT, "desktop", "bot_entry.py"),
                         encoding="utf-8").read()

        self.assertIn('applicationId "com.voidai.bot"', gradle)
        self.assertIn('buildConfigField "boolean", "BOT_APP", "true"', gradle)
        self.assertIn('android:label="VOIDASI BOT"', manifest)
        self.assertIn("VOIDAIBOT:", project)
        self.assertIn("PRODUCT_BUNDLE_IDENTIFIER: com.voidai.bot", project)
        self.assertIn('VOIDAI_DISPLAY_NAME: "VOIDASI BOT"', project)
        self.assertIn("SWIFT_ACTIVE_COMPILATION_CONDITIONS: BOT_APP", project)
        self.assertIn("VOIDAI-BOT-Desktop", build_script)
        self.assertIn("bot_entry.py", build_script)
        self.assertIn('main(["--bot", "--show"]', bot_entry)

    def test_ios_photo_is_gallery_only_and_voice_is_two_way(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        swift = open(os.path.join(ROOT, "ios-app", "VOIDAI", "ViewController.swift"),
                     encoding="utf-8").read()
        plist = open(os.path.join(ROOT, "ios-app", "VOIDAI", "Info.plist"),
                     encoding="utf-8").read()
        readme = open(os.path.join(ROOT, "ios-app", "README.md"),
                      encoding="utf-8").read()

        self.assertIn("PHPickerViewController", swift)
        self.assertIn("presentPhotoPicker", swift)
        self.assertIn("voidaiAttachImage(false)", swift)
        self.assertNotIn("UIImagePickerController", swift)
        self.assertIn("Live camera is disabled on iOS", swift)
        self.assertIn("getUserMedia", swift)
        self.assertNotIn("AVCaptureSession", swift)
        self.assertIn("camera is never used for live video", readme)
        self.assertNotIn("NSCameraUsageDescription", plist)
        self.assertIn("NSPhotoLibraryUsageDescription", plist)
        self.assertIn("NSSpeechRecognitionUsageDescription", plist)
        self.assertNotIn('data-va-action="live"', html)
        self.assertNotIn('data-va-action="screen"', html)
        self.assertNotIn("VOIDAI LIVE", html)
        self.assertNotIn("data-va-live", html)
        self.assertIn("voidaiAttachImage(false)", html)
        manifest = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                     "AndroidManifest.xml"), encoding="utf-8").read()
        activity = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                     "java", "com", "voidai", "app", "MainActivity.kt"),
                        encoding="utf-8").read()
        self.assertNotIn("android.permission.CAMERA", manifest)
        self.assertNotIn("RESOURCE_VIDEO_CAPTURE -> Manifest.permission.CAMERA", activity)
        self.assertIn("request.deny()", activity)

        self.assertIn("voiceMode: false", html)
        self.assertIn("voiceSpeaking: false", html)
        self.assertIn("function startVoiceMode()", html)
        self.assertIn("function stopVoiceMode()", html)
        self.assertIn("function resumeVoice()", html)
        self.assertIn("state.voiceMode || state.liveVoice", html)
        self.assertIn("data-va-tool=\"mic\" aria-pressed=\"false\" title=\"Toggle voice input\"", html)
        self.assertIn("id=\"voidai-voice-chip\"", html)
        self.assertIn("id=\"va-voice-select\"", html)
        self.assertIn("function populateVoiceSelects()", html)
        self.assertIn("u.voice = voice", html)
        self.assertIn("u.rate = state.voiceRate", html)
        self.assertIn("window.voidaiVoiceMode = true;", html)
        self.assertIn("window.voidaiAutoSpeak || window.voidaiVoiceMode || window.voidaiLiveVoice", html)

    def test_scene_extraction_drops_trailing_prose(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        start = html.index("  function sceneSyntaxError(code)")
        end = html.index("  function generateScene(prompt)", start)
        harness = html[start:end] + r"""
var cases = [
  "var COUNT = 1;\nfor (var i=0;i<COUNT;i++){}\nwindow.update = function(t){};\nThis scene wants more objects.",
  "Here is the scene:\nvar x = 1;\nwindow.update = function(t){};\nThis scene wants more.",
  "```javascript\nvar y = 2;\nwindow.update = function(t){};\n```\nThe scene wants more."
];
var out = cases.map(function(c) {
  var scene = extractSceneCode(c);
  return {code: scene, error: sceneSyntaxError(scene)};
});
process.stdout.write(JSON.stringify(out));
"""
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
            fh.write(harness)
            path = fh.name
        try:
            result = subprocess.run([node, path], check=True, text=True,
                                    capture_output=True)
            repairs = json.loads(result.stdout)
        finally:
            os.unlink(path)
        for repair in repairs:
            self.assertEqual(repair["error"], "")
            self.assertNotIn("wants", repair["code"])
            self.assertIn("window.update", repair["code"])

    def test_builder_dimension_sync(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        start = html.index("  function parseTemplate(input)")
        end = html.index("  function codeFor(key, count)", start)
        harness = html[start:end] + r"""
var cases = [
  ["build 60 bouncing objects", 3, "objects", 3],
  ["4d tesseract", 3, "tesseract", 4],
  ["5D penteract", 3, "penteract", 5],
  ["neon city", 5, "penteract", 5],
  ["3d objects", 5, "objects", 3],
  ["4-dimensional hypercube", 3, "tesseract", 4]
];
var out = cases.map(function(c) {
  var cfg = sceneConfigFor(c[0], c[1]);
  return {key: cfg.key, dim: cfg.dim, expectedKey: c[2], expectedDim: c[3]};
});
process.stdout.write(JSON.stringify(out));
"""
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
            fh.write(harness)
            path = fh.name
        try:
            result = subprocess.run([node, path], check=True, text=True,
                                    capture_output=True)
            repairs = json.loads(result.stdout)
        finally:
            os.unlink(path)
        for repair in repairs:
            self.assertEqual(repair["key"], repair["expectedKey"])
            self.assertEqual(repair["dim"], repair["expectedDim"])

    def test_builder_uses_prompt_in_3d_4d_and_5d(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        self.assertIn("Build the requested object itself, not a generic tesseract or penteract", html)
        self.assertIn("function isKnownSceneRequest(input)", html)
        self.assertIn("function isSimSceneRequest(input)", html)
        self.assertIn("generateScene(request);", html)
        self.assertIn("window.voidaiOpenWebGL('ai ' + prompt + ' ' + dim + 'd')", html)
        self.assertNotIn("if (cfg.dim >= 4) {\n      // 4D/5D are mathematical projections", html)

    def test_worker_predict_mode_has_provider_fallback(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("async function callWorkersText", worker)
        self.assertIn("if (env.AI)", worker)
        self.assertIn("mode === 'predict' || mode === 'protein'", worker)
        self.assertIn("callGroqAuto(env, finalMessages, DEFAULT_MODEL, callOpts)", worker)
        self.assertIn("empty_upstream", worker)
        self.assertIn("detail: String(emptyDetail)", worker)

    def test_godcode_vortex_is_sandboxed_and_deterministic(self):
        from voidai import godcode_vortex

        first = godcode_vortex.snapshot(seed="test-user", steps=12, attempts=2)
        second = godcode_vortex.snapshot(seed="test-user", steps=12, attempts=2)
        self.assertEqual(first, second)
        self.assertEqual(first["mode"], "symbolic")
        self.assertEqual(len(first["sequence"]), 7)
        self.assertEqual(len(first["voxels"]), 7)
        self.assertIn("Symbolic geometry", first["disclosure"])
        layers = first["layers"]
        self.assertEqual(first["thresholds"], layers["thresholds"])
        self.assertEqual(first["thresholds"]["veil"], 0.58)
        self.assertEqual(first["thresholds"]["energy"], 0.34)
        self.assertEqual(first["thresholds"]["temporal_decay"], 0.82)
        self.assertEqual(first["thresholds"]["voxel_limit"], 3)
        self.assertEqual(first["thresholds"]["max_workspace"], 9)
        self.assertEqual(first["decay"], 0.82)
        self.assertFalse(first["quantum"]["hardware"])
        self.assertAlmostEqual(sum(first["quantum"]["probabilities"].values()), 1.0)
        self.assertIn(first["quantum"]["measured"], ("000", "111"))
        self.assertFalse(first["consciousness"]["sentient"])
        self.assertEqual(first["consciousness"]["workspace_limit"], 9)
        self.assertFalse(first["superintelligence"]["claim"])
        self.assertEqual(first["superintelligence"]["status"], "not-asi")
        self.assertIn("persistence=", godcode_vortex.format_report(first))
        self.assertLessEqual(godcode_vortex.snapshot(seed="x", steps=9999)["steps"], 240)
        self.assertFalse(godcode_vortex.is_relevant("a portal frame"))
        self.assertTrue(godcode_vortex.is_relevant("phb portal"))

        source = open(os.path.join(ROOT, "python-src", "voidai",
                                   "godcode_vortex.py"), encoding="utf-8").read()
        tree = ast.parse(source)
        banned_modules = {"socket", "subprocess", "urllib", "requests", "http", "ftplib"}
        imported = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                imported.update(alias.name.split(".")[0] for alias in node.names)
            elif isinstance(node, ast.ImportFrom) and node.module:
                imported.add(node.module.split(".")[0])
        self.assertFalse(imported & banned_modules)
        banned_calls = {"eval", "exec", "compile", "__import__", "open"}
        banned_attrs = {"system", "popen", "spawn", "run", "call", "check_output"}
        calls = set()
        attrs = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name):
                    calls.add(node.func.id)
                elif isinstance(node.func, ast.Attribute):
                    attrs.add(node.func.attr)
        self.assertFalse(calls & banned_calls)
        self.assertFalse(attrs & banned_attrs)

    def test_temple_key_claims_are_answered_from_the_local_audit(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("function wantsTempleAudit", worker)
        self.assertIn("function templeAuditAnswer", worker)
        self.assertIn("voidai-temple-audit", worker)
        self.assertIn("Verified physical temple keys: **0**", worker)
        self.assertIn("zero real temple keys", worker)
        self.assertIn("wantsTempleAudit(userText)", worker)
        self.assertIn("wantsTempleAudit(gptUserText)", worker)
        self.assertIn("CREATIVE_REQUEST_RE", worker)

    def test_godcode_vortex_is_wired_into_worker_and_app(self):
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        start = worker.index("// PHB God-Code Vortex")
        end = worker.index("function buildSystemPrompt", start)
        block = worker[start:end]
        self.assertIn("VORTEX_DISCLOSURE", block)
        self.assertIn("function buildVortexSnapshot", block)
        self.assertIn("function vortexLayers", block)
        self.assertIn("superintelligence", block)
        self.assertIn("closestScore", block)
        self.assertIn("const emergency = await callGroqAuto", worker)
        self.assertIn("result = await callGroqAuto(env, fm, DEFAULT_MODEL, opts);", worker)
        self.assertIn("Symbolic geometry only", block)
        self.assertNotIn("fetch(", block)
        self.assertNotIn("eval(", block)
        self.assertNotIn("require(", block)
        self.assertIn("pathname === '/vortex'", worker)
        self.assertIn("vortex: buildVortexSnapshot('brain', 24, 4)", worker)
        self.assertIn("godcode_vortex", worker)
        self.assertIn("ALICE PERSONA", worker)
        self.assertIn("ALICE PRESENCE", worker)
        self.assertIn("vortexPromptBlock(userText", worker)
        self.assertNotIn("YOUR CURRENT MIND STATE", worker)
        self.assertIn("## CONTINUITY AND VOICE", worker)
        self.assertIn("SYMBOLIC VOCABULARY (bounded)", worker)
        self.assertIn("Jesus/religious questions", worker)
        self.assertIn("Time travel/dx dy ds2", worker)
        self.assertIn("NON_SYMBOLIC_QUERY_RE", worker)

        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        self.assertIn("PHB God-Code Vortex", html)
        self.assertIn("PROXY_URL + '/vortex?seed='", html)
        self.assertIn("function localVortexSnapshot", html)
        self.assertIn("function localVortexLayers", html)
        self.assertIn("function vortexReply", html)
        self.assertIn("^[@\\/](vortex|vitruvian|godcode|codex)", html)
        self.assertIn("v.disclosure", html)
        self.assertIn("postChatWithRetry('fast', 2, true)", html)
        self.assertIn("**Sources**", html)
        self.assertIn("voidai://auth-callback", html)

        android_main = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                         "java", "com", "voidai", "app", "MainActivity.kt"),
                            encoding="utf-8").read()
        self.assertIn("withTimeoutOrNull(15000) { sb.handleDeeplinks(intent) }", android_main)
        ios_auth = open(os.path.join(ROOT, "ios-app", "VOIDAI", "AuthManager.swift"),
                        encoding="utf-8").read()
        self.assertIn("exchangeAttempt", ios_auth)
        self.assertIn("request.timeoutInterval = 30", ios_auth)

        from voidai import chat
        handled, reply = chat._command("vortex-user", "@vortex")
        self.assertTrue(handled)
        self.assertIn("PHB God-Code Vortex", reply)
        self.assertIn("Symbolic geometry", reply)

        class Capture:
            def __init__(self):
                self.messages = []
            def chat(self, messages, **kwargs):
                self.messages = messages
                return "ok"

        capture = Capture()
        chat.answer(user_id="vortex-user", user_text="show the vortex coherence state", client=capture)
        combined = "\n".join(str(m.get("content", "")) for m in capture.messages)
        self.assertNotIn("PHB GOD-CODE VORTEX", combined)
        self.assertNotIn("symbolic geometry", combined)

    def test_whisper_listening_path_and_service(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        server = open(os.path.join(ROOT, "local-media", "stt_server.py"),
                      encoding="utf-8").read()
        manifest = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                     "AndroidManifest.xml"), encoding="utf-8").read()
        info = open(os.path.join(ROOT, "ios-app", "VOIDAI", "Info.plist"),
                    encoding="utf-8").read()
        self.assertIn("function startWhisperMic(liveAuto)", html)
        self.assertIn("function transcribeWhisper(blob, liveAuto)", html)
        self.assertIn("fetch(state.sttUrl", html)
        self.assertIn("id=\"va-stt-url\"", html)
        self.assertIn("save-stt", html)
        self.assertIn("def do_POST(self):", server)
        self.assertIn('path not in ("/listen", "/transcribe", "/")', server)
        self.assertIn("whisper.load_model", server)
        self.assertIn('android:usesCleartextTraffic="true"', manifest)
        self.assertIn("NSAllowsLocalNetworking", info)
        ios = open(os.path.join(ROOT, "ios-app", "VOIDAI", "ViewController.swift"),
                   encoding="utf-8").read()
        android = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                    "java", "com", "voidai", "app", "MainActivity.kt"),
                       encoding="utf-8").read()
        self.assertIn("requestMediaCapturePermissionFor", ios)
        self.assertIn("type == .microphone", ios)
        self.assertIn("function startNativeMic(liveAuto)", html)
        self.assertIn("function nativeSttBridge()", html)
        self.assertIn("window.voidaiNativeSpeechResult", html)
        self.assertIn("SpeechRecognizer.createSpeechRecognizer", android)
        self.assertIn("fun startListening(): Boolean", android)
        self.assertIn("SFSpeechRecognizer(locale:", ios)
        self.assertIn("case \"startListening\":", ios)

    def test_voice_has_native_tts_fallback(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        android = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                    "java", "com", "voidai", "app", "MainActivity.kt"),
                       encoding="utf-8").read()
        ios = open(os.path.join(ROOT, "ios-app", "VOIDAI", "ViewController.swift"),
                   encoding="utf-8").read()
        self.assertIn("function nativeTtsBridge()", html)
        self.assertIn("window.voidaiNativeSpeechDone", html)
        self.assertIn("fun speak(text: String, rate: Float, pitch: Float, token: String): Boolean", android)
        self.assertIn("TextToSpeech(this)", android)
        self.assertIn("selectFemaleTtsVoice", android)
        self.assertIn("private let speechSynth = AVSpeechSynthesizer()", ios)
        self.assertIn("case \"speak\":", ios)
        self.assertIn("preferredSpeechVoice", ios)

    def test_voice_prefers_young_female_english(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        start = html.index("  function isFemaleVoice(v)")
        end = html.index("  function selectedVoice()", start)
        harness = html[start:end] + r"""
var cases = [
  [[{name:"David",lang:"en-US"},{name:"Samantha",lang:"en-US"},{name:"Zira",lang:"en-US"}]],
  [[{name:"Daniel",lang:"en-GB"},{name:"Karen",lang:"en-GB"}]],
  [[{name:"English (United States)",lang:"en-US"},{name:"Daniel",lang:"en-GB"}]],
  [[{name:"Thomas",lang:"fr-FR"},{name:"Amelie",lang:"fr-FR"}]]
];
var out = cases.map(function(c) { var v = pickPreferredVoice(c[0]); return v ? v.name : null; });
process.stdout.write(JSON.stringify(out));
"""
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
            fh.write(harness)
            path = fh.name
        try:
            result = subprocess.run([node, path], check=True, text=True,
                                    capture_output=True)
            picked = json.loads(result.stdout)
        finally:
            os.unlink(path)
        self.assertEqual(picked, ["Samantha", "Karen", "English (United States)", "Thomas"])
        self.assertIn("savedAutoSpeak === '1'", html)
        self.assertIn("u.pitch = 1.0", html)
        self.assertIn("ALICE VOICE: AUTO", html)

    def test_builder_routes_object_prompts_by_dimension(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")

        sim_start = html.index("  function isSimSceneRequest(input)")
        sim_end = html.index("  function parsePrompt(input)", sim_start)
        sim_harness = html[sim_start:sim_end] + r"""
process.stdout.write(JSON.stringify({
  human: isSimSceneRequest("build a human"),
  tesseract: isSimSceneRequest("4d tesseract"),
  orbit: isSimSceneRequest("300 orbiting objects")
}));
"""
        known_start = html.index("  function isKnownSceneRequest(input)")
        known_end = html.index("  function codeFor(key, count)", known_start)
        known_harness = html[known_start:known_end] + r"""
process.stdout.write(JSON.stringify({
  human: isKnownSceneRequest("build a human"),
  objects: isKnownSceneRequest("60 bouncing objects"),
  explicit4d: isExplicitNDTemplate("4d tesseract")
}));
"""
        for harness, expected in (
            (sim_harness, {"human": False, "tesseract": True, "orbit": True}),
            (known_harness, {"human": False, "objects": True, "explicit4d": True}),
        ):
            with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
                fh.write(harness)
                path = fh.name
            try:
                result = subprocess.run([node, path], check=True, text=True,
                                        capture_output=True)
                self.assertEqual(json.loads(result.stdout), expected)
            finally:
                os.unlink(path)

    def test_builder_normalizer_strips_imports_and_global_redeclarations(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        start = html.index("  function sceneSyntaxError(code)")
        end = html.index("  function generateScene(prompt)", start)
        sample = """```javascript
import * as THREE from 'https://cdn.jsdelivr.net/npm/three@0.165.0/build/three.module.js';
const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(60, innerWidth / innerHeight, 0.1, 1000);
const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setSize(innerWidth, innerHeight);
document.body.appendChild(renderer.domElement);
const mesh = new THREE.Mesh(new THREE.SphereGeometry(1), new THREE.MeshBasicMaterial());
scene.add(mesh);
window.update = function(t) { mesh.rotation.y = t; };
```"""
        harness = html[start:end] + "\nvar c = normalizeSceneCode(extractSceneCode(" + json.dumps(sample) + "));\nprocess.stdout.write(JSON.stringify({code: c, error: sceneSyntaxError(c)}));\n"
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as fh:
            fh.write(harness)
            path = fh.name
        try:
            result = subprocess.run([node, path], check=True, text=True,
                                    capture_output=True)
            normalized = json.loads(result.stdout)
        finally:
            os.unlink(path)
        self.assertEqual(normalized["error"], "")
        self.assertNotIn("import ", normalized["code"])
        self.assertNotIn("const scene", normalized["code"])
        self.assertNotIn("const camera", normalized["code"])
        self.assertNotIn("const renderer", normalized["code"])
        self.assertIn("scene.add", normalized["code"])
        self.assertIn("window.update", normalized["code"])

    def test_python_rejects_untrusted_llm_base_url(self):
        sys.path.insert(0, PY_SRC)
        from voidai import server as py_server
        self.assertEqual(py_server.safe_base_url("https://api.openai.com/v1"),
                         "https://api.openai.com/v1")
        self.assertEqual(py_server.safe_base_url("http://127.0.0.1:8080/v1"),
                         "http://127.0.0.1:8080/v1")
        self.assertIsNone(py_server.safe_base_url("https://evil.example/v1"))
        self.assertIsNone(py_server.safe_base_url("http://api.openai.com/v1"))
        with patched_env(VOIDAI_SERVER_TOKEN=None):
            with self.assertRaises(RuntimeError):
                py_server.create_server("0.0.0.0", 0)


class BackendTests(BaseCase):
    def setUp(self):
        self.env = patched_env(
            VOIDAI_BACKEND_HOME=os.path.join(self.home, "backend"),
            VOIDAI_API_KEY="k",
            VOIDAI_BASE_URL=self.base_url,
            VOIDAI_MODEL="backend-model",
            VOIDAI_USER="alice",
        )
        self.env.__enter__()
        if BACKEND not in sys.path:
            sys.path.insert(0, BACKEND)
        import engine
        import server as backend_server
        self.engine = engine
        self.backend_server = backend_server

    def tearDown(self):
        self.env.__exit__(None, None, None)

    def test_generate_reply(self):
        reply = self.engine.generate_reply([{"role": "user", "content": "hi"}], user_id="alice")
        self.assertEqual(reply, "ECHO: hi")
        self.assertEqual(FakeOpenAI.requests[-1]["model"], "backend-model")

    def test_tool_memory_is_per_user(self):
        out = self.engine.apply_tools_from_reply(
            'ok\nTOOL: {"action": "save_note", "content": "likes rust"}\ndone', "alice")
        self.assertEqual(out, "ok\ndone")
        self.assertEqual([n["content"] for n in self.engine.load_memory("alice")["notes"]],
                         ["likes rust"])
        self.assertEqual(self.engine.load_memory("bob")["notes"], [])
        read = self.engine.apply_tools_from_reply('TOOL: {"action": "read_notes"}', "alice")
        self.assertIn("likes rust", read)

    def test_unconfigured_message(self):
        with patched_env(VOIDAI_API_KEY=None, DEEPSEEK_API_KEY=None,
                         OPENAI_API_KEY=None, OPENROUTER_API_KEY=None,
                         VOIDAI_BASE_URL=None, DEEPSEEK_ENDPOINT=None):
            reply = self.engine.generate_reply([{"role": "user", "content": "yo"}], user_id="alice")
        self.assertIn("not configured", reply)
        self.assertIn("yo", reply)

    def test_keyless_local_endpoint(self):
        with patched_env(VOIDAI_API_KEY=None, DEEPSEEK_API_KEY=None,
                         OPENAI_API_KEY=None, OPENROUTER_API_KEY=None,
                         VOIDAI_BASE_URL=self.base_url):
            reply = self.engine.generate_reply([{"role": "user", "content": "local"}],
                                               user_id="alice")
        self.assertEqual(reply, "ECHO: local")

    def test_server(self):
        srv = self.backend_server.create_server("127.0.0.1", 0)
        port = srv.server_address[1]
        threading.Thread(target=srv.serve_forever, daemon=True).start()

        def call(method, path, body=None, headers=None):
            data = json.dumps(body).encode() if body is not None else None
            request = urllib.request.Request(
                "http://127.0.0.1:%d%s" % (port, path),
                data=data, method=method,
                headers={"Content-Type": "application/json", **(headers or {})})
            try:
                with urllib.request.urlopen(request, timeout=15) as response:
                    return response.status, dict(response.headers), response.read().decode()
            except urllib.error.HTTPError as exc:
                return exc.code, dict(exc.headers), exc.read().decode()

        try:
            status, headers, body = call("GET", "/health")
            self.assertEqual(status, 200)
            self.assertEqual(headers.get("Access-Control-Allow-Origin"), "*")
            self.assertTrue(json.loads(body)["engine_loaded"])

            status, _, body = call("POST", "/chat", {"message": "backend hello", "user_id": "dave"})
            self.assertEqual(status, 200)
            self.assertEqual(json.loads(body)["reply"], "ECHO: backend hello")
            self.assertEqual(json.loads(body)["user_id"], "dave")

            self.assertEqual(call("POST", "/chat", {"messages": "bad"})[0], 400)
            self.assertEqual(call("POST", "/nope", {})[0], 404)

            with patched_env(VOIDAI_BACKEND_TOKEN="secret"):
                self.assertEqual(call("POST", "/chat", {"message": "x"})[0], 401)
                self.assertEqual(call("GET", "/health")[0], 200)
                status, _, _ = call("POST", "/chat", {"message": "token hello"},
                                    headers={"Authorization": "Bearer secret"})
                self.assertEqual(status, 200)
        finally:
            srv.shutdown()
            srv.server_close()


class QuantumTests(unittest.TestCase):
    def test_bell_and_ghz_are_correlated(self):
        from voidai import quantum
        bell = quantum.bell().run(shots=2000, seed="bell")
        self.assertEqual({row["bits"] for row in bell["counts"]}, {"00", "11"})
        self.assertAlmostEqual(bell["states"][0]["probability"], 0.5, places=6)
        ghz = quantum.ghz(4).run(shots=2000, seed="ghz")
        self.assertEqual({row["bits"] for row in ghz["counts"]}, {"0000", "1111"})

    def test_program_parser_and_bounds(self):
        from voidai import quantum
        circuit = quantum.from_program("H 0; CX 0 1; RZ 1 0.25", qubits=2)
        result = circuit.run(shots=128, seed="parser")
        self.assertEqual(result["gate_count"], 3)
        self.assertLessEqual(quantum.Circuit(99).qubits, quantum.MAX_QUBITS)
        with self.assertRaises(quantum.QuantumError):
            quantum.from_program("H 4", qubits=2)
        with self.assertRaises(quantum.QuantumError):
            quantum.from_program("NOPE 0", qubits=2)

    def test_bb84_clean_and_eavesdropped(self):
        from voidai import quantum
        clean = quantum.bb84(bits=128, seed="clean")
        self.assertEqual(clean["error_rate"], 0.0)
        self.assertEqual(clean["status"], "secure")
        self.assertTrue(clean["key"])
        dirty = quantum.bb84(bits=256, eavesdropper=True, seed="eve-demo")
        self.assertGreater(dirty["error_rate"], 0.11)
        self.assertEqual(dirty["status"], "compromised")
        self.assertEqual(dirty["key"], [])

    def test_qaoa_maxcut_is_bounded(self):
        from voidai import quantum
        result = quantum.maxcut([(0, 1), (1, 2), (2, 3), (3, 0)], layers=2, seed="cut")
        self.assertEqual(result["optimal_cut"], 4)
        self.assertGreater(result["best_cut"], 0)
        self.assertLessEqual(result["best_cut"], result["optimal_cut"])
        self.assertLessEqual(result["approximation_ratio"], 1.0)

    def test_quantum_command_text(self):
        from voidai import quantum
        text = quantum.command("bell", user="alice")
        self.assertIn("PHB QUANTUM CIRCUIT", text)
        self.assertIn("Statevector simulation only", text)
        self.assertIn("BB84", quantum.command("bb84 32", user="alice"))


class PHBMindTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="voidai-mind-")
        self.env = patched_env(VOIDAI_HOME=self.home)
        self.env.__enter__()

    def tearDown(self):
        self.env.__exit__(None, None, None)
        shutil.rmtree(self.home, ignore_errors=True)

    def test_mind_is_per_user_and_syncs(self):
        from voidai import phb_mind
        before = phb_mind.snapshot("alice")
        phb_mind.observe("I need to verify this design idea with a test", "alice")
        after = phb_mind.snapshot("alice")
        self.assertGreater(after["turns"], before["turns"])
        self.assertGreater(after["axes"]["rigor"], before["axes"]["rigor"])
        self.assertEqual(phb_mind.snapshot("bob")["turns"], 0)
        synced = phb_mind.sync("alice")
        self.assertGreaterEqual(synced["coherence"], after["coherence"])
        self.assertIn("PHB MIND", phb_mind.command("status", "alice"))

    def test_mind_goal_and_chat_command(self):
        from voidai import chat, phb_mind
        phb_mind.command("goal ship the upgrade", "alice")
        self.assertEqual(phb_mind.snapshot("alice")["goal"], "ship the upgrade")
        handled, reply = chat._command("alice", "@mind sync")
        self.assertTrue(handled)
        self.assertIn("PHB MIND", reply)
        handled, reply = chat._command("alice", "@quantum bell")
        self.assertTrue(handled)
        self.assertIn("PHB QUANTUM CIRCUIT", reply)


class NoraHumanTouchTests(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp(prefix="voidai-nora-")
        self.env = patched_env(VOIDAI_HOME=self.home)
        self.env.__enter__()

    def tearDown(self):
        self.env.__exit__(None, None, None)
        shutil.rmtree(self.home, ignore_errors=True)

    def test_nora_state_is_private_and_commands_work(self):
        from voidai import nora
        self.assertTrue(nora.detect_tone("I am exhausted and overwhelmed")["support"])
        self.assertFalse(nora.detect_tone("I am excited about this launch")["support"])
        nora.command("name Alice", "alice")
        nora.command("remember I prefer dark mode", "alice")
        nora.command("win I shipped the fix", "alice")
        nora.command("loop I need to test the build", "alice")
        state = nora.snapshot("alice")
        self.assertEqual(state["name"], "Alice")
        self.assertIn("I prefer dark mode", state["preferences"])
        self.assertIn("I shipped the fix", state["wins"])
        self.assertIn("I need to test the build", state["open_loops"])
        self.assertEqual(nora.snapshot("bob")["name"], "")
        nora.observe("My name is Jacob. Remember the plan.", user="bob")
        self.assertEqual(nora.snapshot("bob")["name"], "Jacob")
        context = nora.context("alice", "I am tired and stuck")
        self.assertIn("NORA HUMAN TOUCH", context)
        self.assertIn("Alice", context)
        self.assertIn("dark mode", context)
        self.assertIn("not a therapist", context.lower())

    def test_nora_is_wired_into_persona_chat_and_cli(self):
        from voidai import chat, nora, phb
        prompt = phb.system_prompt("companion")
        self.assertIn("NORA HUMAN TOUCH", prompt)
        self.assertIn("not a therapist", prompt.lower())
        handled, reply = chat._command("alice", "@nora checkin")
        self.assertTrue(handled)
        self.assertTrue(reply.startswith("Good "))
        handled, reply = chat._command("alice", "@nora status")
        self.assertTrue(handled)
        self.assertIn("NORA HUMAN TOUCH", reply)
        desktop = open(os.path.join(ROOT, "python-src", "voidai_desktop", "app.py"),
                       encoding="utf-8").read()
        cli = open(os.path.join(ROOT, "python-src", "voidai", "bot_cli.py"),
                   encoding="utf-8").read()
        self.assertIn('if command == "/nora"', desktop)
        self.assertIn("def _cmd_nora", cli)
        self.assertIn("/nora", cli)

    def test_nora_visual_and_voice_surfaces_are_wired(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        for marker in (
            'data-va-tool="nora"',
            'data-va-tool="mic"',
            "VOICE: OFF",
            "state.autoSpeak = savedAutoSpeak === '1'",
            "function voiceScore",
            "ALICE CONTINUITY",
            "noraHasWake",
            "nora-listening",
            "noraCommand",
            "va-nora-summary",
        ):
            self.assertIn(marker, html)
        self.assertNotIn("voidai-nora-orb", html)
        worker = open(os.path.join(ROOT, "cloudflare-worker", "worker.js"),
                      encoding="utf-8").read()
        self.assertIn("NORA HUMAN TOUCH", worker)
        self.assertIn("nora-human-touch-v1", worker)
        self.assertIn("human_touch", worker)


class PQCTests(unittest.TestCase):
    def test_status_is_honest(self):
        from voidai import pqc
        data = pqc.status()
        self.assertIn("available", data)
        self.assertIn("package_signing", data)
        self.assertIn("classical", data["package_signing"].lower())

    def test_mldsa_and_mlkem_roundtrip_when_installed(self):
        from voidai import pqc
        if not pqc.status()["available"]:
            self.skipTest("optional pqc extra is not installed")
        home = tempfile.mkdtemp(prefix="voidai-pqc-")
        try:
            keys = pqc.generate_keypair(home)
            target = os.path.join(home, "manifest.json")
            with open(target, "w", encoding="utf-8") as handle:
                handle.write("{\"test\": true}\n")
            signed = pqc.sign_file(target, keys["private_key"])
            self.assertTrue(pqc.verify_file(target, signed["path"], keys["public_key"]))
            kem = pqc.generate_kem_keypair(home)
            encapsulated = pqc.encapsulate(kem["public_key"])
            recovered = pqc.decapsulate(kem["private_key"], encapsulated["ciphertext"])
            self.assertEqual(recovered["shared_secret"], encapsulated["shared_secret"])
            manifest = pqc.manifest([target], root=home, version="test")
            self.assertEqual(len(manifest["files"]), 1)
            self.assertEqual(manifest["files"][0]["name"], "manifest.json")
        finally:
            shutil.rmtree(home, ignore_errors=True)


class QuantumSurfaceTests(unittest.TestCase):
    def test_quantum_lab_is_wired_into_shared_ui_and_cli(self):
        html = open(os.path.join(ROOT, "android-app", "app", "src", "main",
                                 "assets", "index.html"), encoding="utf-8").read()
        for marker in (
            'data-va-tool="quantum"',
            "window.voidaiOpenQuantum = open;",
            "window.voidaiQuantumCommand = command;",
            "quantum-modal",
            "BB84",
            "QAOA MAX-CUT",
            "PHB MIND",
            "ML-DSA-65",
            "voidai_mind_v1",
        ):
            self.assertIn(marker, html)
        from voidai import features
        names = {name for name, _detail in features.FEATURES}
        self.assertIn("Quantum Lab", names)
        self.assertIn("Post-quantum tooling", names)
        desktop = open(os.path.join(ROOT, "python-src", "voidai_desktop", "app.py"),
                       encoding="utf-8").read()
        cli = open(os.path.join(ROOT, "python-src", "voidai", "bot_cli.py"),
                   encoding="utf-8").read()
        self.assertIn('if command == "/quantum"', desktop)
        self.assertIn("def _cmd_quantum", cli)
        self.assertIn("def _cmd_pqc", cli)


class QuantumCLITests(BaseCase):
    def test_quantum_and_pqc_cli(self):
        result = self.cli("quantum", "bell", "--shots", "128", "--seed", "cli")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PHB QUANTUM CIRCUIT", result.stdout)
        result = self.cli("pqc", "status")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("PQC available", result.stdout)
        result = self.cli("quantum", "maxcut", "--shots", "256", "--seed", "cli")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("QAOA MAX-CUT", result.stdout)


if __name__ == "__main__":
    unittest.main(verbosity=2)


class FeatureSurfaceTests(unittest.TestCase):
    def test_feature_manifest_has_grok_style_core(self):
        from voidai import features
        names = {name for name, _detail in features.FEATURES}
        for expected in (
            "Chat and 13 PHB modes",
            "Live research",
            "Image generation",
            "Image understanding",
            "Voice",
            "Attachments",
            "History and sync",
            "Conversation search",
            "Share and export",
            "Retry",
            "PHB memory",
            "Nora human touch",
            "Builder/Simulator",
            "Protein Studio",
            "BOT OPS",
            "Separate packages",
        ):
            self.assertIn(expected, names)
        text = features.text()
        self.assertIn("Not included", text)
        self.assertIn("xAI Grok account or API integration", text)

    def test_both_android_packages_use_one_shared_asset_surface(self):
        with open(os.path.join(ROOT, "android-app", "bot-app", "build.gradle"), encoding="utf-8") as handle:
            bot_gradle = handle.read()
        self.assertIn("assets.srcDirs = ['../app/src/main/assets']", bot_gradle)
        with open(os.path.join(ROOT, "android-app", "app", "src", "main", "assets", "index.html"), encoding="utf-8") as handle:
            html = handle.read()
        for marker in (
            "voidai-conv-search",
            "voidaiSearchConvs",
            "SHARE / EXPORT CHAT",
            "voidaiExportConv",
            "RETRY",
            "voidaiRegenerate",
            "FEATURE_TEXT",
            "var featuresCmd",
        ):
            self.assertIn(marker, html)

    def test_all_ios_targets_use_one_shared_surface(self):
        project = open(os.path.join(ROOT, "ios-app", "project.yml"), encoding="utf-8").read()
        for target in ("VOIDAI:", "VOIDAIBOT:", "VOIDAITERMINAL:", "VOIDAIBOTTERMINAL:", "VOIDASIGPT:"):
            self.assertIn(target, project)
        self.assertEqual(project.count("path: VOIDAI\n"), 5)
        self.assertEqual(project.count("path: ../android-app/app/src/main/assets/index.html"), 5)
        self.assertIn("PRODUCT_BUNDLE_IDENTIFIER: com.voidai.app", project)
        self.assertIn("PRODUCT_BUNDLE_IDENTIFIER: com.voidai.bot", project)
        self.assertIn("PRODUCT_BUNDLE_IDENTIFIER: com.voidasi.gpt", project)
        self.assertIn("SWIFT_ACTIVE_COMPILATION_CONDITIONS: BOT_APP", project)
        self.assertIn("SWIFT_ACTIVE_COMPILATION_CONDITIONS: TERMINAL_APP", project)
        self.assertIn("SWIFT_ACTIVE_COMPILATION_CONDITIONS: GPT_APP", project)
        self.assertIn("SWIFT_ACTIVE_COMPILATION_CONDITIONS: \"BOT_APP TERMINAL_APP\"", project)

    def test_desktop_and_cli_expose_features_command(self):
        with open(os.path.join(ROOT, "python-src", "voidai_desktop", "app.py"), encoding="utf-8") as handle:
            desktop = handle.read()
        with open(os.path.join(ROOT, "python-src", "voidai", "bot_cli.py"), encoding="utf-8") as handle:
            cli = handle.read()
        self.assertIn('if command == "/features"', desktop)
        self.assertIn("def _cmd_features", cli)
        self.assertIn("/features", cli)
        self.assertIn('if command == "/retry"', desktop)
        self.assertIn('if command == "/export"', desktop)
