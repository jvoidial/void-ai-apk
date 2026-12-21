"""Compute and corpus planning for VOIDASI model work.

The estimates are planning ranges, not quotes. They use a simple 6ND FLOP
model for pretraining and full fine-tuning, a smaller factor for QLoRA, and a
realistic MFU plus overhead multiplier. Replace the defaults with measured
throughput before committing to a budget.
"""

from __future__ import annotations

GPU_CATALOG = (
    {
        "id": "h100",
        "name": "NVIDIA H100 80GB SXM",
        "vram_gb": 80,
        "peak_bf16_tflops": 989,
        "price_low": 1.99,
        "price_high": 4.89,
        "notes": "Best default for 1B-7B pretraining. RunPod Community to Lambda on-demand range.",
    },
    {
        "id": "h200",
        "name": "NVIDIA H200 141GB",
        "vram_gb": 141,
        "peak_bf16_tflops": 989,
        "price_low": 3.59,
        "price_high": 5.29,
        "notes": "More memory for 13B-70B fine-tunes; price varies by host.",
    },
    {
        "id": "a100",
        "name": "NVIDIA A100 80GB",
        "vram_gb": 80,
        "peak_bf16_tflops": 312,
        "price_low": 0.81,
        "price_high": 3.19,
        "notes": "Cheap workhorse for 1B-8B. Vast.ai low end to Lambda on-demand.",
    },
    {
        "id": "l40s",
        "name": "NVIDIA L40S 48GB",
        "vram_gb": 48,
        "peak_bf16_tflops": 362,
        "price_low": 0.69,
        "price_high": 1.15,
        "notes": "Good value for 7B-8B QLoRA and inference.",
    },
    {
        "id": "t4",
        "name": "NVIDIA T4 16GB",
        "vram_gb": 16,
        "peak_bf16_tflops": 65,
        "price_low": 0.0,
        "price_high": 0.40,
        "notes": "Kaggle and Colab free tier. Use 4-bit QLoRA, short sequences, and adapter-only builds.",
    },
    {
        "id": "rtx4090",
        "name": "NVIDIA RTX 4090 24GB",
        "vram_gb": 24,
        "peak_bf16_tflops": 165,
        "price_low": 0.34,
        "price_high": 0.74,
        "notes": "Cheapest useful QLoRA card for 7B-8B at short sequence length.",
    },
    {
        "id": "rtx5090",
        "name": "NVIDIA RTX 5090 32GB",
        "vram_gb": 32,
        "peak_bf16_tflops": 210,
        "price_low": 0.55,
        "price_high": 1.10,
        "notes": "More VRAM than a 4090; check host reliability.",
    },
)

CORPUS_CATALOG = (
    {
        "id": "fineweb",
        "name": "FineWeb",
        "tokens": 15_000_000_000_000,
        "license": "ODC-By 1.0",
        "source": "HuggingFaceFW/fineweb",
        "notes": "English web text from 96 Common Crawl dumps. Strong general baseline.",
    },
    {
        "id": "fineweb-edu",
        "name": "FineWeb-Edu",
        "tokens": 1_300_000_000_000,
        "license": "ODC-By 1.0",
        "source": "HuggingFaceFW/fineweb-edu",
        "notes": "Education-filtered web text. The 10BT sample is practical for smoke tests.",
    },
    {
        "id": "dolma3",
        "name": "Dolma 3",
        "tokens": 5_900_000_000_000,
        "license": "ODC-By 1.0 (check subset terms)",
        "source": "allenai/dolma3",
        "notes": "Web, science PDFs, code, and reference text. Check each subset before shipping.",
    },
    {
        "id": "redpajama-v2",
        "name": "RedPajama-Data-v2",
        "tokens": 20_000_000_000_000,
        "license": "Apache 2.0 tooling; per-source data terms",
        "source": "togethercomputer/RedPajama-Data-V2",
        "notes": "30T raw tokens with quality signals; filter before use.",
    },
    {
        "id": "slimpajama",
        "name": "SlimPajama",
        "tokens": 627_000_000_000,
        "license": "Apache 2.0",
        "source": "cerebras/SlimPajama-627B",
        "notes": "Deduplicated multi-source corpus. Good for a 1B-3B run.",
    },
    {
        "id": "the-stack-v2",
        "name": "The Stack v2",
        "tokens": 0,
        "license": "Per-document licence and opt-outs",
        "source": "bigcode/the-stack-v2",
        "notes": "Code corpus. Filter by licence and honour opt-outs before training.",
    },
    {
        "id": "wikipedia",
        "name": "Wikipedia",
        "tokens": 4_000_000_000,
        "license": "CC BY-SA 4.0",
        "source": "wikimedia/wikipedia",
        "notes": "High-quality reference text. Attribution and share-alike apply.",
    },
    {
        "id": "tinystories",
        "name": "TinyStories",
        "tokens": 500_000_000,
        "license": "CDLA-Sharing-1.0",
        "source": "roneneldan/TinyStories",
        "notes": "Small synthetic stories for a 10M-100M smoke model.",
    },
)

