"""A-level and beyond reference topics for VOIDAI.

A static reference library of topics and formulas. It is not an exam board
specification, textbook, or proof, and it does not replace a teacher.
"""

from __future__ import annotations

from typing import Any

DISCLOSURE = (
    "Static curriculum reference. It summarizes A-level core topics and selected "
    "beyond-syllabus topics; it is not exhaustive, not an exam board "
    "specification, and not a textbook. Check the current specification for "
    "your course."
)


class CurriculumError(ValueError):
    """Raised when a topic or subject is not found."""


TOPICS = [
    {
        "id": "math-algebra",
        "subject": "maths",
        "level": "A-level",
        "title": "Algebra and functions",
        "summary": "Quadratics, polynomials, indices, logarithms, and function transformations.",
        "formulas": ["x = (-b +/- sqrt(b^2 - 4ac)) / 2a", "log(ab) = log a + log b", "a^x = e^(x ln a)"],
        "keywords": ["quadratic", "logarithm", "polynomial", "function"],
    },
    {
        "id": "math-calculus",
        "subject": "maths",
        "level": "A-level",
        "title": "Differentiation and integration",
        "summary": "Derivatives, chain/product/quotient rules, stationary points, definite integrals, and areas.",
        "formulas": ["d/dx x^n = n x^(n-1)", "d/dx e^x = e^x", "d/dx ln x = 1/x", "integral x^n dx = x^(n+1)/(n+1) + C"],
        "keywords": ["derivative", "integral", "chain rule", "stationary"],
    },
    {
        "id": "math-vectors",
        "subject": "maths",
        "level": "A-level",
        "title": "Vectors",
        "summary": "Vector algebra, dot and cross products, lines and planes, and geometric proof.",
        "formulas": ["a . b = |a||b| cos theta", "a x b = |a||b| sin theta n", "r = a + t b"],
        "keywords": ["vector", "dot", "cross", "plane"],
    },
    {
        "id": "math-statistics",
        "subject": "maths",
        "level": "A-level",
        "title": "Statistics and probability",
        "summary": "Probability rules, distributions, correlation, regression, and hypothesis tests.",
        "formulas": ["P(A|B) = P(A and B) / P(B)", "E(X) = sum x P(X=x)", "z = (x - mu) / sigma"],
        "keywords": ["probability", "distribution", "hypothesis", "regression"],
    },
    {
        "id": "math-mechanics",
        "subject": "maths",
        "level": "A-level",
        "title": "Mechanics",
        "summary": "Kinematics, Newton's laws, moments, projectiles, and energy.",
        "formulas": ["v = u + at", "s = ut + at^2/2", "F = ma", "p = mv"],
        "keywords": ["kinematics", "newton", "moment", "projectile"],
    },
    {
        "id": "math-complex",
        "subject": "maths",
        "level": "A-level",
        "title": "Complex numbers",
        "summary": "Argand diagrams, modulus-argument form, Euler's formula, and roots.",
        "formulas": ["z = r(cos theta + i sin theta)", "e^(i theta) = cos theta + i sin theta", "|z| = sqrt(a^2 + b^2)"],
        "keywords": ["complex", "argand", "euler", "modulus"],
    },
    {
        "id": "math-matrices",
        "subject": "maths",
        "level": "A-level",
        "title": "Matrices",
        "summary": "Matrix algebra, determinants, inverses, and linear transformations.",
        "formulas": ["det [[a,b],[c,d]] = ad - bc", "A^-1 = adj(A) / det(A)", "AB != BA in general"],
        "keywords": ["matrix", "determinant", "inverse", "transformation"],
    },
    {
        "id": "physics-mechanics",
        "subject": "physics",
        "level": "A-level",
        "title": "Mechanics",
        "summary": "SUVAT, Newton's laws, momentum, work, energy, and power.",
        "formulas": ["v = u + at", "F = ma", "p = mv", "KE = mv^2/2", "W = Fs cos theta"],
        "keywords": ["suvat", "force", "momentum", "energy"],
    },
    {
        "id": "physics-electricity",
        "subject": "physics",
        "level": "A-level",
        "title": "Electricity",
        "summary": "Current, voltage, resistance, resistivity, circuits, and capacitors.",
        "formulas": ["V = IR", "P = VI = I^2 R", "R = rho L / A", "Q = CV"],
        "keywords": ["current", "resistance", "circuit", "capacitor"],
    },
    {
        "id": "physics-waves",
        "subject": "physics",
        "level": "A-level",
        "title": "Waves and optics",
        "summary": "Wave equation, reflection, refraction, diffraction, interference, and standing waves.",
        "formulas": ["v = f lambda", "n = c / v", "d sin theta = n lambda", "f' = f (v +/- vo)/(v -/+ vs)"],
        "keywords": ["wave", "refraction", "interference", "diffraction"],
    },
    {
        "id": "physics-thermal",
        "subject": "physics",
        "level": "A-level",
        "title": "Thermal physics",
        "summary": "Specific heat, latent heat, ideal gases, and thermodynamic processes.",
        "formulas": ["Q = mc delta T", "Q = mL", "pV = nRT", "E_k = 3kT/2"],
        "keywords": ["heat", "ideal gas", "thermodynamics", "latent"],
    },
    {
        "id": "physics-quantum",
        "subject": "physics",
        "level": "A-level",
        "title": "Quantum and nuclear physics",
        "summary": "Photons, photoelectric effect, de Broglie wavelength, energy levels, and decay.",
        "formulas": ["E = hf", "E = hc/lambda", "lambda = h/p", "A = lambda N"],
        "keywords": ["photon", "photoelectric", "de broglie", "decay"],
    },
    {
        "id": "physics-fields",
        "subject": "physics",
        "level": "A-level",
        "title": "Fields and orbits",
        "summary": "Gravitational and electric fields, potential, capacitance, and orbital motion.",
        "formulas": ["F = Gm1m2/r^2", "g = GM/r^2", "V = -GM/r", "v_orbit = sqrt(GM/r)"],
        "keywords": ["gravity", "electric field", "potential", "orbit"],
    },
    {
        "id": "physics-rf",
        "subject": "physics",
        "level": "Beyond",
        "title": "RF, antennas, and 5G bands",
        "summary": "Wavelength, photon energy, free-space path loss, power density, dBm, and common 5G bands.",
        "formulas": ["lambda = c / f", "E = hf", "FSPL(dB) = 20 log10(4 pi d f / c)", "S = P G / (4 pi d^2)", "P(dBm) = 10 log10(P/W) + 30"],
        "keywords": ["rf", "5g", "antenna", "dbm", "path loss", "mmwave"],
    },
    {
        "id": "physics-uv",
        "subject": "physics",
        "level": "Beyond",
        "title": "Ultraviolet radiation",
        "summary": "UVA/UVB/UVC bands, photon energy, and the WHO UV index scale.",
        "formulas": ["E = hc/lambda", "UVA 315-400 nm", "UVB 280-315 nm", "UVC 100-280 nm"],
        "keywords": ["uv", "ultraviolet", "uv index", "photon"],
    },
    {
        "id": "chemistry-atomic",
        "subject": "chemistry",
        "level": "A-level",
        "title": "Atomic structure",
        "summary": "Subatomic particles, isotopes, orbitals, electron configuration, and ionisation energy.",
        "formulas": ["A = Z + N", "E = hf", "1s < 2s < 2p < 3s < 3p < 4s < 3d"],
        "keywords": ["atom", "isotope", "orbital", "ionisation"],
    },
    {
        "id": "chemistry-bonding",
        "subject": "chemistry",
        "level": "A-level",
        "title": "Bonding and structure",
        "summary": "Ionic, covalent, and metallic bonding, VSEPR shapes, polarity, and intermolecular forces.",
        "formulas": ["octet rule", "VSEPR: electron pairs repel", "Delta EN predicts polarity"],
        "keywords": ["bonding", "vsepr", "polarity", "intermolecular"],
    },
    {
        "id": "chemistry-energetics",
        "subject": "chemistry",
        "level": "A-level",
        "title": "Energetics",
        "summary": "Enthalpy changes, Hess's law, bond energies, entropy, and Gibbs free energy.",
        "formulas": ["Delta H = H_products - H_reactants", "Delta G = Delta H - T Delta S", "q = mc delta T"],
        "keywords": ["enthalpy", "hess", "entropy", "gibbs"],
    },
    {
        "id": "chemistry-equilibrium",
        "subject": "chemistry",
        "level": "A-level",
        "title": "Equilibrium, acids, and bases",
        "summary": "Le Chatelier, Kc and Kp, pH, buffers, and titration curves.",
        "formulas": ["Kc = [products]^n / [reactants]^m", "pH = -log10[H+]", "Kw = [H+][OH-]"],
        "keywords": ["equilibrium", "acid", "base", "ph", "buffer"],
    },
    {
        "id": "chemistry-organic",
        "subject": "chemistry",
        "level": "A-level",
        "title": "Organic chemistry",
        "summary": "Functional groups, isomerism, reaction mechanisms, and polymers.",
        "formulas": ["alkane CnH2n+2", "alkene CnH2n", "alcohol CnH2n+1OH"],
        "keywords": ["organic", "mechanism", "isomer", "polymer"],
    },
    {
        "id": "chemistry-analysis",
        "subject": "chemistry",
        "level": "A-level",
        "title": "Analytical chemistry",
        "summary": "Titrations, IR, NMR, mass spectrometry, and chromatography.",
        "formulas": ["moles = concentration x volume", "Rf = distance solute / distance solvent"],
        "keywords": ["titration", "spectroscopy", "nmr", "chromatography"],
    },
    {
        "id": "biology-cells",
        "subject": "biology",
        "level": "A-level",
        "title": "Cells and transport",
        "summary": "Cell structure, membranes, diffusion, osmosis, active transport, and enzymes.",
        "formulas": ["rate = change / time", "water potential psi = psi_s + psi_p"],
        "keywords": ["cell", "membrane", "osmosis", "enzyme"],
    },
    {
        "id": "biology-genetics",
        "subject": "biology",
        "level": "A-level",
        "title": "Genetics",
        "summary": "DNA replication, transcription, translation, inheritance, and mutations.",
        "formulas": ["A pairs with T", "C pairs with G", "codon -> amino acid"],
        "keywords": ["dna", "rna", "codon", "inheritance", "mutation"],
    },
    {
        "id": "biology-micro",
        "subject": "biology",
        "level": "Beyond",
        "title": "Microbiology",
        "summary": "Bacterial growth, plate counts, dilution series, Gram staining, and aseptic technique.",
        "formulas": ["N = N0 2^(t/d)", "CFU/mL = colonies / (dilution x volume)", "growth rate = ln(N/N0) / t"],
        "keywords": ["microbiology", "bacteria", "cfu", "gram stain", "aseptic"],
    },
    {
        "id": "biology-ecology",
        "subject": "biology",
        "level": "A-level",
        "title": "Ecology",
        "summary": "Populations, energy flow, nutrient cycles, and biodiversity.",
        "formulas": ["population growth = births - deaths + immigration - emigration", "10% energy transfer rule"],
        "keywords": ["ecology", "population", "energy flow", "biodiversity"],
    },
    {
        "id": "biology-physiology",
        "subject": "biology",
        "level": "A-level",
        "title": "Physiology",
        "summary": "Gas exchange, circulation, homeostasis, nerves, and hormones.",
        "formulas": ["cardiac output = heart rate x stroke volume", "filtration = net pressure gradient"],
        "keywords": ["gas exchange", "circulation", "homeostasis", "nerve"],
    },
    {
        "id": "math-further",
        "subject": "maths",
        "level": "A-level",
        "title": "Further mathematics",
        "summary": "Further calculus, polar coordinates, differential equations, and hyperbolic functions.",
        "formulas": ["dy/dx = (dy/dt)/(dx/dt)", "r = f(theta)", "d^2y/dx^2 + k^2 y = 0", "cosh^2 x - sinh^2 x = 1"],
        "keywords": ["further maths", "polar", "differential equation", "hyperbolic"],
    },
    {
        "id": "math-numerical",
        "subject": "maths",
        "level": "A-level",
        "title": "Numerical methods",
        "summary": "Iteration, Newton-Raphson, the trapezium rule, and error bounds.",
        "formulas": ["x_{n+1} = g(x_n)", "x_{n+1} = x_n - f(x_n)/f'(x_n)", "area ~ h/2 (y0 + 2y1 + ... + yn)"],
        "keywords": ["numerical", "iteration", "newton-raphson", "trapezium"],
    },
    {
        "id": "physics-practical",
        "subject": "physics",
        "level": "A-level",
        "title": "Practical skills and uncertainty",
        "summary": "SI units, significant figures, uncertainty, graphs, and experimental design.",
        "formulas": ["percentage uncertainty = (uncertainty/value) x 100", "combined uncertainty = sqrt(a^2 + b^2)"],
        "keywords": ["practical", "uncertainty", "units", "graph"],
    },
    {
        "id": "chemistry-redox",
        "subject": "chemistry",
        "level": "A-level",
        "title": "Redox and electrochemistry",
        "summary": "Oxidation states, half-equations, electrode potentials, and electrolysis.",
        "formulas": ["E_cell = E_cathode - E_anode", "moles = Q / (nF)", "F = 96485 C/mol"],
        "keywords": ["redox", "electrode", "electrolysis", "oxidation"],
    },
    {
        "id": "biology-immunity",
        "subject": "biology",
        "level": "A-level",
        "title": "Immunology",
        "summary": "Innate and adaptive immunity, antibodies, vaccines, and immune responses.",
        "formulas": ["antibody-antigen binding", "primary vs secondary response"],
        "keywords": ["immunity", "antibody", "vaccine", "antigen"],
    },
    {
        "id": "biology-plant",
        "subject": "biology",
        "level": "A-level",
        "title": "Plant biology",
        "summary": "Photosynthesis, transpiration, transport, and plant hormones.",
        "formulas": ["6CO2 + 6H2O -> C6H12O6 + 6O2", "transpiration pull", "rate = change / time"],
        "keywords": ["plant", "photosynthesis", "transpiration", "xylem"],
    },
    {
        "id": "micro-virology",
        "subject": "biology",
        "level": "Beyond",
        "title": "Virology",
        "summary": "Virus structure, replication cycles, burst size, and vaccine principles.",
        "formulas": ["burst size = viruses released / cells lysed", "MOI = viruses / cells"],
        "keywords": ["virus", "virology", "replication", "vaccine"],
    },
]


