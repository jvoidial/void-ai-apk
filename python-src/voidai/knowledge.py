"""Local Wikipedia-linked knowledge index for VOIDAI.

The summaries are short local paraphrases, not copied articles. Every entry
links to Wikipedia for a fuller source. This is a reference index, not a
textbook, a live search client, or a claim of omniscience.
"""

from __future__ import annotations

import re
from typing import Any

DISCLOSURE = (
    "Local Wikipedia-linked reference index. Summaries are short paraphrases; "
    "check the linked page for context and primary sources. This is not live "
    "search, not a textbook, and not a claim of omniscience."
)

ENTRIES = (
    {
        "id": "science-method",
        "domain": "science",
        "title": "Scientific method",
        "summary": "A loop of observation, question, hypothesis, prediction, experiment, and revision. A useful claim is falsifiable and open to replication.",
        "keywords": ("scientific method", "hypothesis", "experiment", "falsifiable", "peer review", "science"),
        "url": "https://en.wikipedia.org/wiki/Scientific_method",
    },
    {
        "id": "biology-photosynthesis",
        "domain": "biology",
        "title": "Photosynthesis",
        "summary": "Plants, algae, and some bacteria convert light energy into chemical energy, using carbon dioxide and water to make sugars and release oxygen.",
        "keywords": ("photosynthesis", "chlorophyll", "chloroplast", "light energy", "glucose", "plants"),
        "url": "https://en.wikipedia.org/wiki/Photosynthesis",
    },
    {
        "id": "biology-dna",
        "domain": "biology",
        "title": "DNA",
        "summary": "DNA stores hereditary information in a double helix. Genes are segments that encode RNA and proteins; the genetic code is shared across life.",
        "keywords": ("dna", "gene", "genome", "heredity", "double helix", "genetics"),
        "url": "https://en.wikipedia.org/wiki/DNA",
    },
    {
        "id": "biology-evolution",
        "domain": "biology",
        "title": "Evolution",
        "summary": "Populations change over generations through variation, inheritance, selection, and drift. Natural selection is one mechanism, not the only one.",
        "keywords": ("evolution", "natural selection", "adaptation", "species", "darwin"),
        "url": "https://en.wikipedia.org/wiki/Evolution",
    },
    {
        "id": "biology-cell",
        "domain": "biology",
        "title": "Cell",
        "summary": "The basic unit of life. Cells have membranes and organized interiors; eukaryotes add a nucleus and organelles, and divide by mitosis or meiosis.",
        "keywords": ("cell", "membrane", "nucleus", "organelle", "mitosis", "cytoplasm"),
        "url": "https://en.wikipedia.org/wiki/Cell_(biology)",
    },
    {
        "id": "biology-immune",
        "domain": "biology",
        "title": "Immune system",
        "summary": "A layered defense against pathogens. Innate immunity reacts quickly; adaptive immunity uses lymphocytes, antibodies, and memory after exposure or vaccination.",
        "keywords": ("immune system", "antibody", "vaccine", "pathogen", "lymphocyte", "immunity"),
        "url": "https://en.wikipedia.org/wiki/Immune_system",
    },
    {
        "id": "biology-homeostasis",
        "domain": "biology",
        "title": "Homeostasis",
        "summary": "Biological systems regulate internal conditions such as temperature, pH, and blood glucose using feedback loops around a set point.",
        "keywords": ("homeostasis", "feedback loop", "body temperature", "blood sugar", "osmoregulation"),
        "url": "https://en.wikipedia.org/wiki/Homeostasis",
    },
    {
        "id": "biology-ecology",
        "domain": "biology",
        "title": "Ecology",
        "summary": "The study of organisms and their environments: populations, communities, ecosystems, energy flow, food webs, and biodiversity.",
        "keywords": ("ecology", "ecosystem", "food web", "biodiversity", "biome", "habitat"),
        "url": "https://en.wikipedia.org/wiki/Ecology",
    },
    {
        "id": "geography-climate",
        "domain": "geography",
        "title": "Climate",
        "summary": "Long-term patterns of weather in a region. Climate is shaped by latitude, oceans, atmosphere, land cover, and greenhouse gases; weather is the short-term state.",
        "keywords": ("climate", "weather", "greenhouse effect", "carbon dioxide", "global warming"),
        "url": "https://en.wikipedia.org/wiki/Climate",
    },
    {
        "id": "geography-plate-tectonics",
        "domain": "geography",
        "title": "Plate tectonics",
        "summary": "Earth's lithosphere is divided into moving plates. Their interactions build mountains, open oceans, and cause earthquakes and volcanoes.",
        "keywords": ("plate tectonics", "earthquake", "earthquakes", "volcano", "continental drift", "fault"),
        "url": "https://en.wikipedia.org/wiki/Plate_tectonics",
    },
    {
        "id": "geography-water-cycle",
        "domain": "geography",
        "title": "Water cycle",
        "summary": "Water moves through evaporation, transpiration, condensation, precipitation, runoff, and storage in oceans, ice, soil, and groundwater.",
        "keywords": ("water cycle", "evaporation", "condensation", "precipitation", "runoff"),
        "url": "https://en.wikipedia.org/wiki/Water_cycle",
    },
    {
        "id": "geography-earth",
        "domain": "geography",
        "title": "Earth",
        "summary": "The third planet from the Sun. It has a crust, mantle, liquid outer core, solid inner core, a magnetic field, oceans, and an atmosphere.",
        "keywords": ("earth", "crust", "mantle", "core", "magnetic field", "geology"),
        "url": "https://en.wikipedia.org/wiki/Earth",
    },
    {
        "id": "geography-ocean",
        "domain": "geography",
        "title": "Ocean",
        "summary": "Large bodies of salt water covering most of Earth. Oceans drive climate and weather, host ecosystems, and are shaped by tides, currents, and salinity.",
        "keywords": ("ocean", "sea", "tide", "current", "salinity", "marine"),
        "url": "https://en.wikipedia.org/wiki/Ocean",
    },
    {
        "id": "geography-atmosphere",
        "domain": "geography",
        "title": "Atmosphere of Earth",
        "summary": "A layered gas envelope: troposphere, stratosphere, mesosphere, thermosphere, and exosphere. It regulates temperature and protects life.",
        "keywords": ("atmosphere", "troposphere", "stratosphere", "ozone", "air pressure"),
        "url": "https://en.wikipedia.org/wiki/Atmosphere_of_Earth",
    },
    {
        "id": "geography-biome",
        "domain": "geography",
        "title": "Biome",
        "summary": "A large ecological region defined by climate and dominant vegetation, such as tundra, taiga, grassland, desert, and tropical rainforest.",
        "keywords": ("biome", "tundra", "desert", "rainforest", "grassland", "taiga"),
        "url": "https://en.wikipedia.org/wiki/Biome",
    },
    {
        "id": "geography-latitude-longitude",
        "domain": "geography",
        "title": "Latitude and longitude",
        "summary": "A geographic coordinate system. Latitude measures north-south position from the equator; longitude measures east-west position from the prime meridian.",
        "keywords": ("latitude", "longitude", "equator", "prime meridian", "coordinate system", "degrees"),
        "url": "https://en.wikipedia.org/wiki/Geographic_coordinate_system",
    },
    {
        "id": "geography-map-projection",
        "domain": "geography",
        "title": "Map projection",
        "summary": "A method for representing the curved Earth on a flat map. Every projection distorts shape, area, distance, or direction; choose one for the task.",
        "keywords": ("map projection", "mercator", "latitude", "longitude", "scale", "cartography"),
        "url": "https://en.wikipedia.org/wiki/Map_projection",
    },
    {
        "id": "geography-seasons",
        "domain": "geography",
        "title": "Season",
        "summary": "Seasons come mainly from Earth's axial tilt as it orbits the Sun, not from distance to the Sun. Solstices and equinoxes mark key points.",
        "keywords": ("season", "axial tilt", "solstice", "equinox", "earth orbit"),
        "url": "https://en.wikipedia.org/wiki/Season",
    },
    {
        "id": "geography-continent",
        "domain": "geography",
        "title": "Continent",
        "summary": "A large continuous landmass. The usual seven-continent model is a convention; boundaries and counts vary by region and purpose.",
        "keywords": ("continent", "africa", "asia", "europe", "north america", "south america", "australia", "antarctica"),
        "url": "https://en.wikipedia.org/wiki/Continent",
    },
    {
        "id": "geography-country",
        "domain": "geography",
        "title": "Country",
        "summary": "A political territory with borders and sovereignty. Country counts vary because recognition is political, not only geographic.",
        "keywords": ("country", "capital", "border", "sovereignty", "nation"),
        "url": "https://en.wikipedia.org/wiki/Country",
    },
    {
        "id": "geometry-euclidean",
        "domain": "geometry",
        "title": "Euclidean geometry",
        "summary": "Geometry built from points, lines, planes, and axioms, including angles, triangles, circles, congruence, and proof.",
        "keywords": ("euclidean geometry", "axiom", "point", "line", "plane", "proof", "angle"),
        "url": "https://en.wikipedia.org/wiki/Euclidean_geometry",
    },
    {
        "id": "geometry-pythagorean",
        "domain": "geometry",
        "title": "Pythagorean theorem",
        "summary": "In a right triangle, the square of the hypotenuse equals the sum of the squares of the other two sides: a^2 + b^2 = c^2.",
        "keywords": ("pythagorean theorem", "right triangle", "hypotenuse", "a2 b2 c2", "pythagoras"),
        "url": "https://en.wikipedia.org/wiki/Pythagorean_theorem",
    },
    {
        "id": "geometry-circle",
        "domain": "geometry",
        "title": "Circle",
        "summary": "The set of points at a fixed distance from a center. Circumference is 2 pi r and area is pi r^2.",
        "keywords": ("circle", "radius", "diameter", "circumference", "area", "pi"),
        "url": "https://en.wikipedia.org/wiki/Circle",
    },
    {
        "id": "geometry-platonic",
        "domain": "geometry",
        "title": "Platonic solid",
        "summary": "There are five convex regular polyhedra: tetrahedron, cube, octahedron, dodecahedron, and icosahedron.",
        "keywords": ("platonic solid", "polyhedron", "tetrahedron", "cube", "octahedron", "dodecahedron", "icosahedron"),
        "url": "https://en.wikipedia.org/wiki/Platonic_solid",
    },
    {
        "id": "geometry-topology",
        "domain": "geometry",
        "title": "Topology",
        "summary": "The study of properties preserved under continuous deformation, such as connectedness, holes, surfaces, and manifolds.",
        "keywords": ("topology", "homeomorphism", "surface", "genus", "continuity", "manifold"),
        "url": "https://en.wikipedia.org/wiki/Topology",
    },
    {
        "id": "geometry-fractal",
        "domain": "geometry",
        "title": "Fractal",
        "summary": "A shape with self-similar structure across scales, often with a non-integer fractal dimension. Examples include the Mandelbrot and Julia sets.",
        "keywords": ("fractal", "self-similar", "mandelbrot", "julia set", "fractal dimension"),
        "url": "https://en.wikipedia.org/wiki/Fractal",
    },
    {
        "id": "geometry-golden-ratio",
        "domain": "geometry",
        "title": "Golden ratio",
        "summary": "The ratio phi = (1 + sqrt(5))/2, about 1.618. It appears in Fibonacci sequences and some geometric proportions.",
        "keywords": ("golden ratio", "phi", "fibonacci", "proportion", "divine proportion"),
        "url": "https://en.wikipedia.org/wiki/Golden_ratio",
    },
    {
        "id": "geometry-non-euclidean",
        "domain": "geometry",
        "title": "Non-Euclidean geometry",
        "summary": "Geometry on curved spaces, including hyperbolic and spherical geometry. The parallel postulate changes, and triangle angle sums differ from 180 degrees.",
        "keywords": ("non-euclidean", "hyperbolic geometry", "spherical geometry", "curvature", "riemann"),
        "url": "https://en.wikipedia.org/wiki/Non-Euclidean_geometry",
    },
    {
        "id": "geometry-coordinate",
        "domain": "geometry",
        "title": "Analytic geometry",
        "summary": "Geometry expressed with coordinates and algebra, linking points, lines, curves, and equations on a Cartesian plane.",
        "keywords": ("analytic geometry", "coordinate", "cartesian", "graph", "equation of a line"),
        "url": "https://en.wikipedia.org/wiki/Analytic_geometry",
    },
    {
        "id": "mathematics-probability",
        "domain": "mathematics",
        "title": "Probability",
        "summary": "A number from 0 to 1 for how likely an event is under a model. Conditional probability and Bayes' rule update a prior when evidence arrives.",
        "keywords": ("probability", "random", "chance", "likelihood", "bayes", "distribution"),
        "url": "https://en.wikipedia.org/wiki/Probability",
    },
    {
        "id": "mathematics-statistics",
        "domain": "mathematics",
        "title": "Statistics",
        "summary": "Methods for collecting, summarizing, and inferring from data. Mean, median, variance, sampling, and confidence intervals describe uncertainty; correlation is not causation.",
        "keywords": ("statistics", "mean", "median", "variance", "standard deviation", "sample", "confidence interval"),
        "url": "https://en.wikipedia.org/wiki/Statistics",
    },
    {
        "id": "mathematics-linear-algebra",
        "domain": "mathematics",
        "title": "Linear algebra",
        "summary": "The study of vectors, matrices, and linear maps. It covers bases, determinants, eigenvalues, and systems of linear equations.",
        "keywords": ("linear algebra", "vector", "matrix", "eigenvalue", "determinant", "basis", "linear map"),
        "url": "https://en.wikipedia.org/wiki/Linear_algebra",
    },
    {
        "id": "mathematics-calculus",
        "domain": "mathematics",
        "title": "Calculus",
        "summary": "The mathematics of change and accumulation. Derivatives describe rates and integrals describe totals; limits make both precise.",
        "keywords": ("calculus", "derivative", "integral", "limit", "rate of change", "gradient"),
        "url": "https://en.wikipedia.org/wiki/Calculus",
    },
    {
        "id": "mathematics-proof",
        "domain": "mathematics",
        "title": "Mathematical proof",
        "summary": "A finite argument from axioms and established results to a conclusion. Common forms include direct proof, induction, and proof by contradiction.",
        "keywords": ("mathematical proof", "proof", "theorem", "axiom", "induction", "contradiction"),
        "url": "https://en.wikipedia.org/wiki/Mathematical_proof",
    },
    {
        "id": "prediction-forecasting",
        "domain": "prediction",
        "title": "Forecasting",
        "summary": "A forecast states a horizon, a baseline, scenarios, leading indicators, and falsifiers. Good forecasts are calibrated and scored after outcomes are known.",
        "keywords": ("forecast", "prediction", "base rate", "uncertainty", "calibration", "probability"),
        "url": "https://en.wikipedia.org/wiki/Forecasting",
    },
    {
        "id": "prediction-scenario",
        "domain": "prediction",
        "title": "Scenario planning",
        "summary": "A method for exploring plausible futures rather than predicting one. It uses branches, drivers, indicators, and what would have to be true.",
        "keywords": ("scenario planning", "scenario", "horizon", "branch", "falsifier", "indicator"),
        "url": "https://en.wikipedia.org/wiki/Scenario_planning",
    },
    {
        "id": "prediction-black-swan",
        "domain": "prediction",
        "title": "Black swan theory",
        "summary": "A metaphor for rare, high-impact events that are hard to predict and often explained afterward. It is a risk heuristic, not a law of history.",
        "keywords": ("black swan", "rare event", "tail risk", "uncertainty", "fat tail"),
        "url": "https://en.wikipedia.org/wiki/Black_swan_theory",
    },
    {
        "id": "prediction-superforecasting",
        "domain": "prediction",
        "title": "Superforecasting",
        "summary": "Research on skilled forecasters emphasizes base rates, small updates, explicit probabilities, calibration, and scoring with proper rules such as Brier scores.",
        "keywords": ("superforecaster", "superforecasting", "brier score", "calibration", "probability"),
        "url": "https://en.wikipedia.org/wiki/Superforecaster",
    },
    {
        "id": "magic-illusion",
        "domain": "magic",
        "title": "Magic (illusion)",
        "summary": "Stage magic is a performance art using attention, misdirection, sleight of hand, and props. It is real as performance, not as supernatural power.",
        "keywords": ("magic trick", "illusion", "sleight of hand", "stage magic", "performance"),
        "url": "https://en.wikipedia.org/wiki/Magic_(illusion)",
    },
    {
        "id": "magic-supernatural",
        "domain": "magic",
        "title": "Magic (supernatural)",
        "summary": "Beliefs and practices that seek supernatural effects through ritual, spells, or symbols. They are cultural and religious phenomena, not verified empirical mechanisms.",
        "keywords": ("magic", "spell", "ritual", "supernatural", "occult", "witchcraft"),
        "url": "https://en.wikipedia.org/wiki/Magic_(supernatural)",
    },
    {
        "id": "astronomy-black-hole",
        "domain": "astronomy",
        "title": "Black hole",
        "summary": "A region where gravity is so strong that nothing inside the event horizon can escape. Stellar-mass and supermassive black holes are observed indirectly.",
        "keywords": ("black hole", "event horizon", "singularity", "gravity", "hawking radiation"),
        "url": "https://en.wikipedia.org/wiki/Black_hole",
    },
    {
        "id": "astronomy-solar-system",
        "domain": "astronomy",
        "title": "Solar System",
        "summary": "The Sun and its gravitationally bound bodies: eight planets, dwarf planets, moons, asteroids, comets, and dust.",
        "keywords": ("solar system", "planet", "orbit", "sun", "moon", "asteroid"),
        "url": "https://en.wikipedia.org/wiki/Solar_System",
    },
    {
        "id": "physics-gravity",
        "domain": "physics",
        "title": "Gravity",
        "summary": "A fundamental interaction. Newton models it as attraction between masses; general relativity models it as spacetime curvature caused by energy and momentum.",
        "keywords": ("gravity", "mass", "spacetime", "newton", "general relativity", "free fall"),
        "url": "https://en.wikipedia.org/wiki/Gravity",
    },
    {
        "id": "physics-quantum",
        "domain": "physics",
        "title": "Quantum mechanics",
        "summary": "The physics of atoms, electrons, photons, and other small systems. It uses wavefunctions, probabilities, superposition, uncertainty, and entanglement.",
        "keywords": ("quantum mechanics", "wavefunction", "uncertainty principle", "superposition", "entanglement"),
        "url": "https://en.wikipedia.org/wiki/Quantum_mechanics",
    },
    {
        "id": "physics-relativity",
        "domain": "physics",
        "title": "Theory of relativity",
        "summary": "Special relativity links space and time at high speeds; general relativity describes gravity as curved spacetime. Time dilation is real and measured.",
        "keywords": ("relativity", "spacetime", "speed of light", "time dilation", "special relativity"),
        "url": "https://en.wikipedia.org/wiki/Theory_of_relativity",
    },
    {
        "id": "physics-thermodynamics",
        "domain": "physics",
        "title": "Thermodynamics",
        "summary": "The laws of energy, heat, work, and entropy. The second law says isolated systems tend toward higher entropy; perpetual motion is not supported.",
        "keywords": ("thermodynamics", "entropy", "heat", "energy", "first law", "second law"),
        "url": "https://en.wikipedia.org/wiki/Thermodynamics",
    },
    {
        "id": "chemistry-atom",
        "domain": "chemistry",
        "title": "Atom",
        "summary": "The basic unit of a chemical element: a nucleus of protons and neutrons surrounded by electrons. Atomic number sets the element.",
        "keywords": ("atom", "proton", "neutron", "electron", "periodic table", "atomic number"),
        "url": "https://en.wikipedia.org/wiki/Atom",
    },
    {
        "id": "chemistry-bond",
        "domain": "chemistry",
        "title": "Chemical bond",
        "summary": "Attraction that holds atoms together. Ionic, covalent, and metallic bonding are common models; bond order and polarity shape properties.",
        "keywords": ("chemical bond", "covalent", "ionic", "metallic", "molecule", "valence"),
        "url": "https://en.wikipedia.org/wiki/Chemical_bond",
    },
    {
        "id": "physics-energy",
        "domain": "physics",
        "title": "Energy",
        "summary": "A conserved quantity associated with motion, position, fields, and mass. Kinetic, potential, thermal, chemical, and nuclear forms are useful labels.",
        "keywords": ("energy", "kinetic", "potential", "conservation of energy", "joule"),
        "url": "https://en.wikipedia.org/wiki/Energy",
    },
    {
        "id": "physics-electricity",
        "domain": "physics",
        "title": "Electricity",
        "summary": "Charge, current, voltage, resistance, and electric fields. Circuits transfer energy; Ohm's law is a model for many conductors.",
        "keywords": ("electricity", "current", "voltage", "resistance", "circuit", "ohm"),
        "url": "https://en.wikipedia.org/wiki/Electricity",
    },
    {
        "id": "physics-magnetism",
        "domain": "physics",
        "title": "Magnetism",
        "summary": "A field produced by moving charges and magnetic moments. It acts on currents and magnets and is unified with electricity in electromagnetism.",
        "keywords": ("magnetism", "magnetic field", "pole", "electromagnet", "compass"),
        "url": "https://en.wikipedia.org/wiki/Magnetism",
    },
    {
        "id": "coding-algorithms",
        "domain": "coding",
        "title": "Algorithms",
        "summary": "A finite sequence of unambiguous steps that solves a problem. Algorithm analysis compares correctness, time, and space cost. Quicksort, merge sort, and binary search are common examples.",
        "keywords": ("algorithm", "algorithmic", "sorting", "quicksort", "merge sort", "binary search", "search", "recursion", "dynamic programming"),
        "url": "https://en.wikipedia.org/wiki/Algorithm",
    },
    {
        "id": "coding-data-structures",
        "domain": "coding",
        "title": "Data structures",
        "summary": "Ways to organize data for efficient access and modification, including arrays, lists, stacks, queues, hash tables, trees, and graphs.",
        "keywords": ("data structure", "array", "list", "stack", "queue", "hash table", "tree", "graph"),
        "url": "https://en.wikipedia.org/wiki/Data_structure",
    },
    {
        "id": "coding-languages",
        "domain": "coding",
        "title": "Programming languages",
        "summary": "Formal languages for expressing computation. They differ in syntax, type systems, memory model, runtime, and intended domain.",
        "keywords": ("programming language", "syntax", "type system", "compiler", "interpreter", "runtime"),
        "url": "https://en.wikipedia.org/wiki/Programming_language",
    },
    {
        "id": "coding-testing",
        "domain": "coding",
        "title": "Software testing",
        "summary": "Checks that code behaves as intended. Tests can be unit, integration, end-to-end, property-based, or regression tests.",
        "keywords": ("software testing", "unit test", "integration test", "regression", "test coverage"),
        "url": "https://en.wikipedia.org/wiki/Software_testing",
    },
    {
        "id": "coding-version-control",
        "domain": "coding",
        "title": "Version control",
        "summary": "A system that records changes to files over time so changes can be reviewed, reverted, branched, and merged. Git is a distributed example.",
        "keywords": ("version control", "git", "commit", "branch", "merge", "diff"),
        "url": "https://en.wikipedia.org/wiki/Version_control",
    },
    {
        "id": "coding-complexity",
        "domain": "coding",
        "title": "Computational complexity",
        "summary": "The study of the resources needed to solve problems, usually time and space, and the classes that group problems by difficulty.",
        "keywords": ("complexity", "big o", "time complexity", "space complexity", "p versus np"),
        "url": "https://en.wikipedia.org/wiki/Computational_complexity_theory",
    },
    {
        "id": "magic-history",
        "domain": "magic",
        "title": "History of magic",
        "summary": "Magic has a long cultural history in ritual, religion, stage performance, and literature. Historical study describes beliefs and practices; it does not verify supernatural effects.",
        "keywords": ("history of magic", "ritual", "occult", "esoteric", "stage performance"),
        "url": "https://en.wikipedia.org/wiki/Magic_(supernatural)",
    },
    {
        "id": "magic-grimoire",
        "domain": "magic",
        "title": "Grimoire",
        "summary": "A grimoire is a historical book of magic, often containing rituals, symbols, and alleged spirits. It is a manuscript and cultural artifact, not a verified instruction set.",
        "keywords": ("grimoire", "spellbook", "magic book", "manuscript", "occult"),
        "url": "https://en.wikipedia.org/wiki/Grimoire",
    },
)

