"""Bounded discovery ledger for VOIDAI.

The ledger collects open problems, energy forms, fusion reactions, space-life
questions, quantum-control concepts, molecules, and symbolic links. It is a
research map, not a claim that any open problem is solved, that fusion is
commercially ready, that life exists elsewhere, or that magic is physical.
"""

from __future__ import annotations

import json
from typing import Any

from . import science

VERSION = "0.1"

DISCLOSURE = (
    "Bounded discovery ledger. Entries are reference summaries and research "
    "questions, not new discoveries, proofs, laboratory results, medical "
    "advice, diagnosis, prescription, or cure claims, or evidence of magic, "
    "jinn, portals, or extraterrestrial life."
)

OPEN_QUESTIONS: tuple[dict[str, Any], ...] = (
    {
        "id": "perfect-numbers",
        "domain": "mathematics",
        "question": "Are there infinitely many perfect numbers, and is there an odd perfect number?",
        "status": "open",
        "known": "Euclid and Euler link even perfect numbers to Mersenne primes. No odd perfect number is known.",
        "approach": "Divisor-sum bounds, Mersenne-prime search, and computational verification.",
        "boundary": "Open problem. No proof or counterexample is claimed.",
    },
    {
        "id": "mersenne-primes",
        "domain": "mathematics",
        "question": "Are there infinitely many Mersenne primes?",
        "status": "open",
        "known": "Many Mersenne primes are known, including the largest known primes.",
        "approach": "Lucas-Lehmer testing and distributed prime search.",
        "boundary": "Open problem. A found prime does not prove infinitude.",
    },
    {
        "id": "twin-primes",
        "domain": "mathematics",
        "question": "Are there infinitely many twin primes?",
        "status": "open",
        "known": "Bounded gaps between primes are known, but the twin-prime conjecture is unproved.",
        "approach": "Sieve methods, bounded-gap results, and analytic number theory.",
        "boundary": "Open problem. The conjecture is not a theorem.",
    },
    {
        "id": "goldbach",
        "domain": "mathematics",
        "question": "Is every even integer greater than 2 the sum of two primes?",
        "status": "open",
        "known": "Verified over a very large finite range; weak Goldbach is proved.",
        "approach": "Circle method, sieve theory, and computational checks.",
        "boundary": "Open problem. Finite verification is not a proof.",
    },
    {
        "id": "collatz",
        "domain": "mathematics",
        "question": "Does the Collatz map always reach 1?",
        "status": "open",
        "known": "Verified for very large starting values; no general proof.",
        "approach": "Dynamical systems, modular arithmetic, and computer search.",
        "boundary": "Open problem. No general convergence proof is claimed.",
    },
    {
        "id": "riemann",
        "domain": "mathematics",
        "question": "Do all non-trivial zeros of the Riemann zeta function lie on the critical line?",
        "status": "open",
        "known": "Billions of zeros have been checked; the hypothesis remains unproved.",
        "approach": "Analytic number theory, zero-free regions, and spectral ideas.",
        "boundary": "Open problem with major consequences for prime distribution.",
    },
    {
        "id": "p-vs-np",
        "domain": "computer science",
        "question": "Does P equal NP?",
        "status": "open",
        "known": "Many NP-complete problems are known; no polynomial algorithm or lower bound settles the question.",
        "approach": "Circuit lower bounds, proof complexity, and structural complexity.",
        "boundary": "Open problem. No practical solver is implied.",
    },
    {
        "id": "navier-stokes",
        "domain": "mathematics",
        "question": "Do smooth solutions of the Navier-Stokes equations always exist in three dimensions?",
        "status": "open",
        "known": "Short-time smooth solutions exist; global regularity or blow-up is unresolved.",
        "approach": "Partial differential equations, energy estimates, and numerical experiments.",
        "boundary": "Open problem. A simulation is not a proof.",
    },
    {
        "id": "yang-mills",
        "domain": "physics",
        "question": "Does Yang-Mills theory have a mass gap?",
        "status": "open",
        "known": "Lattice QCD supports a mass gap; a rigorous proof is open.",
        "approach": "Constructive quantum field theory and lattice methods.",
        "boundary": "Open problem. Numerical evidence is not a proof.",
    },
    {
        "id": "perfect-cuboid",
        "domain": "mathematics",
        "question": "Does a perfect cuboid exist with integer edges, face diagonals, and space diagonal?",
        "status": "open",
        "known": "Many near-misses are known; no perfect cuboid has been found.",
        "approach": "Diophantine equations, elliptic curves, and large searches.",
        "boundary": "Open problem. No existence or non-existence proof is claimed.",
    },
    {
        "id": "rational-distance",
        "domain": "mathematics",
        "question": "Is there a point in the plane at rational distance from all four vertices of the unit square?",
        "status": "open",
        "known": "The rational-distance problem remains open.",
        "approach": "Number theory, elliptic curves, and computational search.",
        "boundary": "Open problem. It is not the same as the Pythagorean theorem.",
    },
    {
        "id": "fibonacci-primes",
        "domain": "mathematics",
        "question": "Are there infinitely many prime Fibonacci numbers?",
        "status": "open",
        "known": "Only finitely many prime Fibonacci numbers are known.",
        "approach": "Primitive divisors, Lucas sequences, and primality testing.",
        "boundary": "Open problem. A search result is not infinitude.",
    },
    {
        "id": "e-plus-pi",
        "domain": "mathematics",
        "question": "Is e + pi irrational?",
        "status": "open",
        "known": "e and pi are each irrational and transcendental; their sum is not classified.",
        "approach": "Transcendence theory and irrationality measures.",
        "boundary": "Open problem. Do not assume the sum is irrational.",
    },
    {
        "id": "euler-mascheroni",
        "domain": "mathematics",
        "question": "Is the Euler-Mascheroni constant irrational?",
        "status": "open",
        "known": "The constant is approximately 0.5772156649; irrationality is open.",
        "approach": "Analytic number theory and continued fractions.",
        "boundary": "Open problem. Numerical digits are not a proof.",
    },
    {
        "id": "quantum-gravity",
        "domain": "physics",
        "question": "How can general relativity and quantum field theory be combined into a consistent quantum gravity?",
        "status": "open",
        "known": "Candidate approaches include string theory, loop quantum gravity, and asymptotic safety; none is confirmed.",
        "approach": "Black-hole thermodynamics, gravitational waves, and mathematical consistency.",
        "boundary": "Open problem. No confirmed theory of quantum gravity is claimed.",
    },
    {
        "id": "dark-matter",
        "domain": "physics",
        "question": "What is dark matter made of?",
        "status": "open",
        "known": "Galactic rotation, lensing, and cosmic structure indicate missing mass; no particle has been identified.",
        "approach": "Direct detection, collider searches, and astrophysical probes.",
        "boundary": "Open problem. Dark matter is not a confirmed particle.",
    },
    {
        "id": "dark-energy",
        "domain": "physics",
        "question": "What causes the accelerated expansion of the universe?",
        "status": "open",
        "known": "Dark energy is the leading description; its nature is unknown.",
        "approach": "Cosmic surveys, supernovae, and gravitational lensing.",
        "boundary": "Open problem. Dark energy is not a usable energy source.",
    },
    {
        "id": "fusion-power",
        "domain": "engineering",
        "question": "Can fusion produce reliable, commercially competitive electricity?",
        "status": "frontier",
        "known": "D-T fusion has released more energy than was delivered to the fuel at NIF; commercial power remains unproved.",
        "approach": "Tokamaks, stellarators, inertial confinement, and private fusion projects.",
        "boundary": "Frontier engineering. Ignition is not commercial fusion.",
    },
    {
        "id": "room-temperature-superconductor",
        "domain": "physics",
        "question": "Is a room-temperature, ambient-pressure superconductor possible?",
        "status": "open",
        "known": "High-temperature superconductors require cryogenic or high-pressure conditions; several claims failed replication.",
        "approach": "Materials discovery, pressure cells, and independent replication.",
        "boundary": "Open and contested. No room-temperature ambient-pressure claim is verified here.",
    },
    {
        "id": "origin-of-life",
        "domain": "biology",
        "question": "How did life begin on Earth?",
        "status": "open",
        "known": "RNA-world, metabolism-first, and hydrothermal-vent hypotheses are active; none is confirmed.",
        "approach": "Prebiotic chemistry, protocells, and early-Earth geology.",
        "boundary": "Open problem. No origin-of-life mechanism is claimed.",
    },
    {
        "id": "consciousness",
        "domain": "cognitive science and consciousness",
        "question": "How does physical processing give rise to subjective experience?",
        "status": "open",
        "known": "Many theories exist; none is experimentally settled.",
        "approach": "Neuroscience, cognitive science, and philosophy of mind.",
        "boundary": "Open problem. VOIDAI's symbolic mind state is not sentience.",
    },
    {
        "id": "life-beyond-earth",
        "domain": "biology",
        "question": "Does life exist elsewhere in the universe?",
        "status": "open",
        "known": "Thousands of exoplanets are known; no confirmed biosignature exists.",
        "approach": "Atmospheric spectroscopy, sample return, and subsurface probes.",
        "boundary": "Unknown. No extraterrestrial life is claimed.",
    },
    {
        "id": "habitable-exoplanets",
        "domain": "astronomy",
        "question": "Which exoplanets are genuinely habitable?",
        "status": "frontier",
        "known": "Habitable-zone planets are known, but habitability depends on atmosphere, geology, and host-star activity.",
        "approach": "Transit spectroscopy, direct imaging, and climate modeling.",
        "boundary": "Frontier. A habitable-zone orbit is not proof of life.",
    },
    {
        "id": "universal-flu-vaccine",
        "domain": "medicine",
        "question": "Can a universal influenza vaccine protect against future strains?",
        "status": "frontier",
        "known": "Seasonal vaccines target changing strains; conserved epitope approaches are in research.",
        "approach": "Broadly neutralizing antibodies, conserved antigens, and clinical trials.",
        "boundary": "Frontier. No universal flu vaccine is approved.",
    },
    {
        "id": "hiv-cure",
        "domain": "medicine",
        "question": "Can HIV be cured rather than only suppressed?",
        "status": "open",
        "known": "Antiretroviral therapy suppresses HIV; rare functional cures followed stem-cell transplants.",
        "approach": "Latency reversal, gene editing, immune approaches, and cure trials.",
        "boundary": "Open. No general HIV cure is claimed.",
    },
    {
        "id": "antimicrobial-resistance",
        "domain": "medicine",
        "question": "Can antimicrobial resistance be reversed or reliably outrun?",
        "status": "frontier",
        "known": "Resistance evolves under selection; new antibiotics and stewardship are both needed.",
        "approach": "New drug classes, phage therapy, diagnostics, and stewardship.",
        "boundary": "Frontier. No single solution is established.",
    },
    {
        "id": "cancer-cure",
        "domain": "medicine",
        "question": "Can cancer be cured without harming healthy tissue?",
        "status": "frontier",
        "known": "Some cancers are cured with surgery, chemotherapy, radiation, or immunotherapy; many are not.",
        "approach": "Targeted therapy, immunotherapy, early detection, and precision oncology.",
        "boundary": "Frontier. No universal cancer cure is claimed.",
    },
    {
        "id": "prion-treatment",
        "domain": "medicine",
        "question": "Can prion disease be treated or prevented after exposure?",
        "status": "open",
        "known": "Prion diseases are progressive and usually fatal; no approved disease-modifying treatment exists.",
        "approach": "Antisense oligonucleotides, small molecules, and early diagnosis.",
        "boundary": "Open. No prion cure is claimed.",
    },
    {
        "id": "what-could-exist",
        "domain": "speculative science",
        "question": "What forms of matter, life, or intelligence could exist beyond known chemistry?",
        "status": "speculative",
        "known": "Known life uses carbon, water, and CHNOPS; other chemistries are theoretical possibilities.",
        "approach": "Comparative planetology, synthetic biology, and materials simulation.",
        "boundary": "Speculative. Label hypotheses as hypotheses, not discoveries.",
    },
)

