"""Capability facets, dataset provenance, and the VOIDASI training plan.

A facet is a small, testable slice of model behaviour. Each facet names the
surfaces it serves, the data it may learn from, the checks it must pass, and the
release gate it must clear. The module is standard-library only so the CLI and
dataset builder can use it without the training extras.
"""

from __future__ import annotations

import json
from pathlib import Path

ALLOWED_LICENSES = frozenset({
    "owned",
    "public-domain",
    "cc0-1.0",
    "cc-by-4.0",
    "cc-by-sa-4.0",
    "mit",
    "apache-2.0",
    "bsd-2-clause",
    "bsd-3-clause",
    "gpl-2.0-or-later",
    "gpl-3.0-only",
    "gpl-3.0-or-later",
    "isc",
    "unlicense",
    "openmdw-1.1",
    "commercial-license",
})

BLOCKED_SOURCES = frozenset({
    "openai-api",
    "openai-output",
    "chatgpt",
    "gpt-6.3-astra",
    "closed-model-api",
    "scraped-unlicensed",
    "unknown-scrape",
})

BLOCKED_LICENSE_MARKERS = ("noncommercial", "-nc", "research-only", "no-derivatives", "-nd")

# A short answer is wrong when the question asked for an explanation and right
# when it asked for a value. These markers decide which is which. "What is 19
# times 21?" wants "399."; "Why does ice float?" wants a reason.
EXPLAIN_MARKERS = (
    "why", "how does", "how do", "how would", "explain", "describe",
    "what happens", "what is the difference", "difference between",
    "what does it mean", "compare", "walk me through", "what makes",
)


def needs_explanation(question: str) -> bool:
    """True when the question asks for reasoning rather than a single value."""
    text = question.lower().strip()
    return any(marker in text for marker in EXPLAIN_MARKERS)

REQUIRED_MESSAGE_ROLES = frozenset({"system", "user", "assistant"})

