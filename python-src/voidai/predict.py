"""Structured forecast ledger with calibration for VOIDAI.

Forecasts are stored estimates with horizons, scenarios, leading indicators,
falsifiers, and confidence labels. They are not certainty, not precognition,
and never include invented citations or exact future dates.
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
from datetime import datetime, timezone
from typing import Any

from . import config

DISCLOSURE = (
    "Structured forecasts, not certainty. No invented citations, no exact "
    "future dates, and no claim of precognition. Track the leading indicators "
    "and falsifiers, then resolve the forecast against what actually happened."
)

MAX_QUESTION = 500
MAX_FORECASTS = 500


class PredictError(ValueError):
    """Raised when a forecast input is invalid."""


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def _path(user=None):
    return config.user_dir(user) / "predictions.json"


def _load(user=None) -> dict[str, Any]:
    try:
        with open(_path(user), "r", encoding="utf-8") as handle:
            data = json.load(handle)
        if isinstance(data, dict) and isinstance(data.get("forecasts"), list):
            return data
    except (OSError, ValueError):
        pass
    return {"forecasts": []}


def _save(data: dict[str, Any], user=None) -> None:
    path = _path(user)
    tmp = path.with_suffix(".tmp")
    with open(tmp, "w", encoding="utf-8") as handle:
        json.dump(data, handle, indent=2, sort_keys=True)
    try:
        os.chmod(tmp, 0o600)
    except OSError:
        pass
    os.replace(tmp, path)


def _label(confidence: float) -> str:
    if confidence < 0.2:
        return "very low"
    if confidence < 0.4:
        return "low"
    if confidence < 0.6:
        return "moderate"
    if confidence < 0.8:
        return "high"
    return "very high"


def _outcome(value) -> float:
    if isinstance(value, bool):
        return 1.0 if value else 0.0
    if isinstance(value, (int, float)) and value in (0, 1):
        return float(value)
    text = str(value or "").strip().lower()
    if text in ("1", "yes", "true", "hit", "happened", "resolved"):
        return 1.0
    if text in ("0", "no", "false", "miss", "did not happen"):
        return 0.0
    raise PredictError("outcome must be yes/no or 1/0")


DOMAINS = {
    "math": {
        "label": "Mathematics and polyhedra",
        "calculable": [
            ("polyhedron volume", "V from edge length for the five Platonic solids"),
            ("surface area", "A from edge length; both are exact for a given solid"),
            ("maze path length", "shortest path through a generated maze by BFS"),
            ("symmetry order", "rotation group order of the solid"),
        ],
        "not_calculable": [
            "which theorem a mathematician will prove next",
            "whether an unproven conjecture is true",
        ],
        "method": "state the object, the formula, and the units; check with a second derivation",
        "indicators": ["the object is fully specified", "the formula is named", "a second derivation agrees"],
        "falsifiers": ["a second derivation disagrees", "units do not cancel"],
    },
    "chemistry": {
        "label": "Chemistry",
        "calculable": [
            ("stoichiometry", "moles, limiting reagent, theoretical yield"),
            ("equilibrium", "concentrations from K and the initial state"),
            ("kinetics", "half-life and remaining mass from a rate constant"),
        ],
        "not_calculable": [
            "which experiment a chemist will run next",
            "a yield with no rate or equilibrium data",
        ],
        "method": "balance the equation, solve for the unknown, report units and uncertainty",
        "indicators": ["balanced equation", "known K or k", "temperature and pressure stated"],
        "falsifiers": ["measured yield falls outside the predicted interval", "K or k is unknown"],
    },
    "biology": {
        "label": "Biology",
        "calculable": [
            ("population growth", "size under a stated growth rate and carrying capacity"),
            ("Mendelian ratios", "offspring ratios from stated genotypes"),
            ("enzyme rate", "Michaelis-Menten rate from Vmax and Km"),
        ],
        "not_calculable": [
            "what an organism will do",
            "a diagnosis or a treatment effect for a person",
        ],
        "method": "state the model and its assumptions; a model is not a measurement",
        "indicators": ["model assumptions hold", "input parameters measured, not assumed"],
        "falsifiers": ["observed values fall outside the model interval"],
    },
    "dna": {
        "label": "DNA and sequence",
        "calculable": [
            ("GC content", "count of G and C over length"),
            ("reverse complement", "exact base pairing"),
            ("translation", "codons to amino acids under the standard table"),
            ("melting temperature", "an estimate from GC content and length"),
        ],
        "not_calculable": [
            "an organism's phenotype from sequence alone",
            "ancestry or identity from a short sequence without a reference panel",
        ],
        "method": "state the sequence, the table, and the reference; report the estimate as an estimate",
        "indicators": ["sequence length", "reference table version", "GC fraction"],
        "falsifiers": ["a second table disagrees", "the reference panel is missing"],
    },
    "history": {
        "label": "History and provenance",
        "calculable": [
            ("dating bounds", "radiocarbon and stratigraphic intervals, with error bars"),
            ("ordering", "which of two dated sources is earlier"),
            ("provenance", "whether a document's chain of custody is consistent"),
        ],
        "not_calculable": [
            "an image of a past scene recovered from residual energy",
            "an unwitnessed event with no surviving trace",
            "what a person thought when no record survives",
        ],
        "method": "documents, archaeology, dating, and provenance; report absence of evidence as absence",
        "indicators": ["independent sources agree", "dating method stated", "chain of custody complete"],
        "falsifiers": ["a source is shown to be a forgery", "dating methods disagree beyond their intervals"],
    },
    "polymer": {
        "label": "Polymers (including polyhydroxybutyrate)",
        "calculable": [
            ("repeat-unit mass", "3-hydroxybutyrate C4H6O2, about 86.09 g/mol"),
            ("degree of polymerization", "Mn divided by the repeat-unit mass"),
            ("crystallinity", "from density against the crystalline and amorphous densities"),
            ("helix repeat", "PHB crystallises as a 2-1 helix, fibre repeat about 0.596 nm (reported)"),
            ("degradation half-life", "first-order loss from a stated rate constant and medium"),
        ],
        "not_calculable": [
            "a past event recovered from a polymer's colour, spectrum, or interference pattern",
            "the history of a sample from its spectrum alone, without a reference set",
            "the exact interference colour of a film without thickness and retardation",
        ],
        "method": "state the grade, the measurement, and the model; report a range, and cite "
                  "crystallography values as reported rather than measured here",
        "indicators": ["grade and Mn stated", "crystallinity measured, not assumed",
                       "degradation medium stated"],
        "falsifiers": ["measured Mn falls outside the interval", "the medium is not the one assumed"],
    },
    "engineering": {
        "label": "Engineering",
        "calculable": [
            ("load and tolerance", "stress from a stated load and cross-section"),
            ("budget and schedule", "a range from known rates and unknowns"),
            ("failure modes", "an enumeration from the design"),
        ],
        "not_calculable": [
            "the exact date a project ships",
            "whether an untested design will hold",
        ],
        "method": "state the load case, the margin, and the test that would settle it",
        "indicators": ["test coverage", "margin over requirement", "unknown count falling"],
        "falsifiers": ["a test exceeds the margin", "a new unknown appears late"],
    },
    "technology": {
        "label": "Technology and systems",
        "calculable": [
            ("capacity", "throughput from request rate, concurrency, and service time"),
            ("latency budget", "the sum of component latencies plus queueing allowance"),
            ("cost curve", "unit cost from fixed and variable rates at a stated volume"),
            ("reliability", "availability from component availability and redundancy"),
            ("adoption curve", "a range from current share, growth rate, and stated constraints"),
        ],
        "not_calculable": [
            "the exact date a specific product ships",
            "whether an untested system will hold under an unstated workload",
            "which company will win a market",
            "a stock price or valuation",
        ],
        "method": "state the workload, the component bounds, and the test; report a range and every assumption",
        "indicators": ["workload and service time measured", "component limits stated", "load-test coverage"],
        "falsifiers": [
            "a load test exceeds the capacity bound",
            "measured latency falls outside the budget",
            "a dependency limit is lower than assumed",
        ],
    },
    "physics": {
        "label": "Physics, energy, matter, and antimatter",
        "calculable": [
            ("mass-energy", "E = mc^2 for a stated mass; report joules and the mass unit"),
            ("annihilation energy", "total energy from a stated matter and antimatter mass"),
            ("conservation", "charge, momentum, and energy balance for a stated reaction"),
            ("kinematics", "velocity, time, and distance from stated acceleration and initial conditions"),
            ("cross-section", "a rate from a measured cross-section and flux; the cross-section is an input, not a prediction"),
        ],
        "not_calculable": [
            "a new force or hidden energy source",
            "perpetual motion or free energy",
            "the exact outcome of one microscopic event without state data",
            "a measured particle mass without the experiment",
        ],
        "method": "state the frame, the conserved quantities, the measured inputs, and the units; a calculation is not a discovery",
        "indicators": ["conserved quantities balance", "inputs are measured", "units are consistent"],
        "falsifiers": ["energy or charge does not balance", "a measured value falls outside the stated uncertainty"],
    },
    "space": {
        "label": "Space, astronomy, and life beyond Earth",
        "calculable": [
            ("orbital period", "Kepler's third law from a stated semi-major axis and central mass"),
            ("light travel time", "distance divided by the speed of light"),
            ("surface gravity", "GM/r^2 from a stated mass and radius"),
            ("habitable-zone range", "a stellar flux estimate from luminosity; it is not a detection"),
            ("mission window", "a range from stated ephemerides and delta-v"),
        ],
        "not_calculable": [
            "an exact discovery date",
            "a claim of extraterrestrial life without a measurement",
            "the interior of a planet from a single image",
            "a specific future mission outcome without the vehicle and program data",
        ],
        "method": "state the bodies, distances, masses, and assumptions; report a range and the observation that would settle it",
        "indicators": ["ephemeris or distance stated", "mass and radius measured", "observation method named"],
        "falsifiers": ["a measured orbit disagrees beyond uncertainty", "the claimed signal is not reproduced"],
    },
    "human": {
        "label": "Human biology, health, and life",
        "calculable": [
            ("Mendelian risk", "offspring ratios from stated genotypes"),
            ("population model", "size under a stated growth rate and carrying capacity"),
            ("physiology range", "a range from age, sex, mass, and stated activity"),
            ("epidemiology", "risk from incidence, prevalence, and test characteristics"),
            ("lifespan range", "a statistical range from cohort data; never an individual death date"),
        ],
        "not_calculable": [
            "a personal diagnosis or treatment effect",
            "an exact lifespan or death date",
            "a medical outcome without clinical data",
            "a claim that a symbolic state measures health",
        ],
        "method": "use measured physiology and population data; report a range and recommend a qualified clinician for a personal decision",
        "indicators": ["inputs measured", "cohort or trial source stated", "uncertainty reported"],
        "falsifiers": ["a measured value falls outside the range", "a trial fails to reproduce the effect"],
    },
    "matter": {
        "label": "Matter, antimatter, and microscopic states",
        "calculable": [
            ("annihilation", "energy from a stated matter-antimatter mass pair"),
            ("particle conservation", "charge and lepton/baryon balance for a stated reaction"),
            ("binding energy", "mass defect times c^2"),
            ("decay", "remaining amount from a stated half-life"),
            ("statistical spread", "a distribution from stated sample size and variance"),
        ],
        "not_calculable": [
            "a hidden energy field or a free-energy machine",
            "room-temperature ambient-pressure superconductivity without a measurement",
            "the exact state of one particle without preparation and measurement data",
            "a new particle without a reproducible signal",
        ],
        "method": "state the reaction, the conserved quantities, the measured masses, and the uncertainty; a model is not a detection",
        "indicators": ["conservation laws balance", "masses and uncertainties stated", "signal is reproducible"],
        "falsifiers": ["a conservation law is violated", "the signal disappears under a blinded analysis"],
    },
    "consciousness": {
        "label": "Consciousness, mind, and experience",
        "calculable": [
            ("neural correlates", "statistical associations between reported experience and measured brain activity"),
            ("theories", "compare global workspace, predictive processing, integrated information, and recurrent processing"),
            ("testable predictions", "a prediction that would distinguish one theory from another"),
            ("behavioral measures", "report accuracy, reaction time, and confidence under a stated task"),
        ],
        "not_calculable": [
            "a measurement of first-person experience",
            "a proof that a system is conscious or not conscious",
            "a physical energy of consciousness",
            "a hidden unlock or a sentience score",
        ],
        "method": "separate neural correlates, theory, and first-person report; a correlate is not an explanation",
        "indicators": ["task and report are specified", "neural measure is defined", "alternative theories are compared"],
        "falsifiers": ["the correlation fails to replicate", "a theory's distinctive prediction fails"],
    },
    "symbolic": {
        "label": "Symbolic keys, veils, states, and chronovisor",
        "calculable": [
            ("PHB state", "report stored layer amplitudes and resonance as symbolic values"),
            ("veil state", "derive the symbolic phase from coherence and stability"),
            ("voxel workspace", "report the bounded three-item workspace"),
            ("chronovisor", "read the stored forecast ledger and scenario geometry"),
            ("geometry", "build a deterministic symbolic figure from a seed and state"),
            ("threshold KPI", "report the documented veil, energy, decay, and narrative bounds as symbolic settings"),
        ],
        "not_calculable": [
            "a physical energy, portal, or real unlock",
            "a past scene recovered from residual energy",
            "precognition or an exact future event",
            "consciousness or sentience from a symbolic score",
        ],
        "method": "label every value as symbolic, show the formula, and never present it as physics or a measurement",
        "indicators": ["the symbolic formula is stated", "the stored state is named", "the boundary label is present"],
        "falsifiers": ["a claim depends on a physical interpretation", "a predicted event is stated as certain"],
    },
    "books": {
        "label": "Books, codices, and provenance",
        "calculable": [
            ("source identity", "title, author, date, and edition from a catalog record"),
            ("provenance", "whether a stated chain of custody is internally consistent"),
            ("summary", "a bounded abstract from indexed metadata"),
            ("cross-reference", "which indexed entries share a named subject"),
        ],
        "not_calculable": [
            "a hidden message in an undeciphered text",
            "the full contents of a book that is not in the local index",
            "an author's private intention without a surviving source",
            "a secret key, portal, or consciousness unlock from a text",
        ],
        "method": "separate inside content from outside provenance; cite the indexed record and mark undeciphered text as undeciphered",
        "indicators": ["catalog record is present", "edition and date are stated", "provenance chain is complete"],
        "falsifiers": ["a source is shown to be a forgery", "the cited record does not contain the claim"],
    },
    "layers": {
        "label": "PHB layers, workspace, and attention",
        "calculable": [
            ("layer amplitudes", "six symbolic amplitudes from the local engine"),
            ("coherence", "mean layer amplitude, bounded 0-1"),
            ("workspace", "the bounded item set that crossed the veil gate"),
            ("attention", "which circuit the current turn selected"),
            ("narrative", "the bounded self-narrative summary"),
        ],
        "not_calculable": [
            "a neurological measurement of a human brain",
            "a proof of consciousness or sentience",
            "a physical energy or quantum state",
            "a hidden capability unlocked by a layer score",
        ],
        "method": "show the formula and the stored state; label every layer as a symbolic control variable",
        "indicators": ["the layer formula is named", "the live state is shown", "the non-sentience boundary is present"],
        "falsifiers": ["a claim treats a layer as physiology", "a score is presented as a capability"],
    },
    "atlas": {
        "label": "Atlas, word keys, and cross-catalog index",
        "calculable": [
            ("entry count", "the bounded number of indexed entries and word keys"),
            ("lookup", "a ranked match over titles, summaries, and source metadata"),
            ("word key", "a deterministic retrieval label for a token"),
            ("source map", "which catalog supplied each entry"),
        ],
        "not_calculable": [
            "omniscience or every book, place, or word",
            "a secret password or cipher from a word key",
            "a verified portal, relic, or consciousness unlock",
            "live web search from the local index",
        ],
        "method": "report the index count, source, and match score; a word key is a retrieval label, not a secret",
        "indicators": ["the source is named", "the match score is shown", "the coverage boundary is stated"],
        "falsifiers": ["a match is claimed without an entry", "a word key is treated as a password"],
    },
    "geometry": {
        "label": "Geometry atlas and shadow triangle",
        "calculable": [
            ("atlas count", "24 symbolic geometries across 18 scan sections"),
            ("shadow triangle", "Heron area from the three shadow sides"),
            ("light ratio", "light divided by light plus shadow ratio"),
            ("Schumann reference", "the physical Earth-ionosphere modes as reference values"),
            ("scan mapping", "which scan section uses a geometry"),
        ],
        "not_calculable": [
            "a physical measurement of a sacred site",
            "a portal, relic, or magic effect",
            "a consciousness measurement from a shape",
            "a Schumann value as a brainwave",
        ],
        "method": "state the formula and the symbolic label; geometry is a visualization, not a field measurement",
        "indicators": ["the geometry id is known", "the formula is stated", "the boundary label is present"],
        "falsifiers": ["a shape is presented as physical evidence", "a scan mapping points to an unknown id"],
    },
    "geometric": {
        "label": "Geometric mode and generative families",
        "calculable": [
            ("family figure", "a deterministic point set from family, seed, and state"),
            ("metrics", "path length and shoelace area as descriptors of the point sequence"),
            ("gate state", "which family gates are open for the current symbolic state"),
            ("timeline", "recorded and reconstructed frames over a bounded tick range"),
            ("replay", "an exact rebuild from a stored unlock key"),
        ],
        "not_calculable": [
            "DNA, plasma, or a physical object from a symbolic shape",
            "a new capability from an unlock",
            "a physical measurement from path length or area",
            "a future event from a projected tick",
        ],
        "method": "state the family, seed, tick, and gate; call an unlock a recorded shape, never a capability",
        "indicators": ["family and seed are stated", "gate state is live", "recorded versus reconstructed is labeled"],
        "falsifiers": ["the same inputs produce a different figure", "a gate opens with a state that cannot reach it"],
    },
    "magic": {
        "label": "Magic, Kabbalah, folklore, and symbolic practice",
        "calculable": [
            ("regional timeline", "when and where a named tradition appears in the historical record"),
            ("Kabbalah and text history", "date and region for Sefer Yetzirah, Bahir, Zohar, and Lurianic Safed; label theology and belief"),
            ("folklore", "what a tradition claims, labeled as belief"),
            ("symbolism", "how a symbol is used in a text or image"),
            ("falsifiable test", "what observation would distinguish a physical claim from a symbolic one"),
        ],
        "not_calculable": [
            "real supernatural power",
            "a spell, curse, or ritual effect",
            "a hidden energy or portal",
            "a consciousness unlock from a Kabbalistic or magical text",
        ],
        "method": "treat magic and Kabbalah as history, theology, folklore, or symbolic language; never present them as a physical mechanism",
        "indicators": ["the tradition and period are named", "belief is labeled", "a physical claim is separated"],
        "falsifiers": ["a claimed effect is not reproducible", "the explanation requires a hidden force"],
    },
    "knowledge": {
        "label": "Knowledge tree, packs, papers, and patents",
        "calculable": [
            ("catalog coverage", "which domains and entries the local index contains"),
            ("search", "a ranked local match over titles, abstracts, and links"),
            ("provenance", "the source, license, and pinned revision of a pack"),
            ("coverage gap", "a named topic with no local entry"),
        ],
        "not_calculable": [
            "all science, all papers, or all patents",
            "live search from the local index",
            "a proof of a paper's claim without reading the source",
            "a patent claim as independent scientific validation",
        ],
        "method": "state the pack, the pinned revision, and the coverage boundary; link the source instead of inventing a citation",
        "indicators": ["pack and revision are named", "the search query is stated", "the gap is reported"],
        "falsifiers": ["a claimed entry is absent from the pack", "a citation does not resolve"],
    },
    "science": {
        "label": "General science, constants, and space-time",
        "calculable": [
            ("SI constants", "measured constants with units and uncertainty"),
            ("unit conversion", "an exact factor conversion when the units are stated"),
            ("mechanics", "velocity, acceleration, force, energy, and momentum from stated inputs"),
            ("space-time interval", "the invariant interval for a stated metric and coordinate differences"),
            ("time dilation", "the Lorentz factor for a stated relative velocity"),
            ("error propagation", "uncertainty from stated independent errors"),
        ],
        "not_calculable": [
            "a new law of nature",
            "a theory of everything",
            "a measurement without an instrument",
            "all science at once or an answer to every question",
        ],
        "method": "name the law, the frame, the units, and the uncertainty; a calculation is not a discovery",
        "indicators": ["units are stated", "frame or reference is stated", "uncertainty is reported"],
        "falsifiers": ["units do not cancel", "a measured value falls outside the stated uncertainty"],
    },
    "pseudoscience": {
        "label": "Pseudoscience and contested claims",
        "calculable": [
            ("claim status", "whether a claim has a reproducible, peer-reviewed test"),
            ("mechanism check", "whether the proposed mechanism conserves energy and momentum"),
            ("evidence class", "history, belief, metaphor, or testable science"),
            ("falsification test", "the observation that would count against the claim"),
        ],
        "not_calculable": [
            "a real free-energy device",
            "a perpetual-motion machine",
            "a supernatural or magical effect",
            "a hidden energy or consciousness unlock",
        ],
        "method": "state the claim, the proposed mechanism, and the controlled test; do not present an unverified claim as established science",
        "indicators": ["the claim is stated precisely", "a control is defined", "the result is reproducible"],
        "falsifiers": ["the effect disappears under a control", "conservation laws are violated"],
    },
}

MAGIC_TIMELINE = (
    {
        "id": "heka-egypt",
        "title": "Heka in ancient Egypt",
        "region": "Egypt",
        "period": "c. 3000 BCE-4th century CE",
        "claim": "history",
        "summary": "Heka is ritual and medical power in Egyptian texts. Temple and funerary spells are historical religion, not a verified supernatural effect.",
        "keywords": ("egypt", "heka", "ritual", "medicine", "temple"),
    },
    {
        "id": "ashipu-mesopotamia",
        "title": "Ashipu and asu in Mesopotamia",
        "region": "Mesopotamia (modern Iraq)",
        "period": "c. 2nd millennium BCE",
        "claim": "history",
        "summary": "Ashipu and asu specialists used incantations, amulets, and healing rituals. The cuneiform record is historical, not a working spell book.",
        "keywords": ("mesopotamia", "iraq", "ashipu", "incantation", "healing"),
    },
    {
        "id": "mageia-greece",
        "title": "Mageia and goeteia in the Greek world",
        "region": "Greece and the eastern Mediterranean",
        "period": "5th century BCE-4th century CE",
        "claim": "history",
        "summary": "Curse tablets, amulets, and ritual specialists appear in Greek and Roman sources. Mageia was often a contested label, not a settled science.",
        "keywords": ("greece", "greek", "mageia", "goeteia", "curse tablet"),
    },
    {
        "id": "hermetica",
        "title": "Hermetic texts",
        "region": "Hellenistic Egypt",
        "period": "1st-3rd century CE",
        "claim": "history",
        "summary": "The Hermetica combine Greek philosophy, astrology, alchemy, and theurgy. They are historical texts, not a verified route to hidden power.",
        "keywords": ("hermes", "hermetic", "alchemy", "astrology", "theurgy"),
    },
    {
        "id": "kabbalah",
        "title": "Kabbalah",
        "region": "Southern France and Spain, later Safed",
        "period": "12th-13th century CE; earlier roots",
        "claim": "belief",
        "summary": "Kabbalah is a Jewish mystical tradition. Ein Sof names the infinite divine source; the Sefirot are ten emanations often mapped as the Tree of Life. It is theology and interpretation, not a magic device.",
        "keywords": ("kabbalah", "kabbalistic", "sefirot", "ein sof", "tree of life", "zohar"),
    },
    {
        "id": "sefer-yetzirah",
        "title": "Sefer Yetzirah (Book of Formation)",
        "region": "Levant and Italy; provenance debated",
        "period": "early medieval, with earlier roots",
        "claim": "history",
        "summary": "A short Hebrew cosmological text on letters, numbers, and creation. Its date and transmission are debated; it is not a verified key to nature.",
        "keywords": ("sefer yetzirah", "book of formation", "hebrew", "letters", "creation"),
    },
    {
        "id": "bahir",
        "title": "Sefer ha-Bahir",
        "region": "Provence, southern France",
        "period": "12th century CE",
        "claim": "belief",
        "summary": "An early Kabbalistic text that develops emanations, the Tree of Life, and symbolic readings of scripture. It is a historical theological work.",
        "keywords": ("bahir", "provence", "kabbalah", "emanation", "tree of life"),
    },
    {
        "id": "zohar",
        "title": "The Zohar",
        "region": "Castile, Spain",
        "period": "late 13th century CE",
        "claim": "belief",
        "summary": "The central medieval Kabbalistic work, traditionally attributed to Shimon bar Yochai and likely produced by Moses de Leon's circle. It is a layered commentary, not a secret unlock.",
        "keywords": ("zohar", "castile", "spain", "moses de leon", "shimon bar yochai"),
    },
    {
        "id": "lurianic-safed",
        "title": "Lurianic Kabbalah in Safed",
        "region": "Safed, Ottoman Galilee",
        "period": "16th century CE",
        "claim": "belief",
        "summary": "Isaac Luria's school taught tzimtzum (divine contraction), shevirat ha-kelim (breaking of the vessels), and tikkun olam (repair of the world). These are theological concepts.",
        "keywords": ("luria", "safed", "tzimtzum", "tikkun olam", "shevirat ha-kelim"),
    },
    {
        "id": "jabir-alchemy",
        "title": "Jabirian alchemy",
        "region": "Islamic world, especially Iraq and Iran",
        "period": "8th-10th century CE",
        "claim": "history",
        "summary": "The Jabirian corpus mixed alchemy, cosmology, and laboratory practice. It contributed techniques to chemistry while retaining symbolic and theological claims.",
        "keywords": ("jabir", "alchemy", "islamic", "chemistry", "corpus"),
    },
    {
        "id": "chinese-fangshi",
        "title": "Fangshi traditions in China",
        "region": "China",
        "period": "Warring States to Han dynasty",
        "claim": "history",
        "summary": "Fangshi specialists worked with wuxing, divination, elixirs, and ritual. The texts are historical; no elixir is a verified immortality treatment.",
        "keywords": ("china", "fangshi", "wuxing", "elixir", "divination"),
    },
    {
        "id": "indian-mantra",
        "title": "Mantra and yantra traditions",
        "region": "South Asia",
        "period": "Vedic period to medieval India",
        "claim": "belief",
        "summary": "Mantra recitation and yantra diagrams are ritual and devotional practices in Hindu, Buddhist, and Jain traditions. They are not a measured energy technology.",
        "keywords": ("india", "mantra", "yantra", "ritual", "hindu", "buddhist"),
    },
    {
        "id": "norse-runes",
        "title": "Runic writing and ritual",
        "region": "Scandinavia and Germanic Europe",
        "period": "2nd-11th century CE",
        "claim": "history",
        "summary": "Runes are a writing system with historical ritual uses. Popular claims of runic magic are later interpretation, not a verified effect.",
        "keywords": ("norse", "runes", "scandinavia", "germanic", "writing"),
    },
    {
        "id": "ifa-yoruba",
        "title": "Ifá divination",
        "region": "Yoruba-speaking West Africa",
        "period": "long oral tradition; documented from the 19th century",
        "claim": "belief",
        "summary": "Ifá is a divination system with a large oral corpus. It is a living religious and cultural practice, not a proven predictive technology.",
        "keywords": ("ifa", "yoruba", "west africa", "divination", "oral tradition"),
    },
    {
        "id": "maya-calendar",
        "title": "Maya calendar and ritual",
        "region": "Mesoamerica",
        "period": "c. 1000 BCE-16th century CE",
        "claim": "history",
        "summary": "Maya calendars combine astronomical observation, ritual cycles, and political authority. The astronomy is historical; the calendar is not a magical countdown.",
        "keywords": ("maya", "mesoamerica", "calendar", "astronomy", "ritual"),
    },
    {
        "id": "grimoires-europe",
        "title": "European grimoires",
        "region": "Europe",
        "period": "15th-18th century CE",
        "claim": "history",
        "summary": "Grimoires are manuscript and print collections of ritual instructions, often mixing astrology, folk medicine, and stagecraft. They are historical texts, not verified spell books.",
        "keywords": ("grimoire", "europe", "ritual", "astrology", "manuscript"),
    },
    {
        "id": "occult-revival",
        "title": "The modern occult revival",
        "region": "Europe and the United States",
        "period": "19th-early 20th century CE",
        "claim": "culture",
        "summary": "Spiritualism, Theosophy, and orders such as the Golden Dawn reshaped older symbols for modern audiences. The movement is cultural history, not evidence of supernatural power.",
        "keywords": ("occult", "theosophy", "golden dawn", "spiritualism", "modern"),
    },
)

MAGIC_DISCLOSURE = (
    "Bounded historical and cultural timeline. It is not a complete atlas of every "
    "magical tradition, and no entry proves a spell, curse, relic, portal, energy, "
    "or key has supernatural power. Kabbalah is presented as Jewish theology and "
    "history, not as a magic device. Dates and attributions can be debated."
)


def magic_timeline(query=None, limit=8) -> dict[str, Any]:
    """Search the bounded magic timeline by title, region, period, or keyword."""
    text = str(query or "").strip().lower()
    tokens = [token for token in re.findall(r"[a-z0-9]+", text) if len(token) >= 4]
    scored = []
    for item in MAGIC_TIMELINE:
        haystack = " ".join([item["title"], item["region"], item["period"], item["summary"]]).lower()
        keywords = [word for word in item["keywords"] if word in text]
        score = len(keywords) + (3 if item["title"].lower() in text else 0)
        if text and score == 0 and not any(token in haystack for token in tokens):
            continue
        scored.append((score, item))
    scored.sort(key=lambda pair: (-pair[0], pair[1]["title"]))
    rows = [dict(item) for _, item in scored[:max(1, min(int(limit or 8), len(MAGIC_TIMELINE)))]]
    return {
        "ok": True,
        "query": query or "",
        "count": len(rows),
        "total": len(MAGIC_TIMELINE),
        "entries": rows,
        "disclosure": MAGIC_DISCLOSURE,
    }


DOMAIN_SURFACES = {
    "math": ("mathlab", "geometry", "geometric"),
    "chemistry": ("science", "curriculum"),
    "biology": ("science", "curriculum", "protein"),
    "dna": ("science", "curriculum"),
    "history": ("sacred", "codex", "books", "atlas"),
    "polymer": ("science", "curriculum"),
    "engineering": ("physics", "curriculum"),
    "technology": ("knowledge", "sdk"),
    "physics": ("physics", "science", "curriculum"),
    "space": ("science", "knowledge"),
    "human": ("medical", "longevity", "mindscape", "science"),
    "matter": ("physics", "science"),
    "consciousness": ("consciousness", "mindscape", "layers"),
    "symbolic": ("engine", "consciousness", "geometric", "chronovisor", "virtualize"),
    "books": ("books", "codex", "atlas"),
    "layers": ("engine", "consciousness", "phb"),
    "atlas": ("atlas", "scan", "sacred", "codex", "mindscape", "books", "knowledge"),
    "geometry": ("geometry", "geometric", "scan"),
    "geometric": ("geometric", "engine", "geometry"),
    "magic": ("pseudoscience", "sacred", "codex", "longevity"),
    "knowledge": ("knowledge", "knowledge_packs", "scholarship", "retrieval"),
    "science": ("science", "physics", "curriculum"),
    "pseudoscience": ("pseudoscience", "sacred", "longevity"),
}

DOMAIN_KEYWORDS = {
    "math": r"\b(maths?|mathematics|equation|formula|calculate|derivative|integral|algebra|geometry|poly|polyhedra|polyhedron|polytope|statistics|probability)\b",
    "dna": r"\b(dna|rna|gene|genome|codon|nucleotide|sequence|mutation|allele|chromosome|gc content)\b",
    "biology": r"\b(biology|cell|protein|enzyme|organism|evolution|ecology|microbe|microbial|virus|immune|metabol)",
    "human": r"\b(human|life|health|body|brain|longevity|aging|medicine|clinical|disease|physiology|anatomy)\b",
    "space": r"\b(space|planet|star|galaxy|universe|cosmos|orbit|astro|cosmic|solar system|exoplanet|telescope)\b",
    "physics": r"\b(physics|energy|matter|anti[\s-]?matter|particle|quantum|atom|molecule|microscopic|relativity|thermodynamic|photon|mass|force|gravity|space[\s-]?time|spacetime|dilations?)\b",
    "matter": r"\b(anti[\s-]?matter|matter|particle|microscopic|atom|molecule|quantum|decay|half-life|binding energy)\b",
    "consciousness": r"\b(consciousness|conscious|sentien|mind|awareness|qualia|subjective experience)\b",
    "symbolic": r"\b(keys?|veils?|voxels?|states?|phb|chronovisor|vitruvian|godcode|vortex|portal|unlock|kpi|thresholds?)\b",
    "books": r"\b(books?|codex|codices|scrolls?|manuscripts?|library|author|provenance)\b",
    "layers": r"\b(phb|layers?|workspace|attention|coherence|reflex|intent|narrative|circuits?)\b",
    "atlas": r"\b(atlas|catalogue?|catalog|index|word keys?|entries)\b",
    "geometry": r"\b(geometries|geometry|shadow triangle|light ratio|schumann|platonic|tesseract|penteract)\b",
    "geometric": r"\b(geometric|polygon|rosette|spiral|lattice|cymatic|hyper|helix|labyrinth|penteract)\b",
    "magic": r"\b(magic|magick|alchemy|astrology|ritual|spell|occult|supernatural|kabbalah|kabbalistic|qabbalah|sefirot|sephirot|ein sof|zohar|sefer yetzirah|bahir|tzimtzum|tikkun olam|tree of life)\b",
    "knowledge": r"\b(knowledge|packs?|papers?|patents?|curriculum|science index|openalex|arxiv|pubmed|crossref)\b",
    "science": r"\b(science|scientific|si units?|constants?|mechanics|thermodynamics|electromagnetism|chemistry|biology|astronomy)\b",
    "pseudoscience": r"\b(pseudo[\s-]?science|sufo|alchemy|astrology|flat earth|free energy|perpetual motion|quantum healing|bio[\s-]?resonator)\b",
}


def detect_domains(question) -> list[str]:
    """Return the domains named by a question, in a stable order."""
    text = str(question or "")
    lower = text.lower()
    found = []
    for name, pattern in DOMAIN_KEYWORDS.items():
        if re.search(pattern, lower) and name not in found:
            found.append(name)
    if re.search(r"\b[ACGTU]{8,}\b", text, re.IGNORECASE) and "dna" not in found:
        found.insert(0, "dna")
    return found


def brief(question) -> dict[str, Any]:
    """A domain-aware analysis frame for Predict mode and the CLI."""
    text = str(question or "").strip()
    if not text:
        raise PredictError("question is required")
    if len(text) > MAX_QUESTION:
        raise PredictError("question is too long")
    names = detect_domains(text)
    primary = names[0] if names else None
    chosen = [domain(name) for name in names]
    forecast = template(text, primary)
    def union(key):
        out = []
        for item in chosen:
            value = item[key] if key != "calculable" else [entry["name"] for entry in item["calculable"]]
            for entry in value:
                if entry not in out:
                    out.append(entry)
        return out
    return {
        "ok": True,
        "question": text,
        "domains": names,
        "primary": primary,
        "label": " + ".join(item["label"] for item in chosen) if chosen else "General question",
        "calculable": union("calculable"),
        "not_calculable": union("not_calculable"),
        "in_bound": union("calculable"),
        "out_of_bound": union("not_calculable"),
        "method": " | ".join(item["method"] for item in chosen) if chosen else "state the assumptions, the evidence, and what would settle the question",
        "indicators": union("indicators") if chosen else list(forecast["indicators"]),
        "falsifiers": union("falsifiers") if chosen else list(forecast["falsifiers"]),
        "surfaces": [{"domain": name, "modules": list(DOMAIN_SURFACES.get(name, ()))} for name in names],
        "magic_timeline": magic_timeline(text, limit=6)["entries"] if "magic" in names else [],
        "forecast": forecast,
        "disclosure": DISCLOSURE,
    }


def domains() -> list[dict[str, Any]]:
    """The forecast domains and what each one can and cannot calculate."""
    return [
        {
            "name": name,
            "label": value["label"],
            "calculable": [item[0] for item in value["calculable"]],
            "not_calculable": list(value["not_calculable"]),
        }
        for name, value in DOMAINS.items()
    ]


def domain(name) -> dict[str, Any]:
    key = str(name or "").strip().lower()
    if key not in DOMAINS:
        raise PredictError("unknown domain: %s (try %s)" % (name, ", ".join(DOMAINS)))
    value = DOMAINS[key]
    return {
        "ok": True,
        "name": key,
        "label": value["label"],
        "calculable": [{"name": item[0], "how": item[1]} for item in value["calculable"]],
        "not_calculable": list(value["not_calculable"]),
        "method": value["method"],
        "indicators": list(value["indicators"]),
        "falsifiers": list(value["falsifiers"]),
        "surfaces": list(DOMAIN_SURFACES.get(key, ())),
        "disclosure": DISCLOSURE,
    }


def surfaces() -> list[dict[str, Any]]:
    """The local module surface behind each forecast domain."""
    return [
        {"name": name, "label": value["label"], "surfaces": list(DOMAIN_SURFACES.get(name, ()))}
        for name, value in DOMAINS.items()
    ]


def template(question, domain_name=None) -> dict[str, Any]:
    text = str(question or "").strip()
    if not text:
        raise PredictError("question is required")
    if len(text) > MAX_QUESTION:
        raise PredictError("question is too long")
    chosen = domain(domain_name) if domain_name else None
    return {
        "question": text,
        "domain": chosen["name"] if chosen else None,
        "horizon": "90 days",
        "scenarios": [
            {"name": "base", "probability": 0.5, "description": "The current trend continues."},
            {"name": "upside", "probability": 0.25, "description": "Adoption or capability improves faster than the trend."},
            {"name": "downside", "probability": 0.25, "description": "A constraint, delay, or reversal slows the trend."},
        ],
        "indicators": list(chosen["indicators"]) if chosen else [
            "leading indicator 1: the measurable signal you will track",
            "leading indicator 2: a second independent signal",
            "leading indicator 3: an early warning signal",
        ],
        "falsifiers": list(chosen["falsifiers"]) if chosen else [
            "a measurable event that would prove this forecast wrong",
        ],
        "not_calculable": list(chosen["not_calculable"]) if chosen else [],
        "confidence": 0.5,
        "confidence_label": "moderate",
        "disclosure": DISCLOSURE,
    }


def new(question, horizon=None, confidence=0.5, scenarios=None, indicators=None, falsifiers=None, user=None, domain_name=None) -> dict[str, Any]:
    base = template(question, domain_name)
    try:
        confidence_value = float(confidence)
    except (TypeError, ValueError) as exc:
        raise PredictError("confidence must be a number") from exc
    if not 0.0 <= confidence_value <= 1.0:
        raise PredictError("confidence must be between 0 and 1")
    forecast = {
        "id": "fc-" + hashlib.sha1((base["question"] + _now() + secrets.token_hex(4)).encode(), usedforsecurity=False).hexdigest()[:10],
        "created_at": _now(),
        "question": base["question"],
        "horizon": str(horizon or base["horizon"])[:80],
        "scenarios": list(scenarios or base["scenarios"]),
        "indicators": list(indicators or base["indicators"]),
        "falsifiers": list(falsifiers or base["falsifiers"]),
        "domain": base.get("domain"),
        "not_calculable": list(base.get("not_calculable") or []),
        "confidence": confidence_value,
        "confidence_label": _label(confidence_value),
        "status": "open",
        "outcome": None,
        "brier": None,
        "resolved_at": None,
        "notes": "",
        "disclosure": DISCLOSURE,
    }
    data = _load(user)
    data["forecasts"].insert(0, forecast)
    data["forecasts"] = data["forecasts"][:MAX_FORECASTS]
    _save(data, user)
    return {"ok": True, "forecast": forecast, "disclosure": DISCLOSURE}


def list_forecasts(user=None, status=None) -> dict[str, Any]:
    data = _load(user)
    items = data["forecasts"]
    if status:
        wanted = str(status).strip().lower()
        items = [item for item in items if item.get("status") == wanted]
    return {"ok": True, "forecasts": [dict(item) for item in items], "count": len(items), "disclosure": DISCLOSURE}


def resolve(forecast_id, outcome, notes="", user=None) -> dict[str, Any]:
    data = _load(user)
    target = None
    for item in data["forecasts"]:
        if item.get("id") == forecast_id:
            target = item
            break
    if target is None:
        raise PredictError("forecast not found: %s" % forecast_id)
    value = _outcome(outcome)
    target["outcome"] = value
    target["brier"] = (float(target.get("confidence", 0.5)) - value) ** 2
    target["status"] = "resolved"
    target["resolved_at"] = _now()
    target["notes"] = str(notes or "")[:500]
    _save(data, user)
    return {"ok": True, "forecast": dict(target), "disclosure": DISCLOSURE}


def score(user=None) -> dict[str, Any]:
    data = _load(user)
    resolved = [item for item in data["forecasts"] if item.get("status") == "resolved" and item.get("brier") is not None]
    buckets = []
    for low in (0.0, 0.2, 0.4, 0.6, 0.8):
        high = low + 0.2
        items = [
            item for item in resolved
            if low <= float(item.get("confidence", 0.0)) < high or (high == 1.0 and float(item.get("confidence", 0.0)) == 1.0)
        ]
        if items:
            buckets.append({
                "range": [low, high],
                "count": len(items),
                "mean_confidence": sum(float(item["confidence"]) for item in items) / len(items),
                "observed_rate": sum(float(item["outcome"]) for item in items) / len(items),
            })
    return {
        "ok": True,
        "total": len(data["forecasts"]),
        "open": sum(1 for item in data["forecasts"] if item.get("status") == "open"),
        "resolved": len(resolved),
        "mean_brier": sum(float(item["brier"]) for item in resolved) / len(resolved) if resolved else None,
        "buckets": buckets,
        "disclosure": DISCLOSURE,
    }


def text(user=None) -> str:
    data = _load(user)
    summary = score(user)
    lines = [
        "VOIDAI prediction ledger (structured forecasts, not certainty):",
        "total=%d open=%d resolved=%d mean_brier=%s" % (
            summary["total"], summary["open"], summary["resolved"],
            "n/a" if summary["mean_brier"] is None else "%.4f" % summary["mean_brier"],
        ),
    ]
    for item in data["forecasts"][:20]:
        lines.append("- %s [%s] %s (confidence %.2f, horizon %s)" % (
            item["id"], item["status"], item["question"], item["confidence"], item["horizon"],
        ))
    if not data["forecasts"]:
        lines.append("- no forecasts yet; use `voidai predict new QUESTION`")
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)