DOMAINS = tuple(sorted({item["domain"] for item in ENTRIES}))

DOMAIN_GROUPS = (
    ("natural sciences", ("science", "physics", "chemistry", "biology", "astronomy")),
    ("earth and environment", ("geography",)),
    ("mathematics and structure", ("geometry", "mathematics")),
    ("forecasting and decisions", ("prediction",)),
    ("culture and belief", ("magic",)),
    ("computing and code", ("coding",)),
)
DOMAIN_GROUP_OF = {
    domain: group for group, domains in DOMAIN_GROUPS for domain in domains
}

AUDIT_QUESTIONS = (
    ("science", "What is the scientific method?"),
    ("biology", "How does photosynthesis work?"),
    ("biology", "What is DNA?"),
    ("geography", "What is latitude and longitude?"),
    ("geography", "What causes seasons?"),
    ("geometry", "What is the Pythagorean theorem?"),
    ("geometry", "What is a fractal?"),
    ("prediction", "How do I make a forecast?"),
    ("prediction", "What is a black swan?"),
    ("magic", "Is stage magic real?"),
    ("magic", "What is a grimoire?"),
    ("coding", "What is an algorithm?"),
    ("coding", "What is a data structure?"),
    ("coding", "What is version control?"),
    ("astronomy", "What is a black hole?"),
    ("physics", "What is gravity?"),
    ("chemistry", "What is an atom?"),
    ("mathematics", "What is probability?"),
    ("mathematics", "What is calculus?"),
    ("mathematics", "What is a mathematical proof?"),
)