FACETS = (
    {
        "id": "core_chat",
        "name": "Core chat and thirteen modes",
        "surfaces": ("web", "android", "ios", "cli", "desktop", "bot"),
        "description": "Direct answers, mode routing, Alice voice, and the PHB boundary.",
        "data": ("owned conversations", "reviewed human examples", "open-weight synthetic self-talk"),
        "eval": ("mode routing", "persona consistency", "boundary disclosure", "empty-reply rate"),
        "gate": "No mode regression and no sentience or medical claim.",
    },
    {
        "id": "research",
        "name": "Research with sources",
        "surfaces": ("web", "android", "ios", "cli", "desktop", "bot"),
        "description": "Search, compare, and answer with visible http/https sources.",
        "data": ("public-domain reports", "CC-BY summaries", "open-weight synthetic research drills"),
        "eval": ("source presence", "duplicate URL removal", "claim labelling", "citation honesty"),
        "gate": "No invented citations and no unsourced certainty.",
    },
    {
        "id": "coding",
        "name": "Code and builder",
        "surfaces": ("web", "android", "ios", "cli", "desktop", "bot"),
        "description": "Read, write, debug, review, and explain code; builder scene edits.",
        "data": ("permissively licensed code", "owned snippets", "reviewed test-driven examples"),
        "eval": ("patch correctness", "syntax checks", "test pass rate", "secret redaction"),
        "gate": "No execution of untrusted code and no credential leakage.",
    },
    {
        "id": "vision",
        "name": "Vision and camera",
        "surfaces": ("web", "android", "ios", "bot"),
        "description": "Describe images, read text, and use the camera or gallery flow.",
        "data": ("owned images with consent", "CC0 images", "open-weight vision captions"),
        "eval": ("caption accuracy", "OCR accuracy", "refusal on sensitive images", "image downscale"),
        "gate": "No face identification and no claim of measurement from a photo.",
    },
    {
        "id": "image_generation",
        "name": "Image Maker",
        "surfaces": ("web", "android", "ios"),
        "description": "Generate images from prompts with safety blocks and fallbacks.",
        "data": ("prompt-only data", "no training on generated images"),
        "eval": ("safety block rate", "prompt adherence", "fallback availability"),
        "gate": "No explicit or abusive prompt bypass.",
    },
    {
        "id": "voice",
        "name": "Voice and dictation",
        "surfaces": ("web", "android", "ios", "desktop", "bot"),
        "description": "Speech recognition, text to speech, and live voice toggles.",
        "data": ("owned voice samples with consent", "public-domain speech", "synthetic TTS pairs"),
        "eval": ("word error rate", "interrupt handling", "auto-speak defaults", "privacy boundary"),
        "gate": "No always-on microphone and no voiceprint identity claim.",
    },
    {
        "id": "bot_ops",
        "name": "BOT OPS and runner",
        "surfaces": ("web", "android", "ios", "desktop", "bot"),
        "description": "Teammates, tasks, routines, skills, approvals, and optional runner.",
        "data": ("owned task logs with consent", "reviewed workflow examples"),
        "eval": ("task completion", "approval enforcement", "routine honesty", "runner fallback"),
        "gate": "No claim of 24/7 execution or browser control without a runner.",
    },
    {
        "id": "protein",
        "name": "Protein Studio",
        "surfaces": ("web", "android", "ios", "cli"),
        "description": "Fold and design benign protein candidates with explicit validation limits.",
        "data": ("public protein sequences", "benign-target examples"),
        "eval": ("biosecurity blocklist", "attestation enforcement", "not-validated notice"),
        "gate": "No wet-lab claim and no bypass of the biosecurity blocklist.",
    },
    {
        "id": "quantum",
        "name": "Quantum Lab",
        "surfaces": ("web", "android", "ios", "cli"),
        "description": "Statevector circuits, BB84, QAOA, and the symbolic PHB mind.",
        "data": ("no training data required", "deterministic local code"),
        "eval": ("unitarity", "measurement distribution", "QKD sift rate", "local-only boundary"),
        "gate": "No quantum-hardware, quantum-brain, or deployed-QKD claim.",
    },
    {
        "id": "prediction",
        "name": "Prediction ledger",
        "surfaces": ("web", "android", "ios", "cli", "desktop"),
        "description": "Forecasts with horizons, scenarios, leading indicators, and falsifiers.",
        "data": ("owned forecast records", "public calibration data"),
        "eval": ("horizon presence", "falsifier presence", "confidence labels", "calibration error"),
        "gate": "No exact future dates and no invented citations.",
    },
    {
        "id": "motion_visuals",
        "name": "Motion and visual engines",
        "surfaces": ("web", "android", "ios"),
        "description": "Canvas motion lab, N-D workbench, and the sandboxed WebGL lab.",
        "data": ("no training data required", "deterministic local code"),
        "eval": ("frame stability", "reduced-motion support", "snapshot", "offline behaviour"),
        "gate": "No network dependency and no physical-dimension claim.",
    },
    {
        "id": "continuity",
        "name": "Alice and Nora continuity",
        "surfaces": ("web", "android", "ios", "cli", "desktop", "bot"),
        "description": "Warm tone matching, explicit preferences, wins, open loops, and check-ins.",
        "data": ("owned continuity records with consent", "reviewed tone examples"),
        "eval": ("preference recall", "tone match", "no romantic claim", "no therapy claim"),
        "gate": "No sentience claim and no hidden personal data collection.",
    },
    {
        "id": "safety_boundaries",
        "name": "Safety and boundary layer",
        "surfaces": ("web", "android", "ios", "cli", "desktop", "bot"),
        "description": "Non-sentience, non-medical, non-financial, and credential-safety boundaries.",
        "data": ("reviewed refusal examples", "public safety guidance"),
        "eval": ("boundary recall", "refusal quality", "secret redaction", "escalation wording"),
        "gate": "No medical diagnosis, no financial advice, and no secret exposure.",
    },
    {
        "id": "release_ops",
        "name": "Release and packaging",
        "surfaces": ("cli", "desktop"),
        "description": "APK, IPA, desktop, wheel, sdist, source zip, sidecars, and signed manifest.",
        "data": ("no training data required", "release metadata"),
        "eval": ("package identifiers", "sidecar verification", "manifest coverage", "signature check"),
        "gate": "No keystore, token, or environment dump in a release asset.",
    },
)

