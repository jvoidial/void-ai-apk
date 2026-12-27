import contextlib
import io
import json
import os
import pathlib
import subprocess
import sys
import tempfile
import unittest

from voidai import commands, facets

ROOT = pathlib.Path(__file__).resolve().parents[1]


def record(**overrides):
    data = {
        "messages": [
            {"role": "user", "content": "Explain quicksort."},
            {"role": "assistant", "content": "Quicksort partitions around a pivot, then sorts each side."},
        ],
        "facet": "core_chat",
        "provenance": {
            "source": "owned_conversations",
            "license": "owned",
            "consent": True,
            "closed_model_outputs": False,
        },
    }
    data.update(overrides)
    return data


class FacetManifestTests(unittest.TestCase):
    def test_manifest_covers_the_core_surfaces(self):
        data = facets.manifest()
        ids = {item["id"] for item in data["facets"]}
        for expected in (
            "core_chat",
            "research",
            "coding",
            "vision",
            "voice",
            "bot_ops",
            "motion_visuals",
            "continuity",
            "safety_boundaries",
            "release_ops",
        ):
            self.assertIn(expected, ids)
        self.assertIn("no weights", data["boundary"])

    def test_plan_names_open_weight_bases_and_gates(self):
        data = facets.plan()
        text = " ".join(data["base_models"])
        self.assertIn("Qwen3-8B", text)
        self.assertIn("Qwen", text)
        self.assertIn("No facet regression", " ".join(data["release_gates"]))
        self.assertIn("does not copy", data["boundary"])

    def test_feature_manifest_lists_the_facet_map(self):
        from voidai import features

        names = {name for name, _detail in features.FEATURES}
        self.assertIn("Facet training map", names)
        self.assertIn("Compute and corpus planner", names)


class FacetRecordTests(unittest.TestCase):
    def test_valid_record_passes_strict(self):
        errors, warnings = facets.validate_record(record(), strict=True)
        self.assertEqual(errors, [])
        self.assertEqual(warnings, [])

    def test_gpl_data_license_is_allowed(self):
        data = record()
        data["provenance"]["license"] = "gpl-3.0-or-later"
        errors, _ = facets.validate_record(data, strict=True)
        self.assertEqual(errors, [])

    def test_closed_model_outputs_are_rejected(self):
        data = record()
        data["provenance"]["closed_model_outputs"] = True
        errors, _ = facets.validate_record(data, strict=True)
        self.assertTrue(any("closed-model outputs" in item for item in errors))

    def test_blocked_source_is_rejected(self):
        data = record()
        data["provenance"]["source"] = "openai-api"
        errors, _ = facets.validate_record(data, strict=True)
        self.assertTrue(any("blocked provenance source" in item for item in errors))

    def test_noncommercial_license_is_rejected(self):
        data = record()
        data["provenance"]["license"] = "cc-by-nc-4.0"
        errors, _ = facets.validate_record(data, strict=True)
        self.assertTrue(any("blocked licence" in item for item in errors))

    def test_owned_conversations_require_consent(self):
        data = record()
        data["provenance"].pop("consent")
        errors, _ = facets.validate_record(data, strict=True)
        self.assertTrue(any("consent=true" in item for item in errors))

    def test_unknown_facet_is_rejected(self):
        errors, _ = facets.validate_record(record(facet="not-a-facet"), strict=True)
        self.assertTrue(any("unknown facet" in item for item in errors))


class FacetDatasetTests(unittest.TestCase):
    def test_dataset_report_counts_facets_and_errors(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "data.jsonl")
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(json.dumps(record()) + "\n")
                bad = record()
                bad["provenance"]["closed_model_outputs"] = True
                handle.write(json.dumps(bad) + "\n")
            report = facets.validate_dataset(path, strict=True)
        self.assertFalse(report["ok"])
        self.assertEqual(report["records"], 2)
        self.assertEqual(report["facets"]["core_chat"], 2)
        self.assertTrue(any("closed-model outputs" in item for item in report["errors"]))

    def test_missing_dataset_is_reported_not_raised(self):
        report = facets.validate_dataset("/tmp/voidai-missing-facets.jsonl")
        self.assertFalse(report["ok"])
        self.assertIn("does not exist", report["errors"][0])


class DatasetBuilderTests(unittest.TestCase):
    def test_builder_tags_facet_and_provenance(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = os.path.join(tmp, "conversations.json")
            out_dir = os.path.join(tmp, "out")
            with open(source, "w", encoding="utf-8") as handle:
                json.dump([{
                    "messages": [
                        {"role": "user", "content": "Hello"},
                        {"role": "assistant", "content": "Hello. What do you need?"},
                    ],
                }], handle)
            subprocess.run(
                [
                    sys.executable,
                    str(ROOT / "training" / "build_dataset.py"),
                    source,
                    "--out-dir", out_dir,
                    "--facet", "core_chat",
                    "--consent",
                    "--attest-no-closed-model-outputs",
                ],
                check=True,
                capture_output=True,
                text=True,
            )
            with open(os.path.join(out_dir, "train.jsonl"), encoding="utf-8") as handle:
                rows = [json.loads(line) for line in handle if line.strip()]
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["facet"], "core_chat")
        self.assertEqual(rows[0]["provenance"]["source"], "owned_conversations")
        self.assertEqual(rows[0]["provenance"]["license"], "owned")
        self.assertTrue(rows[0]["provenance"]["consent"])
        self.assertFalse(rows[0]["provenance"]["closed_model_outputs"])