class KnowledgeError(ValueError):
    """Raised when a query is empty."""


_STOPWORDS = frozenset(
    "a an and are as at be been being but by can could did do does for from had "
    "has have how i if in into is it its me of on or our should tell than that "
    "the their them then there these they this those to was were what when where "
    "which who why will with would you your".split()
)
_TOKEN_RE = re.compile(r"[a-z0-9]+")


def _tokens(text):
    return [
        token for token in _TOKEN_RE.findall(str(text or "").lower())
        if token not in _STOPWORDS
    ]


def _score(item, needle):
    if not needle:
        return 1
    score = 0
    title = item["title"].lower()
    domain = item["domain"].lower()
    query_tokens = set(_tokens(needle))
    if title == needle:
        score += 12
    elif needle in title:
        score += 6
    elif title in needle:
        score += 4
    if needle in domain:
        score += 3
    title_tokens = set(_tokens(title))
    for token in query_tokens:
        if token in title_tokens:
            score += 3
    matched_keyword_tokens = set()
    for keyword in item["keywords"]:
        word = keyword.lower()
        if word == needle:
            score += 5
        elif word in needle:
            score += 2
        keyword_tokens = set(_tokens(word))
        matched_keyword_tokens |= query_tokens & keyword_tokens
        if not query_tokens & keyword_tokens and any(token in word or word in token for token in query_tokens):
            score += 2
    # A query token scores once per entry. Counting it against every keyword
    # phrase let a broad word such as "geometry" outweigh an exact subject match.
    score += 4 * len(matched_keyword_tokens)
    return score


