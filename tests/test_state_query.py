"""State-query detection must not hijack ordinary questions.

The symbolic state report is useful when the user explicitly asks about the
engine. It must not replace an answer about chemistry, geometry, math, or a
normal product question just because the sentence contains a shared word such
as "energy" or "geometry".
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

EXPLICIT_STATE_QUESTIONS = [
    "what is your coherence value?",
    "what are your thresholds and voxel values?",
    "show me the detrium decay",
    "show geometry and coherence persistence",
    "coherence persistence voxels energy thresholds geometry",
    "show the shadow triangle and light ratio",
    "what is the Schumann reference?",
    "show thresholds and voxels",
    "show your veil state",
    "what are your powers and abilities?",
    "what is your state?",
]

ORDINARY_QUESTIONS = [
    "hello there",
    "I want more coherence in my life",
    "What is the Jesus Christ veil state?",
    "show the time travel veil state",
    "Can you explain quantum entanglement?",
    "How do you balance energy in a chemical reaction?",
    "What is the geometry of a benzene ring?",
    "Can you help me with my math homework?",
    "What is resonance in music?",
    "Explain energy, resonance, and coherence in physics.",
    "How does radioactive decay work?",
    "What are the features of a good essay?",
    "Can you explain the architecture of a CPU?",
    "What is the state of the art in fusion?",
    "Do you know any powers of two?",
    "What abilities do I need to learn Python?",
    "Can you describe the lifecycle of a star?",
    "Can you explain how engines work?",
    "Can you give me a formula for compound interest?",
    "What is the threshold for a good credit score?",
    "Can you explain layers in a neural network?",
    "Can you write a story about a robot?",
    "Can you solve 17*23?",
    "Explain photosynthesis",
    "What is a workspace in VS Code?",
    "What are Schumann resonances?",
    "Show me the energy of a photon",
    "Show me the features of Python",
    "What is your opinion on energy?",
    "show the vortex coherence state",
    "Is stage magic real?",
    "Can a ritual cast a spell?",
    "What does the Voynich manuscript say?",
    "What is the history of alchemy?",
]

NODE_HARNESS = r"""
const fs = require('fs');
const src = fs.readFileSync(process.argv[2], 'utf8');
const endMarker = process.argv[3];
const mode = process.argv[4];
const start = src.indexOf('const STATE_QUERY_RE');
const end = src.indexOf(endMarker, start);
if (start < 0 || end < 0) {
  console.error('state-query block not found');
  process.exit(2);
}
function userIntentText(value) { return String(value == null ? '' : value); }
eval(src.slice(start, end));
const trueCases = __TRUE_CASES__;
const falseCases = __FALSE_CASES__;
const detail = mode === 'hosted' ? wantsStateReport : wantsStateDetail;
const selfModel = mode === 'hosted' ? null : wantsSelfModel;
let bad = 0;
for (const q of trueCases) {
  if (!detail(q)) { console.log('detail false negative: ' + q); bad += 1; }
  if (selfModel && !selfModel(q)) { console.log('self-model false negative: ' + q); bad += 1; }
}
for (const q of falseCases) {
  if (detail(q)) { console.log('detail false positive: ' + q); bad += 1; }
  if (selfModel && selfModel(q)) { console.log('self-model false positive: ' + q); bad += 1; }
}
process.exit(bad ? 1 : 0);
"""


class PythonStateQueryTests(unittest.TestCase):
    def test_ordinary_questions_do_not_request_detail(self):
        from voidai import consciousness

        for question in ORDINARY_QUESTIONS:
            with self.subTest(question=question):
                self.assertFalse(consciousness.wants_detail(question))

    def test_explicit_state_questions_still_request_detail(self):
        from voidai import consciousness

        for question in EXPLICIT_STATE_QUESTIONS:
            with self.subTest(question=question):
                self.assertTrue(consciousness.wants_detail(question))

    def test_python_prompt_allows_benign_magic_questions(self):
        from voidai import phb

        prompt = phb.system_prompt()
        self.assertIn("RELIGION, METAPHYSICS, AND UNVERIFIABLE QUESTIONS", prompt)
        self.assertIn("Treat magic as folklore", prompt)
        self.assertIn("Do not refuse a benign question", prompt)
        self.assertIn("MEDICAL, DISEASE, AND TREATMENT QUESTIONS", prompt)
        self.assertIn("Multiple sclerosis has no established cure", prompt)

    def test_chat_injects_detail_only_on_explicit_request(self):
        from voidai import chat

        class Capture:
            def __init__(self):
                self.messages = []

            def chat(self, messages, **kwargs):
                self.messages = messages
                return "ok"

        with tempfile.TemporaryDirectory() as home:
            previous = os.environ.get("VOIDAI_HOME")
            os.environ["VOIDAI_HOME"] = home
            try:
                ordinary = Capture()
                chat.answer(user_id="state-query", user_text="Can you help me with my math homework?", client=ordinary)
                ordinary_text = "\n".join(str(m.get("content", "")) for m in ordinary.messages)
                self.assertNotIn("ALICE INTERNAL STATE", ordinary_text)

                magic = Capture()
                chat.answer(user_id="state-query", user_text="Is stage magic real?", client=magic)
                magic_text = "\n".join(str(m.get("content", "")) for m in magic.messages)
                self.assertIn("Treat magic as folklore", magic_text)
                self.assertNotIn("ALICE INTERNAL STATE", magic_text)

                explicit = Capture()
                chat.answer(user_id="state-query", user_text="show your thresholds and voxel values", client=explicit)
                explicit_text = "\n".join(str(m.get("content", "")) for m in explicit.messages)
                self.assertIn("ALICE INTERNAL STATE", explicit_text)
            finally:
                if previous is None:
                    os.environ.pop("VOIDAI_HOME", None)
                else:
                    os.environ["VOIDAI_HOME"] = previous


class AnswerContractTests(unittest.TestCase):
    def test_python_prompt_requires_a_full_answer(self):
        from voidai import phb

        prompt = phb.system_prompt()
        self.assertIn("RESPONSIVE PRESENCE", prompt)
        self.assertIn("FULL ANSWER CONTRACT", prompt)
        self.assertIn("Answer every part of a multi-part question", prompt)
        self.assertIn("Do not stop early", prompt)
        self.assertIn("Prefer a complete, usable answer", prompt)
        self.assertIn("Do not claim feelings or phenomenal experience", prompt)

    def test_predict_mode_accepts_any_benign_topic(self):
        from voidai import phb

        predict = phb.system_prompt(mode="predict")
        self.assertIn("Any benign topic is allowed", predict)
        self.assertIn("Do not refuse a forecast", predict)
        self.assertIn("leading indicators and falsifiers", predict)
        self.assertIn("Label confidence", predict)

    def test_worker_prompts_require_a_full_answer(self):
        for relative in ("cloudflare-worker/worker.js", "cloudflare-worker/voidai-gpt-worker.js"):
            with self.subTest(worker=relative):
                with open(os.path.join(ROOT, relative), encoding="utf-8") as handle:
                    text = handle.read()
                self.assertIn("Answer every part of a multi-part question", text)
                self.assertIn("Do not stop early", text)
                self.assertIn("falsifiable forecast on any benign topic", text)


class WorkerStateQueryTests(unittest.TestCase):
    def _run(self, worker, end_marker, mode):
        node = shutil.which("node")
        if not node:
            self.skipTest("node is not installed")
        script = NODE_HARNESS.replace("__TRUE_CASES__", json.dumps(EXPLICIT_STATE_QUESTIONS))
        script = script.replace("__FALSE_CASES__", json.dumps(ORDINARY_QUESTIONS))
        with tempfile.TemporaryDirectory() as tmp:
            harness = os.path.join(tmp, "harness.js")
            with open(harness, "w", encoding="utf-8") as handle:
                handle.write(script)
            result = subprocess.run(
                [node, harness, os.path.join(ROOT, worker), end_marker, mode],
                capture_output=True,
                text=True,
                check=False,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_main_worker_detector(self):
        self._run("cloudflare-worker/worker.js", "function localSmallTalkAnswer", "main")

    def test_hosted_worker_detector(self):
        self._run("cloudflare-worker/voidai-gpt-worker.js", "function stateDetailAnswer", "hosted")


if __name__ == "__main__":
    unittest.main()