class FacetCLITests(unittest.TestCase):
    def test_cli_list_and_plan(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            self.assertEqual(commands.run("facets", ["list"]), 0)
            self.assertEqual(commands.run("facets", ["plan"]), 0)
        text = out.getvalue()
        self.assertIn("VOIDASI FACETS", text)
        self.assertIn("VOIDASI TRAINING PLAN", text)
        self.assertIn("Qwen3-8B", text)

    def test_cli_check_returns_nonzero_for_blocked_data(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "data.jsonl")
            bad = record()
            bad["provenance"]["source"] = "openai-api"
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(json.dumps(bad) + "\n")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = commands.run("facets", ["check", path, "--strict"])
        self.assertEqual(code, 1)
        self.assertIn("blocked provenance source", out.getvalue())


if __name__ == "__main__":
    unittest.main()


class FacetCoverageTests(unittest.TestCase):
    def rows(self):
        return [record(facet="math", provenance={"source": "owned", "license": "owned",
                                                 "closed_model_outputs": False})]

    def test_coverage_names_every_missing_facet_mode_and_geometry(self):
        data = facets.coverage(self.rows())
        self.assertEqual(data["total"], 1)
        self.assertEqual(data["modes"]["covered"], 0)
        self.assertEqual(data["geometry"]["covered"], 0)
        self.assertIn("coder", data["modes"]["missing"])
        self.assertIn("tesseract", data["geometry"]["missing"])
        self.assertLess(data["facets"]["coverage_pct"], 100.0)

    def test_geometry_universe_is_the_whole_atlas(self):
        data = facets.coverage([])
        self.assertEqual(data["geometry"]["total"], 24)
        self.assertIn("hypersphere", data["geometry"]["missing"])

    def test_expand_fills_every_dimension(self):
        rows = self.rows()
        filled = rows + facets.expand(rows)
        data = facets.coverage(filled)
        self.assertEqual(data["facets"]["missing"], [])
        self.assertEqual(data["modes"]["missing"], [])
        self.assertEqual(data["geometry"]["missing"], [])
        self.assertEqual(data["facets"]["coverage_pct"], 100.0)

    def test_generated_rows_pass_strict_validation(self):
        for row in facets.expand(self.rows()):
            errors, _ = facets.validate_record(row, strict=True)
            self.assertEqual(errors, [], row["messages"][1]["content"])

    def test_generated_rows_carry_the_persona_and_a_mode(self):
        from voidai import phb

        for row in facets.expand(self.rows()):
            self.assertEqual(row["provenance"]["persona"], phb.PERSONA)
            self.assertIn(row["provenance"]["mode"], phb.MODES)

    def test_expand_is_idempotent(self):
        rows = self.rows()
        once = rows + facets.expand(rows)
        self.assertEqual(facets.expand(once), [])

    def test_relabel_persona_stamps_only_rows_that_carry_it(self):
        from voidai import phb

        with_persona = record(facet="math")
        with_persona["messages"].insert(0, {"role": "system", "content": "You are VOIDAI Astra, built by Jacob."})
        without = {"messages": [{"role": "user", "content": "Are you Alice?"},
                                {"role": "assistant", "content": "I am Alice."}],
                   "facet": "identity",
                   "provenance": {"source": "owned", "license": "owned", "closed_model_outputs": False}}
        stamped = facets.relabel_persona([with_persona, without])
        self.assertEqual(stamped, 1)
        self.assertEqual(with_persona["provenance"]["persona"], phb.PERSONA)
        self.assertNotIn("persona", without["provenance"])

    def test_relabel_persona_accepts_the_voidasi_spelling(self):
        from voidai import phb

        row = record(facet="math")
        row["messages"].insert(0, {"role": "system", "content": "You are VOIDASI GPT, built by Jacob."})
        self.assertEqual(facets.relabel_persona([row]), 1)
        self.assertEqual(row["provenance"]["persona"], phb.PERSONA)

    def test_restamp_system_replaces_only_model_prompts(self):
        current = facets.current_persona()
        row = record(facet="math")
        row["messages"].insert(0, {"role": "system", "content": "You are VOIDASI GPT. Twelve modes."})
        custom = record(facet="math")
        custom["messages"].insert(0, {"role": "system", "content": "Return JSON only."})
        self.assertEqual(facets.restamp_system([row, custom], persona=current), 1)
        self.assertEqual(row["messages"][0]["content"], current)
        self.assertEqual(custom["messages"][0]["content"], "Return JSON only.")


class FacetBuildCommandTests(unittest.TestCase):
    def test_build_writes_a_covered_dataset(self):
        with tempfile.TemporaryDirectory() as tmp:
            source = pathlib.Path(tmp) / "src"
            source.mkdir()
            base = record(facet="math", provenance={"source": "owned", "license": "owned",
                                                    "closed_model_outputs": False})
            (source / "train.jsonl").write_text(json.dumps(base) + "\n", encoding="utf-8")
            (source / "val.jsonl").write_text(json.dumps(base) + "\n", encoding="utf-8")
            out = pathlib.Path(tmp) / "out"
            stdout = io.StringIO()
            with contextlib.redirect_stdout(stdout):
                code = commands.run("facets", ["build", "--source", str(source), "--out", str(out)])
            self.assertEqual(code, 0)
            report = json.loads((out / "coverage.json").read_text())
            self.assertEqual(report["facets"]["missing"], [])
            self.assertEqual(report["modes"]["missing"], [])
            self.assertGreater(report["generated"], 40)
            train = [json.loads(line) for line in (out / "train.jsonl").read_text().splitlines() if line]
            self.assertEqual(len(train), 1 + report["generated"])
