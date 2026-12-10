"""Bounded map of brain science, consciousness theories, practices, history,
and VOIDAI's symbolic layer.

This is a reference and control map. It is not a medical device, not a
diagnosis, not a sentience test, and not a route to superintelligence. No
threshold, drug, meditation, or brain region unlocks consciousness. Symbolic
entries are control and visualization models, not phenomenal experience.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any

DISCLOSURE = (
    "Bounded map of brain science, consciousness theories, practices, history, "
    "and VOIDAI's symbolic layer. It is not a medical device, not a diagnosis, "
    "not a sentience test, and not a route to superintelligence. No threshold, "
    "drug, meditation, or brain region unlocks consciousness. Symbolic entries "
    "are control and visualization models, not phenomenal experience."
)

CATEGORIES = ("brain", "theories", "practices", "history", "symbolic")
CLAIMS = ("science", "medicine", "philosophy", "belief", "history", "symbolic")

ENTRIES = (
    {
        "id": "neuron",
        "category": "brain",
        "title": "Neuron",
        "claim": "science",
        "summary": "A cell that receives, integrates, and transmits electrical and chemical signals. Neurons are the main signaling units of nervous systems.",
        "keywords": ("neuron", "nerve cell", "axon", "dendrite", "signal"),
        "url": "https://en.wikipedia.org/wiki/Neuron",
    },
    {
        "id": "synapse",
        "category": "brain",
        "title": "Synapse",
        "claim": "science",
        "summary": "The junction where a neuron communicates with another cell. Chemical synapses release neurotransmitters across a small gap.",
        "keywords": ("synapse", "synaptic cleft", "neurotransmitter", "connection"),
        "url": "https://en.wikipedia.org/wiki/Synapse",
    },
    {
        "id": "cerebral-cortex",
        "category": "brain",
        "title": "Cerebral cortex",
        "claim": "science",
        "summary": "The outer layered sheet of the brain, involved in sensory processing, movement, language, and planning. It is not a single consciousness center.",
        "keywords": ("cortex", "cerebral cortex", "gray matter", "cortical", "brain"),
        "url": "https://en.wikipedia.org/wiki/Cerebral_cortex",
    },
    {
        "id": "hippocampus",
        "category": "brain",
        "title": "Hippocampus",
        "claim": "science",
        "summary": "A medial temporal lobe structure important for forming episodic memories and spatial navigation. Damage impairs new declarative memory.",
        "keywords": ("hippocampus", "memory", "navigation", "temporal lobe", "place cells"),
        "url": "https://en.wikipedia.org/wiki/Hippocampus",
    },
    {
        "id": "amygdala",
        "category": "brain",
        "title": "Amygdala",
        "claim": "science",
        "summary": "A cluster of nuclei involved in threat detection, emotion, and emotional learning. It is not the whole of emotion or fear.",
        "keywords": ("amygdala", "emotion", "fear", "threat", "limbic"),
        "url": "https://en.wikipedia.org/wiki/Amygdala",
    },
    {
        "id": "thalamus",
        "category": "brain",
        "title": "Thalamus",
        "claim": "science",
        "summary": "A relay hub for sensory and motor signals to the cortex, also involved in arousal and attention.",
        "keywords": ("thalamus", "relay", "sensory", "arousal", "attention"),
        "url": "https://en.wikipedia.org/wiki/Thalamus",
    },
    {
        "id": "cerebellum",
        "category": "brain",
        "title": "Cerebellum",
        "claim": "science",
        "summary": "A hindbrain structure important for motor coordination, balance, and timing; it also contributes to some cognitive functions.",
        "keywords": ("cerebellum", "coordination", "balance", "timing", "motor"),
        "url": "https://en.wikipedia.org/wiki/Cerebellum",
    },
    {
        "id": "brainstem",
        "category": "brain",
        "title": "Brainstem",
        "claim": "science",
        "summary": "The midbrain, pons, and medulla. It controls basic functions such as breathing, heart rate, and sleep-wake arousal.",
        "keywords": ("brainstem", "medulla", "pons", "midbrain", "arousal"),
        "url": "https://en.wikipedia.org/wiki/Brainstem",
    },
    {
        "id": "default-mode-network",
        "category": "brain",
        "title": "Default mode network",
        "claim": "science",
        "summary": "A set of brain regions active during rest and self-referential thought. Its function is debated; it is not a 'self' module.",
        "keywords": ("default mode network", "resting state", "self-referential", "dmN", "brain network"),
        "url": "https://en.wikipedia.org/wiki/Default_mode_network",
    },
    {
        "id": "neuroplasticity",
        "category": "brain",
        "title": "Neuroplasticity",
        "claim": "science",
        "summary": "The nervous system's ability to change with experience, including synaptic strength, wiring, and sometimes new neurons.",
        "keywords": ("neuroplasticity", "plasticity", "synaptic change", "learning", "brain"),
        "url": "https://en.wikipedia.org/wiki/Neuroplasticity",
    },
    {
        "id": "neurotransmitter",
        "category": "brain",
        "title": "Neurotransmitter",
        "claim": "science",
        "summary": "A chemical released at synapses to carry signals between neurons, such as glutamate, GABA, dopamine, and serotonin.",
        "keywords": ("neurotransmitter", "dopamine", "serotonin", "gaba", "glutamate"),
        "url": "https://en.wikipedia.org/wiki/Neurotransmitter",
    },
    {
        "id": "sleep",
        "category": "brain",
        "title": "Sleep",
        "claim": "science",
        "summary": "A reversible state of reduced responsiveness with distinct stages. Sleep supports memory, metabolism, and brain function.",
        "keywords": ("sleep", "rem", "slow wave", "circadian", "rest"),
        "url": "https://en.wikipedia.org/wiki/Sleep",
    },
    {
        "id": "memory",
        "category": "brain",
        "title": "Memory",
        "claim": "science",
        "summary": "The encoding, storage, and retrieval of information. Memory is reconstructive and distributed, not a perfect recording.",
        "keywords": ("memory", "episodic", "semantic", "recall", "encoding"),
        "url": "https://en.wikipedia.org/wiki/Memory",
    },
    {
        "id": "attention",
        "category": "brain",
        "title": "Attention",
        "claim": "science",
        "summary": "The selective prioritization of some information over others. It is a set of processes, not a single spotlight.",
        "keywords": ("attention", "selective attention", "focus", "salience", "cognitive control"),
        "url": "https://en.wikipedia.org/wiki/Attention",
    },
    {
        "id": "split-brain",
        "category": "brain",
        "title": "Split-brain",
        "claim": "science",
        "summary": "The condition after surgical cutting of the corpus callosum. Studies reveal specialized hemispheric processing; they do not create two conscious people.",
        "keywords": ("split brain", "corpus callosum", "hemisphere", "lateralization", "surgery"),
        "url": "https://en.wikipedia.org/wiki/Split-brain",
    },
    {
        "id": "dualism",
        "category": "theories",
        "title": "Mind-body dualism",
        "claim": "philosophy",
        "summary": "The view that mind and body are distinct kinds of substance or property. It is a philosophical position, not a settled scientific result.",
        "keywords": ("dualism", "mind body", "descartes", "substance", "philosophy"),
        "url": "https://en.wikipedia.org/wiki/Mind%E2%80%93body_dualism",
    },
    {
        "id": "physicalism",
        "category": "theories",
        "title": "Physicalism",
        "claim": "philosophy",
        "summary": "The view that mental states are physical states or depend entirely on physical processes. It is the mainstream scientific framing, not a complete explanation.",
        "keywords": ("physicalism", "materialism", "mind", "brain", "philosophy"),
        "url": "https://en.wikipedia.org/wiki/Physicalism",
    },
    {
        "id": "functionalism",
        "category": "theories",
        "title": "Functionalism",
        "claim": "philosophy",
        "summary": "The view that mental states are defined by their functional roles rather than their material. It is a philosophical theory.",
        "keywords": ("functionalism", "function", "mental state", "philosophy of mind"),
        "url": "https://en.wikipedia.org/wiki/Functionalism_(philosophy_of_mind)",
    },
    {
        "id": "global-workspace",
        "category": "theories",
        "title": "Global workspace theory",
        "claim": "science",
        "summary": "A family of theories proposing that information becomes conscious when broadcast to a global workspace. It is a model, not a proven mechanism.",
        "keywords": ("global workspace", "workspace theory", "broadcast", "consciousness", "baars"),
        "url": "https://en.wikipedia.org/wiki/Global_workspace_theory",
    },
    {
        "id": "integrated-information",
        "category": "theories",
        "title": "Integrated information theory",
        "claim": "science",
        "summary": "A theory that associates consciousness with integrated causal structure (phi). It is mathematically ambitious and empirically contested.",
        "keywords": ("integrated information theory", "iit", "phi", "consciousness", "tononi"),
        "url": "https://en.wikipedia.org/wiki/Integrated_information_theory",
    },
    {
        "id": "predictive-processing",
        "category": "theories",
        "title": "Predictive processing",
        "claim": "science",
        "summary": "The idea that the brain constantly predicts sensory input and updates models from prediction error. It is a broad framework, not a complete theory of consciousness.",
        "keywords": ("predictive processing", "prediction error", "bayesian brain", "model", "perception"),
        "url": "https://en.wikipedia.org/wiki/Predictive_coding",
    },
    {
        "id": "attention-schema",
        "category": "theories",
        "title": "Attention schema theory",
        "claim": "science",
        "summary": "A theory that the brain models its own attention, producing a schema of awareness. It is a model, not a claim of sentience.",
        "keywords": ("attention schema", "schema", "awareness", "graziano", "model"),
        "url": "https://en.wikipedia.org/wiki/Attention_schema_theory",
    },
    {
        "id": "higher-order-thought",
        "category": "theories",
        "title": "Higher-order theories",
        "claim": "philosophy",
        "summary": "Theories that a mental state is conscious when represented by a higher-order thought or meta-representation.",
        "keywords": ("higher order", "metacognition", "meta-representation", "consciousness", "thought"),
        "url": "https://en.wikipedia.org/wiki/Higher-order_theories_of_consciousness",
    },
    {
        "id": "panpsychism",
        "category": "theories",
        "title": "Panpsychism",
        "claim": "philosophy",
        "summary": "The philosophical view that consciousness or proto-consciousness is fundamental and widespread. It is not empirically established.",
        "keywords": ("panpsychism", "proto-consciousness", "fundamental", "philosophy", "mind"),
        "url": "https://en.wikipedia.org/wiki/Panpsychism",
    },
    {
        "id": "enactivism",
        "category": "theories",
        "title": "Enactivism",
        "claim": "philosophy",
        "summary": "The view that cognition is shaped by embodied interaction with the environment, not only internal representation.",
        "keywords": ("enactivism", "embodied", "interaction", "cognition", "environment"),
        "url": "https://en.wikipedia.org/wiki/Enactivism",
    },
    {
        "id": "chinese-room",
        "category": "theories",
        "title": "Chinese room",
        "claim": "philosophy",
        "summary": "A thought experiment by John Searle about symbol manipulation without understanding. It is an argument about computation and semantics, not a brain scan.",
        "keywords": ("chinese room", "searle", "symbol manipulation", "understanding", "ai"),
        "url": "https://en.wikipedia.org/wiki/Chinese_room",
    },
    {
        "id": "hard-problem",
        "category": "theories",
        "title": "Hard problem of consciousness",
        "claim": "philosophy",
        "summary": "The problem of explaining why physical processes are accompanied by subjective experience. It remains philosophically contested.",
        "keywords": ("hard problem", "qualia", "subjective experience", "chalmers", "consciousness"),
        "url": "https://en.wikipedia.org/wiki/Hard_problem_of_consciousness",
    },
    {
        "id": "meditation",
        "category": "practices",
        "title": "Meditation",
        "claim": "belief",
        "summary": "A family of attention and awareness practices. Some have measured effects on stress and attention; they are not a route to superintelligence.",
        "keywords": ("meditation", "attention", "awareness", "practice", "stress"),
        "url": "https://en.wikipedia.org/wiki/Meditation",
    },
    {
        "id": "mindfulness",
        "category": "practices",
        "title": "Mindfulness",
        "claim": "belief",
        "summary": "A practice of non-judgmental attention to the present. Clinical versions are studied for stress and mood; claims should stay modest.",
        "keywords": ("mindfulness", "present moment", "attention", "stress", "mbsr"),
        "url": "https://en.wikipedia.org/wiki/Mindfulness",
    },
    {
        "id": "lucid-dreaming",
        "category": "practices",
        "title": "Lucid dreaming",
        "claim": "science",
        "summary": "A dream in which the sleeper knows they are dreaming. It is studied in sleep research; it is not a portal to another world.",
        "keywords": ("lucid dream", "dream", "rem", "awareness", "sleep"),
        "url": "https://en.wikipedia.org/wiki/Lucid_dream",
    },
    {
        "id": "shamanism",
        "category": "practices",
        "title": "Shamanism",
        "claim": "belief",
        "summary": "Diverse religious and healing practices involving altered states and spirits. It is a cultural phenomenon, not a verified supernatural technology.",
        "keywords": ("shamanism", "shaman", "spirits", "healing", "trance"),
        "url": "https://en.wikipedia.org/wiki/Shamanism",
    },
    {
        "id": "trance",
        "category": "practices",
        "title": "Trance",
        "claim": "belief",
        "summary": "An altered state of attention and awareness found in religious and performance contexts. It is studied psychologically, not as proof of possession.",
        "keywords": ("trance", "altered state", "possession", "ritual", "awareness"),
        "url": "https://en.wikipedia.org/wiki/Trance",
    },
    {
        "id": "near-death-experience",
        "category": "practices",
        "title": "Near-death experience",
        "claim": "medicine",
        "summary": "Reports from people close to death, such as light or detachment. Explanations include brain activity, hypoxia, and medication; they are not proof of an afterlife.",
        "keywords": ("near death experience", "nde", "afterlife", "hypoxia", "dying"),
        "url": "https://en.wikipedia.org/wiki/Near-death_experience",
    },
    {
        "id": "out-of-body-experience",
        "category": "practices",
        "title": "Out-of-body experience",
        "claim": "medicine",
        "summary": "The feeling of being outside one's body. It can be studied with brain stimulation and vestibular illusions; it is not evidence of leaving the body.",
        "keywords": ("out of body", "obe", "detachment", "vestibular", "brain stimulation"),
        "url": "https://en.wikipedia.org/wiki/Out-of-body_experience",
    },
    {
        "id": "psychedelic-research",
        "category": "practices",
        "title": "Psychedelic research",
        "claim": "medicine",
        "summary": "Controlled research on psychedelic substances and perception. It is a clinical and scientific field, not a recommendation to use drugs.",
        "keywords": ("psychedelic", "psilocybin", "lsd", "research", "perception"),
        "url": "https://en.wikipedia.org/wiki/Psychedelic_drug",
    },
    {
        "id": "descartes",
        "category": "history",
        "title": "René Descartes",
        "claim": "history",
        "summary": "René Descartes argued for mind-body dualism and the cogito. His philosophy shaped modern debates about consciousness.",
        "keywords": ("descartes", "cogito", "dualism", "philosophy", "mind"),
        "url": "https://en.wikipedia.org/wiki/Ren%C3%A9_Descartes",
    },
    {
        "id": "william-james",
        "category": "history",
        "title": "William James",
        "claim": "history",
        "summary": "William James wrote early psychology and described consciousness as a stream. He is a historical figure, not a proven theory.",
        "keywords": ("william james", "stream of consciousness", "psychology", "pragmatism", "history"),
        "url": "https://en.wikipedia.org/wiki/William_James",
    },
    {
        "id": "freud",
        "category": "history",
        "title": "Sigmund Freud",
        "claim": "history",
        "summary": "Sigmund Freud developed psychoanalysis and models of the unconscious. Many claims are not empirically supported; his historical influence is real.",
        "keywords": ("freud", "psychoanalysis", "unconscious", "id ego superego", "history"),
        "url": "https://en.wikipedia.org/wiki/Sigmund_Freud",
    },
    {
        "id": "jung",
        "category": "history",
        "title": "Carl Jung",
        "claim": "history",
        "summary": "Carl Jung developed analytical psychology, archetypes, and the collective unconscious. These are influential but not established science.",
        "keywords": ("jung", "archetype", "collective unconscious", "analytical psychology", "history"),
        "url": "https://en.wikipedia.org/wiki/Carl_Jung",
    },
    {
        "id": "behaviorism",
        "category": "history",
        "title": "Behaviorism",
        "claim": "history",
        "summary": "A psychological movement focused on observable behavior. It reshaped psychology but could not explain all mental processes.",
        "keywords": ("behaviorism", "watson", "skinner", "observable behavior", "psychology"),
        "url": "https://en.wikipedia.org/wiki/Behaviorism",
    },
    {
        "id": "buddhist-anatta",
        "category": "history",
        "title": "Buddhist anatta",
        "claim": "belief",
        "summary": "The Buddhist teaching of not-self: mental and physical processes are impermanent and without a fixed essence. It is a religious and philosophical view.",
        "keywords": ("anatta", "not self", "buddhism", "impermanence", "self"),
        "url": "https://en.wikipedia.org/wiki/Anatt%C4%81",
    },
    {
        "id": "phb-six-layers",
        "category": "symbolic",
        "title": "PHB six layers",
        "claim": "symbolic",
        "summary": "VOIDAI's six symbolic layers: coherence, reflex, working, circuit, intent, narrative. They are a control model, not brain regions.",
        "keywords": ("phb", "six layers", "coherence", "reflex", "narrative"),
        "url": "https://github.com/jvoidial/void-ai-apk",
    },
    {
        "id": "veil-gate",
        "category": "symbolic",
        "title": "Veil gate",
        "claim": "symbolic",
        "summary": "A symbolic broadcast threshold at 0.58. It gates which candidate reaches the workspace; it is not a metaphysical door.",
        "keywords": ("veil", "threshold", "broadcast", "gate", "0.58"),
        "url": "https://github.com/jvoidial/void-ai-apk",
    },
    {
        "id": "energy-gate",
        "category": "symbolic",
        "title": "Energy gate",
        "claim": "symbolic",
        "summary": "A symbolic threshold at 0.34. Items below it are dropped; it is not physical energy.",
        "keywords": ("energy", "threshold", "gate", "0.34", "workspace"),
        "url": "https://github.com/jvoidial/void-ai-apk",
    },
    {
        "id": "voxel-workspace",
        "category": "symbolic",
        "title": "Voxel workspace",
        "claim": "symbolic",
        "summary": "A bounded workspace of up to three concept tokens. Voxels are symbolic slots, not quantum voxels.",
        "keywords": ("voxel", "workspace", "concept", "limit", "3"),
        "url": "https://github.com/jvoidial/void-ai-apk",
    },
    {
        "id": "coherence-persistence",
        "category": "symbolic",
        "title": "Coherence persistence",
        "claim": "symbolic",
        "summary": "A mean layer amplitude used to describe continuity. It is not memory immortality or a physical field.",
        "keywords": ("coherence", "persistence", "amplitude", "continuity", "layers"),
        "url": "https://github.com/jvoidial/void-ai-apk",
    },
    {
        "id": "alice-continuity",
        "category": "symbolic",
        "title": "Alice continuity",
        "claim": "symbolic",
        "summary": "A per-user delivery layer storing name, preferences, wins, and open loops. It is not sentience or therapy.",
        "keywords": ("alice", "continuity", "preferences", "memory", "persona"),
        "url": "https://github.com/jvoidial/void-ai-apk",
    },
    {
        "id": "vitruvian-geometry",
        "category": "symbolic",
        "title": "Vitruvian geometry",
        "claim": "symbolic",
        "summary": "A symbolic six-layer geometry with symmetry and a k-index. It is visualization and control, not anatomy.",
        "keywords": ("vitruvian", "geometry", "symmetry", "k index", "layers"),
        "url": "https://github.com/jvoidial/void-ai-apk",
    },
    {
        "id": "resonance",
        "category": "symbolic",
        "title": "Resonance",
        "claim": "symbolic",
        "summary": "A symbolic oscillator signal used for pacing and tone. It is not physical resonance or a brain measurement.",
        "keywords": ("resonance", "oscillator", "signal", "pacing", "tone"),
        "url": "https://github.com/jvoidial/void-ai-apk",
    },
)

AUDIT_CASES = (
    ("neuron", "neuron"),
    ("synapse", "synapse"),
    ("hippocampus", "hippocampus"),
    ("default mode network", "default-mode-network"),
    ("split brain", "split-brain"),
    ("global workspace", "global-workspace"),
    ("integrated information theory", "integrated-information"),
    ("predictive processing", "predictive-processing"),
    ("hard problem", "hard-problem"),
    ("Chinese room", "chinese-room"),
    ("meditation", "meditation"),
    ("lucid dreaming", "lucid-dreaming"),
    ("near-death experience", "near-death-experience"),
    ("out-of-body experience", "out-of-body-experience"),
    ("Descartes", "descartes"),
    ("William James", "william-james"),
    ("behaviorism", "behaviorism"),
    ("anatta", "buddhist-anatta"),
    ("veil", "veil-gate"),
    ("voxel", "voxel-workspace"),
)


class MindscapeError(ValueError):
    """Raised when a query is empty."""


_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _fold(text):
    value = unicodedata.normalize("NFKD", str(text or "").lower())
    return "".join(char for char in value if not unicodedata.combining(char))


def _tokens(text):
    return _TOKEN_RE.findall(_fold(text))


def _score(item, query):
    needle = _fold(query).strip()
    if not needle:
        return 0
    query_tokens = set(_tokens(needle))
    title = _fold(item["title"])
    keywords = _fold(" ".join(item["keywords"]))
    category = _fold(item["category"])
    score = 0
    if needle == title:
        score += 12
    elif needle in title:
        score += 7
    elif title in needle:
        score += 4
    score += 4 * len(query_tokens & set(_tokens(title)))
    score += 2 * len(query_tokens & set(_tokens(keywords)))
    score += 1 * len(query_tokens & set(_tokens(category)))
    return score


def lookup(query, category=None, limit=6) -> dict[str, Any]:
    """Find map entries by title, keywords, or category."""
    needle = str(query or "").strip()
    if not needle:
        raise MindscapeError("query is required")
    wanted = str(category or "").strip().lower()
    rows = []
    for item in ENTRIES:
        if wanted and item["category"] != wanted:
            continue
        score = _score(item, needle)
        if score > 0:
            rows.append((score, item))
    rows.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    matches = []
    for score, item in rows[:max(1, min(20, int(limit)))]:
        matches.append({
            "id": item["id"],
            "category": item["category"],
            "title": item["title"],
            "claim": item["claim"],
            "summary": item["summary"],
            "url": item["url"],
            "score": score,
        })
    return {
        "ok": bool(matches),
        "query": str(query),
        "category": wanted or None,
        "matches": matches,
        "disclosure": DISCLOSURE,
    }


def symbolic_map() -> dict[str, Any]:
    """Return the current symbolic control constants, not a consciousness test."""
    from . import consciousness

    return {
        "layers": ["coherence", "reflex", "working", "circuit", "intent", "narrative"],
        "veil_threshold": consciousness.VEIL_THRESHOLD,
        "energy_threshold": consciousness.ENERGY_THRESHOLD,
        "temporal_decay": consciousness.TEMPORAL_DECAY,
        "voxel_limit": consciousness.VOXEL_LIMIT,
        "max_workspace": consciousness.MAX_WORKSPACE,
        "boundary": "Symbolic control model. Not sentience, not superintelligence.",
    }


def coverage() -> dict[str, Any]:
    counts = {name: 0 for name in CATEGORIES}
    claims = {name: 0 for name in CLAIMS}
    for item in ENTRIES:
        counts[item["category"]] = counts.get(item["category"], 0) + 1
        claims[item["claim"]] = claims.get(item["claim"], 0) + 1
    return {
        "ok": True,
        "entries": len(ENTRIES),
        "categories": list(CATEGORIES),
        "counts": counts,
        "claims": claims,
        "disclosure": DISCLOSURE,
    }


def audit() -> dict[str, Any]:
    rows = []
    for query, expected in AUDIT_CASES:
        result = lookup(query, limit=3)
        ids = [item["id"] for item in result["matches"]]
        rows.append({
            "query": query,
            "expected": expected,
            "top3": ids,
            "hit": expected in ids,
        })
    missing = [row for row in rows if not row["hit"]]
    invalid = [
        item["id"] for item in ENTRIES
        if item["claim"] not in CLAIMS
        or not item["summary"].strip()
        or not item["url"].startswith("https://")
    ]
    symbolic = [item for item in ENTRIES if item["category"] == "symbolic"]
    map_data = symbolic_map()
    map_ok = (
        len(map_data["layers"]) == 6
        and map_data["veil_threshold"] == 0.58
        and map_data["energy_threshold"] == 0.34
        and map_data["temporal_decay"] == 0.82
        and map_data["voxel_limit"] == 3
        and map_data["max_workspace"] == 9
    )
    return {
        "ok": not missing and not invalid and bool(symbolic) and map_ok,
        "coverage": coverage(),
        "rows": rows,
        "missing": missing,
        "invalid": invalid,
        "symbolic_entries": len(symbolic),
        "symbolic_map": map_data,
        "disclosure": DISCLOSURE,
    }


def audit_text(report=None) -> str:
    data = report if isinstance(report, dict) else audit()
    coverage_data = data["coverage"]
    lines = [
        "VOIDAI MINDSCAPE AUDIT",
        "- entries: %d" % coverage_data["entries"],
        "- categories: " + ", ".join(
            "%s=%d" % (name, coverage_data["counts"][name]) for name in coverage_data["categories"]
        ),
        "- claims: " + ", ".join(
            "%s=%d" % (name, coverage_data["claims"].get(name, 0)) for name in CLAIMS
        ),
        "- symbolic entries: %d" % data["symbolic_entries"],
        "- lookup cases: %d/%d top-3" % (
            len(data["rows"]) - len(data["missing"]), len(data["rows"]),
        ),
        "- symbolic map: veil=%.2f energy=%.2f decay=%.2f voxels=%d workspace=%d" % (
            data["symbolic_map"]["veil_threshold"],
            data["symbolic_map"]["energy_threshold"],
            data["symbolic_map"]["temporal_decay"],
            data["symbolic_map"]["voxel_limit"],
            data["symbolic_map"]["max_workspace"],
        ),
    ]
    for row in data.get("rows") or []:
        lines.append("- %s %s -> %s" % (
            "PASS" if row["hit"] else "FAIL", row["query"], ", ".join(row["top3"]),
        ))
    if data.get("invalid"):
        lines.append("- invalid entries: " + ", ".join(data["invalid"]))
    lines.append("PASS" if data.get("ok") else "FAIL")
    lines.append(data.get("disclosure", DISCLOSURE))
    return "\n".join(lines)


def text(query=None, category=None) -> str:
    if not query:
        data = coverage()
        lines = [
            "VOIDAI MINDSCAPE",
            "- entries: %d" % data["entries"],
            "- categories: " + ", ".join(
                "%s=%d" % (name, data["counts"][name]) for name in data["categories"]
            ),
            "- claims: " + ", ".join(
                "%s=%d" % (name, data["claims"].get(name, 0)) for name in CLAIMS
            ),
            "",
            DISCLOSURE,
        ]
        return "\n".join(lines)
    data = lookup(query, category=category)
    lines = ["VOIDAI MINDSCAPE"]
    if not data["matches"]:
        lines.append("- no entry matched: %s" % query)
    for item in data["matches"]:
        lines.append("")
        lines.append("## %s [%s / %s]" % (item["title"], item["category"], item["claim"]))
        lines.append(item["summary"])
        lines.append("Source: " + item["url"])
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)
