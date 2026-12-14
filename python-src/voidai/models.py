"""Model and mode catalog shared by the CLI, bot, and desktop client.

The Worker remains the routing authority. This catalog exists so the desktop
and bot surfaces expose the same modes and image choices as the mobile UI
instead of maintaining a smaller private list.
"""

from . import phb, premium


DEFAULT_CHAT_MODEL = "openai/gpt-oss-120b"
FALLBACK_PROVIDERS = ("openrouter", "gemini", "workers-ai")
CONSENSUS_MODELS = (
    "openai/gpt-oss-120b",
    "openai/gpt-oss-20b",
)
IMAGE_MODELS = ("flux", "turbo", "kontext")
IMAGE_MODEL_LABELS = {"flux": "FLUX", "turbo": "TURBO", "kontext": "KONTEXT"}
VISION_GROQ_MODELS = ("meta-llama/llama-4-maverick-17b-128e-instruct",)
VISION_OPENROUTER_MODELS = (
    "google/gemini-3.5-flash",
    "openai/gpt-4o-mini",
    "qwen/qwen2.5-vl-72b-instruct",
    "anthropic/claude-sonnet-5",
)
VISION_GEMINI_MODELS = ("gemini-2.5-flash", "gemini-2.0-flash", "gemini-1.5-flash")
WORKERS_AI_VISION_MODELS = (
    "@cf/meta/llama-3.2-11b-vision-instruct",
    "@cf/llava-hf/llava-1.5-7b-hf",
)
WORKERS_AI_CHAT_MODELS = (
    "@cf/meta/llama-3.1-8b-instruct",
    "@cf/meta/llama-3.3-70b-instruct-fp8-fast",
)
ASTRA_MODELS = ("voidai-astra", "voidai-gpt")

# Optional external answer engines. These are never bundled with the app and
# never become part of the weightless symbolic calibration.
REMOTE_MODELS = {
    "deepseek-v4.1-flash-1214": {
        "id": "deepseek-ai/DeepSeek-V4.1-Flash-1214",
        "name": "DeepSeek V4.1 Flash 1214",
        "parameters": "763B (763,205,315,794; FP8/I8 MoE)",
        "context_tokens": 1048576,
        "license": "MIT",
        "pipeline": "image-text-to-text",
        "serving": (
            "DeepSeek reference inference with 8-way model parallel, or an "
            "OpenAI-compatible host that supports the deepseek_v41 architecture"
        ),
        "remote_only": True,
        "weightless": "unchanged; this is an optional answer engine, not symbolic calibration",
        "note": (
            "Use --base-url/OPENAI_BASE_URL and --model/VOIDAI_MODEL. "
            "Do not download 763B weights into the app, desktop client, or Worker."
        ),
    },
}


def catalog():
    return {
        "chat_modes": dict(phb.MODES),
        "bot_modes": list(phb.MODES),
        "image_models": list(IMAGE_MODELS),
        "image_model_labels": dict(IMAGE_MODEL_LABELS),
        "routing": {
            "primary": DEFAULT_CHAT_MODEL,
            "fallbacks": list(FALLBACK_PROVIDERS),
            "consensus": list(CONSENSUS_MODELS),
            "vision": {
                "groq": list(VISION_GROQ_MODELS),
                "openrouter": list(VISION_OPENROUTER_MODELS),
                "gemini": list(VISION_GEMINI_MODELS),
                "workers_ai": list(WORKERS_AI_VISION_MODELS),
            },
            "workers_ai_chat": list(WORKERS_AI_CHAT_MODELS),
            "astra": list(ASTRA_MODELS),
        },
        "astra": {
            "models": list(ASTRA_MODELS),
            "worker": "voidai-gpt",
            "full_weights": "Hugging Face Inference Endpoint or vLLM",
        },
        "remote_models": {name: dict(info) for name, info in REMOTE_MODELS.items()},
        "premium": premium.describe(),
    }
