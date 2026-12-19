import contextlib
import io
import json
import unittest

from voidai import commands, hardware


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


if __name__ == "__main__":
    unittest.main()