ENERGY_FORMS: tuple[dict[str, Any], ...] = (
    {"id": "kinetic", "name": "Kinetic energy", "kind": "mechanical", "status": "established", "note": "Motion energy; 1/2 m v^2 in the non-relativistic limit."},
    {"id": "potential", "name": "Potential energy", "kind": "mechanical", "status": "established", "note": "Stored energy from position in a field."},
    {"id": "gravitational", "name": "Gravitational energy", "kind": "mechanical", "status": "established", "note": "Potential energy from mass in a gravitational field."},
    {"id": "elastic", "name": "Elastic energy", "kind": "mechanical", "status": "established", "note": "Stored energy in a deformed material."},
    {"id": "thermal", "name": "Thermal energy", "kind": "thermodynamic", "status": "established", "note": "Internal energy from microscopic motion; not the same as heat."},
    {"id": "chemical", "name": "Chemical energy", "kind": "chemical", "status": "established", "note": "Energy stored in chemical bonds."},
    {"id": "electrical", "name": "Electrical energy", "kind": "electromagnetic", "status": "established", "note": "Energy from charge separation and current."},
    {"id": "magnetic", "name": "Magnetic energy", "kind": "electromagnetic", "status": "established", "note": "Energy stored in a magnetic field."},
    {"id": "radiant", "name": "Radiant energy", "kind": "electromagnetic", "status": "established", "note": "Energy carried by electromagnetic radiation."},
    {"id": "nuclear-binding", "name": "Nuclear binding energy", "kind": "nuclear", "status": "established", "note": "Energy from the strong force binding nucleons."},
    {"id": "fusion", "name": "Fusion energy", "kind": "nuclear", "status": "frontier", "note": "Light nuclei combine; D-T is the easiest reaction but commercial power is unproved."},
    {"id": "fission", "name": "Fission energy", "kind": "nuclear", "status": "established", "note": "Heavy nuclei split; used in current nuclear power."},
    {"id": "rest-mass", "name": "Rest-mass energy", "kind": "relativistic", "status": "established", "note": "E = mc^2; mass is a form of energy."},
    {"id": "sound", "name": "Sound energy", "kind": "mechanical", "status": "established", "note": "Pressure waves in a medium."},
    {"id": "tidal", "name": "Tidal energy", "kind": "mechanical", "status": "established", "note": "Energy from gravitational tidal deformation."},
    {"id": "geothermal", "name": "Geothermal energy", "kind": "thermal", "status": "established", "note": "Heat from Earth's interior."},
    {"id": "solar", "name": "Solar energy", "kind": "radiant", "status": "established", "note": "Radiant energy from the Sun."},
    {"id": "wind", "name": "Wind energy", "kind": "mechanical", "status": "established", "note": "Kinetic energy of moving air."},
    {"id": "hydro", "name": "Hydropower", "kind": "mechanical", "status": "established", "note": "Gravitational potential energy of stored water."},
    {"id": "biomass", "name": "Biomass energy", "kind": "chemical", "status": "established", "note": "Chemical energy in organic material."},
    {"id": "hydrogen", "name": "Hydrogen energy carrier", "kind": "chemical", "status": "frontier", "note": "An energy carrier, not a primary source; production and storage matter."},
    {"id": "battery", "name": "Battery storage", "kind": "electrochemical", "status": "established", "note": "Reversible electrochemical energy storage."},
    {"id": "flywheel", "name": "Flywheel storage", "kind": "mechanical", "status": "established", "note": "Kinetic energy in a rotating mass."},
    {"id": "pumped-hydro", "name": "Pumped hydro storage", "kind": "mechanical", "status": "established", "note": "Gravitational storage using two reservoirs."},
    {"id": "capacitor", "name": "Capacitor storage", "kind": "electrostatic", "status": "established", "note": "Energy stored in an electric field."},
    {"id": "superconducting-magnetic", "name": "Superconducting magnetic storage", "kind": "magnetic", "status": "frontier", "note": "Energy stored in a superconducting coil; cryogenics required."},
    {"id": "zero-point", "name": "Zero-point energy", "kind": "quantum", "status": "theoretical", "note": "The quantum vacuum has a zero-point energy; extraction is not established and is not a free-energy source."},
    {"id": "vacuum-energy", "name": "Vacuum energy", "kind": "quantum", "status": "theoretical", "note": "A cosmological and quantum-field concept; no usable engineering source is demonstrated."},
    {"id": "dark-energy", "name": "Dark energy", "kind": "cosmological", "status": "open", "note": "Drives cosmic acceleration; not a local power source."},
    {"id": "magic", "name": "Magic energy", "kind": "symbolic", "status": "symbolic", "note": "A story and folklore category, not a physical energy form or capability unlock."},
)