GRANTS = (
    {
        "program": "Kaggle Notebooks",
        "credits": "~30 GPU hours/week, 2x T4",
        "eligibility": "Verified account; no credit card",
        "route": "kaggle.com/docs/efficient-gpu-usage",
        "caveat": "12-hour session cap; not for always-on serving.",
    },
    {
        "program": "Google Colab",
        "credits": "Free T4; Pro $9.99/mo, Pro+ $49.99/mo",
        "eligibility": "Google account",
        "route": "colab.research.google.com",
        "caveat": "Free GPU allowance is unpublished and availability-limited.",
    },
    {
        "program": "Lightning AI",
        "credits": "15 free credits/month (~22 T4 hours)",
        "eligibility": "New account",
        "route": "lightning.ai",
        "caveat": "Credits change; check the current plan.",
    },
    {
        "program": "Modal",
        "credits": "$30/month free; startup $500-$50K",
        "eligibility": "Startup under 5 years for the startup tier",
        "route": "modal.com/startups",
        "caveat": "Serverless; good for burst jobs, not a free cluster.",
    },
    {
        "program": "NVIDIA Inception",
        "credits": "No fixed cash; partner credits and discounts",
        "eligibility": "Incorporated AI startup under 10 years",
        "route": "nvidia.com/inception",
        "caveat": "Gateway program; unlocks Nebius, CoreWeave, and AWS paths.",
    },
    {
        "program": "Nebius AI Lift",
        "credits": "$5K-$150K plus $10K inference",
        "eligibility": "Inception member; bootstrap to pre-Series B",
        "route": "nebius.com/ai-lift",
        "caveat": "Requires Inception membership; capacity varies.",
    },
    {
        "program": "AWS Activate",
        "credits": "$1K-$5K self-funded; up to $200K portfolio",
        "eligibility": "Startup under 10 years; portfolio needs an Org ID",
        "route": "aws.amazon.com/activate",
        "caveat": "Portfolio tier needs an accelerator, VC, or angel.",
    },
    {
        "program": "Google for Startups Cloud",
        "credits": "Up to $350K over two years for AI-first",
        "eligibility": "VC-funded AI-first startup up to Series A",
        "route": "cloud.google.com/startup",
        "caveat": "Credits do not cover third-party models.",
    },
    {
        "program": "Microsoft for Startups",
        "credits": "Up to $150K Azure; $1K-$5K entry",
        "eligibility": "Software startup; referral for the top tier",
        "route": "microsoft.com/startups",
        "caveat": "Tiered; the largest amounts need a partner referral.",
    },
    {
        "program": "TPU Research Cloud",
        "credits": "Free Cloud TPU cluster for open research",
        "eligibility": "Researchers anywhere; public sharing required",
        "route": "sites.research.google/trc",
        "caveat": "Compute only; VMs and storage may cost a little.",
    },
    {
        "program": "NAIRR Pilot",
        "credits": "In-kind GPU and cloud allocations",
        "eligibility": "US academic, nonprofit, federal, or startup with a federal grant",
        "route": "nairr.org",
        "caveat": "Reviewed request; startups need federal grant support.",
    },
    {
        "program": "EuroHPC AI Factories",
        "credits": "Free GPU hours; Playground to 50K+ Fast Lane",
        "eligibility": "EU SMEs and startups for innovation",
        "route": "access.eurohpc-ju.europa.eu",
        "caveat": "EU/associated-country entities; capacity varies by system.",
    },
    {
        "program": "CoreWeave Accelerator",
        "credits": "Custom credits and discounts",
        "eligibility": "AI/ML startup; often Inception-linked",
        "route": "coreweave.com/startups",
        "caveat": "Application and capacity review.",
    },
    {
        "program": "RunPod Startup",
        "credits": "Up to $1K for startups under $1M raised",
        "eligibility": "Early startup",
        "route": "runpod.io/startups",
        "caveat": "Small credit; useful for a first QLoRA run.",
    },
    {
        "program": "Vast.ai Startup",
        "credits": "Up to $2.5K",
        "eligibility": "AI workload migration",
        "route": "vast.ai/startup",
        "caveat": "Marketplace reliability varies by host.",
    },
    {
        "program": "Groq for Startups",
        "credits": "$10K inference credits",
        "eligibility": "Selected startups or VC referral",
        "route": "groq.com/startups",
        "caveat": "Inference, not training.",
    },
)

