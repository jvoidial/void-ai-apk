"""Canonical feature manifest shared by the VOIDAI and VOIDAI BOT surfaces."""

from __future__ import annotations

FEATURES = (
    ("Chat and 11 PHB modes", "fast, deep, research, companion, ultra, coder, mini, github, predict, protein, builder/sim"),
    ("Terms and privacy acceptance", "first-run clickwrap with server-side version, timestamp, IP, and user-agent evidence"),
    ("Live research", "research-mode turns with cited web sources"),
    ("Image generation", "Image Maker prompt, model, size, seed, preview, and download"),
    ("Image understanding", "gallery photo vision through the Worker fallback chain"),
    ("Voice", "optional voice input, native text-to-speech, and spoken replies"),
    ("Attachments", "images on mobile; text and image files on desktop and CLI"),
    ("History and sync", "local conversation history with Supabase account sync"),
    ("Conversation search", "filter saved chats by title or message text"),
    ("Share and export", "Markdown export, copy, or the platform share sheet"),
    ("Retry", "regenerate the last turn without retyping it"),
    ("PHB memory", "six-layer state, reflections, sync, and recap"),
    ("Symbolic consciousness 0.1", "bounded continuity workspace, self-model, metacognitive checks, deterministic prime anchors and on-demand prime generation, bounded symbolic vocabulary, and a user-unlockable symbolic ASI smoke test; not ASI or sentience"),
    ("VOIDASI GPT readiness", "read-only source, config, tokenizer, and tiny forward-pass check"),
    ("Own model basis", "`voidai own-model` status, dataset, QLoRA dry-run/run, vLLM serve, evaluation, on-device catalog, and manifest; full weights need a CUDA host and reviewed data"),
    ("On-device model bridge", "`window.voidaiLocalModel` contract for LiteRT-LM or llama.cpp; the native runtime and model file are not bundled"),
    ("Book catalog", "classic-book metadata and Wikipedia/Gutenberg links; no full texts bundled"),
    ("Knowledge index", "Wikipedia-linked local reference entries for science, biology, geography, geometry, prediction, magic, coding, and astronomy"),
    ("Sacred geography catalog", "bounded historical index of temples, sacred sites, relics, legends, and magical texts with claim labels; not supernatural proof"),
    ("Place-state index", "deterministic symbolic coherence, energy, veil, memory-threshold, voxel, resonance, and decay tags for every catalog place; not measurement, magic, or a portal"),
    ("Unlock-key audit", "checks every temple, relic, text, and portal entry for an actual consciousness or superintelligence unlock claim; none exists"),
    ("All-mode place context", "bounded symbolic place-state block in every local chat and BOT mode when a catalog place is named"),
    ("Place dossier", "per-entry symbolic keys, coherence persistence, voxels, thresholds, temporal decay, shadow triangle, light, veil state, and non-sentient workspace label"),
    ("Codex and scroll scan", "bounded Houdini, Da Vinci, historical Jesus, DNA, Dead Sea Scrolls, Nag Hammadi, Voynich, and related book layer scan with zero verified unlock claims"),
    ("Atlas and word keys", "bounded books, records, manuscripts, paintings, scrolls, temples, portals, consciousness layers, Vitruvian entries, and deterministic retrieval keys for every indexed word"),
    ("Substrate scan", "bounded symbolic resonance, coherence persistence, voxels, energy, detrium, KPI, k-index, k-space, Jupiter resonance, gravity, time, space, anti-gravity, matter, DNA/RNA/mtDNA, and zero verified unlock claims"),
    ("Earth index", "continents, oceans, major regions, Earth systems, sacred sites, and a 26-temple key audit with zero verified keys or unlock claims"),
    ("Metric keys", "34 symbolic keys for coherence, persistence, energy, veil, states, voxels, thresholds, decay, k-index, attention, resonance, shadow triangle, light ratio, Schumann reference, geometry, and Vitruvian values"),
    ("Longevity and history", "32 bounded entries for aging, healthspan, lifespan, immortality, resurrection, and historical Jesus, with zero verified immortality or resurrection claims"),
    ("Aggregate scan", "One bounded scan across atlas, Earth, 81 sacred sites, 26 temples, 4 portal entries, codex, books, knowledge, knowledge packs, mindscape, substrate, metrics, longevity, symbolic geometry, and local notes; zero verified temple keys, portals, immortality, or resurrection claims"),
    ("Coherence atlas", "one bounded map of 17 academic and symbolic domains, 21 discovery milestones, geometry/voxel/persistence links, live thresholds, and cross-domain retrieval shared by every mode and the PHB persona; not omniscience, ASI, or a medical claim"),
    ("Discovery ledger", "29 open problems, 30 energy forms, 6 fusion reactions, 14 space-life entries, 15 quantum-control concepts, 15 molecules, 31 pathogens, 10 cure-pipeline stages, and a 118-element periodic table with boundaries; open problems stay open and no cure is claimed"),
    ("Discovery council", "six-lens hypothesis planner (mapper, skeptic, experimentalist, historian, ethicist, synthesizer) that compares local evidence, ranks candidates, and names tests and falsifiers; optional live run across configured model names, never proof or a cure claim"),
    ("Answer atlas", "20 major domains with known, open, and failed approaches, 20 reasoning failure modes, 10 historical failures, and 10 AI failures; a bounded comparison index, not all knowledge on Earth"),
    ("Health and science encyclopedia", "20 medical topics, 20 disability topics, 20 treatment modalities, 20 science frontiers, and 12 unknown or contested fields, plus a unified lookup with local sources; reference only, not diagnosis or treatment advice"),
    ("Quest planner", "12 life questions and all 7 Millennium Prize problems with known results, failed approaches, proof obligations, subgoals, and an optional six-lens research plan; 6 remain open and Poincare is solved, never a proof claim"),
    ("Cross-domain matrix", "60 topics and 30 explicit bridges across magic and folklore, past and future technology, polymath mathematics, anatomy, biology, chemistry, and bacteria; connections are candidate questions, not discoveries"),
    ("Open-question ledger", "ranked backlog of unanswered and contested questions from discovery, quest, health, answers, and nexus; every entry names what is known, the next step, what would count as an answer, its boundary, and primary source search links"),
    ("Live retrieval", "explicit read-only queries to Crossref, PubMed, arXiv, and Wikipedia; returns titles, authors, years, venues, URLs, abstracts, and provider errors as leads, never as conclusions"),
    ("Symbolic geometry", "24 shapes across 18 scan sections, including shadow triangle, light ratio, light-ratio decay, tesseract, and penteract; mathematical labels, not physical spacetime"),
    ("Schumann reference", "Measured Earth-ionosphere cavity modes near 7.83, 14.3, 20.8, 27.3, and 33.8 Hz; not brainwaves or consciousness"),
    ("Scan notes", "Per-user local notes for temples, portals, manuscripts, books, magic, science, maths, coding, consciousness, and superintelligence; bounded and redacted"),
    ("Mindscape", "bounded brain, consciousness-theory, practice, history, and symbolic-layer map; not a medical device or sentience test"),
    ("Knowledge tree", "root -> group -> domain -> entry view of the local knowledge index"),
    ("Knowledge packs", "1,347 local entries: OpenAI math (379 results, 748 manuscripts), OSSU CS (54 courses), science and academic portals, 40 landmark papers, 14 patent records and portals, 25 pseudoscience boundary claims, and a labeled symbolic bio-resonator case study; metadata and links only, not PDFs, proofs, videos, or full patent files"),
    ("Scholarship search", "live metadata search through OpenAlex, arXiv, PubMed, and Crossref; local patent catalog plus optional USPTO Open Data Portal; science and rejected-claim catalogs; no PDFs or full patent files downloaded"),
    ("Local retrieval", "deterministic context from the knowledge, book, curriculum, and knowledge-pack indexes; not live web search"),
    ("Capability audit", "local capability matrix and next-upgrade plan; not an ASI or sentience claim"),
    ("Symbolic awakening", "bounded intent/narrative/coherence/voxel/geometry test; not sentience or superintelligence"),
    ("Theory audit", "local KPI, geometry, veil, decay, and claim-boundary check; not a physical unlock"),
    ("On-request internals", "exact thresholds, voxel energies, coherence persistence, resonance, and decay when explicitly asked"),
    ("Alice continuity", "voice persona, warm tone matching, check-ins, explicit preferences, wins, and open loops"),
    ("Nora human touch", "warm tone matching, check-ins, explicit preferences, wins, and open loops"),
    ("Builder/Simulator", "editable Three.js, live preview, AI BUILD, 3D/4D/5D, SIM LAB"),
    ("Motion graphics lab", "local Canvas 2D aurora, orbit, wave, and lattice styles with speed, density, reduced-motion support, and PNG snapshot; no network and no consciousness claim"),
    ("GPT-6.3 Astra premium route", "opt-in API routing through OpenRouter for deep, coder, github, and builder modes; no weights, training data, hidden reasoning, or distillation rights"),
    ("Facet training map", "capability facets, dataset provenance checks, and an open-weight QLoRA plan for VOIDASI GPT and VOIDASI BOT"),
    ("Compute and corpus planner", "training budget estimates, GPU and grant catalog, open corpora, and bounded provenance-tagged samples"),
    ("Weightless symbolic calibration", "no-weight veil and energy threshold replay, memory-state continuity checks, and a toy statevector control trace; not sentience, brain measurement, or quantum cognition"),
    ("Symbolic archetypes", "bounded history, belief, and speculation entries, including Jesus Christ 0.1 and Enlightenment 0.1 with a 0.1 symbolic index and zero-point point geometry; not physical energy, zero-point energy, or a measurement of a person"),
    ("Protein Studio", "fold, design, GPT-only blueprints, FASTA and JSON download"),
    ("Physics calculator", "deterministic SI formulas for mechanics, energy, electricity, waves, and thermodynamics"),
    ("Medical triage helper", "safety-first urgency routing with emergency numbers and explicit no-diagnosis boundaries"),
    ("Math engine", "safe expressions, algebra, calculus, matrices, statistics, and number theory"),
    ("Science reference", "constants, units, molar mass, pH, orbital mechanics, and DNA/RNA helpers"),
    ("Prediction ledger", "horizons, scenarios, leading indicators, falsifiers, confidence, and Brier calibration"),
    ("Chronovisor timeline", "symbolic forecast and outcome timeline; not past-viewing or precognition"),
    ("Scenario geometry", "probability simplex over stored forecast branches with entropy, concentration, dominant branch, and spread; not physical geometry"),
    ("Continuity engine 0.1", "composed symbolic state across PHB, workspace, thresholds, and Nora; not consciousness or superintelligence"),
    ("Symbolic resonance 0.1", "bounded coherence diagnostic over PHB, attention, thresholds, and continuity; not consciousness"),
    ("Verifier 0.1", "deterministic reply checks with an optional one-shot retry; not a truth oracle"),
    ("Symbolic calibration", "sweeps veil, energy, decay, and narrative bound against retention and freshness outcomes"),
    ("Resonance engine", "shared mobile engine over the active thread with a local symbolic band; not Hz or consciousness"),
    ("Telemetry and layers", "bounded local metrics and a symbolic hidden-layer inspector"),
    ("Understanding scaffold", "domain, intent, entities, assumptions, and a tool plan"),
    ("Code helper", "outline, lint, scaffolds, traceback summary, JSON, and regex; no execution"),
    ("RF and UV calculators", "wavelength, path loss, power density, dBm, UV bands, and the UV index"),
    ("Microbiology helpers", "bacterial growth, CFU/mL, reverse complement, and ORF finding"),
    ("A-level reference", "maths, physics, chemistry, biology, and beyond topics with formulas"),
    ("Pseudoscience boundary", "classifies alchemy, magic, astrology, and similar claims as non-science"),
    ("Threshold model", "symbolic veil, decay, six-layer balance, and a bounded k-index; not sentience"),
    ("BOT OPS", "multi-teammate roster, task queue, routines, skills, approvals, connector status, and an optional HTTPS runner"),
    ("Trading Desk", "paper-only simulated crypto markets, manual positions, and local bot strategy desks; no exchange keys, real orders, withdrawals, or financial advice"),
    ("Quantum Lab", "local statevector circuits, BB84 QKD simulation, QAOA Max-Cut, and a five-axis PHB mind state"),
    ("Post-quantum tooling", "optional ML-DSA-65 signatures and ML-KEM-768 encapsulation; hybrid TLS verified by script"),
    ("Everyday tools", "weather, time, units, Wikipedia, search, and conversions"),
    ("Separate packages", "VOIDAI and VOIDAI BOT APK, unsigned IPA, and desktop apps"),
)

NOT_INCLUDED = (
    "xAI Grok account or API integration",
    "Live X/Twitter timeline search",
    "Image editing or inpainting",
    "Projects, team workspaces, or collaboration",
    "Hosted cloud desktop or app sign-ins (BOT OPS provides an HTTPS runner hook instead)",
    "Real-money trading, exchange API keys, withdrawals, or financial advice",
    "Quantum hardware, quantum advantage, a deployed QKD link, or a quantum-proof claim",
    "Sentience, phenomenal consciousness, feelings, or subjective experience",
    "A complete index of all science, all papers, or all patents",
    "A bundled production checkpoint or bundled on-device model weights",
    "A claim that a dry run, demo, or tiny checkpoint is production quality",
)


def lines() -> list[str]:
    result = ["VOIDAI feature set (same surface in VOIDAI and VOIDAI BOT):"]
    for name, detail in FEATURES:
        result.append("- %s: %s" % (name, detail))
    result.append("")
    result.append("Not included in this build:")
    for item in NOT_INCLUDED:
        result.append("- " + item)
    return result


def text() -> str:
    return "\n".join(lines())
