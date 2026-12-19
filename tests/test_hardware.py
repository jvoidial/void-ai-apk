import contextlib
import io
import json
import unittest

from voidai import commands, hardware, ownmodel


def probe(cuda=False, torch_version="2.6.0"):
    return {
        "torch": torch_version,
        "platform": "test",
        "devices": {
            "cpu": {"available": True, "cores": 4},
            "cuda": {"available": cuda, "reason": "no CUDA device"},
            "mps": {"available": False, "reason": "no Metal device"},
        },
    }


class LocalProbeTest(unittest.TestCase):
    def test_cpu_is_always_reported(self):
        report = hardware.local()
        self.assertTrue(report["devices"]["cpu"]["available"])
        self.assertGreaterEqual(report["devices"]["cpu"]["cores"], 1)
        self.assertIn("torch", report)

    def test_every_local_backend_is_probed(self):
        report = hardware.local()
        self.assertEqual(set(report["devices"]), set(hardware.LOCAL_BACKENDS))


class PlanTest(unittest.TestCase):
    def test_train_falls_back_to_cpu_without_cuda(self):
        chosen = hardware.plan("train", probe(cuda=False))
        self.assertEqual(chosen["backend"], "cpu")
        self.assertEqual(chosen["command"], "scripts/train_cpu_lora.py")

    def test_train_uses_cuda_when_present(self):
        chosen = hardware.plan("train", probe(cuda=True))
        self.assertEqual(chosen["backend"], "cuda")
        self.assertEqual(chosen["command"], "training/train_qlora.py")

    def test_missing_torch_is_reported_as_such(self):
        chosen = hardware.plan("train", probe(cuda=False, torch_version=None))
        self.assertIn("torch is not installed", chosen["reason"])

    def test_serve_switches_on_cuda(self):
        self.assertEqual(hardware.plan("serve", probe(cuda=True))["backend"], "cuda")
        self.assertEqual(hardware.plan("serve", probe(cuda=False))["backend"], "cpu")

    def test_unknown_workload_is_rejected(self):
        with self.assertRaises(ValueError):
            hardware.plan("pretrain", probe())

    def test_research_backend_is_never_selected(self):
        for workload in hardware.WORKLOADS:
            for cuda in (False, True):
                chosen = hardware.plan(workload, probe(cuda=cuda))
                self.assertNotEqual(chosen["backend"], "aoc")
                self.assertIn(chosen["backend"], hardware.LOCAL_BACKENDS)

    def test_aoc_entry_carries_citation_and_access_status(self):
        aoc = hardware.RESEARCH_BACKENDS["aoc"]
        self.assertEqual(aoc["doi"], "10.1038/s41586-025-09430-z")
        self.assertIn("Nature 645, 354-361 (2025)", aoc["citation"])
        self.assertIn("no SDK", aoc["access"])
        self.assertIn("fine-tuning", aoc["not_supported"])


class SummaryTest(unittest.TestCase):
    def test_summary_covers_all_workloads(self):
        summary = hardware.summary(probe())
        self.assertEqual(set(summary["plan"]), set(hardware.WORKLOADS))
        self.assertEqual(set(summary["accelerators"]), set(hardware.LOCAL_BACKENDS))
        self.assertEqual(summary["research_backends"], ["aoc"])

    def test_text_states_the_research_backend_is_not_selectable(self):
        rendered = hardware.text(probe())
        self.assertIn("RESEARCH BACKENDS (never selected)", rendered)
        self.assertIn("10.1038/s41586-025-09430-z", rendered)
        self.assertIn("- train: cpu", rendered)


class CommandTest(unittest.TestCase):
    def test_hardware_command_emits_json(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = commands.run("own-model", ["hardware", "--json"])
        self.assertEqual(code, 0)
        report = json.loads(buffer.getvalue())
        self.assertIn("aoc", report["research"])
        self.assertEqual(set(report["plan"]), set(hardware.WORKLOADS))

    def test_status_reports_the_selected_backends(self):
        from voidai import ownmodel

        report = ownmodel.status()
        self.assertIn("hardware", report)
        self.assertIn("train", report["hardware"]["plan"])
        self.assertIn("accelerator:", ownmodel.text(report))


class FitTest(unittest.TestCase):
    def test_largest_base_that_fits_is_recommended(self):
        self.assertEqual(ownmodel.fit(24)["recommended"], "deepseek-r1-32b")
        self.assertEqual(ownmodel.fit(16)["recommended"], "qwen3-14b")
        self.assertEqual(ownmodel.fit(8)["recommended"], "deepseek-r1-7b")

    def test_bases_above_the_card_are_excluded(self):
        report = ownmodel.fit(8)
        self.assertIn("astra", report["too_big"])
        self.assertIn("deepseek-r1-14b", report["too_big"])
        self.assertNotIn("deepseek-r1-7b", report["too_big"])

    def test_cpu_only_machine_gets_the_small_previews(self):
        report = ownmodel.fit(None)
        self.assertIsNone(report["vram_gb"])
        self.assertEqual(
            sorted(row["base"] for row in report["trainable"]),
            ["deepseek-r1-1.5b", "qwen3-0.6b"],
        )

    def test_duplicate_model_ids_are_listed_once(self):
        ids = [row["id"] for row in ownmodel.fit(48)["trainable"]]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertIn("astra", [row["base"] for row in ownmodel.fit(48)["trainable"]])
        self.assertNotIn("qwen3-8b", [row["base"] for row in ownmodel.fit(48)["trainable"]])

    def test_every_base_carries_licence_and_memory_floor(self):
        for key, info in ownmodel.BASE_MODELS.items():
            self.assertTrue(info["license"], key)
            self.assertIn("min_vram_gb", info, key)
            self.assertIn("params_b", info, key)

    def test_deepseek_entries_are_mit(self):
        for key in ("deepseek-r1-1.5b", "deepseek-r1-7b", "deepseek-r1-14b", "deepseek-r1-32b"):
            self.assertEqual(ownmodel.BASE_MODELS[key]["license"], "MIT", key)
            self.assertTrue(ownmodel.BASE_MODELS[key]["id"].startswith("deepseek-ai/"), key)

    def test_fit_command_emits_json(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            code = commands.run("own-model", ["fit", "--vram", "24", "--json"])
        self.assertEqual(code, 0)
        report = json.loads(buffer.getvalue())
        self.assertEqual(report["recommended"], "deepseek-r1-32b")

    def test_fit_text_names_the_production_default(self):
        rendered = ownmodel.fit_text(ownmodel.fit(16))
        self.assertIn("recommended: qwen3-14b", rendered)
        self.assertIn("production default: astra", rendered)


if __name__ == "__main__":
    unittest.main()
