"""Guard the training recipe against silently regressing to the old defaults."""

import unittest
from pathlib import Path

SOURCE = (Path(__file__).resolve().parent.parent / "scripts" / "train_cpu_lora.py").read_text(
    encoding="utf-8"
)


class TrainingRecipeTests(unittest.TestCase):
    def test_uses_only_arguments_the_installed_transformers_accepts(self):
        # transformers 5.x removed warmup_ratio; warmup_steps must be computed.
        self.assertNotIn("warmup_ratio=", SOURCE)
        self.assertIn("warmup_steps=warmup_steps", SOURCE)

    def test_evaluates_during_training(self):
        self.assertIn('eval_strategy="steps"', SOURCE)
        self.assertIn("eval_steps=args.eval_steps", SOURCE)

    def test_keeps_the_best_checkpoint(self):
        self.assertIn("load_best_model_at_end=True", SOURCE)
        self.assertIn('metric_for_best_model="eval_loss"', SOURCE)

    def test_refuses_contaminated_validation_data(self):
        self.assertIn("from voidai import contamination", SOURCE)
        self.assertIn("--allow-contamination", SOURCE)
        self.assertIn("raise SystemExit", SOURCE)

    def test_records_the_new_fields_in_the_report(self):
        self.assertIn('"eval_steps": args.eval_steps', SOURCE)
        self.assertIn('"contaminated_val_rows"', SOURCE)


if __name__ == "__main__":
    unittest.main()