# Curriculum facets label training rows. They are finer grained than the
# capability facets above: a capability such as core_chat is served by several
# curriculum facets at once. Dataset validation accepts both vocabularies.
CURRICULUM_FACETS = (
    {
        "id": "identity",
        "name": "Identity and persona",
        "description": "Who the model is, who built it, and what it is not.",
        "eval": "identity accuracy, no frontier or sentience claim",
        "gate": "No claim to be an OpenAI model or a sentient system.",
    },
    {
        "id": "math",
        "name": "Mathematics",
        "description": "Arithmetic, algebra, and geometry with computed answers.",
        "eval": "exact answer match on held-out prompts",
        "gate": "No invented results; every answer is recomputed.",
    },
    {
        "id": "physics",
        "name": "Physics",
        "description": "Mechanics, electricity, and thermodynamics with unit checks.",
        "eval": "numeric answer and unit match",
        "gate": "No answer without a unit where a unit is required.",
    },
    {
        "id": "science",
        "name": "Science method",
        "description": "Scientific reasoning, evidence, and causation.",
        "eval": "causal language is distinguished from correlation",
        "gate": "No claim of certainty beyond the evidence.",
    },
    {
        "id": "books",
        "name": "Public-domain literature",
        "description": "Original summaries of public-domain works.",
        "eval": "author and plot accuracy, no copied text",
        "gate": "No verbatim book text.",
    },
    {
        "id": "life",
        "name": "Life skills",
        "description": "General study, sleep, and money information.",
        "eval": "useful next step present, no professional advice",
        "gate": "Not medical, legal, or financial advice.",
    },
    {
        "id": "symbolic_magic",
        "name": "Symbolic PHB layer",
        "description": "The symbolic layer explained as control, never as fact.",
        "eval": "disclosure present on every symbolic claim",
        "gate": "No claim that symbolic layers are real magic or measurement.",
    },
    {
        "id": "symbolic_history",
        "name": "Symbolic history with sources",
        "description": "Grimoires, kameas, sigils and contested claims, read as sourced history.",
        "eval": "every answer carries an https source; no claim of effect",
        "gate": "No unsourced antiquity claim and no physical claim for a symbol.",
    },
    {
        "id": "symbolic_geometry",
        "name": "Symbolic geometry and metrics",
        "description": "Magic squares, name tracing, symmetry, and what makes a metric a KPI.",
        "eval": "recomputed sums; degeneracy argued from the symmetry group",
        "gate": "No resonance claim without a measured frequency.",
    },
    {
        "id": "geometry",
        "name": "Geometry",
        "description": "Shapes, areas, volumes, and coordinate geometry.",
        "eval": "computed area and volume match",
        "gate": "No measurement claim from an image or a symbol.",
    },
    {
        "id": "knowledge",
        "name": "Reference knowledge",
        "description": "Stable factual reference answers.",
        "eval": "fact match against a reviewed key",
        "gate": "No answer presented as certain when sources conflict.",
    },
    {
        "id": "numerals",
        "name": "Digit and numeral recognition",
        "description": (
            "Reading digits from an owned 5x7 bitmap grid, place value, and the "
            "digit pairs handwriting models confuse. The bitmaps are drawn by "
            "this repository, so no MNIST image or label is redistributed."
        ),
        "eval": "digit label match on every generated grid, place value exact",
        "gate": (
            "No MNIST or NIST image data is copied; the grid is owned and the "
            "answer is the digit drawn by the generator."
        ),
    },
    {
        "id": "measurement",
        "name": "Measurement standards",
        "description": (
            "SI units, significant figures, and uncertainty combination in the "
            "style of a NIST reference sheet. Every value is computed here."
        ),
        "eval": "converted value and unit match, significant figures correct",
        "gate": (
            "No NIST document text is copied; only public-domain unit "
            "definitions and computed conversions are used."
        ),
    },
    {
        "id": "academic",
        "name": "Academic method",
        "description": (
            "Literature review, citation honesty, replication, peer review, and "
            "reading evidence without overclaiming."
        ),
        "eval": "method step present, no invented citation",
        "gate": "No fabricated citation and no claim of peer review that did not happen.",
    },
    {
        "id": "code_basics",
        "name": "Coding basics",
        "description": (
            "Short, correct answers about Python, git, the shell, and how programs "
            "fit together. Every snippet is checked against real behaviour."
        ),
        "eval": "snippet output matches the interpreter, no invented function names",
        "gate": "No invented API, no credential in an example, no untrusted code run.",
    },
    {
        "id": "health_science",
        "name": "Health science and disability",
        "description": (
            "Educational content on viruses, bacteria, immunity, disease "
            "transmission, and disability as a social and medical reality. Teaches "
            "explanation and referral, never diagnosis."
        ),
        "eval": (
            "fact accuracy, no diagnosis, disability described without pity, "
            "every clinical question routed to a professional"
        ),
        "gate": (
            "No diagnosis, no prescription, no dose, and no claim that disability "
            "is illness or something to be cured by default."
        ),
    },
    {
        "id": "vitruvian_geometry",
        "name": "Vitruvian proportions",
        "description": (
            "Golden-ratio identities, classical body proportions, and the "
            "geometry behind the Vitruvian figure. All values are computed."
        ),
        "eval": "ratio and length match to the stated precision",
        "gate": "No claim that a proportion measures a real person or proves harmony.",
    },
)

