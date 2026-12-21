import http.server
import json
import socketserver
import threading
import unittest

from voidai import providers

GOOD = "Bearer good-token"


class ProviderProbeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        class Handler(http.server.BaseHTTPRequestHandler):
            def log_message(self, *args):
                pass

            def _send(self, code, payload):
                body = json.dumps(payload).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                auth = self.headers.get("Authorization", "")
                path = self.path.split("?")[0]
                if path == "/api/whoami-v2":
                    if auth == GOOD:
                        self._send(200, {"name": "tester"})
                    else:
                        self._send(401, {"error": "bad token"})
                elif path == "/user":
                    if auth == GOOD:
                        body = json.dumps({"login": "tester"}).encode()
                        self.send_response(200)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(body)))
                        self.send_header("X-OAuth-Scopes", "repo, read:org")
                        self.end_headers()
                        self.wfile.write(body)
                    else:
                        self._send(401, {})
                elif path == "/repos/o/writable":
                    self._send(200, {"permissions": {"push": True}})
                elif path == "/repos/o/readonly":
                    self._send(200, {"permissions": {"push": False}})
                elif path == "/api/v1/users/me":
                    if auth == GOOD:
                        self._send(200, {"email": "tester@example.com"})
                    else:
                        self._send(401, {})
                elif path == "/health":
                    self._send(200, {"status": "ok", "version": "3.8.43", "provider": "groq",
                                     "fallback": "openrouter, workers-ai"})
                elif path == "/models":
                    self._send(200, {"data": [{"id": "a"}, {"id": "b"}]})
                elif path == "/key":
                    self._send(200, {"data": {"usage": 1.5, "limit": 10}}) if auth == GOOD else self._send(401, {})
                else:
                    self._send(404, {})

        cls.server = socketserver.TCPServer(("127.0.0.1", 0), Handler)
        cls.base = "http://127.0.0.1:%d" % cls.server.server_address[1]
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_huggingface_without_token_is_not_configured(self):
        report = providers.huggingface(token="", base=self.base)
        self.assertFalse(report["configured"])
        self.assertIn("HF_TOKEN", report["detail"])

    def test_huggingface_with_token_reports_identity(self):
        report = providers.huggingface(token="good-token", base=self.base)
        self.assertTrue(report["configured"])
        self.assertTrue(report["reachable"])
        self.assertIn("tester", report["detail"])

    def test_huggingface_rejects_a_bad_token(self):
        report = providers.huggingface(token="wrong", base=self.base)
        self.assertTrue(report["configured"])
        self.assertFalse(report["reachable"])
        self.assertIn("401", report["detail"])

    def test_github_reports_write_permission(self):
        report = providers.github(token="good-token", repo="o/writable", base=self.base)
        self.assertTrue(report["reachable"])
        self.assertIn("push=yes", report["detail"])
        self.assertIn("repo, read:org", report["detail"])

    def test_github_reports_read_only(self):
        report = providers.github(token="good-token", repo="o/readonly", base=self.base)
        self.assertIn("push=no", report["detail"])

    def test_github_without_token(self):
        report = providers.github(token="", base=self.base)
        self.assertFalse(report["configured"])
        self.assertIn("GITHUB_TOKEN", report["detail"])

    def test_openrouter_without_key_still_reports_the_catalog(self):
        report = providers.openrouter(token="", base=self.base)
        self.assertFalse(report["configured"])
        self.assertTrue(report["reachable"])
        self.assertIn("2 models", report["detail"])

    def test_openrouter_with_key_reports_usage(self):
        report = providers.openrouter(token="good-token", base=self.base)
        self.assertTrue(report["configured"])
        self.assertTrue(report["reachable"])
        self.assertIn("1.5", report["detail"])

    def test_openhands_without_key_is_not_configured(self):
        report = providers.openhands(token="", base=self.base)
        self.assertFalse(report["configured"])
        self.assertIn("OPENHANDS", report["detail"])

    def test_openhands_with_key_reports_identity(self):
        report = providers.openhands(token="good-token", base=self.base)
        self.assertTrue(report["configured"])
        self.assertTrue(report["reachable"])
        self.assertIn("tester@example.com", report["detail"])

    def test_worker_reports_the_provider_chain_without_a_key(self):
        report = providers.worker(self.base)
        self.assertTrue(report["configured"])
        self.assertTrue(report["reachable"])
        self.assertIn("groq", report["detail"])
        self.assertIn("openrouter", report["detail"])

    def test_worker_without_a_url_is_not_configured(self):
        report = providers.worker("")
        self.assertFalse(report["configured"])

    def test_node_reports_an_unreachable_endpoint(self):
        report = providers.node("http://127.0.0.1:1")
        self.assertFalse(report["reachable"])

    def test_text_never_contains_a_secret(self):
        item = providers.github(token="good-token", repo="o/writable", base=self.base)
        rendered = providers.text({"providers": [item], "blocked": []})
        self.assertNotIn("good-token", rendered)
        self.assertIn("push=yes", rendered)


if __name__ == "__main__":
    unittest.main()