MODE_FACTORS = {
    "pretrain": 6.0,
    "full-finetune": 6.0,
    "qlora": 3.5,
}


def gpu(gpu_id: str) -> dict:
    for item in GPU_CATALOG:
        if item["id"] == gpu_id:
            return dict(item)
    raise ValueError("unknown GPU: %s" % gpu_id)


def estimate(
    params_b: float,
    tokens_b: float,
    mode: str = "pretrain",
    gpu_id: str = "h100",
    mfu: float = 0.35,
    overhead: float = 2.5,
) -> dict:
    if params_b <= 0 or tokens_b <= 0:
        raise ValueError("params_b and tokens_b must be positive")
    if mode not in MODE_FACTORS:
        raise ValueError("unknown mode: %s" % mode)
    if not 0.05 <= mfu <= 0.9:
        raise ValueError("mfu must be between 0.05 and 0.9")
    if overhead < 1:
        raise ValueError("overhead must be at least 1")

    hardware = gpu(gpu_id)
    flops = MODE_FACTORS[mode] * params_b * 1e9 * tokens_b * 1e9
    effective_tflops = hardware["peak_bf16_tflops"] * mfu
    gpu_hours = flops / (effective_tflops * 1e12 * 3600) * overhead
    cost_low = gpu_hours * hardware["price_low"]
    cost_high = gpu_hours * hardware["price_high"]
    return {
        "params_b": params_b,
        "tokens_b": tokens_b,
        "tokens_per_param": tokens_b / params_b,
        "mode": mode,
        "gpu": hardware,
        "mfu": mfu,
        "overhead": overhead,
        "flops": flops,
        "gpu_hours": gpu_hours,
        "cost_low": cost_low,
        "cost_high": cost_high,
        "notes": (
            "Planning range only. Measure tokens/s on the target host before "
            "committing budget. MoE models should use active parameters."
        ),
    }


def recommended_tiers() -> tuple[dict, ...]:
    return (
        estimate(0.1, 2.0, "pretrain", "h100"),
        estimate(1.0, 20.0, "pretrain", "h100"),
        estimate(7.0, 140.0, "pretrain", "h100"),
        estimate(70.0, 1400.0, "pretrain", "h100"),
    )