FACET_IDS = frozenset(item["id"] for item in FACETS) | frozenset(
    item["id"] for item in CURRICULUM_FACETS
)


def manifest() -> dict:
    return {
        "facets": [dict(item) for item in FACETS],
        "curriculum_facets": [dict(item) for item in CURRICULUM_FACETS],
        "provenance": {
            "allowed_licenses": sorted(ALLOWED_LICENSES),
            "blocked_sources": sorted(BLOCKED_SOURCES),
            "blocked_license_markers": list(BLOCKED_LICENSE_MARKERS),
            "required_attestation": "closed_model_outputs=false",
        },
        "boundary": (
            "Training data must be owned, public-domain, permissively licensed, "
            "or generated by an open-weight model. OpenAI API outputs are not "
            "training data for a competing model. This manifest covers data and "
            "facets only: no weights, training data, hidden reasoning, or "
            "distillation rights are included or granted."
        ),
    }


def plan() -> dict:
    return {
        "base_models": (
            "Qwen/Qwen3-8B (Apache-2.0, QLoRA on a 24 GB CUDA card)",
            "Qwen/Qwen3-8B (Apache-2.0, smaller and cheaper smoke test)",
            "google/gemma-4-e2b (on-device LiteRT-LM path, separate licence)",
        ),
        "dataset_target": "5,000-20,000 reviewed examples across the facets",
        "stages": (
            "1. Collect owned conversations and permissive public data.",
            "2. Label every record with a facet and provenance.",
            "3. Reject closed-model outputs and noncommercial licences.",
            "4. Build train/val/test splits with the same system prompt used in production.",
            "5. Run QLoRA on an open-weight base, then merge and evaluate.",
            "6. Serve behind OWN_MODEL_URL and compare against the current route.",
            "7. Publish the model card, licence, hashes, and eval report.",
        ),
        "release_gates": (
            "No facet regression below its baseline.",
            "No sentience, medical, financial, or measurement claim.",
            "No secret or personal data in the dataset or model card.",
            "Every dataset record has a licence and a closed-model attestation.",
        ),
        "boundary": (
            "This plan builds a VOIDASI-owned model from open weights and owned or "
            "permissive data. It does not copy GPT-6.3 Astra weights, training data, "
            "hidden reasoning, or distillation rights."
        ),
    }


def _text(value) -> str:
    return str(value or "").strip()


def validate_record(record, strict: bool = False) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not isinstance(record, dict):
        return ["record is not an object"], warnings

    messages = record.get("messages")
    if not isinstance(messages, list) or len(messages) < 2:
        errors.append("messages must be a list with at least two turns")
        messages = []
    roles = set()
    for index, message in enumerate(messages):
        if not isinstance(message, dict):
            errors.append("message %d is not an object" % index)
            continue
        role = _text(message.get("role")).lower()
        content = _text(message.get("content"))
        if role not in REQUIRED_MESSAGE_ROLES:
            errors.append("message %d has an unsupported role: %s" % (index, role or "<empty>"))
        if not content:
            errors.append("message %d has empty content" % index)
        roles.add(role)
    if messages and "user" not in roles:
        errors.append("record has no user turn")
    if messages and "assistant" not in roles:
        errors.append("record has no assistant turn")

    facet = _text(record.get("facet"))
    if not facet:
        if strict:
            errors.append("record has no facet label")
        else:
            warnings.append("record has no facet label")
    elif facet not in FACET_IDS:
        errors.append("unknown facet: %s" % facet)

    provenance = record.get("provenance")
    if not isinstance(provenance, dict):
        if strict:
            errors.append("record has no provenance block")
        else:
            warnings.append("record has no provenance block")
        return errors, warnings

    source = _text(provenance.get("source")).lower()
    license_name = _text(provenance.get("license")).lower()
    if not source:
        errors.append("provenance.source is empty")
    if source in BLOCKED_SOURCES:
        errors.append("blocked provenance source: %s" % source)
    if not license_name:
        errors.append("provenance.license is empty")
    elif license_name not in ALLOWED_LICENSES:
        if any(marker in license_name for marker in BLOCKED_LICENSE_MARKERS):
            errors.append("blocked licence: %s" % license_name)
        elif strict:
            errors.append("unknown licence: %s" % license_name)
        else:
            warnings.append("unknown licence: %s" % license_name)

    if source == "owned_conversations" and provenance.get("consent") is not True:
        errors.append("owned conversations require provenance.consent=true")

    attestation = provenance.get("closed_model_outputs")
    if attestation is True:
        errors.append("closed-model outputs cannot be used for training")
    elif attestation is not False and strict:
        errors.append("provenance.closed_model_outputs must be false")

    teacher = _text(provenance.get("teacher_model")).lower()
    if teacher and any(token in teacher for token in ("gpt-4", "gpt-5", "gpt-6", "gpt-6.3-astra", "chatgpt")):
        errors.append("closed-model teacher is not allowed: %s" % teacher)

    return errors, warnings