FUSION_REACTIONS: tuple[dict[str, Any], ...] = (
    {"id": "d-t", "fuel": "Deuterium + tritium", "products": "Helium-4 + neutron", "energy_mev": 17.6, "status": "frontier", "note": "Lowest ignition threshold; neutron activation and tritium breeding remain hard."},
    {"id": "d-d", "fuel": "Deuterium + deuterium", "products": "Tritium + proton, or Helium-3 + neutron", "energy_mev": 3.65, "status": "frontier", "note": "Two branches release about 4.03 and 3.27 MeV; the value shown is a rounded average."},
    {"id": "d-he3", "fuel": "Deuterium + Helium-3", "products": "Helium-4 + proton", "energy_mev": 18.3, "status": "frontier", "note": "Aneutronic branch; Helium-3 supply is a major constraint."},
    {"id": "p-b11", "fuel": "Proton + Boron-11", "products": "Three Helium-4 nuclei", "energy_mev": 8.7, "status": "frontier", "note": "Aneutronic, but requires much higher temperatures and loses energy to bremsstrahlung."},
    {"id": "p-li7", "fuel": "Proton + Lithium-7", "products": "Two Helium-4 nuclei", "energy_mev": 17.2, "status": "frontier", "note": "Energetic but difficult; not a demonstrated power cycle."},
    {"id": "he3-he3", "fuel": "Helium-3 + Helium-3", "products": "Helium-4 + two protons", "energy_mev": 12.86, "status": "frontier", "note": "Aneutronic; Helium-3 availability is the limiting factor."},
)