def subjects() -> dict[str, Any]:
    return {"ok": True, "subjects": sorted({topic["subject"] for topic in TOPICS}), "disclosure": DISCLOSURE}


def levels() -> dict[str, Any]:
    return {"ok": True, "levels": sorted({topic["level"] for topic in TOPICS}), "disclosure": DISCLOSURE}


def topics(subject=None, level=None) -> dict[str, Any]:
    items = TOPICS
    if subject:
        wanted = str(subject).strip().lower()
        items = [topic for topic in items if topic["subject"] == wanted]
    if level:
        wanted = str(level).strip().lower()
        items = [topic for topic in items if topic["level"].lower() == wanted]
    return {"ok": True, "topics": [dict(topic) for topic in items], "count": len(items), "disclosure": DISCLOSURE}


def show(topic) -> dict[str, Any]:
    wanted = str(topic or "").strip().lower()
    for item in TOPICS:
        if wanted in (item["id"], item["title"].lower()):
            return {"ok": True, "topic": dict(item), "disclosure": DISCLOSURE}
    raise CurriculumError("topic not found: %s" % topic)


def search(query) -> dict[str, Any]:
    wanted = str(query or "").strip().lower()
    if not wanted:
        raise CurriculumError("query is required")
    results = [
        dict(topic) for topic in TOPICS
        if wanted in topic["title"].lower()
        or wanted in topic["summary"].lower()
        or any(wanted in keyword for keyword in topic["keywords"])
    ]
    return {"ok": True, "results": results, "count": len(results), "disclosure": DISCLOSURE}


def text() -> str:
    lines = ["VOIDAI curriculum reference (A-level and beyond):"]
    for topic in TOPICS:
        lines.append("- [%s] %s: %s" % (topic["level"], topic["title"], topic["summary"]))
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)