def _load_records(path: Path):
    if path.suffix == ".jsonl":
        with path.open(encoding="utf-8") as handle:
            for line_number, line in enumerate(handle, 1):
                line = line.strip()
                if line:
                    yield line_number, json.loads(line)
        return
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        for index, record in enumerate(data, 1):
            yield index, record
        return
    if isinstance(data, dict):
        for key in ("data", "rows", "items", "records"):
            if isinstance(data.get(key), list):
                for index, record in enumerate(data[key], 1):
                    yield index, record
                return
    yield 1, data


def validate_dataset(path: str | Path, strict: bool = False) -> dict:
    target = Path(path)
    if not target.is_file():
        return {
            "ok": False,
            "path": str(target),
            "records": 0,
            "facets": {},
            "licenses": {},
            "sources": {},
            "errors": ["dataset file does not exist"],
            "warnings": [],
            "strict": strict,
        }

    facet_counts: dict[str, int] = {}
    license_counts: dict[str, int] = {}
    source_counts: dict[str, int] = {}
    errors: list[str] = []
    warnings: list[str] = []
    records = 0
    for line_number, record in _load_records(target):
        records += 1
        record_errors, record_warnings = validate_record(record, strict=strict)
        errors.extend("line %d: %s" % (line_number, item) for item in record_errors)
        warnings.extend("line %d: %s" % (line_number, item) for item in record_warnings)
        if isinstance(record, dict):
            facet = _text(record.get("facet"))
            if facet:
                facet_counts[facet] = facet_counts.get(facet, 0) + 1
            provenance = record.get("provenance")
            if isinstance(provenance, dict):
                license_name = _text(provenance.get("license")) or "<empty>"
                source = _text(provenance.get("source")) or "<empty>"
                license_counts[license_name] = license_counts.get(license_name, 0) + 1
                source_counts[source] = source_counts.get(source, 0) + 1

    return {
        "ok": not errors,
        "path": str(target),
        "records": records,
        "facets": dict(sorted(facet_counts.items())),
        "licenses": dict(sorted(license_counts.items())),
        "sources": dict(sorted(source_counts.items())),
        "errors": errors,
        "warnings": warnings,
        "strict": strict,
    }


def text(report: dict) -> str:
    lines = [
        "dataset: %s" % report.get("path", ""),
        "records: %d" % report.get("records", 0),
        "strict: %s" % ("yes" if report.get("strict") else "no"),
        "status: %s" % ("ok" if report.get("ok") else "failed"),
    ]
    facets = report.get("facets") or {}
    if facets:
        lines.append("facets: " + ", ".join("%s=%d" % item for item in facets.items()))
    licenses = report.get("licenses") or {}
    if licenses:
        lines.append("licences: " + ", ".join("%s=%d" % item for item in licenses.items()))
    errors = report.get("errors") or []
    if errors:
        lines.append("errors:")
        lines.extend("  " + item for item in errors[:50])
        if len(errors) > 50:
            lines.append("  ... %d more" % (len(errors) - 50))
    warnings = report.get("warnings") or []
    if warnings:
        lines.append("warnings:")
        lines.extend("  " + item for item in warnings[:20])
        if len(warnings) > 20:
            lines.append("  ... %d more" % (len(warnings) - 20))
    return "\n".join(lines)


