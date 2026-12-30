"""Symbolic facets: long answers, and a source on every historical claim."""

import importlib.util
import json
import tempfile
from pathlib import Path
from unittest import TestCase

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("build_curriculum", ROOT / "scripts" / "build_curriculum.py")
curriculum = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(curriculum)

AUDIT = importlib.util.spec_from_file_location(
    "audit_training_data", ROOT / "scripts" / "audit_training_data.py")


class SymbolicHistoryTests(TestCase):
    def rows(self):
        return curriculum.symbolic_history()

    def test_every_answer_cites_a_source(self):
        missing = [q for q, a in self.rows() if "https://" not in a]
        self.assertEqual([], missing)

    def test_every_answer_explains_rather_than_names(self):
        for question, answer in self.rows():
            self.assertGreaterEqual(len(answer), 200, question)

    def test_contested_claims_are_labelled(self):
        joined = " ".join(a for _, a in self.rows()).lower()
        for marker in ("no evidence", "no archaeological site", "not evidence"):
            self.assertIn(marker, joined)


class SymbolicGeometryTests(TestCase):
    def test_answers_are_long_enough_to_teach(self):
        for question, answer in curriculum.symbolic_geometry():
            self.assertGreaterEqual(len(answer), 200, question)

    def test_the_kamea_sums_are_the_historical_ones(self):
        joined = " ".join(a for _, a in curriculum.symbolic_geometry())
        for total in ("15", "34", "175"):
            self.assertIn(total, joined)

    def test_nothing_promises_an_effect(self):
        joined = " ".join(a for _, a in curriculum.symbolic_geometry()).lower()
        self.assertIn("no measured effect", joined)
        self.assertNotIn("will manifest", joined)


def load_audit():
    module = importlib.util.module_from_spec(AUDIT)
    AUDIT.loader.exec_module(module)
    return module


class SymbolicAuditTests(TestCase):
    def test_the_generated_rows_pass_the_data_audit(self):
        module = load_audit()
        rows = (curriculum.rows_for("symbolic_history", "system")
                + curriculum.rows_for("symbolic_geometry", "system"))
        result = module.audit(rows)
        self.assertEqual([], result["errors"])


AUDIT_SPEC = AUDIT


class ExplanationRuleTests(TestCase):
    """A short answer is a defect only when the question asked for a reason."""

    def setUp(self):
        self.audit = load_audit()
        self.facets = self.audit.facets

    def test_value_questions_do_not_need_length(self):
        for question in ("What is 19 multiplied by 21?", "What is the chemical symbol for gold?",
                         "What is the capital of France?"):
            self.assertFalse(self.facets.needs_explanation(question), question)

    def test_reason_questions_need_length(self):
        for question in ("Why does ice float on water?", "Explain the greenhouse effect.",
                         "How does a transformer work?", "Describe what a kamea is."):
            self.assertTrue(self.facets.needs_explanation(question), question)

    def row(self, question, answer):
        return {"messages": [{"role": "user", "content": question},
                             {"role": "assistant", "content": answer}],
                "facet": "life",
                "provenance": {"source": "owned_synthetic_curriculum", "license": "owned",
                               "consent": True, "closed_model_outputs": False}}

    def test_a_terse_explanation_fails_the_audit(self):
        rows = [self.row("Why does ice float on water?", "It is less dense.") for _ in range(4)]
        errors = self.audit.audit(rows)["errors"]
        self.assertTrue(any("explaining rows" in error for error in errors), errors)

    def test_a_terse_value_answer_passes_the_audit(self):
        rows = [self.row("What is 19 multiplied by 21?", "399.") for _ in range(4)]
        self.assertEqual([], self.audit.audit(rows)["errors"])

    def test_strict_exits_non_zero_on_errors(self):
        with tempfile.NamedTemporaryFile("w", suffix=".jsonl", delete=False) as handle:
            for _ in range(4):
                handle.write(json.dumps(self.row("Why? Explain.", "Yes.")) + "\n")
            path = handle.name
        self.assertEqual(1, self.audit.main([path, "--strict"]))
