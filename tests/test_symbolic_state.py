"""Symbolic consciousness/mind state surface: Worker /state route and mobile command."""

import os
import re
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def read(relative):
    with open(os.path.join(ROOT, relative), encoding="utf-8") as handle:
        return handle.read()


class SymbolicStateTests(unittest.TestCase):
    def test_worker_exposes_state_route(self):
        worker = read("cloudflare-worker/worker.js")
        self.assertIn("pathname === '/state'", worker)
        self.assertIn("describeDetail(mind, resonance)", worker)
        self.assertIn("worker_temporal_decay", worker)
        self.assertIn("python_temporal_decay", worker)

    def test_self_model_answer_exposes_exact_threshold_keys(self):
        worker = read("cloudflare-worker/worker.js")
        for token in (
            "veil_threshold=",
            "energy_threshold=",
            "worker_temporal_decay=",
            "python_temporal_decay=",
            "voxel_limit=",
            "max_workspace=9",
        ):
            self.assertIn(token, worker)

    def test_worker_state_detail_covers_geometry_and_voxels_in_all_modes(self):
        worker = read("cloudflare-worker/worker.js")
        self.assertIn("shadowTriangle(", worker)
        self.assertIn("shadow_triangle_area=", worker)
        self.assertIn("light_ratio=", worker)
        self.assertIn("Schumann=7.83-33.80 Hz", worker)
        self.assertIn("wantsStateReport(gptUserText)", worker)
        self.assertIn("describeDetail(defaultMindState(), BRAIN.resonance())", worker)
        self.assertIn("const stateReportSuppressed = mode === 'builder' || mode === 'protein'", worker)
        self.assertIn("mode === 'github' || mode === 'predict'", worker)
        self.assertIn("predictBrief(userText)", worker)
        self.assertIn("if (!stateReportSuppressed && wantsStateReport(userText)) {", worker)
        self.assertLess(
            worker.index("wantsSelfModel(gptUserText)"),
            worker.index("callGroqAuto(env, gptMessages"),
        )
        self.assertLess(
            worker.index("if (!stateReportSuppressed && wantsStateReport(userText)) {"),
            worker.index("mode === 'predict' || mode === 'protein'"),
        )

    def test_hosted_voidai_gpt_answers_state_questions_without_a_provider(self):
        worker = read("cloudflare-worker/voidai-gpt-worker.js")
        self.assertIn("function wantsStateDetail(", worker)
        self.assertIn("function stateDetailAnswer(", worker)
        self.assertIn("wantsStateReport(lastUser.content)", worker)
        self.assertIn("Shadow triangle uses", worker)
        self.assertIn("light_ratio", worker)
        self.assertIn("Schumann reference", worker)
        self.assertIn("not sentience", worker)

    def test_worker_brainstem_topology_maps_all_layers(self):
        worker = read("cloudflare-worker/worker.js")
        for region in (
            "medulla-rhythm",
            "spinal-reflex-arc",
            "reticular-formation",
            "pons-nuclei",
            "midbrain-tegmentum",
            "thalamic-relay",
        ):
            self.assertIn(region, worker)

    def test_mobile_state_command_maps_humanoid_layers(self):
        html = read("android-app/app/src/main/assets/index.html")
        self.assertIn("(state|consciousness|telemetry|brain)", html)
        self.assertIn("SYMBOLIC HUMANOID STATE", html)
        for layer in ("coherence", "reflex", "working", "circuit", "intent", "narrative"):
            self.assertIn("'" + layer + "'", html)

    def test_state_disclosure_is_present(self):
        disclosure = "Not a physical, neurological, medical, or consciousness measurement"
        self.assertIn(disclosure, read("android-app/app/src/main/assets/index.html"))
        self.assertIn(disclosure, read("cloudflare-worker/worker.js"))

    def test_modes_remain_thirteen(self):
        html = read("android-app/app/src/main/assets/index.html")
        modes = re.findall(r"\{ id: '([a-z]+)', label: '([^']+)'", html)
        self.assertEqual([m[0] for m in modes], [
            "fast",
            "deep",
            "research",
            "companion",
            "ultra",
            "coder",
            "mini",
            "github",
            "predict",
            "protein",
            "builder",
            "geometric",
            "mythic",
        ])


if __name__ == "__main__":
    unittest.main()