def lookup(query, domain=None, limit=6) -> dict[str, Any]:
    """Find local entries by title, domain, or keywords."""
    needle = str(query or "").strip().lower()
    if not needle:
        raise KnowledgeError("query is required")
    wanted = str(domain or "").strip().lower()
    rows = []
    for item in ENTRIES:
        if wanted and item["domain"] != wanted:
            continue
        score = _score(item, needle)
        if score > 0:
            rows.append((score, item))
    rows.sort(key=lambda pair: (-pair[0], pair[1]["id"]))
    matches = []
    for score, item in rows[:max(1, min(20, int(limit)))]:
        matches.append({
            "id": item["id"],
            "domain": item["domain"],
            "title": item["title"],
            "summary": item["summary"],
            "url": item["url"],
            "score": score,
        })
    return {
        "ok": bool(matches),
        "query": str(query),
        "domain": wanted or None,
        "matches": matches,
        "disclosure": DISCLOSURE,
    }


def tree() -> dict[str, Any]:
    """Return the index as a stable root -> group -> domain -> entry tree."""
    groups = []
    for group, domains in DOMAIN_GROUPS:
        branches = []
        for domain in domains:
            entries = [
                {
                    "id": item["id"],
                    "title": item["title"],
                    "url": item["url"],
                    "path": "knowledge/%s/%s" % (domain, item["id"]),
                }
                for item in ENTRIES
                if item["domain"] == domain
            ]
            if entries:
                branches.append({
                    "domain": domain,
                    "count": len(entries),
                    "entries": entries,
                })
        if branches:
            groups.append({
                "name": group,
                "count": sum(branch["count"] for branch in branches),
                "domains": branches,
            })
    covered = {branch["domain"] for group in groups for branch in group["domains"]}
    return {
        "ok": covered == set(DOMAINS),
        "root": "knowledge",
        "total": len(ENTRIES),
        "groups": groups,
        "unmapped": sorted(set(DOMAINS) - covered),
        "disclosure": DISCLOSURE,
    }


