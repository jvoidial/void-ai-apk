#!/usr/bin/env python3
"""Scan public Hugging Face metadata for China/Japan Astra base candidates.

This script only reads official model metadata. It does not download weights,
scrape closed-model outputs, or bypass access controls.
"""

from __future__ import annotations

import argparse
import json
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable, Iterable

HF_API = "https://huggingface.co/api/models"
USER_AGENT = "VOIDAI-Astra-Source-Scan/1.0 (+https://github.com/jvoidial/void-ai-apk)"

PERMISSIVE_LICENSES = {
    "apache-2.0",
    "mit",
    "bsd-2-clause",
    "bsd-3-clause",
    "isc",
    "unlicense",
    "cc0-1.0",
}
CONDITIONAL_LICENSES = {
    "cc-by-4.0",
    "cc-by-sa-4.0",
    "openrail",
    "openrail++",
    "bigscience-openrail-m",
    "llama3",
    "llama3.1",
    "llama3.2",
    "llama4",
    "gemma",
    "qwen",
    "deepseek",
    "other",
}
NONCOMMERCIAL_LICENSES = {
    "cc-by-nc-4.0",
    "cc-by-nc-sa-4.0",
    "cc-by-nc-nd-4.0",
    "non-commercial",
    "noncommercial",
}

LLM_PIPELINES = {
    "text-generation",
    "text2text-generation",
    "image-text-to-text",
    "any-to-any",
    "visual-question-answering",
    "audio-text-to-text",
}

# OCR, embedding, speech, and 3D assets are useful tools, but they are not
# Astra base models. Keep the shortlist focused on generative text/VLM bases.
NON_ASTRA_TERMS = (
    "ocr",
    "embedding",
    "clip",
    "3d",
    "tts",
    "whisper",
    "asr",
    "diffusion",
    "stable-diffusion",
    "sdxl",
    "controlnet",
    "segmentation",
    "detection",
    "depth",
    "pose",
    "vae",
    "image-to-image",
    "video-to-video",
    "text-to-image",
    "image-to-3d",
)


@dataclass(frozen=True)
class Org:
    region: str
    author: str
    company: str
    filter_terms: tuple[str, ...] = ()


ORGS: tuple[Org, ...] = (
    Org("China", "Qwen", "Alibaba"),
    Org("China", "deepseek-ai", "DeepSeek"),
    Org("China", "zai-org", "Zhipu / Z.ai"),
    Org("China", "moonshotai", "Moonshot AI"),
    Org("China", "tencent", "Tencent"),
    Org("China", "baidu", "Baidu"),
    Org("China", "01-ai", "01.AI"),
    Org("China", "internlm", "Shanghai AI Lab"),
    Org("China", "baichuan-inc", "Baichuan"),
    Org("China", "MiniMaxAI", "MiniMax"),
    Org("China", "ByteDance-Seed", "ByteDance"),
    Org("China", "OpenBMB", "OpenBMB"),
    Org("China", "THUDM", "Tsinghua / Zhipu"),
    Org("China", "stepfun-ai", "StepFun"),
    Org("China", "XiaomiMiMo", "Xiaomi"),
    Org("Japan", "Rakuten", "Rakuten"),
    Org("Japan", "llm-jp", "LLM-jp"),
    Org("Japan", "SakanaAI", "Sakana AI"),
    Org("Japan", "cyberagent", "CyberAgent"),
    Org("Japan", "sbintuitions", "SoftBank"),
    Org("Japan", "stockmark", "Stockmark"),
    Org("Japan", "elyza", "ELYZA"),
    Org("Japan", "rinna", "rinna"),
    Org("Japan", "pfnet", "Preferred Networks"),
    Org("Japan", "abeja", "Abeja"),
    Org("Japan", "stabilityai", "Stability AI Japan", ("japanese", "ja", "jp")),
)


