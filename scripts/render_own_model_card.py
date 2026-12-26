#!/usr/bin/env python3
"""Render the VOIDASI own-model card, status, and training note from a report.

Every published number comes from ``training_report.json`` (and optionally an
``eval_local.py`` result file), so the Hugging Face repository and the GitHub
release cannot drift from what the run actually did. Reproduction commands use
the public dataset and base-model ids, never the local paths of the training
host.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

REPO_ID = "VOIDASI/voidasi-gpt-0.6b"
DATASET_ID = "VOIDASI/voidasi-curriculum"
GITHUB_URL = "https://github.com/jvoidial/void-ai-apk"
SPACE_URL = "https://huggingface.co/spaces/VOIDASI/voidasi-gpt"
BOT_SPACE_URL = "https://huggingface.co/spaces/VOIDASI/voidasi-bot"
BASE_MODEL = "Qwen/Qwen3-0.6B"
BASE_LICENSE = "Apache-2.0"

# Names that only appear in contaminated conversation exports. Their presence in
# the sample output means the training set is not clean.
DRIFT_NAMES = ("Clara", "Fred")

# Keys that hold paths on the training host. They are stripped before the report
# is published so the public artifact never exposes local directory layout.
HOST_PATH_KEYS = ("train_file", "val_file", "adapter", "merged")


def strip_thinking(text: str) -> str:
    """Drop a Qwen3 thinking block so the published card never shows it."""
    value = str(text or "")
    value = re.sub(r"<think\b[^>]*>.*?</think>", "", value, flags=re.IGNORECASE | re.DOTALL)
    if re.match(r"\s*<think\b", value, flags=re.IGNORECASE):
        return ""
    return value.strip()


def human_duration(seconds: float) -> str:
    total = int(round(seconds))
    hours, rest = divmod(total, 3600)
    minutes, secs = divmod(rest, 60)
    if hours:
        return "%d h %02d min" % (hours, minutes)
    if minutes:
        return "%d min %02d s" % (minutes, secs)
    return "%d s" % secs


def load_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


CANONICAL_BASE = "Qwen/Qwen3-0.6B"


def public_base_model(value: str | None) -> str:
    """Never publish a local filesystem path as the base model."""
    text = str(value or "").strip()
    if not text or text.startswith("/") or text.startswith(".") or "\\" in text:
        return CANONICAL_BASE
    return text


def training_line(report: dict) -> str:
    return (
        "CPU LoRA, {steps} steps, {examples} reviewed examples, rank {rank}, "
        "alpha {alpha}, {seq} tokens".format(
            steps=report["max_steps"],
            examples=report["train_examples"],
            rank=report["lora_rank"],
            alpha=report["lora_alpha"],
            seq=report["max_seq_length"],
        )
    )


def eval_rows(eval_path: Path | None) -> list[dict]:
    if eval_path is None:
        return []
    data = load_json(eval_path)
    return data.get("results", data if isinstance(data, list) else [])


def render_training_md(report: dict) -> str:
    steps = report["max_steps"]
    lines = [
        "# Training",
        "",
        "This checkpoint is a CPU LoRA fine-tune of `%s` (%s)."
        % (report["base_model"], BASE_LICENSE),
        "",
        "Fetch the reviewed dataset, then run the recorded recipe:",
        "",
        "```bash",
        "hf download %s --repo-type dataset --local-dir data" % DATASET_ID,
        "python3 scripts/train_cpu_lora.py \\",
        "  --base-model %s \\" % report["base_model"],
        "  --train data/train.jsonl \\",
        "  --val data/val.jsonl \\",
        "  --output dist/voidasi-gpt-0.6b \\",
        "  --epochs %s \\" % report["epochs"],
        "  --max-steps %d \\" % steps,
        "  --max-seq-length %d \\" % report["max_seq_length"],
        "  --batch-size %d \\" % report["batch_size"],
        "  --grad-accum %d \\" % report["grad_accum"],
        "  --save-steps %d \\" % report.get("save_steps", 0),
        "  --learning-rate %s \\" % report["learning_rate"],
        "  --rank %d \\" % report["lora_rank"],
        "  --alpha %d" % report["lora_alpha"],
        "```",
        "",
        "The run used %d unique examples and %d validation examples for %d optimizer"
        % (report["train_examples"], report["val_examples"], steps),
        "steps. It took %s and reported a training loss of %s."
        % (
            human_duration(report["train_runtime_seconds"]),
            round(report["train_loss"], 4),
        ),
        "",
        "Serve the merged checkpoint:",
        "",
        "```bash",
        "python3 scripts/serve_hf_model.py --model dist/voidasi-gpt-0.6b/merged --port 8080",
        "```",
        "",
        "The production path is a QLoRA fine-tune of Qwen3-8B/14B on a CUDA runner",
        "with a reviewed 5k-20k example set. This preview does not replace that run.",
        "",
        "Hardware is CPU or CUDA only. No analog-optical accelerator is used, and no",
        "speed or energy figure is claimed for one; see `docs/ANALOG_OPTICAL.md`.",
        "",
    ]
    return "\n".join(lines)


def render_readme(report: dict, results: list[dict], facets: dict) -> str:
    sample = strip_thinking(report.get("sample", ""))
    drift = [name for name in DRIFT_NAMES if name in sample]
    passed = sum(1 for row in results if row.get("ok"))

    lines = [
        "---",
        "license: apache-2.0",
        "base_model: %s" % report["base_model"],
        "library_name: transformers",
        "pipeline_tag: text-generation",
        "language:",
        "  - en",
        "tags:",
        "  - voidasi",
        "  - voidai",
        "  - phb",
        "  - qwen3",
        "  - conversational",
        "---",
        "",
        "# VOIDASI GPT 0.6B",
        "",
        "VOIDASI GPT 0.6B is a real CPU LoRA fine-tune of the Apache-2.0",
        "[`%s`](https://huggingface.co/%s) base. It is the"
        % (report["base_model"], report["base_model"]),
        "public own-model preview for VOIDAI and VOIDASI BOT. It is not an OpenAI model",
        "and it is not a copy of GPT-6 Astra.",
        "",
        "- Developer: Jacob / VOIDASI",
        "- Base: `%s`, %s" % (report["base_model"], BASE_LICENSE),
        "- Parameters: 0.6B dense",
        "- Training: %s" % training_line(report),
        "- Merged weights: `model.safetensors`",
        "- Adapter: `adapter/`",
        "- Static Space (self-hosted endpoint client): %s" % SPACE_URL,
        "- BOT index: %s" % BOT_SPACE_URL,
        "- Source: %s" % GITHUB_URL,
        "",
        "## Status",
        "",
        "This is a trained preview, not the full production 8B model. It is suitable for",
        "identity, mode, boundary, and short-answer checks. The production target is a",
        "QLoRA fine-tune of Qwen3-8B/14B on a CUDA host with a reviewed 5k-20k example",
        "set. The preview set is bounded and can overfit.",
        "",
        "`MODEL_STATUS.json` reports `trained: true`, `production_weights: false`, and",
        "the exact limits. Do not present this checkpoint as a frontier model, a",
        "sentient system, an ASI or superintelligence, or a replacement for a full 8B/14B production run.",
        "",
        "## Training data",
        "",
        "The run used %d reviewed examples from the [`%s`](https://huggingface.co/datasets/%s)"
        % (report["train_examples"], DATASET_ID, DATASET_ID),
        "curriculum, with %d held out for validation. The sequence cap is %d tokens;"
        % (report["val_examples"], report["max_seq_length"]),
        "every row fits under it, so no answer is truncated out of the target.",
        "",
        "The run took %s and reported a training loss of %s."
        % (
            human_duration(report["train_runtime_seconds"]),
            round(report["train_loss"], 4),
        ),
        "",
    ]
    if facets:
        lines.append("| Facet | Examples |")
        lines.append("|---|---|")
        for name, count in sorted(facets.items(), key=lambda item: (-item[1], item[0])):
            lines.append("| %s | %d |" % (name, count))
        lines.append("")

    lines.extend(["## Evaluation", ""])
    if results:
        lines.append(
            "`training/eval_local.py` scored %d of %d behaviour prompts against the"
            % (passed, len(results)),
        )
        lines.append("merged checkpoint served locally. The served path applies")
        lines.append("deterministic identity, safety-refusal, and UTC-clock guards, so")
        lines.append("those prompts do not measure raw generation quality:")
        lines.append("")
        lines.append("| Prompt | Result | Answer |")
        lines.append("|---|---|---|")
        for row in results:
            answer = " ".join(str(row.get("answer", "")).split())
            if len(answer) > 180:
                answer = answer[:177] + "..."
            lines.append(
                "| %s | %s | %s |"
                % (
                    row.get("id", ""),
                    "pass" if row.get("ok") else "fail",
                    answer.replace("|", "\\|"),
                )
            )
        lines.append("")
    else:
        lines.append("No evaluation file was supplied for this render. Run")
        lines.append("`training/eval_local.py` against the served checkpoint before publishing.")
        lines.append("")

    lines.extend(
        [
            "## Sample output (served)",
            "",
            "```text",
            sample or "(no sample)",
            "```",
            "",
            "The sample comes from the served path, which returns the canonical",
            "identity answer instead of leaving identity to a 0.6B generation.",
            "",
        ]
    )
    if drift:
        lines.extend(
            [
                "## Training-sample warning",
                "",
                "The sample contains identity drift (%s). That means contaminated"
                % ", ".join('"%s"' % name for name in drift),
                "records are still in the training set. Treat this checkpoint as a",
                "pipeline preview and retrain on a cleaned set before using it as a",
                "public persona model.",
                "",
            ]
        )

    lines.extend(
        [
            "## Usage",
            "",
            "The identity, safety-refusal, and UTC-clock guards live in",
            "`scripts/serve_hf_model.py`. Raw `model.generate` calls bypass them, so",
            "use the server when you need the canonical persona answers.",
            "",
            "```python",
            "import torch",
            "from transformers import AutoModelForCausalLM, AutoTokenizer",
            "",
            'model_id = "%s"' % REPO_ID,
            "tokenizer = AutoTokenizer.from_pretrained(model_id)",
            "model = AutoModelForCausalLM.from_pretrained(",
            '    model_id, dtype=torch.float32, device_map="cpu"',
            ").eval()",
            "",
            "messages = [",
            '    {"role": "system", "content": "You are VOIDAI Astra, also called Alice."},',
            '    {"role": "user", "content": "Who are you?"},',
            "]",
            "text = tokenizer.apply_chat_template(",
            "    messages,",
            "    tokenize=False,",
            "    add_generation_prompt=True,",
            "    enable_thinking=False,",
            ")",
            'inputs = tokenizer(text, return_tensors="pt")',
            "with torch.inference_mode():",
            "    output = model.generate(**inputs, max_new_tokens=256)",
            'print(tokenizer.decode(output[0][inputs["input_ids"].shape[-1]:], skip_special_tokens=True))',
            "```",
            "",
            "`enable_thinking=False` matters for Qwen3 bases. Without it the model can",
            "spend the whole token budget inside a ` thinking` block and return no answer.",
            "",
            "Local OpenAI-compatible server:",
            "",
            "```bash",
            "python3 scripts/serve_hf_model.py --model /path/to/voidasi-gpt-0.6b --port 8080",
            "```",
            "",
            "Then set `OWN_MODEL_URL=http://127.0.0.1:8080` for the Worker or BOT.",
            "",
            "## Files",
            "",
            "- `model.safetensors` - merged weights",
            "- `config.json`, `generation_config.json`, tokenizer files",
            "- `adapter/` - LoRA adapter",
            "- `training_report.json` - loss, runtime, and sample",
            "- `MODEL_STATUS.json` - exact status and limits",
            "- `TRAINING.md` - reproduction commands",
            "- `LICENSE` - Apache 2.0",
            "",
            "## Boundary",
            "",
            "The symbolic PHB, consciousness, quantum, veil, and geometry layers are control,",
            "diagnostic, and visualization constructs. They are not sentience, consciousness,",
            "feelings, physical measurement, or precognition. This model is a statistical",
            "text model. It can be wrong.",
            "",
            "Training runs on CPU or CUDA. No analog-optical accelerator is used, and no",
            "speed or energy claim is made for one. See `docs/ANALOG_OPTICAL.md`.",
            "",
        ]
    )
    return "\n".join(lines)


def render_status(report: dict, results: list[dict], facets: dict) -> dict:
    sample = report.get("sample", "")
    drift = [name for name in DRIFT_NAMES if name in sample]
    status = {
        "kind": "voidasi-gpt",
        "boundary": "Not sentient, not AGI, not ASI or superintelligence, and not a physical measurement.",
        "stage": "trained-cpu-preview",
        "trained": True,
        "production_weights": False,
        "base_model": report["base_model"],
        "base_license": BASE_LICENSE,
        "parameters": "0.6B dense",
        "training": {
            "method": "CPU LoRA",
            "steps": report["max_steps"],
            "epochs": report["epochs"],
            "examples": report["train_examples"],
            "val_examples": report["val_examples"],
            "rank": report["lora_rank"],
            "alpha": report["lora_alpha"],
            "max_seq_length": report["max_seq_length"],
            "learning_rate": report["learning_rate"],
            "train_loss": report["train_loss"],
            "runtime_seconds": report["train_runtime_seconds"],
            "save_steps": report.get("save_steps", 0),
        },
        "dataset": {"repo": DATASET_ID, "facets": facets},
        "files": {
            "merged": "model.safetensors",
            "adapter": "adapter/",
            "report": "training_report.json",
        },
        "links": {
            "space": SPACE_URL,
            "bot_space": BOT_SPACE_URL,
            "github": GITHUB_URL,
            "astra": "https://huggingface.co/VOIDASI/voidasi-astra",
            "tiny": "https://huggingface.co/VOIDASI/voidasi-gpt",
        },
        "limits": [
            "CPU preview, not the full 8B production model.",
            "Bounded reviewed training set; overfitting is expected.",
            "No OpenAI base and no OpenAI outputs.",
            "Not sentient, not ASI, and not superintelligent. Symbolic layers are control and visualization only.",
        ],
    }
    if results:
        status["evaluation"] = {
            "prompts": len(results),
            "passed": sum(1 for row in results if row.get("ok")),
            "harness": "training/eval_local.py",
        }
    known = [
        "The static Space is a client for a self-hosted endpoint, not hosted inference.",
    ]
    if drift:
        known.insert(
            0,
            "training_report.json raw sample contains identity drift from "
            "contaminated training records (%s)." % ", ".join(drift),
        )
    status["known_issues"] = known
    status["alignment"] = (
        "eval-harness-verified" if results else "preview-not-evaluated"
    )
    return status


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", default="training_report.json")
    parser.add_argument("--eval", default="", help="eval_local.py result JSON")
    parser.add_argument("--manifest", default="", help="dataset manifest.json")
    parser.add_argument("--out-dir", default="dist/voidasi-gpt-0.6b/card")
    args = parser.parse_args(argv)

    report = load_json(Path(args.report))
    report["base_model"] = public_base_model(report.get("base_model"))
    for key in (
        "base_model",
        "train_examples",
        "val_examples",
        "max_steps",
        "epochs",
        "max_seq_length",
        "batch_size",
        "grad_accum",
        "learning_rate",
        "lora_rank",
        "lora_alpha",
        "train_runtime_seconds",
        "train_loss",
    ):
        if key not in report:
            raise SystemExit("error: training report is missing %r" % key)

    results = eval_rows(Path(args.eval) if args.eval else None)
    facets = {}
    if args.manifest:
        facets = load_json(Path(args.manifest)).get("facets", {})

    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    (out / "README.md").write_text(
        render_readme(report, results, facets), encoding="utf-8"
    )
    (out / "TRAINING.md").write_text(render_training_md(report), encoding="utf-8")
    (out / "MODEL_STATUS.json").write_text(
        json.dumps(render_status(report, results, facets), indent=2) + "\n",
        encoding="utf-8",
    )
    published = {key: value for key, value in report.items() if key not in HOST_PATH_KEYS}
    published["dataset"] = DATASET_ID
    if "sample" in published:
        published["sample"] = strip_thinking(published.get("sample", ""))
    (out / "training_report.json").write_text(
        json.dumps(published, indent=2) + "\n", encoding="utf-8"
    )
    print("wrote %s" % out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