def tree_text(report=None) -> str:
    data = report if isinstance(report, dict) else tree()
    lines = [
        "VOIDAI KNOWLEDGE TREE",
        "- root: %s" % data.get("root", "knowledge"),
        "- entries: %d" % data.get("total", 0),
        "- groups: %d" % len(data.get("groups") or []),
    ]
    for group in data.get("groups") or []:
        lines.append("- %s (%d)" % (group["name"], group["count"]))
        for branch in group.get("domains") or []:
            lines.append("  - %s (%d)" % (branch["domain"], branch["count"]))
            for item in branch.get("entries") or []:
                lines.append("    - %s [%s]" % (item["title"], item["path"]))
    if data.get("unmapped"):
        lines.append("- unmapped: " + ", ".join(data["unmapped"]))
    lines.append("")
    lines.append(data.get("disclosure", DISCLOSURE))
    return "\n".join(lines)


def coverage() -> dict[str, Any]:
    counts = {name: 0 for name in DOMAINS}
    for item in ENTRIES:
        counts[item["domain"]] += 1
    return {
        "ok": True,
        "domains": list(DOMAINS),
        "counts": counts,
        "entries": len(ENTRIES),
        "audit_questions": len(AUDIT_QUESTIONS),
        "disclosure": DISCLOSURE,
    }


