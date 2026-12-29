"""No request may reach a paid provider unless the operator asks for it.

The Worker is an ES module, so the test copies it to a temporary `.mjs` and
runs it in node with a stubbed `fetch`, then reads which URLs were contacted.
"""

import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from unittest import TestCase, skipUnless

ROOT = Path(__file__).resolve().parents[1]
WORKER = ROOT / "cloudflare-worker" / "worker.js"
NODE = shutil.which("node")

HARNESS = r"""
const calls = [];
globalThis.fetch = async (url, init) => {
  const target = String(url);
  calls.push(target);
  if (target.includes('openrouter.ai')) {
    return new Response(JSON.stringify({ choices: [{ message: { role: 'assistant', content: 'paid' } }] }),
      { status: 200, headers: { 'Content-Type': 'application/json' } });
  }
  return new Response(JSON.stringify({ choices: [{ message: { role: 'assistant', content: 'free' } }] }),
    { status: 200, headers: { 'Content-Type': 'application/json' } });
};
const worker = (await import(process.argv[2])).default;
const ctx = { waitUntil() {}, passThroughOnException() {} };
const env = { VOIDAI: 'k', GROQ_API_KEY: 'g', OPENROUTER_API_KEY: 'o',
  AI: { run: async () => ({ response: 'ai' }) } };
const messages = [{ role: 'user', content: 'write a python function that adds two numbers' }];
async function post(body, key, target = env) {
  const headers = { 'Content-Type': 'application/json' };
  if (key) headers['X-VOID-KEY'] = key;
  return worker.fetch(new Request('https://worker.test/v1/chat/completions',
    { method: 'POST', headers, body: JSON.stringify(body) }), target, ctx);
}
const coder = await post({ messages, mode: 'coder' }, 'k');
const premium = await post({ messages, mode: 'coder', premium: true }, 'k');
const fast = await post({ messages, mode: 'fast' }, 'k');
const wrong = await post({ messages, mode: 'fast' }, 'nope');
const unset = await post({ messages, mode: 'fast' }, 'k', { GROQ_API_KEY: 'g' });
console.log(JSON.stringify({
  coder: coder.status, premium: premium.status, fast: fast.status,
  wrong: wrong.status, unset: unset.status,
  openrouter: calls.filter((u) => u.includes('openrouter.ai')).length,
  groq: calls.filter((u) => u.includes('groq')).length,
}));
"""


@skipUnless(NODE, "node is not installed")
class PaidPathTests(TestCase):
    def run_worker(self) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            worker = Path(tmp) / "worker.mjs"
            shutil.copyfile(WORKER, worker)
            harness = Path(tmp) / "harness.mjs"
            harness.write_text(HARNESS, encoding="utf-8")
            done = subprocess.run([NODE, str(harness), str(worker)],
                                  capture_output=True, text=True, timeout=120)
            self.assertEqual(0, done.returncode, done.stderr[-2000:])
            return json.loads(done.stdout.strip().splitlines()[-1])

    def test_no_paid_model_is_contacted_without_the_switch(self):
        result = self.run_worker()
        self.assertEqual(0, result["openrouter"], result)
        self.assertEqual(200, result["coder"])
        self.assertEqual(200, result["premium"])
        self.assertEqual(200, result["fast"])
        self.assertGreater(result["groq"], 0)

    def test_a_wrong_or_missing_key_is_refused(self):
        result = self.run_worker()
        self.assertEqual(401, result["wrong"])
        self.assertEqual(401, result["unset"])