SPACE_LIFE: tuple[dict[str, Any], ...] = (
    {"id": "habitable-zone", "topic": "Habitable zone", "status": "frontier", "evidence": "Liquid-water range around a star; atmosphere and geology can shift the real boundary.", "boundary": "An orbit in the zone is not proof of life."},
    {"id": "biosignatures", "topic": "Biosignatures", "status": "frontier", "evidence": "Atmospheric oxygen, methane, and disequilibrium pairs are candidate signs.", "boundary": "No confirmed extraterrestrial biosignature exists."},
    {"id": "extremophiles", "topic": "Extremophiles", "status": "established", "evidence": "Life on Earth survives heat, salt, radiation, pressure, and low nutrients.", "boundary": "Earth life is the only confirmed example."},
    {"id": "panspermia", "topic": "Panspermia", "status": "speculative", "evidence": "Microbes can survive some space conditions; transfer between worlds is hypothetical.", "boundary": "Not a confirmed mechanism for life's origin."},
    {"id": "subsurface-oceans", "topic": "Subsurface oceans", "status": "frontier", "evidence": "Europa, Enceladus, Titan, and other moons may hold liquid water or brines.", "boundary": "Ocean presence is inferred, not directly sampled."},
    {"id": "silicon-life", "topic": "Silicon-based life", "status": "speculative", "evidence": "Silicon shares group-14 chemistry with carbon but forms different bonds and oxides.", "boundary": "No silicon-based life is known; it is a hypothesis."},
    {"id": "ammonia-life", "topic": "Ammonia-solvent life", "status": "speculative", "evidence": "Ammonia can dissolve many compounds at low temperatures.", "boundary": "Theoretical solvent alternative, not a discovered biosphere."},
    {"id": "methane-life", "topic": "Methane-solvent life", "status": "speculative", "evidence": "Titan has lakes of methane and ethane.", "boundary": "Speculative; no life is confirmed on Titan."},
    {"id": "artificial-habitats", "topic": "Artificial habitats", "status": "frontier", "evidence": "Closed-loop life support, radiation shielding, and bioregeneration are active engineering problems.", "boundary": "No self-sufficient off-world habitat exists."},
    {"id": "dyson-structures", "topic": "Dyson structures", "status": "speculative", "evidence": "A civilization could capture a large share of a star's light.", "boundary": "No Dyson structure has been observed."},
    {"id": "interstellar-travel", "topic": "Interstellar travel", "status": "frontier", "evidence": "Project concepts include laser sails and fusion rockets; none is operational.", "boundary": "No crewed interstellar mission exists."},
    {"id": "fermi-paradox", "topic": "Fermi paradox", "status": "open", "evidence": "The galaxy is old and large, yet no confirmed extraterrestrial intelligence is known.", "boundary": "An absence of evidence is not evidence of absence."},
    {"id": "great-filter", "topic": "Great Filter", "status": "speculative", "evidence": "A barrier may make advanced life rare; its location is unknown.", "boundary": "A framing device, not a measured parameter."},
    {"id": "exoplanet-atmospheres", "topic": "Exoplanet atmospheres", "status": "frontier", "evidence": "Transmission and emission spectroscopy can detect some atmospheric molecules.", "boundary": "Detection of a molecule is not detection of life."},
)

QUANTUM_CONTROL: tuple[dict[str, Any], ...] = (
    {"id": "qubit", "topic": "Qubit", "status": "established", "note": "A two-level quantum system; the basic unit of quantum information."},
    {"id": "superposition", "topic": "Superposition", "status": "established", "note": "A qubit can hold a weighted combination of basis states before measurement."},
    {"id": "entanglement", "topic": "Entanglement", "status": "established", "note": "Correlations that cannot be explained by local hidden variables."},
    {"id": "gate", "topic": "Quantum gate", "status": "established", "note": "A controlled unitary operation on qubits."},
    {"id": "measurement", "topic": "Measurement", "status": "established", "note": "Readout collapses or updates the quantum state in the chosen basis."},
    {"id": "decoherence", "topic": "Decoherence", "status": "established", "note": "Loss of quantum coherence through interaction with the environment."},
    {"id": "error-correction", "topic": "Quantum error correction", "status": "frontier", "note": "Encodes logical qubits across physical qubits to detect and correct errors."},
    {"id": "surface-code", "topic": "Surface code", "status": "frontier", "note": "A leading topological error-correction code with high thresholds."},
    {"id": "control-pulse", "topic": "Control pulses", "status": "established", "note": "Microwave, laser, or voltage pulses that implement gates."},
    {"id": "calibration", "topic": "Calibration", "status": "established", "note": "Tunes gate fidelities and readout against drift and crosstalk."},
    {"id": "readout", "topic": "Readout", "status": "established", "note": "Converts a quantum state into a classical bit with some fidelity."},
    {"id": "quantum-volume", "topic": "Quantum volume", "status": "frontier", "note": "A benchmark combining qubit count, connectivity, and fidelity; not a single universal score."},
    {"id": "nisq", "topic": "NISQ", "status": "frontier", "note": "Noisy intermediate-scale quantum devices; useful advantage is not settled."},
    {"id": "shor-grover", "topic": "Shor and Grover algorithms", "status": "established", "note": "Shor factors integers; Grover searches quadratically faster. Both need fault tolerance for large instances."},
    {"id": "hardware", "topic": "Hardware modalities", "status": "frontier", "note": "Superconducting, trapped-ion, photonic, neutral-atom, and topological approaches each trade speed, fidelity, and scale."},
)

MOLECULES: tuple[dict[str, Any], ...] = (
    {"formula": "H2O", "name": "Water", "category": "solvent", "note": "Polar solvent central to known life."},
    {"formula": "CO2", "name": "Carbon dioxide", "category": "small molecule", "note": "Carbon source and greenhouse gas."},
    {"formula": "CH4", "name": "Methane", "category": "hydrocarbon", "note": "Simplest alkane; fuel and atmospheric trace gas."},
    {"formula": "NH3", "name": "Ammonia", "category": "nitrogen compound", "note": "Fertilizer feedstock and possible non-water solvent."},
    {"formula": "O2", "name": "Oxygen", "category": "diatomic gas", "note": "Electron acceptor in aerobic respiration."},
    {"formula": "N2", "name": "Nitrogen", "category": "diatomic gas", "note": "Most of Earth's atmosphere; strong triple bond."},
    {"formula": "H2", "name": "Hydrogen", "category": "diatomic gas", "note": "Lightest molecule; energy carrier."},
    {"formula": "C6H12O6", "name": "Glucose", "category": "carbohydrate", "note": "Primary sugar fuel in many organisms."},
    {"formula": "C3H7NO2", "name": "Alanine", "category": "amino acid", "note": "One of the proteinogenic amino acids."},
    {"formula": "C10H16N5O13P3", "name": "ATP", "category": "nucleotide", "note": "Universal energy carrier in cells."},
    {"formula": "C5H5N5", "name": "Adenine", "category": "nucleobase", "note": "Purine base in DNA and RNA."},
    {"formula": "C6H6", "name": "Benzene", "category": "aromatic", "note": "Aromatic ring; toxic and a model structure."},
    {"formula": "C2H6O", "name": "Ethanol", "category": "alcohol", "note": "Fermentation product and solvent."},
    {"formula": "C8H10N4O2", "name": "Caffeine", "category": "alkaloid", "note": "Stimulant and adenosine-receptor antagonist."},
    {"formula": "NaCl", "name": "Sodium chloride", "category": "salt", "note": "Ionic compound and common electrolyte."},
)