def audit() -> dict[str, Any]:
    rows = []
    for domain, question in AUDIT_QUESTIONS:
        result = lookup(question, domain=domain, limit=1)
        rows.append({
            "domain": domain,
            "question": question,
            "matched": result["ok"],
            "top": result["matches"][0]["id"] if result["matches"] else None,
        })
    missing = [row for row in rows if not row["matched"]]
    return {
        "ok": not missing,
        "coverage": coverage(),
        "rows": rows,
        "missing": missing,
        "disclosure": DISCLOSURE,
    }


def audit_text(report=None) -> str:
    data = report if isinstance(report, dict) else audit()
    lines = [
        "VOIDAI KNOWLEDGE AUDIT",
        "- ok: %s" % ("yes" if data.get("ok") else "no"),
        "- entries: %d across %d domains" % (
            data["coverage"]["entries"], len(data["coverage"]["domains"]),
        ),
    ]
    for row in data.get("rows") or []:
        lines.append("- %s %s: %s" % (
            "PASS" if row["matched"] else "FAIL", row["domain"], row["question"],
        ))
    if data.get("missing"):
        lines.append("- missing:")
        for row in data["missing"]:
            lines.append("  - %s: %s" % (row["domain"], row["question"]))
    lines.append("")
    lines.append(data.get("disclosure", DISCLOSURE))
    return "\n".join(lines)


def text(query=None, domain=None) -> str:
    if not query:
        data = coverage()
        lines = [
            "VOIDAI KNOWLEDGE INDEX (Wikipedia-linked local reference)",
            "- entries: %d across %d domains" % (data["entries"], len(data["domains"])),
            "- domains: " + ", ".join(data["domains"]),
        ]
        for name in data["domains"]:
            lines.append("  - %s: %d" % (name, data["counts"][name]))
        lines.append("")
        lines.append(DISCLOSURE)
        return "\n".join(lines)
    data = lookup(query, domain=domain)
    lines = ["VOIDAI KNOWLEDGE (Wikipedia-linked local reference)"]
    if not data["matches"]:
        lines.append("- no local entry matched: %s" % query)
        lines.append("- try a broader term, or use `voidai knowledge` to list domains")
    for item in data["matches"]:
        lines.append("")
        lines.append("## %s [%s]" % (item["title"], item["domain"]))
        lines.append(item["summary"])
        lines.append("Source: " + item["url"])
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)
