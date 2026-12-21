"""Read and audit GLP (GGUF Layer Projection) steering vectors.

GLP is a small runtime intervention: a GGUF file carries per-layer unit
directions and the reader applies ``h <- h - alpha * (h . d) d`` at the
listed residual-stream layers. It is not a model checkpoint and it does not
remove the base weights. This module is deliberately stdlib-only so a serving
host can audit a vector before it starts a model.

Spec: https://github.com/msuiche/weightless/blob/main/docs/spec/GLP.md
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import struct
import urllib.request
from pathlib import Path

MAGIC = b"GGUF"
HOOK_POINT = "residual_stream_post_layer"
_DIRECTION_RE = re.compile(r"direction\.(\d+)(?:\.(\d+))?$")
_FMT = {0: "<B", 1: "<b", 2: "<H", 3: "<h", 4: "<I", 5: "<i", 6: "<f", 7: "<B", 10: "<Q", 11: "<q", 12: "<d"}
_SIZE = {0: 1, 1: 1, 2: 2, 3: 2, 4: 4, 5: 4, 6: 4, 7: 1, 10: 8, 11: 8, 12: 8}
_TENSOR_TYPES = {0: "F32", 1: "F16", 2: "Q4_0", 3: "Q4_1", 6: "Q5_0", 7: "Q5_1", 8: "Q8_0", 9: "Q8_1"}


class GLPError(ValueError):
    """A vector failed a reader-conformance gate."""


def _string(data: bytes, offset: int) -> tuple[str, int]:
    if offset + 8 > len(data):
        raise GLPError("truncated GGUF string length")
    (length,) = struct.unpack_from("<Q", data, offset)
    offset += 8
    end = offset + length
    if end > len(data):
        raise GLPError("truncated GGUF string")
    try:
        return data[offset:end].decode("utf-8"), end
    except UnicodeDecodeError as exc:
        raise GLPError("invalid UTF-8 in GGUF string") from exc


def _value(data: bytes, offset: int, kind: int):
    if kind == 8:
        return _string(data, offset)
    if kind == 9:
        if offset + 12 > len(data):
            raise GLPError("truncated GGUF array")
        elem, count = struct.unpack_from("<IQ", data, offset)
        offset += 12
        values = []
        for _ in range(count):
            item, offset = _value(data, offset, elem)
            values.append(item)
        return values, offset
    if kind not in _FMT:
        raise GLPError("unsupported GGUF metadata type %s" % kind)
    size = _SIZE[kind]
    if offset + size > len(data):
        raise GLPError("truncated GGUF metadata value")
    return struct.unpack_from(_FMT[kind], data, offset)[0], offset + size


def _read_gguf(path: str | Path) -> dict:
    path = Path(path)
    data = path.read_bytes()
    if len(data) < 24 or data[:4] != MAGIC:
        raise GLPError("%s: not a GGUF file" % path)
    version, tensor_count, kv_count = struct.unpack_from("<IQQ", data, 4)
    if version != 3:
        raise GLPError("%s: GGUF version %s, expected 3" % (path, version))
    offset = 24
    metadata = {}
    for _ in range(kv_count):
        key, offset = _string(data, offset)
        if offset + 4 > len(data):
            raise GLPError("truncated metadata type")
        kind = struct.unpack_from("<I", data, offset)[0]
        offset += 4
        value, offset = _value(data, offset, kind)
        metadata[key] = value
    tensors = []
    for _ in range(tensor_count):
        name, offset = _string(data, offset)
        if offset + 4 > len(data):
            raise GLPError("truncated tensor rank")
        rank = struct.unpack_from("<I", data, offset)[0]
        offset += 4
        if offset + rank * 8 + 12 > len(data):
            raise GLPError("truncated tensor info")
        dims = struct.unpack_from("<%dQ" % rank, data, offset)
        offset += rank * 8
        kind = struct.unpack_from("<I", data, offset)[0]
        offset += 4
        tensor_offset = struct.unpack_from("<Q", data, offset)[0]
        offset += 8
        count = 1
        for dim in dims:
            count *= int(dim)
        tensors.append({"name": name, "dims": tuple(int(dim) for dim in dims),
                        "type": kind, "type_name": _TENSOR_TYPES.get(kind, "type-%s" % kind),
                        "offset": int(tensor_offset), "count": count})
    alignment = int(metadata.get("general.alignment", 32) or 32)
    if alignment < 1 or alignment & (alignment - 1):
        raise GLPError("%s: general.alignment must be a power of two" % path)
    data_start = (offset + alignment - 1) // alignment * alignment
    return {"path": str(path), "version": version, "metadata": metadata,
            "tensors": tensors, "data_start": data_start, "size": len(data),
            "sha256": hashlib.sha256(data).hexdigest(), "data": data}


def _as_int(value, default=None):
    if value is None or value == "":
        return default
    try:
        return int(float(str(value)))
    except (TypeError, ValueError):
        raise GLPError("expected an integer, got %r" % (value,))


def _as_float(value, default=None):
    if value is None or value == "":
        return default
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise GLPError("expected a number, got %r" % (value,)) from None
    if not math.isfinite(number):
        raise GLPError("metadata number is not finite")
    return number


def _as_bool(value):
    return str(value).strip().lower() in ("true", "1", "yes")


def _direction_tensor(container: dict, tensor: dict) -> list[float]:
    if tensor["type"] != 0:
        raise GLPError("%s: %s is %s, expected F32" % (container["path"], tensor["name"], tensor["type_name"]))
    start = container["data_start"] + tensor["offset"]
    end = start + tensor["count"] * 4
    if end > container["size"]:
        raise GLPError("%s: %s payload is truncated" % (container["path"], tensor["name"]))
    return list(struct.unpack_from("<%df" % tensor["count"], container["data"], start))


def inspect(path: str | Path, *, stats: bool = True) -> dict:
    """Validate a GLP vector and return a JSON-safe report.

    Reader gates follow the GLP spec: mode is mandatory and ``project``,
    hook point is the post-layer residual stream, ``direction.0`` is invalid,
    rank and width are consistent, and a rank-k basis must declare itself
    orthonormal and actually be orthonormal. The function raises ``GLPError``
    on a malformed file; callers that want a report use ``audit``.
    """
    container = _read_gguf(path)
    metadata = container["metadata"]
    mode = metadata.get("glp.mode")
    if mode is None:
        raise GLPError("%s: missing glp.mode; refusing to guess project vs add" % path)
    if mode != "project":
        raise GLPError("%s: glp.mode=%r, this reader only applies project" % (path, mode))
    hook = metadata.get("glp.hook_point")
    if hook != HOOK_POINT:
        raise GLPError("%s: glp.hook_point=%r, expected %r" % (path, hook, HOOK_POINT))
    version = _as_int(metadata.get("glp.spec_version"), 1)
    if version not in (1, 2, 3, 4):
        raise GLPError("%s: glp.spec_version=%r is not supported" % (path, metadata.get("glp.spec_version")))
    clamp = str(metadata.get("glp.clamp", "none"))
    if clamp not in ("none", "relu"):
        raise GLPError("%s: glp.clamp=%r is not recognised" % (path, clamp))
    stream = str(metadata.get("glp.stream_convention", "single"))
    if stream not in ("single", "mean", "per_stream", "concat"):
        raise GLPError("%s: glp.stream_convention=%r is not recognised" % (path, stream))
    rank = _as_int(metadata.get("glp.rank"), 1)
    if rank < 1:
        raise GLPError("%s: glp.rank must be >= 1" % path)
    if version == 1 and rank != 1:
        raise GLPError("%s: rank > 1 requires glp.spec_version 2" % path)
    if version < 4 and (clamp != "none" or stream != "single" or metadata.get("glp.layer_biases")):
        raise GLPError("%s: v4 keys require glp.spec_version 4" % path)

    grouped: dict[int, dict[int, dict]] = {}
    for tensor in container["tensors"]:
        match = _DIRECTION_RE.fullmatch(tensor["name"])
        if not match:
            continue
        layer, index = int(match.group(1)), int(match.group(2) or 0)
        if layer < 1:
            raise GLPError("%s: %s is invalid; direction.0 is not a layer" % (path, tensor["name"]))
        grouped.setdefault(layer, {})[index] = tensor
    if not grouped:
        raise GLPError("%s: no direction.<N> tensors found" % path)

    widths = set()
    ranks = set()
    layers = []
    vectors: dict[int, list[list[float]]] = {}
    for layer in sorted(grouped):
        positions = grouped[layer]
        if sorted(positions) != list(range(len(positions))):
            raise GLPError("%s: layer %s has direction indices %s; expected 0..k-1" % (
                path, layer, sorted(positions)))
        rows = []
        for index in sorted(positions):
            tensor = positions[index]
            if len(tensor["dims"]) != 1 or tensor["dims"][0] < 1:
                raise GLPError("%s: %s must be a non-empty 1-D tensor" % (path, tensor["name"]))
            rows.append(_direction_tensor(container, tensor))
        widths.add(len(rows[0]))
        ranks.add(len(rows))
        vectors[layer] = rows
        layers.append(layer)
    if len(widths) != 1:
        raise GLPError("%s: inconsistent direction width %s" % (path, sorted(widths)))
    if len(ranks) != 1:
        raise GLPError("%s: inconsistent rank across layers %s" % (path, sorted(ranks)))
    actual_rank = ranks.pop()
    if actual_rank != rank:
        raise GLPError("%s: glp.rank=%s but tensors carry rank %s" % (path, rank, actual_rank))
    width = widths.pop()
    if actual_rank > 1 and not _as_bool(metadata.get("glp.orthonormal")):
        raise GLPError("%s: rank %s requires glp.orthonormal=true" % (path, actual_rank))

    declared = metadata.get("glp.layer_ids_zero_based")
    if declared not in (None, ""):
        if isinstance(declared, str):
            ids = {int(item) for item in declared.replace(",", " ").split() if item}
        else:
            ids = {int(item) for item in declared}
        if ids != set(layers):
            raise GLPError("%s: glp.layer_ids_zero_based=%s does not match tensors %s" % (
                path, sorted(ids), layers))

    norm_stats = {}
    if stats:
        max_off = 0.0
        nonzero = True
        for layer in layers:
            row_norms = []
            for row in vectors[layer]:
                norm = math.sqrt(math.fsum(value * value for value in row))
                if not math.isfinite(norm) or norm == 0.0:
                    raise GLPError("%s: layer %s has a zero or non-finite direction" % (path, layer))
                row_norms.append(round(norm, 6))
                nonzero = nonzero and all(math.isfinite(value) for value in row)
            if actual_rank > 1:
                for a in range(actual_rank):
                    for b in range(a + 1, actual_rank):
                        dot = math.fsum(x * y for x, y in zip(vectors[layer][a], vectors[layer][b]))
                        max_off = max(max_off, abs(dot))
            norm_stats[layer] = row_norms
        if not nonzero:
            raise GLPError("%s: direction contains a non-finite value" % path)
        if actual_rank > 1 and max_off > 1e-3:
            raise GLPError("%s: rank-%s basis is not orthonormal (max cross term %.6f)" % (
                path, actual_rank, max_off))

    alpha = _as_float(metadata.get("glp.alpha_default"), 1.0)
    base = (metadata.get("general.base_model.0.name")
            or metadata.get("glp.base_model") or "")
    revision = (metadata.get("general.base_model.0.version")
                or metadata.get("glp.base_revision") or "")
    warnings = []
    derived = metadata.get("glp.derived_at")
    if derived and derived != hook:
        warnings.append("transferred vector: derived_at=%s, apply hook=%s" % (derived, hook))
    return {
        "ok": True,
        "path": str(path),
        "sha256": container["sha256"],
        "bytes": container["size"],
        "gguf_version": container["version"],
        "spec_version": version,
        "mode": mode,
        "hook_point": hook,
        "derived_at": derived or hook,
        "clamp": clamp,
        "stream_convention": stream,
        "rank": actual_rank,
        "alpha_default": alpha,
        "layers": layers,
        "layer_count": len(layers),
        "width": width,
        "base_model": base,
        "base_revision": revision,
        "orthonormal": bool(metadata.get("glp.orthonormal")),
        "norms": norm_stats if stats else {},
        "warnings": warnings,
        "boundary": "Runtime activation steering, not a checkpoint, quantization, or training.",
    }


def audit(path: str | Path, *, stats: bool = True) -> dict:
    """Return ``inspect`` output or a structured failure report."""
    try:
        return inspect(path, stats=stats)
    except (GLPError, OSError, struct.error) as exc:
        return {"ok": False, "path": str(path), "error": str(exc)}


def text_report(report: dict) -> str:
    if not report.get("ok"):
        return "GLP FAIL  %s\n  %s" % (report.get("path", "?"), report.get("error", "unknown error"))
    lines = [
        "GLP PASS  %s" % report["path"],
        "  sha256        %s" % report["sha256"],
        "  bytes         %d" % report["bytes"],
        "  spec          v%s · mode=%s · hook=%s" % (
            report["spec_version"], report["mode"], report["hook_point"]),
        "  basis         rank %d · width %d · %d layer(s) %s" % (
            report["rank"], report["width"], report["layer_count"],
            "%s..%s" % (report["layers"][0], report["layers"][-1]) if report["layers"] else "none"),
        "  alpha         %s" % report["alpha_default"],
        "  clamp         %s · stream %s" % (report["clamp"], report["stream_convention"]),
        "  base          %s %s" % (report["base_model"] or "unpinned", report["base_revision"] or ""),
        "  boundary      %s" % report["boundary"],
    ]
    for warning in report.get("warnings", []):
        lines.append("  warning       %s" % warning)
    return "\n".join(lines)


def _config_value(config: dict, *keys):
    for key in keys:
        value = config.get(key)
        if value not in (None, ""):
            return value
    for nested in ("text_config", "language_config", "llm_config"):
        sub = config.get(nested)
        if isinstance(sub, dict):
            for key in keys:
                value = sub.get(key)
                if value not in (None, ""):
                    return value
    return None


def probe_model(model: str, *, revision: str = "", offline: bool = False,
                timeout: float = 10.0) -> dict:
    """Read a Hugging Face config and describe the model's GLP surface.

    This uses only the config file, not the weights. It is a planning probe:
    hidden size and decoder depth decide whether a vector can apply, not
    whether the model is good.
    """
    model = str(model).strip()
    if not model:
        raise GLPError("model id is empty")
    revision = str(revision or "").strip() or "main"
    config = {}
    source = "offline"
    local = Path(model).expanduser()
    if local.is_dir() and (local / "config.json").is_file():
        try:
            config = json.loads((local / "config.json").read_text(encoding="utf-8"))
        except Exception as exc:
            raise GLPError("%s: could not read config: %s" % (model, exc)) from exc
        source = "local"
    elif not offline:
        url = "https://huggingface.co/%s/resolve/%s/config.json" % (model, revision)
        request = urllib.request.Request(
            url, headers={"User-Agent": "voidai-glp-probe/1"})
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                if response.status != 200:
                    raise GLPError("%s: config HTTP %s" % (model, response.status))
                payload = response.read(2 * 1024 * 1024 + 1)
                if len(payload) > 2 * 1024 * 1024:
                    raise GLPError("%s: config is unexpectedly large" % model)
                config = json.loads(payload.decode("utf-8"))
                source = "huggingface"
        except GLPError:
            raise
        except Exception as exc:
            raise GLPError("%s: could not read config: %s" % (model, exc)) from exc
    if not isinstance(config, dict):
        raise GLPError("%s: config is not a JSON object" % model)

    hidden = _as_int(_config_value(config, "hidden_size", "d_model", "n_embd"), 0)
    layers = _as_int(_config_value(config, "num_hidden_layers", "n_layer", "num_layers"), 0)
    architectures = config.get("architectures") or []
    if not isinstance(architectures, list):
        architectures = [str(architectures)]
    model_type = str(_config_value(config, "model_type") or "")
    # The vLLM plugin ships adapters for a known set; everything else can use
    # the transformers hook server in deploy/glp-universal.
    vllm_archs = {
        "LlamaForCausalLM", "Qwen2ForCausalLM", "Qwen3ForCausalLM",
        "MistralForCausalLM", "GemmaForCausalLM", "Gemma2ForCausalLM",
        "Gemma3ForCausalLM", "Phi3ForCausalLM", "GPTNeoXForCausalLM",
        "DeepseekV2ForCausalLM", "DeepseekV3ForCausalLM",
        "GlmForCausalLM", "Glm4ForCausalLM",
    }
    supported = bool(hidden >= 1 and layers >= 2)
    engine = "vllm" if any(arch in vllm_archs for arch in architectures) else "transformers"
    recommended = [layer for layer in range(1, max(1, layers))]
    return {
        "ok": supported,
        "model": model,
        "revision": revision,
        "source": source,
        "architectures": [str(arch) for arch in architectures],
        "model_type": model_type,
        "hidden_size": hidden,
        "num_layers": layers,
        "engine": engine,
        "vllm_plugin_arch": engine == "vllm",
        "recommended_layers": recommended,
        "recommended_span": [recommended[0], recommended[-1]] if recommended else [],
        "note": "Planning probe only. It reads config.json and does not load weights.",
    }


def match_vector(report: dict, model: dict) -> dict:
    """Check a GLP report against a model probe."""
    if not report.get("ok"):
        return {"ok": False, "error": report.get("error", "invalid vector")}
    if not model.get("ok"):
        return {"ok": False, "error": model.get("error", "unknown model surface")}
    errors = []
    if report.get("width") != model.get("hidden_size"):
        errors.append("vector width %s != model hidden_size %s" % (
            report.get("width"), model.get("hidden_size")))
    if report.get("layers") and max(report["layers"]) >= model.get("num_layers", 0):
        errors.append("vector layer %s is outside model depth %s" % (
            max(report["layers"]), model.get("num_layers")))
    return {
        "ok": not errors,
        "vector": report.get("path"),
        "model": model.get("model"),
        "hidden_size": model.get("hidden_size"),
        "num_layers": model.get("num_layers"),
        "engine": model.get("engine"),
        "layers": report.get("layers"),
        "errors": errors,
    }


def load_directions(path: str | Path) -> tuple[dict, dict[int, list[list[float]]]]:
    """Validate a vector and return its per-layer directions.

    The return value is ``(report, {layer: [[unit_direction, ...], ...]})``.
    Rows are normalised here so a projector can assume unit vectors even when
    a producer rounded the payload. The report is the same object ``inspect``
    returns.
    """
    report = inspect(path)
    container = _read_gguf(path)
    grouped: dict[int, dict[int, dict]] = {}
    for tensor in container["tensors"]:
        match = _DIRECTION_RE.fullmatch(tensor["name"])
        if not match:
            continue
        grouped.setdefault(int(match.group(1)), {})[int(match.group(2) or 0)] = tensor
    directions = {}
    for layer, rows in grouped.items():
        cleaned = []
        for index in sorted(rows):
            vector = _direction_tensor(container, rows[index])
            norm = math.sqrt(math.fsum(value * value for value in vector))
            if norm == 0.0 or not math.isfinite(norm):
                raise GLPError("%s: layer %s has an invalid direction" % (path, layer))
            cleaned.append([value / norm for value in vector])
        directions[layer] = cleaned
    return report, directions
