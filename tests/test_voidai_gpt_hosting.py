import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
WORKER_DIR = ROOT / "cloudflare-worker"


class HostedVoidaiGptTests(unittest.TestCase):
    def test_dedicated_worker_contract(self):
        worker = (WORKER_DIR / "voidai-gpt-worker.js").read_text(encoding="utf-8")
        self.assertIn("@cf/openai/gpt-oss-20b", worker)
        self.assertIn("/v1/chat/completions", worker)
        self.assertIn("X-VOID-KEY", worker)
        self.assertIn("env.UPSTREAM.fetch", worker)
        self.assertIn("PREFER_UPSTREAM", worker)
        self.assertIn("const VERSION = '1.2.1'", worker)
        self.assertIn("const MODES = {", worker)
        self.assertIn("function normalizeMode", worker)
        self.assertIn("/capabilities", worker)
        self.assertIn("ACTIVE MODE:", worker)
        self.assertIn("request.headers.get('Authorization')", worker)
        self.assertNotIn("/debug/", worker)
        self.assertNotIn("sk-", worker)

    def test_the_gpt_worker_refuses_without_a_configured_key(self):
        worker = (WORKER_DIR / "voidai-gpt-worker.js").read_text(encoding="utf-8")
        self.assertIn("if (!env.VOIDAI) {", worker)
        self.assertIn("worker key not configured", worker)
        self.assertNotIn("env.VOIDAI && !sameKey", worker)

    def test_the_main_worker_treats_an_empty_key_as_unconfigured(self):
        worker = (WORKER_DIR / "worker.js").read_text(encoding="utf-8")
        self.assertIn("function keyConfigured", worker)
        self.assertIn("keyConfigured(env.VOIDAI) && timingSafeEqual", worker)

    def test_service_binding_config(self):
        config = (WORKER_DIR / "wrangler.gpt.toml").read_text(encoding="utf-8")
        self.assertIn('name = "voidai-gpt"', config)
        self.assertIn('service = "void-ai-proxy"', config)
        self.assertIn('binding = "UPSTREAM"', config)

    def test_main_worker_route_and_prompt(self):
        worker = (WORKER_DIR / "worker.js").read_text(encoding="utf-8")
        self.assertIn("VOIDAI_GPT_SYSTEM_PROMPT", worker)
        self.assertIn("pathname === '/voidai-gpt'", worker)
        self.assertIn("VOIDAI_GPT_MODEL = 'openai/gpt-oss-20b'", worker)

    def test_hosting_doc_and_supabase_row(self):
        doc = (WORKER_DIR / "VOIDAI_GPT_HOSTING.md").read_text(encoding="utf-8")
        self.assertIn("voidai-gpt.jacoboliverrevellangel.workers.dev", doc)
        schema = (ROOT / "supabase" / "schema.sql").read_text(encoding="utf-8")
        self.assertIn("values ('voidai-gpt'", schema)


class RegistryRlsTests(unittest.TestCase):
    def test_registry_rls_is_select_only(self):
        sql = (ROOT / "supabase" / "registry_rls.sql").read_text(encoding="utf-8")
        self.assertIn("grant select on public.voidai_models to anon, authenticated", sql)
        self.assertIn("for select", sql)
        self.assertIn("using (enabled = true)", sql)
        self.assertNotIn("for insert", sql)
        self.assertNotIn("for update", sql)
        self.assertNotIn("for delete", sql)
        self.assertIn("notify pgrst", sql)


if __name__ == "__main__":
    unittest.main()