TRAINING_VENDORS: tuple[dict[str, str], ...] = (
    {"name": "NVIDIA NeMo", "category": "Training framework", "url": "https://www.nvidia.com/en-us/ai-data-science/generative-ai/nemo-framework/"},
    {"name": "PyTorch", "category": "Training framework", "url": "https://pytorch.org"},
    {"name": "JAX", "category": "Training framework", "url": "https://jax.readthedocs.io"},
    {"name": "Megatron-LM", "category": "Training framework", "url": "https://github.com/NVIDIA/Megatron-LM"},
    {"name": "DeepSpeed", "category": "Training framework", "url": "https://www.deepspeed.ai"},
    {"name": "Ray Train", "category": "Training orchestration", "url": "https://docs.ray.io/en/latest/train/train.html"},
    {"name": "Determined AI", "category": "Training platform", "url": "https://www.determined.ai"},
    {"name": "Unsloth", "category": "QLoRA", "url": "https://unsloth.ai"},
    {"name": "Axolotl", "category": "Fine-tuning", "url": "https://axolotl.ai"},
    {"name": "LLaMA-Factory", "category": "Fine-tuning", "url": "https://github.com/hiyouga/LLaMA-Factory"},
    {"name": "Hugging Face TRL", "category": "Post-training", "url": "https://huggingface.co/docs/trl"},
    {"name": "AWS SageMaker", "category": "Managed training", "url": "https://aws.amazon.com/sagemaker/"},
    {"name": "Google Vertex AI", "category": "Managed training", "url": "https://cloud.google.com/vertex-ai"},
    {"name": "Azure AI Foundry", "category": "Managed training", "url": "https://azure.microsoft.com/en-us/products/ai-foundry"},
    {"name": "NVIDIA DGX Cloud", "category": "GPU compute", "url": "https://www.nvidia.com/en-us/data-center/dgx-cloud/"},
    {"name": "Lambda", "category": "GPU compute", "url": "https://lambda.ai"},
    {"name": "CoreWeave", "category": "GPU compute", "url": "https://www.coreweave.com"},
    {"name": "RunPod", "category": "GPU compute", "url": "https://www.runpod.io"},
    {"name": "Modal", "category": "Serverless GPU", "url": "https://modal.com"},
    {"name": "Together AI", "category": "Fine-tuning and inference", "url": "https://www.together.ai"},
    {"name": "Fireworks AI", "category": "Fine-tuning and inference", "url": "https://fireworks.ai"},
    {"name": "Databricks Mosaic AI", "category": "Managed training", "url": "https://www.databricks.com/product/machine-learning"},
    {"name": "Scale AI", "category": "Data engine", "url": "https://scale.com"},
    {"name": "Surge AI", "category": "Data engine", "url": "https://www.surgehq.ai"},
    {"name": "Appen", "category": "Data engine", "url": "https://www.appen.com"},
    {"name": "Labelbox", "category": "Data labeling", "url": "https://labelbox.com"},
    {"name": "Snorkel AI", "category": "Programmatic labeling", "url": "https://snorkel.ai"},
    {"name": "Alibaba Cloud PAI", "category": "China cloud training", "url": "https://www.alibabacloud.com/product/machine-learning"},
    {"name": "Baidu AI Cloud", "category": "China cloud training", "url": "https://cloud.baidu.com"},
    {"name": "Tencent Cloud TI", "category": "China cloud training", "url": "https://cloud.tencent.com/product/ti"},
    {"name": "Huawei Cloud ModelArts", "category": "China cloud training", "url": "https://www.huaweicloud.com/product/modelarts.html"},
    {"name": "Rakuten AI", "category": "Japan model lab", "url": "https://rakuten.ai"},
    {"name": "Sakana AI", "category": "Japan model lab", "url": "https://sakana.ai"},
    {"name": "LLM-jp", "category": "Japan model lab", "url": "https://llm-jp.nii.ac.jp"},
    {"name": "Preferred Networks", "category": "Japan model lab", "url": "https://www.preferred.jp"},
    {"name": "Fujitsu Kozuchi", "category": "Japan AI platform", "url": "https://www.fujitsu.com/global/services/ai/kozuchi/"},
    {"name": "SB Intuitions", "category": "Japan model lab", "url": "https://www.sbintuitions.co.jp"},
    {"name": "CyberAgent AI Lab", "category": "Japan model lab", "url": "https://www.cyberagent.co.jp/en/technology/ai/"},
    {"name": "Abeja", "category": "Japan model lab", "url": "https://www.abejainc.com"},
)


ROBOTICS_SOURCES: tuple[dict[str, str], ...] = (
    {
        "name": "Unitree",
        "region": "China",
        "url": "https://www.unitree.com",
        "focus": "Quadruped and humanoid hardware; no sentience claim.",
    },
    {
        "name": "UBTech",
        "region": "China",
        "url": "https://www.ubtrobot.com",
        "focus": "Service and humanoid robotics; no sentience claim.",
    },
    {
        "name": "Fourier Intelligence",
        "region": "China",
        "url": "https://www.fourierintelligence.com",
        "focus": "Rehabilitation and humanoid robotics.",
    },
    {
        "name": "AgiBot",
        "region": "China",
        "url": "https://www.agibot.com",
        "focus": "Embodied AI and humanoid platforms.",
    },
    {
        "name": "Matrix Robotics",
        "region": "China",
        "url": "https://www.matrixrobotics.ai",
        "focus": "MATRIX-3 humanoid; no verified consciousness.",
    },
    {
        "name": "Honda",
        "region": "Japan",
        "url": "https://global.honda",
        "focus": "ASIMO-era humanoid research; not sentient.",
    },
    {
        "name": "Toyota Research Institute",
        "region": "Japan / US",
        "url": "https://www.tri.global",
        "focus": "Robotics and embodied AI research.",
    },
    {
        "name": "Kawasaki Robotics",
        "region": "Japan",
        "url": "https://kawasaki-robotics.com",
        "focus": "Industrial robotics and automation.",
    },
    {
        "name": "SoftBank Robotics",
        "region": "Japan",
        "url": "https://www.softbankrobotics.com",
        "focus": "Pepper and NAO platforms; not sentient.",
    },
)