def corpus_for(tokens_b: float) -> list[dict]:
    target = tokens_b * 1e9
    options = []
    for item in CORPUS_CATALOG:
        if item["tokens"] >= target:
            options.append(dict(item))
    return options


def text_plan() -> str:
    lines = [
        "VOIDASI COMPUTE PLAN",
        "",
        "Assumptions: 6ND pretraining FLOPs, 35% MFU, 2.5x real-world overhead,",
        "H100 SXM at $1.99-$4.89/GPU-hour. These are ranges, not quotes.",
        "",
        "%-8s %-10s %-9s %-14s %s" % ("params", "tokens", "tok/param", "GPU-hours", "cost"),
    ]
    for item in recommended_tiers():
        lines.append(
            "%-8s %-10s %-9.0f %-14s $%s-$%s"
            % (
                "%gB" % item["params_b"],
                "%gB" % item["tokens_b"],
                item["tokens_per_param"],
                format(item["gpu_hours"], ",.0f"),
                format(item["cost_low"], ",.0f"),
                format(item["cost_high"], ",.0f"),
            )
        )
    lines.extend([
        "",
        "Reading:",
        "  0.1B / 2B tokens is a pipeline smoke test, not a product model.",
        "  1B / 20B tokens is the first credible from-scratch VOIDASI model.",
        "  7B / 140B tokens is a serious model and a serious bill.",
        "  70B / 1.4T tokens is frontier-scale and needs grants or investors.",
        "",
        "Start with the 1B tier. It proves the corpus, tokenizer, training loop,",
        "evaluation, and serving path without burning a year of budget.",
        "",
        "For a first owned model, QLoRA on an open-weight 8B-20B base is still",
        "cheaper and better than a 1B from-scratch model. Use the 1B run to learn",
        "the pipeline, not to beat the base model.",
    ])
    return "\n".join(lines)


def text_corpora() -> str:
    lines = ["VOIDASI CORPUS OPTIONS", ""]
    for item in CORPUS_CATALOG:
        tokens = "unknown" if not item["tokens"] else "%.1fT" % (item["tokens"] / 1e12)
        lines.append("%-16s %-10s %s" % (item["id"], tokens, item["license"]))
        lines.append("  source: " + item["source"])
        lines.append("  notes: " + item["notes"])
    lines.append("")
    lines.append(
        "Use streaming or bounded samples first. Do not download a multi-terabyte "
        "corpus before the tokenizer and training loop are measured."
    )
    return "\n".join(lines)


def text_grants() -> str:
    lines = ["VOIDASI COMPUTE GRANTS AND FREE TIERS", ""]
    for item in GRANTS:
        lines.append(item["program"])
        lines.append("  credits: " + item["credits"])
        lines.append("  eligibility: " + item["eligibility"])
        lines.append("  route: " + item["route"])
        lines.append("  caveat: " + item["caveat"])
    lines.append("")
    lines.append(
        "Apply in this order if bootstrapped: Kaggle/Colab for smoke tests, "
        "NVIDIA Inception, then Modal or RunPod, then Nebius or a hyperscaler "
        "credit program. Do not apply to a program you cannot use lawfully."
    )
    return "\n".join(lines)


def text_estimate(item: dict) -> str:
    return "\n".join([
        "mode: %s" % item["mode"],
        "params: %gB" % item["params_b"],
        "tokens: %gB" % item["tokens_b"],
        "tokens per parameter: %.1f" % item["tokens_per_param"],
        "GPU: %s" % item["gpu"]["name"],
        "MFU: %.0f%%" % (item["mfu"] * 100),
        "overhead: %.1fx" % item["overhead"],
        "FLOPs: %.3e" % item["flops"],
        "GPU-hours: %.1f" % item["gpu_hours"],
        "cost: $%s-$%s" % (format(item["cost_low"], ",.0f"), format(item["cost_high"], ",.0f")),
        item["notes"],
    ])