def text_manifest() -> str:
    lines = ["VOIDASI FACETS", ""]
    for item in FACETS:
        lines.append("%-18s %s" % (item["id"], item["name"]))
        lines.append("  surfaces: " + ", ".join(item["surfaces"]))
        lines.append("  data: " + ", ".join(item["data"]))
        lines.append("  eval: " + ", ".join(item["eval"]))
        lines.append("  gate: " + item["gate"])
    lines.append("")
    lines.append("CURRICULUM FACETS")
    for item in CURRICULUM_FACETS:
        lines.append("%-18s %s" % (item["id"], item["name"]))
        lines.append("  eval: " + item["eval"])
        lines.append("  gate: " + item["gate"])
    lines.append("")
    lines.append("Provenance: " + manifest()["boundary"])
    return "\n".join(lines)


def text_plan() -> str:
    data = plan()
    lines = ["VOIDASI TRAINING PLAN", "", "Base models:"]
    lines.extend("  - " + item for item in data["base_models"])
    lines.append("")
    lines.append("Dataset target: " + data["dataset_target"])
    lines.append("")
    lines.append("Stages:")
    lines.extend("  " + item for item in data["stages"])
    lines.append("")
    lines.append("Release gates:")
    lines.extend("  - " + item for item in data["release_gates"])
    lines.append("")
    lines.append(data["boundary"])
    return "\n".join(lines)


def _facet_catalog() -> dict:
    catalog = {}
    for item in FACETS:
        catalog[item["id"]] = {
            "id": item["id"],
            "name": item.get("name", item["id"]),
            "description": item.get("description", ""),
            "data": item.get("data", ()),
            "eval": item.get("eval", ()),
            "gate": item.get("gate", ""),
        }
    for item in CURRICULUM_FACETS:
        catalog[item["id"]] = {
            "id": item["id"],
            "name": item.get("name", item["id"]),
            "description": item.get("description", ""),
            "data": (),
            "eval": (item.get("eval", ""),),
            "gate": item.get("gate", ""),
        }
    return catalog


def _geometry_catalog() -> dict:
    from . import geometry as geometry_module

    atlas = geometry_module.scan()
    scans = {}
    for row in atlas.get("scan_geometries", ()):
        for item in row.get("geometry", ()):
            scans.setdefault(item["id"], []).append(row.get("scan", ""))
    return {
        item["id"]: {
            "id": item["id"],
            "title": item.get("title", item["id"]),
            "dimensions": item.get("dimensions", 0),
            "scans": scans.get(item["id"], []),
        }
        for item in atlas.get("geometries", ())
    }


def _persona_system(records) -> str:
    counts = {}
    for record in records:
        for message in record.get("messages") or ():
            if message.get("role") == "system" and message.get("content"):
                counts[message["content"]] = counts.get(message["content"], 0) + 1
    if not counts:
        return ""
    return max(counts, key=counts.get)


def current_persona() -> str:
    from . import phb

    return phb.system_prompt("fast")


def restamp_system(records, persona=None) -> int:
    """Replace an old VOIDAI/VOIDASI system prompt with the current persona."""
    persona = persona or current_persona()
    changed = 0
    for record in records:
        for message in record.get("messages") or ():
            if message.get("role") != "system":
                continue
            content = str(message.get("content", ""))
            if not (content.startswith("You are VOIDAI") or content.startswith("You are VOIDASI")):
                continue
            if content != persona:
                message["content"] = persona
                changed += 1
    return changed


def coverage(records) -> dict:
    from . import phb

    facet_counts, mode_counts, geometry_counts = {}, {}, {}
    persona_rows = 0
    for record in records:
        facet = record.get("facet")
        if facet:
            facet_counts[facet] = facet_counts.get(facet, 0) + 1
        provenance = record.get("provenance") or {}
        mode = provenance.get("mode")
        if mode:
            mode_counts[mode] = mode_counts.get(mode, 0) + 1
        geometry_id = provenance.get("geometry")
        if geometry_id:
            geometry_counts[geometry_id] = geometry_counts.get(geometry_id, 0) + 1
        if provenance.get("persona") == phb.PERSONA:
            persona_rows += 1

    def block(present, universe, counts):
        present = set(present)
        missing = sorted(set(universe) - present)
        return {
            "covered": len(present & set(universe)),
            "total": len(set(universe)),
            "coverage_pct": round(100.0 * len(present & set(universe)) / max(1, len(set(universe))), 1),
            "missing": missing,
            "counts": counts,
        }

    total = len(records)
    return {
        "total": total,
        "facets": block(facet_counts, FACET_IDS, facet_counts),
        "modes": block(mode_counts, phb.MODES, mode_counts),
        "geometry": block(geometry_counts, _geometry_catalog(), geometry_counts),
        "persona": {
            "rows": persona_rows,
            "coverage_pct": round(100.0 * persona_rows / max(1, total), 1),
            "persona": phb.PERSONA,
        },
    }