def classify_license(license_name: str) -> str:
    parts = [p for p in re.split(r"[\s,]+", (license_name or "").lower()) if p]
    if any(p in NONCOMMERCIAL_LICENSES for p in parts):
        return "noncommercial"
    if any(p in PERMISSIVE_LICENSES for p in parts):
        return "permissive"
    if any(p in CONDITIONAL_LICENSES for p in parts):
        return "conditional"
    return "review"


def parse_size_b(model_id: str) -> str:
    match = re.search(r"(?<![A-Za-z0-9])(\d+(?:\.\d+)?)B(?![A-Za-z0-9])", model_id or "")
    return f"{match.group(1)}B" if match else ""


def is_candidate(model: dict, org: Org) -> bool:
    if model.get("private"):
        return False
    model_id = str(model.get("id") or model.get("modelId") or "").lower()
    tags = " ".join(str(t) for t in (model.get("tags") or [])).lower()
    if org.filter_terms and not any(term in model_id or term in tags for term in org.filter_terms):
        return False
    pipeline = str(model.get("pipeline_tag") or "").strip()
    if pipeline and pipeline not in LLM_PIPELINES:
        return False
    if any(term in model_id or term in tags for term in NON_ASTRA_TERMS):
        return False
    return True


def fetch_json(url: str, timeout: float) -> object:
    request = urllib.request.Request(
        url,
        headers={"User-Agent": USER_AGENT, "Accept": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:  # nosec B310
        return json.loads(response.read().decode("utf-8"))


def scan_org(
    org: Org,
    limit: int,
    timeout: float,
    delay: float,
    fetcher: Callable[[str, float], object] = fetch_json,
) -> tuple[list[dict], str | None]:
    params = urllib.parse.urlencode(
        {
            "author": org.author,
            "limit": max(1, limit),
            "sort": "downloads",
            "direction": -1,
        }
    )
    url = f"{HF_API}?{params}"
    try:
        payload = fetcher(url, timeout)
    except urllib.error.HTTPError as exc:
        if exc.code == 404:
            return [], None
        return [], f"HTTP {exc.code}"
    except Exception as exc:  # noqa: BLE001 - report source failures, keep scanning
        return [], str(exc)

    if not isinstance(payload, list):
        return [], "unexpected response"

    models: list[dict] = []
    for item in payload:
        if not isinstance(item, dict) or not is_candidate(item, org):
            continue
        model_id = str(item.get("id") or item.get("modelId") or "").strip()
        if not model_id:
            continue
        tags = [str(tag) for tag in (item.get("tags") or [])]
        licenses = sorted(
            {tag.split(":", 1)[1] for tag in tags if tag.startswith("license:") and ":" in tag}
        )
        license_name = ", ".join(licenses) if licenses else "unknown"
        models.append(
            {
                "id": model_id,
                "url": f"https://huggingface.co/{model_id}",
                "region": org.region,
                "company": org.company,
                "author": org.author,
                "size": parse_size_b(model_id),
                "downloads": int(item.get("downloads") or 0),
                "likes": int(item.get("likes") or 0),
                "pipeline_tag": item.get("pipeline_tag") or "",
                "library_name": item.get("library_name") or "",
                "license": license_name,
                "license_status": classify_license(license_name),
                "gated": bool(item.get("gated")),
                "created_at": item.get("createdAt") or "",
                "tags": tags,
            }
        )
    time.sleep(max(0.0, delay))
    return models, None


def _table(rows: Iterable[dict]) -> str:
    lines = [
        "| Model | Size | Downloads | Likes | License | Status | Pipeline |",
        "|---|---:|---:|---:|---|---|---|",
    ]
    for row in rows:
        model = str(row["id"]).replace("|", "\\|")
        license_name = str(row["license"]).replace("|", "\\|")
        lines.append(
            "| [{model}]({url}) | {size} | {downloads:,} | {likes:,} | {license} | {status} | {pipeline} |".format(
                model=model,
                url=row["url"],
                size=row.get("size") or "?",
                downloads=row.get("downloads", 0),
                likes=row.get("likes", 0),
                license=license_name,
                status=row["license_status"],
                pipeline=row.get("pipeline_tag") or "?",
            )
        )
    return "\n".join(lines)


def build_report(document: dict) -> str:
    models = document.get("models") or []
    generated = document.get("generated_at") or ""
    lines = [
        "# VOIDAI Astra source scan: China and Japan",
        "",
        f"Generated: {generated}",
        "",
        "Scope: official Hugging Face model metadata only. This scan does not download",
        "weights, scrape closed-model outputs, or bypass access controls. License status",
        "is a heuristic, not legal advice.",
        "",
        "## Summary",
        "",
        "| Region | Models | Permissive | Conditional | Noncommercial | Review |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for region in ("China", "Japan"):
        subset = [m for m in models if m.get("region") == region]
        counts = {status: 0 for status in ("permissive", "conditional", "noncommercial", "review")}
        for model in subset:
            counts[model.get("license_status", "review")] = counts.get(model.get("license_status", "review"), 0) + 1
        lines.append(
            f"| {region} | {len(subset)} | {counts['permissive']} | {counts['conditional']} | "
            f"{counts['noncommercial']} | {counts['review']} |"
        )
    lines.append("")

    for region in ("China", "Japan"):
        subset = [m for m in models if m.get("region") == region]
        lines.extend([f"## {region}", "", _table(subset), ""])

    lines.extend(
        [
            "## Training and compute vendors",
            "",
            "These vendors provide training software, compute, data, or regional model",
            "work. None of them provides GPT-6 Astra weights. Verify current licenses,",
            "data-residency rules, and export-control constraints before contracting.",
            "",
            "| Vendor | Category |",
            "|---|---|",
        ]
    )
    for item in TRAINING_VENDORS:
        lines.append(f"| [{item['name']}]({item['url']}) | {item['category']} |")
    lines.extend(
        [
            "",
            "## Humanoid and robotics sources",
            "",
            "These are hardware and embodied-AI companies, not sentient models. Treat",
            "their marketing language as product positioning, not evidence of consciousness.",
            "",
            "| Company | Region | Focus |",
            "|---|---|---|",
        ]
    )
    for item in ROBOTICS_SOURCES:
        lines.append(f"| [{item['name']}]({item['url']}) | {item['region']} | {item['focus']} |")
    lines.extend(
        [
            "",
            "## MX3 clarification",
            "",
            "The verifiable MX3 is MemryX's edge AI accelerator, not a sentient humanoid.",
            "Matrix Robotics' MATRIX-3 is a humanoid robot, but no verified consciousness.",
            "",
            "## Recommended next step",
            "",
            "1. Pick one permissive base from the table above.",
            "2. Review the exact model card and license before downloading.",
            "3. Build Astra data with `./astra/build_astra_data.sh`.",
            "4. Fine-tune with `./astra/train_astra.sh` on a 16-24 GB GPU.",
            "5. Serve with `./astra/serve_astra.sh` and set `OWN_MODEL_URL`.",
            "",
        ]
    )
    if document.get("errors"):
        lines.extend(["## Source errors", ""])
        for error in document["errors"]:
            lines.append(f"- {error}")
        lines.append("")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", default="astra/sources/latest.json", help="JSON output path")
    parser.add_argument("--report", default="docs/ASTRA_SOURCE_SCAN.md", help="Markdown report path")
    parser.add_argument("--limit-per-org", type=int, default=8, help="Models per organisation")
    parser.add_argument("--timeout", type=float, default=30.0, help="HTTP timeout in seconds")
    parser.add_argument("--delay", type=float, default=0.75, help="Delay between organisations")
    parser.add_argument("--region", choices=("all", "china", "japan"), default="all")
    args = parser.parse_args(argv)

    selected = [
        org
        for org in ORGS
        if args.region == "all" or org.region.lower() == args.region
    ]
    all_models: list[dict] = []
    errors: list[str] = []
    for index, org in enumerate(selected):
        models, error = scan_org(org, args.limit_per_org, args.timeout, args.delay)
        all_models.extend(models)
        if error:
            errors.append(f"{org.company} ({org.author}): {error}")
        print(f"{org.region:5s} {org.company:22s} {len(models):2d} models" + (f"  ERROR: {error}" if error else ""))
        if index == len(selected) - 1:
            break

    document = {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "scope": "Hugging Face public model metadata only; no weights downloaded",
        "orgs": [asdict(org) for org in selected],
        "models": sorted(
            all_models,
            key=lambda m: (m["region"], -m["downloads"], m["id"]),
        ),
        "errors": errors,
    }

    out_path = Path(args.out)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(document, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    report_path = Path(args.report)
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(build_report(document), encoding="utf-8")

    print(f"\nWrote {out_path} ({len(all_models)} models)")
    print(f"Wrote {report_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