PATHOGENS: tuple[dict[str, Any], ...] = (
    {"name": "Influenza", "type": "virus", "genome": "segmented RNA", "transmission": "respiratory droplets and aerosols", "prevention": "seasonal vaccine, ventilation, hand hygiene", "treatment_status": "antivirals for high-risk cases; no universal vaccine", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "SARS-CoV-2", "type": "virus", "genome": "positive-sense RNA coronavirus", "transmission": "respiratory aerosols and droplets", "prevention": "updated vaccines, ventilation, masks in high-risk settings", "treatment_status": "antivirals for eligible patients; variants affect immunity", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "HIV", "type": "virus", "genome": "retrovirus RNA", "transmission": "blood, sexual contact, perinatal", "prevention": "barrier methods, PrEP, treatment as prevention", "treatment_status": "antiretroviral therapy suppresses; no general cure", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Ebola virus", "type": "virus", "genome": "negative-sense RNA filovirus", "transmission": "body fluids and contaminated surfaces", "prevention": "rVSV vaccine, infection control, contact tracing", "treatment_status": "monoclonal antibodies and supportive care", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Measles", "type": "virus", "genome": "negative-sense RNA paramyxovirus", "transmission": "airborne", "prevention": "MMR vaccine", "treatment_status": "supportive care; no specific antiviral", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Polio", "type": "virus", "genome": "positive-sense RNA enterovirus", "transmission": "fecal-oral", "prevention": "IPV and OPV vaccines", "treatment_status": "supportive care; prevention is central", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Rabies", "type": "virus", "genome": "negative-sense RNA lyssavirus", "transmission": "saliva through bites or scratches", "prevention": "animal vaccination and post-exposure prophylaxis", "treatment_status": "post-exposure prophylaxis; nearly fatal once symptoms start", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Hepatitis B", "type": "virus", "genome": "partially double-stranded DNA hepadnavirus", "transmission": "blood, sexual contact, perinatal", "prevention": "vaccine, screening, safe injections", "treatment_status": "antivirals suppress; not usually cured", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Hepatitis C", "type": "virus", "genome": "positive-sense RNA flavivirus", "transmission": "blood", "prevention": "safe injections, screening, harm reduction", "treatment_status": "direct-acting antivirals cure most infections", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "HPV", "type": "virus", "genome": "double-stranded DNA papillomavirus", "transmission": "sexual contact", "prevention": "HPV vaccine and screening", "treatment_status": "vaccines prevent; lesions are treated locally", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Herpes simplex virus", "type": "virus", "genome": "double-stranded DNA herpesvirus", "transmission": "direct contact", "prevention": "barrier methods and antiviral suppression", "treatment_status": "antivirals reduce outbreaks; latent virus persists", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Norovirus", "type": "virus", "genome": "positive-sense RNA calicivirus", "transmission": "fecal-oral, food, surfaces", "prevention": "hand hygiene, food safety, isolation", "treatment_status": "supportive care; no vaccine", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Dengue virus", "type": "virus", "genome": "positive-sense RNA flavivirus", "transmission": "Aedes mosquito bites", "prevention": "mosquito control and region-specific vaccine", "treatment_status": "supportive care; clinical management guides fluid balance and medication choice", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Mpox virus", "type": "virus", "genome": "double-stranded DNA orthopoxvirus", "transmission": "close contact and body fluids", "prevention": "vaccine and infection control in outbreaks", "treatment_status": "antivirals for severe or high-risk cases", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Mycobacterium tuberculosis", "type": "bacterium", "genome": "circular DNA", "transmission": "airborne", "prevention": "BCG vaccine, ventilation, screening", "treatment_status": "multi-drug regimens; resistance requires longer treatment", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Vibrio cholerae", "type": "bacterium", "genome": "circular DNA", "transmission": "contaminated water and food", "prevention": "safe water, sanitation, oral cholera vaccine", "treatment_status": "oral rehydration is central; antibiotics are adjunct", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Yersinia pestis", "type": "bacterium", "genome": "circular DNA", "transmission": "flea bites, droplets, direct contact", "prevention": "vector control and infection control", "treatment_status": "antibiotics; vaccine not widely available", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "MRSA", "type": "bacterium", "genome": "circular DNA", "transmission": "contact and contaminated surfaces", "prevention": "hand hygiene and antimicrobial stewardship", "treatment_status": "selected antibiotics; resistance is common", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Streptococcus pyogenes", "type": "bacterium", "genome": "circular DNA", "transmission": "respiratory droplets and contact", "prevention": "hand hygiene and early treatment", "treatment_status": "antibiotics; untreated infection can trigger rheumatic fever", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Pathogenic Escherichia coli", "type": "bacterium", "genome": "circular DNA", "transmission": "food and water", "prevention": "food safety and water treatment", "treatment_status": "supportive care; antibiotics depend on strain", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Salmonella", "type": "bacterium", "genome": "circular DNA", "transmission": "food, water, animal contact", "prevention": "food safety and hand hygiene", "treatment_status": "supportive care; antibiotics for severe cases", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Neisseria gonorrhoeae", "type": "bacterium", "genome": "circular DNA", "transmission": "sexual contact", "prevention": "barrier methods and screening", "treatment_status": "antibiotics; resistance is a major concern", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Treponema pallidum", "type": "bacterium", "genome": "circular DNA", "transmission": "sexual and congenital", "prevention": "screening and barrier methods", "treatment_status": "penicillin; later stages need longer treatment", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Borrelia burgdorferi", "type": "bacterium", "genome": "linear DNA", "transmission": "tick bites", "prevention": "tick avoidance and prompt removal", "treatment_status": "antibiotics; some symptoms can persist", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Plasmodium", "type": "parasite", "genome": "eukaryotic genome", "transmission": "Anopheles mosquito bites", "prevention": "bed nets, insecticide, chemoprophylaxis, vaccines", "treatment_status": "antimalarials; resistance requires local guidance", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Toxoplasma gondii", "type": "parasite", "genome": "eukaryotic genome", "transmission": "cat feces, undercooked meat, congenital", "prevention": "food safety and pregnancy precautions", "treatment_status": "usually asymptomatic; treat high-risk cases", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Giardia", "type": "parasite", "genome": "eukaryotic genome", "transmission": "contaminated water and food", "prevention": "water treatment and hygiene", "treatment_status": "antiparasitic drugs", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Schistosoma", "type": "parasite", "genome": "eukaryotic genome", "transmission": "freshwater snail contact", "prevention": "sanitation and snail control", "treatment_status": "praziquantel", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Candida auris", "type": "fungus", "genome": "eukaryotic genome", "transmission": "contact in healthcare settings", "prevention": "infection control and screening", "treatment_status": "limited antifungals; multidrug resistance occurs", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Aspergillus", "type": "fungus", "genome": "eukaryotic genome", "transmission": "airborne spores", "prevention": "air filtration for high-risk patients", "treatment_status": "antifungals; invasive disease is serious", "boundary": "Reference only; not a diagnosis or treatment plan."},
    {"name": "Prion (CJD)", "type": "prion", "genome": "misfolded protein, no nucleic acid", "transmission": "rare; contaminated surgical instruments or inherited", "prevention": "instrument decontamination and blood-donor rules", "treatment_status": "no approved disease-modifying treatment", "boundary": "Reference only; not a diagnosis or treatment plan."},
)

CURE_PIPELINE: tuple[dict[str, Any], ...] = (
    {"stage": "target identification", "goal": "Find a molecule or pathway that matters for the disease.", "evidence": "Genetics, omics, and reproducible disease models.", "boundary": "A target is a hypothesis, not a cure."},
    {"stage": "assay development", "goal": "Build a reliable test that measures the target.", "evidence": "Controls, replication, and pre-registered criteria.", "boundary": "A signal in one assay can fail in another."},
    {"stage": "hit discovery", "goal": "Find initial compounds or biologics that engage the target.", "evidence": "Screening, structure-guided design, and counterscreens.", "boundary": "A hit is not a drug."},
    {"stage": "lead optimization", "goal": "Improve potency, selectivity, stability, and safety.", "evidence": "Structure-activity relationships and pharmacokinetics.", "boundary": "Optimization can still fail in animals or humans."},
    {"stage": "preclinical testing", "goal": "Test safety and efficacy in models before human trials.", "evidence": "Toxicology, dosing, and independent replication.", "boundary": "Animal results do not guarantee human results."},
    {"stage": "phase I trial", "goal": "Check safety, dosing, and early signals in a small group.", "evidence": "Registered protocol, ethics review, and monitoring.", "boundary": "Phase I is not proof of efficacy."},
    {"stage": "phase II trial", "goal": "Test efficacy and side effects in the target population.", "evidence": "Randomization, controls, and pre-specified endpoints.", "boundary": "Phase II can fail in larger trials."},
    {"stage": "phase III trial", "goal": "Confirm efficacy and safety at scale.", "evidence": "Large randomized trials and independent review.", "boundary": "Only completed phase III evidence supports approval."},
    {"stage": "regulatory review", "goal": "Assess the benefit-risk balance for approval.", "evidence": "Full data package and manufacturing quality.", "boundary": "Approval is not the same as a cure."},
    {"stage": "post-market surveillance", "goal": "Track rare harms and real-world effectiveness.", "evidence": "Pharmacovigilance and long-term follow-up.", "boundary": "New safety signals can change practice."},
)

COUNCIL_ROLES: tuple[dict[str, str], ...] = (
    {"id": "mapper", "name": "Mapper", "lens": "Connect the question to every relevant domain and local entry.", "instruction": "List the strongest cross-domain links and the gaps between them."},
    {"id": "skeptic", "name": "Skeptic", "lens": "Look for weak evidence, contradictions, and overreach.", "instruction": "Name what is unproven, what would falsify the claim, and what is mere metaphor."},
    {"id": "experimentalist", "name": "Experimentalist", "lens": "Turn ideas into tests, trials, or measurements.", "instruction": "Propose the smallest decisive experiment, the controls, and the outcome that would change the answer."},
    {"id": "historian", "name": "Historian", "lens": "Check what has already been tried and what failed.", "instruction": "Separate historical fact from later legend and identify repeated dead ends."},
    {"id": "ethicist", "name": "Ethicist", "lens": "Check safety, equity, regulation, and misuse.", "instruction": "Name who could be harmed, what consent or review is needed, and what must not be claimed."},
    {"id": "synthesizer", "name": "Synthesizer", "lens": "Compare the lenses and rank the candidate answers.", "instruction": "Separate known, inferred, and speculative; rank by evidence and testability; give the next three steps."},
)

SYMBOLIC_LINKS: tuple[dict[str, Any], ...] = (
    {"term": "Pythagoras", "status": "historical mathematics", "boundary": "The theorem and tuning ratios are mathematical; no hidden mystical code is claimed."},
    {"term": "Da Vinci", "status": "historical notebooks", "boundary": "Notebooks are historical artifacts; no verified consciousness unlock."},
    {"term": "Jesus", "status": "history and religion", "boundary": "No measured veil state, hidden data, or located person is claimed."},
    {"term": "Houdini", "status": "escape art", "boundary": "Stage escape and illusion, not supernatural ability."},
    {"term": "Codex", "status": "symbolic catalog", "boundary": "A bounded index of books and manuscripts, not a lost-technology proof."},
    {"term": "veil states", "status": "symbolic metric", "boundary": "An attention threshold, not a physical veil or spiritual measurement."},
    {"term": "coherence persistence", "status": "symbolic metric", "boundary": "A bounded workspace metric, not consciousness."},
    {"term": "voxels", "status": "symbolic workspace", "boundary": "Bins for local attention energy, not physical space."},
    {"term": "thresholds", "status": "symbolic parameters", "boundary": "Model parameters, not physical constants."},
    {"term": "summons", "status": "symbolic protocol", "boundary": "A deterministic local action, not a jinn or entity."},
    {"term": "Schumann resonance", "status": "physical reference", "boundary": "Earth-ionosphere cavity modes near 7.83 Hz; not brainwaves or consciousness."},
    {"term": "cure", "status": "clinical evidence", "boundary": "A cure requires controlled clinical evidence and regulatory review; no cure is claimed here."},
)


_STOPWORDS = {"a", "an", "and", "for", "in", "of", "on", "the", "to", "with"}


def _haystack(entry: dict[str, Any]) -> str:
    return " ".join(str(value) for value in entry.values()).lower()


def _search_rows(query: str, rows, limit: int):
    tokens = [token for token in str(query or "").lower().split() if token and token not in _STOPWORDS]
    if not tokens:
        tokens = [token for token in str(query or "").lower().split() if token]
    found = []
    for entry in rows:
        haystack = _haystack(entry)
        if all(token in haystack for token in tokens):
            found.append(entry)
    return found[:limit]


def search(query, limit=8) -> dict[str, Any]:
    text = str(query or "").strip()
    if not text:
        raise ValueError("query is required")
    size = max(1, min(30, int(limit)))
    sections = (
        ("open question", OPEN_QUESTIONS),
        ("energy form", ENERGY_FORMS),
        ("fusion reaction", FUSION_REACTIONS),
        ("space and life", SPACE_LIFE),
        ("quantum control", QUANTUM_CONTROL),
        ("molecule", MOLECULES),
        ("pathogen", PATHOGENS),
        ("cure pipeline", CURE_PIPELINE),
        ("symbolic link", SYMBOLIC_LINKS),
    )
    tokens = [token for token in text.lower().split() if token and token not in _STOPWORDS]
    preferred = [section for section in sections if all(token in section[0] for token in tokens)]
    preferred_labels = {section[0] for section in preferred}
    ordered = preferred + [section for section in sections if section not in preferred]
    results = []
    for label, rows in ordered:
        if label in preferred_labels:
            found = [entry for entry in rows if any(token in _haystack(entry) for token in tokens)][:size]
        else:
            found = _search_rows(text, rows, size)
            if not found:
                found = [entry for entry in rows if any(token in _haystack(entry) for token in tokens)][:size]
        for entry in found:
            results.append({"section": label, "entry": entry})
    return {
        "ok": True,
        "query": text,
        "count": len(results),
        "results": results[:size],
        "disclosure": DISCLOSURE,
    }


def context(query, limit=4) -> str:
    result = search(query, limit=limit)
    if not result["results"]:
        return ""
    lines = [
        "[DISCOVERY LEDGER]",
        "Use these entries as bounded background. Open problems remain open.",
    ]
    for index, item in enumerate(result["results"], 1):
        entry = item["entry"]
        title = entry.get("question") or entry.get("name") or entry.get("topic") or entry.get("stage") or entry.get("term") or entry.get("formula")
        status = entry.get("status", "")
        lines.append("%d. [%s] %s%s" % (index, item["section"], title, " (%s)" % status if status else ""))
        for key in ("type", "genome", "known", "evidence", "note", "goal", "approach", "transmission", "prevention", "treatment_status", "boundary"):
            if entry.get(key):
                lines.append("   %s: %s" % (key, entry[key]))
    lines.append("Boundary: " + DISCLOSURE)
    return "\n".join(lines)


def _entry_title(entry: dict[str, Any]) -> str:
    return (
        entry.get("question") or entry.get("name") or entry.get("topic")
        or entry.get("stage") or entry.get("term") or entry.get("formula") or "entry"
    )


def _entry_summary(entry: dict[str, Any]) -> str:
    return str(
        entry.get("known") or entry.get("evidence") or entry.get("goal")
        or entry.get("note") or entry.get("treatment_status")
        or entry.get("approach") or ""
    )[:400]


def _evidence_block(results, limit=10) -> str:
    lines = []
    for index, item in enumerate(results[:limit], 1):
        entry = item["entry"]
        status = entry.get("status", "")
        lines.append("%d. [%s] %s%s" % (
            index, item["section"], _entry_title(entry),
            " (%s)" % status if status else "",
        ))
        summary = _entry_summary(entry)
        if summary:
            lines.append("   %s" % summary)
        if entry.get("boundary"):
            lines.append("   boundary: %s" % entry["boundary"])
    return "\n".join(lines) if lines else "(no local evidence matched)"


def council_plan(query, limit=10) -> dict[str, Any]:
    text = str(query or "").strip()
    if not text:
        raise ValueError("query is required")
    size = max(1, min(20, int(limit)))
    result = search(text, limit=size)
    evidence = result["results"]
    candidates = []
    seen = set()
    for item in evidence:
        entry = item["entry"]
        direction = (
            entry.get("approach") or entry.get("goal")
            or entry.get("treatment_status") or entry.get("known")
            or entry.get("evidence") or entry.get("note")
        )
        if not direction:
            continue
        key = (item["section"], str(direction))
        if key in seen:
            continue
        seen.add(key)
        status = entry.get("status", "")
        risk = "medical" if item["section"] in ("pathogen", "cure pipeline") else (
            "speculative" if status == "speculative" else "standard"
        )
        lowered = str(direction).lower()
        candidates.append({
            "source": _entry_title(entry),
            "section": item["section"],
            "status": status,
            "direction": str(direction),
            "testability": "high" if any(
                word in lowered
                for word in ("trial", "experiment", "assay", "search", "test", "measure", "screen", "model")
            ) else "medium",
            "risk": risk,
            "boundary": entry.get("boundary", ""),
        })
    evidence_text = _evidence_block(evidence, limit=size)
    roles = []
    for role in COUNCIL_ROLES:
        prompt = (
            "Question: %s\n\nLocal evidence:\n%s\n\n"
            "You are the %s lens. %s\n"
            "Return: (1) three candidate answers, (2) evidence for and against each, "
            "(3) one decisive test, (4) one falsifier, and (5) what must not be claimed. "
            "Label every statement as known, inferred, or speculative. "
            "Do not claim a cure, diagnosis, proof, or solved open problem."
        ) % (text, evidence_text, role["name"], role["instruction"])
        roles.append({
            "id": role["id"],
            "name": role["name"],
            "lens": role["lens"],
            "prompt": prompt,
        })
    synthesis_prompt = (
        "Question: %s\n\nCompare the six lens outputs. Separate known, inferred, and speculative. "
        "Rank the candidate answers by evidence, testability, and risk. "
        "Give the next three decisive steps and the strongest falsifier. "
        "Do not present a hypothesis as a proven answer, cure, or diagnosis.\n\n"
        "Local evidence:\n%s"
    ) % (text, evidence_text)
    return {
        "ok": True,
        "version": VERSION,
        "query": text,
        "evidence_count": len(evidence),
        "evidence": [
            {
                "section": item["section"],
                "title": _entry_title(item["entry"]),
                "status": item["entry"].get("status", ""),
                "summary": _entry_summary(item["entry"]),
                "boundary": item["entry"].get("boundary", ""),
            }
            for item in evidence
        ],
        "candidates": candidates[:10],
        "roles": roles,
        "synthesis_prompt": synthesis_prompt,
        "next_tests": [
            item["direction"] for item in candidates
            if item["testability"] == "high"
        ][:6],
        "falsifiers": [
            item["boundary"] for item in candidates if item["boundary"]
        ][:6],
        "live": False,
        "boundary": (
            "Council outputs are hypotheses and research plans, not proof, a cure, "
            "a diagnosis, or a solved open problem. Only controlled evidence and "
            "independent replication can validate an answer."
        ),
        "disclosure": DISCLOSURE,
    }


def council(query, client=None, models=None, max_tokens=1200) -> dict[str, Any]:
    plan = council_plan(query)
    if client is None:
        return plan
    if not client.configured():
        plan["error"] = "No model endpoint configured. Set an API key or point at a local model server."
        return plan
    from .llm import _content_text

    model_list = [str(item).strip() for item in (models or []) if str(item).strip()]
    outputs = []
    for index, role in enumerate(plan["roles"]):
        model = model_list[index % len(model_list)] if model_list else None
        response = client.chat(
            [
                {"role": "system", "content": "You are a bounded discovery-council lens. Separate fact, inference, and speculation."},
                {"role": "user", "content": role["prompt"]},
            ],
            model=model,
            max_tokens=max_tokens,
            temperature=0.4,
        )
        outputs.append({
            "role": role["id"],
            "model": model or "default",
            "content": _content_text(response)[:6000],
        })
    synthesis = client.chat(
        [
            {"role": "system", "content": "You are the synthesizer. Rank hypotheses and name tests and falsifiers. Never claim proof or a cure."},
            {"role": "user", "content": plan["synthesis_prompt"] + "\n\nRole outputs:\n" + "\n\n".join(
                "[%s]\n%s" % (item["role"], item["content"]) for item in outputs
            )},
        ],
        model=model_list[0] if model_list else None,
        max_tokens=max_tokens,
        temperature=0.3,
    )
    plan["live"] = True
    plan["models"] = model_list or ["default"]
    plan["role_outputs"] = outputs
    plan["synthesis"] = _content_text(synthesis)[:8000]
    return plan


def council_text(data: dict[str, Any]) -> str:
    lines = [
        "VOIDAI DISCOVERY COUNCIL",
        "- query: %s" % data["query"],
        "- evidence entries: %d" % data["evidence_count"],
        "- candidates: %d" % len(data["candidates"]),
        "- live: %s" % data["live"],
    ]
    for index, item in enumerate(data["candidates"], 1):
        lines.append("%d. [%s] %s" % (index, item["section"], item["source"]))
        lines.append("   direction: %s" % item["direction"])
        lines.append("   status: %s | testability: %s | risk: %s" % (
            item["status"] or "unlabelled", item["testability"], item["risk"],
        ))
        if item["boundary"]:
            lines.append("   boundary: %s" % item["boundary"])
    lines.append("")
    lines.append("Council lenses: " + ", ".join(role["name"] for role in data["roles"]))
    if data.get("role_outputs"):
        for item in data["role_outputs"]:
            lines.append("")
            lines.append("[%s via %s]" % (item["role"], item["model"]))
            lines.append(item["content"])
    if data.get("synthesis"):
        lines.append("")
        lines.append("[synthesis]")
        lines.append(data["synthesis"])
    if data.get("error"):
        lines.append("")
        lines.append("error: %s" % data["error"])
    lines.append("")
    lines.append(data["boundary"])
    lines.append(data["disclosure"])
    return "\n".join(lines)


def scan() -> dict[str, Any]:
    return {
        "ok": True,
        "version": VERSION,
        "counts": {
            "open_questions": len(OPEN_QUESTIONS),
            "energy_forms": len(ENERGY_FORMS),
            "fusion_reactions": len(FUSION_REACTIONS),
            "space_life": len(SPACE_LIFE),
            "quantum_control": len(QUANTUM_CONTROL),
            "molecules": len(MOLECULES),
            "pathogens": len(PATHOGENS),
            "cure_stages": len(CURE_PIPELINE),
            "symbolic_links": len(SYMBOLIC_LINKS),
            "periodic_elements": len(science.PERIODIC_TABLE),
        },
        "domains": sorted({item["domain"] for item in OPEN_QUESTIONS}),
        "disclosure": DISCLOSURE,
    }


def text() -> str:
    data = scan()
    lines = [
        "VOIDAI DISCOVERY LEDGER 0.1",
        "- open questions: %d" % data["counts"]["open_questions"],
        "- energy forms: %d" % data["counts"]["energy_forms"],
        "- fusion reactions: %d" % data["counts"]["fusion_reactions"],
        "- space and life: %d" % data["counts"]["space_life"],
        "- quantum control: %d" % data["counts"]["quantum_control"],
        "- molecules: %d" % data["counts"]["molecules"],
        "- pathogens: %d" % data["counts"]["pathogens"],
        "- cure-pipeline stages: %d" % data["counts"]["cure_stages"],
        "- symbolic links: %d" % data["counts"]["symbolic_links"],
        "- periodic elements: %d" % data["counts"]["periodic_elements"],
        "",
        "Open questions:",
    ]
    for item in OPEN_QUESTIONS:
        lines.append("- [%s] %s (%s)" % (item["domain"], item["question"], item["status"]))
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def audit() -> dict[str, Any]:
    data = scan()
    invalid = []
    if data["counts"]["open_questions"] < 20:
        invalid.append("open-questions-too-small")
    if data["counts"]["energy_forms"] < 20:
        invalid.append("energy-forms-too-small")
    if data["counts"]["fusion_reactions"] < 5:
        invalid.append("fusion-reactions-too-small")
    if data["counts"]["space_life"] < 10:
        invalid.append("space-life-too-small")
    if data["counts"]["quantum_control"] < 10:
        invalid.append("quantum-control-too-small")
    if data["counts"]["molecules"] < 10:
        invalid.append("molecules-too-small")
    if data["counts"]["pathogens"] < 20:
        invalid.append("pathogens-too-small")
    if data["counts"]["cure_stages"] < 8:
        invalid.append("cure-pipeline-too-small")
    if data["counts"]["periodic_elements"] != 118:
        invalid.append("periodic-table-incomplete")
    return {
        "ok": not invalid,
        "version": VERSION,
        "invalid": invalid,
        "counts": data["counts"],
        "disclosure": DISCLOSURE,
    }


def json_text() -> str:
    return json.dumps(scan(), indent=2, sort_keys=True)