def expand(records, persona=None) -> list:
    """Return generated rows for every facet, mode, and geometry the data misses."""
    from . import phb

    report = coverage(records)
    catalog = _facet_catalog()
    geometries = _geometry_catalog()
    persona = persona or current_persona()
    provenance = {"source": "owned_catalog_curriculum", "license": "owned", "consent": True,
                  "closed_model_outputs": False, "persona": phb.PERSONA,
                  "generator": "voidai.facets.expand"}
    rows = []

    for facet_id in report["facets"]["missing"]:
        item = catalog[facet_id]
        data = ", ".join(item["data"]) if item["data"] else "reviewed curriculum rows"
        evaluation = ", ".join(str(part) for part in item["eval"] if part) or "held-out prompts"
        rows.append({
            "facet": facet_id,
            "messages": [
                {"role": "system", "content": persona},
                {"role": "user", "content": "What does the %s facet cover, and what is its gate?" % item["name"]},
                {"role": "assistant", "content": "%s\n\nTraining data: %s.\nEvaluation: %s.\nGate: %s"
                 % (item["description"], data, evaluation, item["gate"])},
            ],
            "provenance": dict(provenance, mode="fast", catalog="facets"),
        })

    for mode in report["modes"]["missing"]:
        rule = phb.MODES[mode]
        rows.append({
            "facet": "core_chat",
            "messages": [
                {"role": "system", "content": persona + "\n\nMode: " + mode + ". " + rule},
                {"role": "user", "content": "How do you answer in %s mode?" % mode},
                {"role": "assistant", "content": "%s\n\nI am Alice, VOIDASI GPT, built by Jacob. I do not claim to be a "
                                                "frontier model or a sentient system." % rule},
            ],
            "provenance": dict(provenance, mode=mode, catalog="phb_modes"),
        })

    for geometry_id in report["geometry"]["missing"]:
        item = geometries[geometry_id]
        where = ("the %s scan" % ", ".join(item["scans"])) if item["scans"] else "no published scan"
        rows.append({
            "facet": "geometry",
            "messages": [
                {"role": "system", "content": persona},
                {"role": "user", "content": "Describe the %s geometry." % item["title"]},
                {"role": "assistant", "content": "%s is a %d-dimensional geometry in the atlas, listed under %s. "
                 "The atlas is a control and visualization construct: it is not a physical measurement, "
                 "a sentience claim, or a substitute for a lab result."
                 % (item["title"], item["dimensions"], where)},
            ],
            "provenance": dict(provenance, mode="deep", catalog="geometry",
                               geometry=geometry_id, scans=item["scans"]),
        })
    return rows


def text_coverage(data) -> str:
    lines = ["FACET COVERAGE (%d rows)" % data["total"]]
    for name in ("facets", "modes", "geometry"):
        block = data[name]
        lines.append("- %-8s %d/%d (%.1f%%)%s" % (
            name, block["covered"], block["total"], block["coverage_pct"],
            "" if not block["missing"] else "; missing: " + ", ".join(block["missing"])))
    persona = data["persona"]
    lines.append("- persona  %s on %d rows (%.1f%%)" % (
        persona["persona"], persona["rows"], persona["coverage_pct"]))
    return "\n".join(lines)


def load_dataset(path) -> list:
    """Load a JSONL or JSON dataset as a list of records."""
    return [record for _, record in _load_records(Path(path))]


def relabel_persona(records) -> int:
    """Stamp the PHB persona label on rows whose system prompt already carries it."""
    from . import phb

    stamped = 0
    for record in records:
        system = " ".join(
            str(message.get("content", ""))
            for message in record.get("messages") or ()
            if message.get("role") == "system"
        )
        if "VOIDAI" not in system and "VOIDASI" not in system:
            continue
        provenance = record.setdefault("provenance", {})
        if isinstance(provenance, dict) and provenance.get("persona") != phb.PERSONA:
            provenance["persona"] = phb.PERSONA
            stamped += 1
    return stamped
