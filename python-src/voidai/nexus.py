"""Cross-domain research matrix for magic, technology, mathematics, and life sciences.

The matrix connects topics and produces candidate research questions. It does
not claim that magic works, that a technology is ready, or that a question is
answered. Folklore, history, established science, and speculation are labelled.
"""

from __future__ import annotations

from typing import Any

VERSION = "1.0.0"

DISCLOSURE = (
    "Bounded cross-domain research matrix. Connections are candidate questions, "
    "not discoveries. Magic and folklore are historical or symbolic unless "
    "independent evidence exists. Medical and biological entries are reference "
    "only, not diagnosis or treatment advice."
)

TOPICS: tuple[dict[str, str], ...] = (
    {"name": "Alchemy", "domain": "magic and history", "status": "historical", "known": "Alchemy mixed metallurgy, medicine, and transmutation claims.", "open": "Which alchemical practices became useful chemistry and which failed.", "tags": "chemistry,metallurgy,transmutation,history", "test": "Compare historical recipes with modern chemical analysis.", "boundary": "No transmutation or elixir claim is made."},
    {"name": "Hermeticism", "domain": "magic and history", "status": "historical", "known": "Hermetic texts shaped Western esotericism and some early science.", "open": "How symbolic systems influenced mathematics, astronomy, and art.", "tags": "geometry,symbol,history,astronomy", "test": "Trace textual and architectural influence with dated sources.", "boundary": "Symbolic and historical, not a physical mechanism."},
    {"name": "Jinn folklore", "domain": "magic and folklore", "status": "folklore", "known": "Jinn appear in pre-Islamic and Islamic literature and local belief.", "open": "How sleep paralysis, epilepsy, and mental illness were interpreted culturally.", "tags": "neuroscience,sleep,culture,psychology", "test": "Compare clinical descriptions with ethnographic accounts.", "boundary": "No measured jinn or supernatural entity is claimed."},
    {"name": "Portals folklore", "domain": "magic and folklore", "status": "folklore", "known": "Portals are common in myth, fiction, and sacred architecture.", "open": "Whether any physical shortcut or wormhole is possible under known physics.", "tags": "topology,physics,wormhole,architecture", "test": "Check general relativity solutions and energy conditions.", "boundary": "No physical portal is claimed."},
    {"name": "Ritual and placebo", "domain": "magic and psychology", "status": "established", "known": "Ritual, expectation, and context can change experience and behavior.", "open": "How much of ritual benefit is placebo, meaning, or social support.", "tags": "psychology,neuroscience,placebo,medicine", "test": "Randomized trials with credible and non-credible rituals.", "boundary": "Placebo is not a cure for serious disease."},
    {"name": "Stone tools", "domain": "past technology", "status": "historical", "known": "Knapped stone tools appear in the archaeological record for millions of years.", "open": "How tool use shaped cognition and culture.", "tags": "anatomy,neuroscience,archaeology,materials", "test": "Experimental knapping, use-wear, and brain imaging.", "boundary": "Historical reconstruction, not a claim about all early humans."},
    {"name": "Agriculture", "domain": "past technology", "status": "historical", "known": "Farming changed diets, settlements, and infectious disease exposure.", "open": "How ancient diets shaped the modern microbiome and metabolic disease.", "tags": "microbiome,evolution,nutrition,archaeology", "test": "Ancient DNA, coprolites, and isotopic diet analysis.", "boundary": "Historical inference, not a diet prescription."},
    {"name": "Writing", "domain": "past technology", "status": "historical", "known": "Writing externalized memory and enabled bureaucracy and science.", "open": "How writing and print changed reasoning and error correction.", "tags": "language,memory,AI,history", "test": "Compare oral and written transmission of complex information.", "boundary": "Historical and cognitive, not a claim that writing equals thinking."},
    {"name": "Metallurgy", "domain": "past technology", "status": "established", "known": "Smelting and alloying transformed tools, weapons, and materials.", "open": "How to make cheap, durable, radiation-resistant alloys for fusion.", "tags": "materials,chemistry,fusion,engineering", "test": "Phase diagrams, irradiation tests, and mechanical testing.", "boundary": "Materials research, not a finished reactor."},
    {"name": "Printing", "domain": "past technology", "status": "historical", "known": "Printing accelerated literacy, science, and political change.", "open": "How information technology changes belief, polarization, and replication.", "tags": "information,science,culture,AI", "test": "Natural experiments across print, radio, and internet adoption.", "boundary": "Historical analogy, not a law of media effects."},
    {"name": "Antibiotics", "domain": "past technology", "status": "established", "known": "Antibiotics treat bacterial infections and save lives.", "open": "How to stay ahead of resistance without harming the microbiome.", "tags": "bacteria,evolution,medicine,chemistry", "test": "Susceptibility testing, surveillance, and stewardship trials.", "boundary": "Reference only; not an antibiotic recommendation."},
    {"name": "Vaccines", "domain": "past technology", "status": "established", "known": "Vaccines train the immune system and prevent many diseases.", "open": "Universal vaccines and rapid updates against new pathogens.", "tags": "immunology,medicine,mRNA,public health", "test": "Randomized trials, immunogenicity, and post-market surveillance.", "boundary": "Reference only; schedules are clinical decisions."},
    {"name": "Nuclear fission", "domain": "past technology", "status": "established", "known": "Fission reactors produce power and medical isotopes.", "open": "Safer reactors, waste reduction, and proliferation resistance.", "tags": "physics,energy,medicine,materials", "test": "Reactor tests, fuel-cycle analysis, and safety cases.", "boundary": "No claim that fission is risk-free."},
    {"name": "Semiconductors", "domain": "past technology", "status": "established", "known": "Semiconductor chips underpin computing, sensing, and communication.", "open": "Beyond-silicon devices, chiplets, and quantum-classical integration.", "tags": "materials,computing,quantum,engineering", "test": "Fabrication yield, reliability, and benchmark workloads.", "boundary": "Engineering claims need measured devices."},
    {"name": "Internet", "domain": "past technology", "status": "established", "known": "Packet networks connect computers and people worldwide.", "open": "How to reduce misinformation, concentration, and fragility.", "tags": "information,AI,society,security", "test": "Network measurement, platform experiments, and audits.", "boundary": "Social effects are complex and contested."},
    {"name": "Artificial intelligence", "domain": "present technology", "status": "established", "known": "Machine learning finds patterns and generates text, images, and code.", "open": "Reliable reasoning, truthfulness, alignment, and evaluation.", "tags": "computing,mathematics,neuroscience,language", "test": "Held-out benchmarks, red teaming, and causal interpretability.", "boundary": "Fluency is not understanding or sentience."},
    {"name": "CRISPR", "domain": "present technology", "status": "established", "known": "CRISPR can edit DNA with high precision.", "open": "Delivery, off-target effects, and safe germline policy.", "tags": "genetics,bacteria,medicine,ethics", "test": "Sequencing, off-target assays, and somatic trials.", "boundary": "No germline editing recommendation."},
    {"name": "mRNA vaccines", "domain": "present technology", "status": "established", "known": "mRNA platforms can deliver instructions for immune responses.", "open": "Durability, storage, and use against cancer and other pathogens.", "tags": "immunology,medicine,chemistry,public health", "test": "Randomized trials and long-term safety follow-up.", "boundary": "Reference only; not a prescription."},
    {"name": "Robotics", "domain": "present technology", "status": "established", "known": "Robots can sense, move, and manipulate in structured settings.", "open": "Safe manipulation in messy human environments.", "tags": "anatomy,engineering,AI,disability", "test": "Benchmarks, field trials, and safety certification.", "boundary": "No claim of general-purpose autonomy."},
    {"name": "Satellites", "domain": "present technology", "status": "established", "known": "Satellites support communication, navigation, weather, and Earth observation.", "open": "Orbital debris, space weather, and low-cost access.", "tags": "physics,climate,communication,engineering", "test": "Orbit tracking, calibration, and collision modeling.", "boundary": "Remote sensing has resolution and error limits."},
    {"name": "Batteries", "domain": "present technology", "status": "established", "known": "Lithium-ion and other batteries store energy for devices and grids.", "open": "Cheaper, denser, safer, and longer-lived storage.", "tags": "chemistry,materials,energy,electrochemistry", "test": "Cycle life, thermal runaway, and grid-scale trials.", "boundary": "No claim of a breakthrough chemistry without data."},
    {"name": "Solar power", "domain": "present technology", "status": "established", "known": "Photovoltaics convert sunlight to electricity.", "open": "Higher efficiency, cheaper storage, and recycling.", "tags": "physics,materials,energy,chemistry", "test": "Efficiency, degradation, and lifecycle analysis.", "boundary": "Intermittency and materials limits are real."},
    {"name": "Quantum computing", "domain": "future technology", "status": "frontier", "known": "Small quantum processors outperform classical machines on some narrow tasks.", "open": "Fault tolerance, error correction, and useful advantage at scale.", "tags": "physics,mathematics,cryptography,computing", "test": "Logical qubits, error thresholds, and verifiable benchmarks.", "boundary": "Quantum advantage is task-specific, not general intelligence."},
    {"name": "Fusion power", "domain": "future technology", "status": "frontier", "known": "D-T fusion releases 17.6 MeV and has been demonstrated in laboratories.", "open": "Commercial net energy, materials, tritium supply, and cost.", "tags": "physics,materials,energy,engineering", "test": "Tokamaks, stellarators, inertial confinement, and pilot plants.", "boundary": "Commercial fusion is not proved."},
    {"name": "Room-temperature superconductors", "domain": "future technology", "status": "open", "known": "Many superconductors work only at very low temperatures or high pressure.", "open": "Ambient-pressure, room-temperature superconductivity.", "tags": "materials,physics,chemistry,energy", "test": "Reproducible synthesis, resistivity, and Meissner effect.", "boundary": "Extraordinary claims need independent replication."},
    {"name": "Brain-computer interfaces", "domain": "future technology", "status": "frontier", "known": "Electrodes can record and stimulate neural activity.", "open": "Long-term safety, bandwidth, and decoding intent.", "tags": "neuroscience,anatomy,disability,engineering", "test": "Chronic implantation, signal stability, and user trials.", "boundary": "No mind-reading or full brain upload is claimed."},
    {"name": "Synthetic biology", "domain": "future technology", "status": "frontier", "known": "Cells can be engineered to make molecules and perform logic.", "open": "Safe, predictable engineering of complex organisms.", "tags": "bacteria,genetics,chemistry,engineering", "test": "Biosafety, contained trials, and reproducibility.", "boundary": "Pathogen, toxin, and weaponization work is out of scope."},
    {"name": "Nanomedicine", "domain": "future technology", "status": "frontier", "known": "Nanoparticles can deliver drugs and image tissue.", "open": "Targeting, clearance, and long-term safety.", "tags": "chemistry,medicine,materials,biology", "test": "Pharmacokinetics, imaging, and controlled trials.", "boundary": "No nanobot cure is claimed."},
    {"name": "Space habitats", "domain": "future technology", "status": "frontier", "known": "Closed-loop life support and radiation shielding are studied.", "open": "Long-term health, food, and social stability off Earth.", "tags": "biology,microbiome,engineering,medicine", "test": "Analog missions, ISS experiments, and life-support tests.", "boundary": "No claim that space settlement is safe or imminent."},
    {"name": "Molecular manufacturing", "domain": "future technology", "status": "speculative", "known": "Chemistry can build molecules with precision; bulk manufacturing is different.", "open": "Whether atomically precise manufacturing can scale safely and cheaply.", "tags": "chemistry,materials,engineering,nanotechnology", "test": "Mechanosynthesis, error rates, and energy budgets.", "boundary": "Speculative; no working universal assembler is claimed."},
    {"name": "Climate intervention", "domain": "future technology", "status": "contested", "known": "Emissions reduction is the main lever; some geoengineering ideas are studied.", "open": "Whether solar radiation management or carbon removal can be safe and governable.", "tags": "climate,chemistry,physics,policy", "test": "Small-scale field experiments, modeling, and governance review.", "boundary": "No deployment recommendation is made."},
    {"name": "Number theory", "domain": "polymath mathematics", "status": "established", "known": "Prime numbers and modular arithmetic underpin cryptography and proofs.", "open": "Riemann hypothesis, twin primes, and distribution of primes.", "tags": "mathematics,cryptography,quantum,computing", "test": "Proofs, formal verification, and large-scale computation.", "boundary": "Computation is not proof."},
    {"name": "Geometry and topology", "domain": "polymath mathematics", "status": "established", "known": "Geometry and topology describe shape, space, and continuity.", "open": "Hodge conjecture, geometrization consequences, and quantum topology.", "tags": "mathematics,physics,anatomy,imaging", "test": "Proofs, invariants, and computational geometry.", "boundary": "A model of shape is not a physical claim."},
    {"name": "Probability and statistics", "domain": "polymath mathematics", "status": "established", "known": "Probability models uncertainty; statistics tests claims against data.", "open": "Causal inference, reproducibility, and tail risk.", "tags": "mathematics,medicine,AI,climate", "test": "Pre-registration, randomization, and out-of-sample tests.", "boundary": "Correlation is not causation."},
    {"name": "Optimization", "domain": "polymath mathematics", "status": "established", "known": "Optimization finds best or good solutions under constraints.", "open": "Global optimization, uncertainty, and multi-objective tradeoffs.", "tags": "mathematics,engineering,AI,energy", "test": "Benchmarks, worst-case analysis, and field trials.", "boundary": "A local optimum is not a global answer."},
    {"name": "Cryptography", "domain": "polymath mathematics", "status": "established", "known": "Cryptography protects communication using hard mathematical problems.", "open": "Post-quantum security and side-channel resistance.", "tags": "mathematics,computing,quantum,security", "test": "Cryptanalysis, proofs, and implementation audits.", "boundary": "No system is unbreakable."},
    {"name": "Logic and computation", "domain": "polymath mathematics", "status": "established", "known": "Logic and computability bound what machines can decide.", "open": "P versus NP, proof complexity, and verified software.", "tags": "mathematics,computing,AI,philosophy", "test": "Proofs, formal verification, and complexity lower bounds.", "boundary": "No claim that all problems are decidable."},
    {"name": "P versus NP", "domain": "polymath mathematics", "status": "open", "known": "P is contained in NP; many practical problems are NP-complete; relativization, natural proofs, and algebrization block simple proofs.", "open": "Whether P equals NP, and which techniques can evade the known barriers.", "tags": "mathematics,computing,cryptography,logic", "test": "Restricted-model lower bounds, formal proofs, and algorithm benchmarks.", "boundary": "No proof or polynomial-time algorithm is claimed."},
    {"name": "Cardiovascular anatomy", "domain": "anatomy", "status": "established", "known": "The heart and vessels circulate blood and oxygen.", "open": "Repairing damaged heart muscle and preventing plaque rupture.", "tags": "medicine,biology,robotics,imaging", "test": "Imaging, biomarkers, and clinical trials.", "boundary": "Reference only; not a diagnosis."},
    {"name": "Nervous system anatomy", "domain": "anatomy", "status": "established", "known": "The brain, spinal cord, and nerves control sensation, movement, and cognition.", "open": "Consciousness, repair after injury, and brain-computer interfaces.", "tags": "neuroscience,medicine,AI,disability", "test": "Imaging, electrophysiology, and lesion studies.", "boundary": "No consciousness meter or mind-reading claim."},
    {"name": "Musculoskeletal anatomy", "domain": "anatomy", "status": "established", "known": "Bones, joints, and muscles support movement and protect organs.", "open": "Cartilage regeneration and durable joint replacement.", "tags": "medicine,robotics,materials,rehabilitation", "test": "Imaging, biomechanics, and clinical trials.", "boundary": "Reference only; not a rehabilitation plan."},
    {"name": "Cell biology", "domain": "biology", "status": "established", "known": "Cells are the basic units of life, with membranes, metabolism, and heredity.", "open": "How cells sense, repair, and become cancerous.", "tags": "chemistry,genetics,medicine,bacteria", "test": "Cell culture, microscopy, and perturbation experiments.", "boundary": "In vitro results may not hold in vivo."},
    {"name": "Genetics", "domain": "biology", "status": "established", "known": "DNA carries inherited information and is regulated by environment.", "open": "Polygenic prediction, safe editing, and non-coding function.", "tags": "bacteria,medicine,evolution,CRISPR", "test": "Sequencing, association studies, and functional assays.", "boundary": "A gene is not destiny."},
    {"name": "Evolution", "domain": "biology", "status": "established", "known": "Natural selection and other mechanisms shape populations over time.", "open": "Predicting adaptation and the evolution of resistance.", "tags": "bacteria,genetics,ecology,medicine", "test": "Experimental evolution, genomics, and field studies.", "boundary": "Evolution is not a moral prescription."},
    {"name": "Ecology", "domain": "biology", "status": "established", "known": "Organisms interact with each other and their environments.", "open": "Predicting ecosystem tipping points and biodiversity loss.", "tags": "climate,microbiome,biology,agriculture", "test": "Long-term plots, modeling, and restoration trials.", "boundary": "Ecological forecasts carry uncertainty."},
    {"name": "Neuroscience", "domain": "biology", "status": "established", "known": "Neurons and networks underlie perception, memory, and action.", "open": "Consciousness, reliable decoding, and repair.", "tags": "anatomy,AI,medicine,psychology", "test": "Imaging, electrophysiology, and behavioral experiments.", "boundary": "No claim of mind uploading or machine sentience."},
    {"name": "Immunology", "domain": "biology", "status": "established", "known": "The immune system defends against pathogens and can attack the body.", "open": "Antigen-specific tolerance and universal vaccines.", "tags": "medicine,vaccines,bacteria,biochemistry", "test": "Immunogenicity, challenge studies, and trials.", "boundary": "Reference only; not a treatment plan."},
    {"name": "Organic chemistry", "domain": "chemistry", "status": "established", "known": "Carbon compounds form the basis of life and many materials.", "open": "Cheap, selective synthesis and biodegradable materials.", "tags": "biology,medicine,materials,biochemistry", "test": "Synthesis, spectroscopy, and yield analysis.", "boundary": "A reaction scheme is not a safe process."},
    {"name": "Inorganic chemistry", "domain": "chemistry", "status": "established", "known": "Metals, minerals, and coordination compounds have diverse properties.", "open": "Better catalysts, batteries, and superconductors.", "tags": "materials,energy,catalysis,batteries", "test": "Synthesis, crystallography, and electrochemical tests.", "boundary": "Lab results need scale-up and safety review."},
    {"name": "Physical chemistry", "domain": "chemistry", "status": "established", "known": "Thermodynamics and kinetics describe reaction energy and rates.", "open": "Controlling reactions at interfaces and under extreme conditions.", "tags": "physics,energy,materials,catalysis", "test": "Calorimetry, spectroscopy, and kinetic modeling.", "boundary": "Models are approximations."},
    {"name": "Analytical chemistry", "domain": "chemistry", "status": "established", "known": "Instruments detect and quantify substances.", "open": "Cheap, fast, and reliable point-of-care diagnostics.", "tags": "medicine,environment,materials,diagnostics", "test": "Validation, limits of detection, and interlaboratory studies.", "boundary": "A sensor reading is not a diagnosis."},
    {"name": "Biochemistry", "domain": "chemistry", "status": "established", "known": "Biomolecules perform metabolism, signaling, and heredity.", "open": "Mapping metabolic disease and designing selective drugs.", "tags": "biology,medicine,organic chemistry,genetics", "test": "Enzyme assays, metabolomics, and structural biology.", "boundary": "Reference only; not a prescription."},
    {"name": "Catalysis", "domain": "chemistry", "status": "established", "known": "Catalysts speed reactions without being consumed.", "open": "Cheap catalysts for green chemistry and energy storage.", "tags": "energy,materials,environment,industry", "test": "Turnover number, selectivity, and stability tests.", "boundary": "A catalyst is not automatically scalable or safe."},
    {"name": "Materials science", "domain": "chemistry", "status": "established", "known": "Structure and processing determine material properties.", "open": "Superconductors, radiation-resistant alloys, and self-healing materials.", "tags": "physics,engineering,energy,chemistry", "test": "Synthesis, microscopy, and mechanical/thermal testing.", "boundary": "A predicted material is not a demonstrated material."},
    {"name": "Gut microbiome", "domain": "bacteria", "status": "frontier", "known": "Gut bacteria affect digestion, immunity, and some drug responses.", "open": "Causal effects and reliable microbiome therapy.", "tags": "bacteria,medicine,neuroscience,nutrition", "test": "Controlled diets, probiotics, and fecal transplant trials.", "boundary": "Many microbiome claims are ahead of the evidence."},
    {"name": "Antibiotic resistance", "domain": "bacteria", "status": "established", "known": "Bacteria evolve resistance under antibiotic pressure.", "open": "Resistance-proof drugs, stewardship, and rapid diagnostics.", "tags": "bacteria,evolution,medicine,genetics", "test": "Susceptibility testing, genomic surveillance, and stewardship trials.", "boundary": "No single strategy solves resistance."},
    {"name": "Phage therapy", "domain": "bacteria", "status": "frontier", "known": "Bacteriophages can kill specific bacteria.", "open": "Standardized production, dosing, and regulatory paths.", "tags": "bacteria,medicine,genetics,biotechnology", "test": "Phage characterization, compassionate-use trials, and registries.", "boundary": "Promising but not standard care."},
    {"name": "Bacterial genetics", "domain": "bacteria", "status": "established", "known": "Bacteria exchange genes and use CRISPR-like immune systems.", "open": "Predicting horizontal gene transfer and engineering safe microbes.", "tags": "genetics,CRISPR,evolution,biotechnology", "test": "Sequencing, conjugation assays, and containment studies.", "boundary": "No pathogen engineering guidance is provided."},
    {"name": "Biofilms", "domain": "bacteria", "status": "established", "known": "Surface-attached bacteria form communities that resist treatment.", "open": "Breaking biofilms on implants and in chronic infections.", "tags": "bacteria,medicine,materials,infection", "test": "Microscopy, biofilm assays, and device trials.", "boundary": "Reference only; not an infection treatment plan."},
    {"name": "Extremophiles", "domain": "bacteria", "status": "established", "known": "Some microbes survive heat, salt, acid, radiation, or pressure.", "open": "Limits of life and implications for astrobiology.", "tags": "bacteria,astrobiology,evolution,chemistry", "test": "Culturing, genomics, and planetary analogue studies.", "boundary": "No extraterrestrial life is confirmed."},
)

CONNECTIONS: tuple[dict[str, str], ...] = (
    {"a": "Alchemy", "b": "Chemistry", "bridge": "transmutation and laboratory practice", "question": "Which alchemical techniques became reproducible chemistry, and which were never reproducible?", "test": "Reconstruct recipes and analyze products with modern instruments.", "boundary": "Historical, not a claim that alchemy worked."},
    {"a": "Hermeticism", "b": "Geometry and topology", "bridge": "sacred geometry and symmetry", "question": "How did symbolic geometry influence architecture and early mathematics?", "test": "Dated textual and architectural analysis.", "boundary": "Symbolic influence, not hidden physics."},
    {"a": "Jinn folklore", "b": "Neuroscience", "bridge": "sleep paralysis and altered experience", "question": "How do sleep paralysis and dissociation get interpreted through local folklore?", "test": "Clinical interviews and cross-cultural comparison.", "boundary": "Cultural interpretation, not a measured entity."},
    {"a": "Portals folklore", "b": "Geometry and topology", "bridge": "wormholes and shortcuts", "question": "Which spacetime topologies could allow shortcuts under known physics?", "test": "General-relativity solutions and energy-condition checks.", "boundary": "No physical portal is claimed."},
    {"a": "Ritual and placebo", "b": "Immunology", "bridge": "expectation and physiological response", "question": "How much of ritual benefit is placebo, social support, or conditioned immune response?", "test": "Randomized trials with credible and non-credible rituals.", "boundary": "Placebo is not a cure for serious disease."},
    {"a": "Agriculture", "b": "Gut microbiome", "bridge": "diet, microbes, and metabolic disease", "question": "How did ancient diets shape the modern microbiome and metabolic risk?", "test": "Ancient DNA, coprolites, and controlled feeding trials.", "boundary": "Historical inference, not a diet prescription."},
    {"a": "Writing", "b": "Artificial intelligence", "bridge": "external memory and language models", "question": "Does offloading memory to text or AI change reasoning and error correction?", "test": "Cognitive experiments comparing memory strategies.", "boundary": "No claim that AI memory equals human memory."},
    {"a": "Printing", "b": "Internet", "bridge": "information technology and belief", "question": "How do new media change polarization, replication, and trust?", "test": "Natural experiments across media adoption.", "boundary": "Historical analogy, not a law."},
    {"a": "Metallurgy", "b": "Fusion power", "bridge": "radiation-resistant materials", "question": "Which alloys survive fusion neutron flux without becoming brittle?", "test": "Irradiation campaigns and mechanical testing.", "boundary": "Materials research, not a working reactor."},
    {"a": "Antibiotics", "b": "Antibiotic resistance", "bridge": "selection pressure", "question": "How can stewardship and rapid diagnostics slow resistance without denying care?", "test": "Stewardship trials and genomic surveillance.", "boundary": "Reference only; not an antibiotic recommendation."},
    {"a": "Vaccines", "b": "mRNA vaccines", "bridge": "immune instruction", "question": "Which mRNA platforms give durable immunity with acceptable side effects?", "test": "Randomized trials and long-term follow-up.", "boundary": "Reference only; not a prescription."},
    {"a": "Nuclear fission", "b": "Nanomedicine", "bridge": "medical isotopes", "question": "How can reactor isotopes improve targeted imaging and therapy?", "test": "Isotope production, dosimetry, and clinical trials.", "boundary": "Reference only; not a treatment plan."},
    {"a": "Semiconductors", "b": "Quantum computing", "bridge": "fabrication and control", "question": "Which semiconductor platforms can scale to fault-tolerant qubits?", "test": "Qubit coherence, gate fidelity, and fabrication yield.", "boundary": "No claim of useful quantum advantage yet."},
    {"a": "Artificial intelligence", "b": "Biochemistry", "bridge": "protein structure and drug design", "question": "Can models predict functional biomolecular interactions well enough to guide experiments?", "test": "Prospective predictions confirmed by wet-lab assays.", "boundary": "Predictions are hypotheses, not cures."},
    {"a": "CRISPR", "b": "Bacterial genetics", "bridge": "bacterial immune systems", "question": "How can CRISPR delivery be made precise and reversible in complex tissue?", "test": "Off-target sequencing and somatic trials.", "boundary": "No germline editing recommendation."},
    {"a": "Robotics", "b": "Musculoskeletal anatomy", "bridge": "biomimetic movement", "question": "Which anatomical principles improve safe robot manipulation and prosthetics?", "test": "Biomechanics, prosthetics trials, and field tests.", "boundary": "No claim of general autonomy."},
    {"a": "Brain-computer interfaces", "b": "Nervous system anatomy", "bridge": "neural decoding", "question": "What is the safest long-term electrode interface for reliable decoding?", "test": "Chronic implantation and signal stability studies.", "boundary": "No mind-reading or upload claim."},
    {"a": "Synthetic biology", "b": "Biofilms", "bridge": "engineered microbial communities", "question": "Can engineered bacteria disrupt harmful biofilms without spreading resistance?", "test": "Contained biofilm assays and biosafety review.", "boundary": "No environmental release recommendation."},
    {"a": "Phage therapy", "b": "Antibiotic resistance", "bridge": "alternative antibacterial strategy", "question": "Which phage cocktails are safe and effective against resistant infections?", "test": "Phage characterization and controlled clinical trials.", "boundary": "Promising but not standard care."},
    {"a": "Gut microbiome", "b": "Neuroscience", "bridge": "gut-brain signaling", "question": "Which microbiome changes causally affect mood or cognition?", "test": "Controlled diets, probiotics, and mechanistic studies.", "boundary": "Many claims are ahead of the evidence."},
    {"a": "Number theory", "b": "Cryptography", "bridge": "hard problems", "question": "Which number-theoretic problems remain hard for quantum and classical attackers?", "test": "Cryptanalysis and security proofs.", "boundary": "No system is unbreakable."},
    {"a": "Geometry and topology", "b": "Anatomy", "bridge": "medical imaging and shape", "question": "How can topological invariants improve segmentation and surgery planning?", "test": "Imaging benchmarks and clinical validation.", "boundary": "A model is not a diagnosis."},
    {"a": "Probability and statistics", "b": "Medicine", "bridge": "trial design", "question": "How can adaptive trials preserve validity while answering more questions?", "test": "Simulation, pre-registration, and independent replication.", "boundary": "Statistical significance is not proof of causation."},
    {"a": "Optimization", "b": "Energy", "bridge": "grid scheduling", "question": "How can optimization handle storage, demand, and weather uncertainty together?", "test": "Simulation, pilot grids, and cost analysis.", "boundary": "A model is not a deployed grid."},
    {"a": "Materials science", "b": "Room-temperature superconductors", "bridge": "structure-property prediction", "question": "Which predicted structures are stable and reproducible at ambient pressure?", "test": "Synthesis, resistivity, and Meissner-effect replication.", "boundary": "A prediction is not a demonstrated material."},
    {"a": "Catalysis", "b": "Climate intervention", "bridge": "carbon capture and conversion", "question": "Which catalysts can capture and convert CO2 at industrially useful rates?", "test": "Turnover, stability, and lifecycle analysis.", "boundary": "No deployment recommendation."},
    {"a": "Extremophiles", "b": "Space habitats", "bridge": "life support and astrobiology", "question": "Which microbes can help recycle waste in closed life-support systems?", "test": "Closed-loop bioreactor tests and planetary analogues.", "boundary": "No claim that space settlement is safe."},
    {"a": "Organic chemistry", "b": "Nanomedicine", "bridge": "drug delivery", "question": "Which molecular carriers reach the target tissue without toxicity?", "test": "Pharmacokinetics, imaging, and controlled trials.", "boundary": "No nanobot cure is claimed."},
    {"a": "Analytical chemistry", "b": "Antibiotic resistance", "bridge": "rapid diagnostics", "question": "Can point-of-care tests distinguish bacterial from viral infection fast enough to guide treatment?", "test": "Diagnostic accuracy and clinical utility trials.", "boundary": "A test result is not a diagnosis."},
    {"a": "Logic and computation", "b": "P versus NP", "bridge": "complexity barriers", "question": "Which proof techniques can evade relativization, natural proofs, and algebrization?", "test": "Formal proof checking and restricted-model lower bounds.", "boundary": "No proof is claimed."},
)


def audit() -> dict[str, Any]:
    statuses: dict[str, int] = {}
    domains: dict[str, int] = {}
    for item in TOPICS:
        statuses[item["status"]] = statuses.get(item["status"], 0) + 1
        domains[item["domain"]] = domains.get(item["domain"], 0) + 1
    return {
        "ok": True,
        "version": VERSION,
        "topics": len(TOPICS),
        "connections": len(CONNECTIONS),
        "domains": domains,
        "statuses": statuses,
        "disclosure": DISCLOSURE,
    }


def _tokens(text: str) -> list[str]:
    stop = {"what", "the", "and", "for", "with", "how", "why", "who", "are", "does", "did", "can", "you", "tell", "about", "explain", "please", "give", "from", "that", "this", "have", "has", "was", "were", "will", "would", "should", "could"}
    return [
        token for token in str(text or "").lower().replace("-", " ").split()
        if len(token) > 2 and token not in stop
    ]


def _haystack(item: dict[str, str]) -> str:
    return " ".join(item.values()).lower()


def _matches(query: str, item: dict[str, str]) -> bool:
    tokens = _tokens(query)
    if not tokens:
        return False
    haystack = _haystack(item)
    return all(token in haystack for token in tokens)


def _score(item: dict[str, str]) -> str:
    text = " ".join(item.values()).lower()
    if any(word in text for word in ("trial", "experiment", "assay", "measure", "test", "benchmark", "sequence")):
        return "high"
    if any(word in text for word in ("model", "simulation", "analysis", "compare")):
        return "medium"
    return "low"


def calculate(query, limit=8) -> dict[str, Any]:
    text = str(query or "").strip()
    if not text:
        raise ValueError("query is required")
    size = max(1, min(20, int(limit)))
    topics = [dict(item) for item in TOPICS if _matches(text, item)]
    if not topics:
        topics = [dict(item) for item in TOPICS if any(token in _haystack(item) for token in _tokens(text))][:size]
    names = {item["name"] for item in topics}
    connections = [
        dict(item) for item in CONNECTIONS
        if item["a"] in names or item["b"] in names or _matches(text, item)
    ][:size]
    tags = set()
    for item in topics:
        tags.update(part.strip() for part in item["tags"].split(",") if part.strip())
    implicit = []
    for item in TOPICS:
        if item["name"] in names:
            continue
        shared = tags.intersection(part.strip() for part in item["tags"].split(","))
        if shared:
            implicit.append({
                "topic": item["name"],
                "domain": item["domain"],
                "shared": sorted(shared),
                "question": item["open"],
                "test": item["test"],
                "boundary": item["boundary"],
            })
    implicit.sort(key=lambda item: len(item["shared"]), reverse=True)
    questions = []
    for item in topics:
        questions.append({
            "from": item["name"],
            "question": item["open"],
            "test": item["test"],
            "status": item["status"],
            "boundary": item["boundary"],
        })
    for item in connections:
        questions.append({
            "from": "%s + %s" % (item["a"], item["b"]),
            "question": item["question"],
            "test": item["test"],
            "status": "bridge",
            "boundary": item["boundary"],
        })
    return {
        "ok": True,
        "version": VERSION,
        "query": text,
        "topics": topics[:size],
        "connections": connections,
        "implicit": implicit[:size],
        "questions": questions[:size * 2],
        "summary": {
            "topics": len(topics),
            "explicit_connections": len(connections),
            "implicit_links": len(implicit),
            "domains": sorted({item["domain"] for item in topics}),
            "testability": "high" if any(_score(item) == "high" for item in topics) else "medium",
        },
        "boundary": DISCLOSURE,
    }


def context(query, limit=2) -> str:
    text = str(query or "").strip()
    if not text:
        return ""
    data = calculate(text, limit=limit)
    if not data["topics"] and not data["connections"]:
        return ""
    lines = [
        "[CROSS-DOMAIN RESEARCH MATRIX]",
        "Use connections as candidate questions. Label history, folklore, established science, and speculation.",
    ]
    for item in data["topics"]:
        lines.append("- [%s] %s (%s)" % (item["domain"], item["name"], item["status"]))
        lines.append("  known: %s" % item["known"])
        lines.append("  open: %s" % item["open"])
        lines.append("  test: %s" % item["test"])
        lines.append("  boundary: %s" % item["boundary"])
    for item in data["connections"]:
        lines.append("- %s + %s -> %s" % (item["a"], item["b"], item["question"]))
        lines.append("  test: %s" % item["test"])
        lines.append("  boundary: %s" % item["boundary"])
    lines.append("Boundary: " + DISCLOSURE)
    return "\n".join(lines)


def text(data: dict[str, Any]) -> str:
    lines = [
        "VOIDAI CROSS-DOMAIN MATRIX",
        "- query: %s" % data["query"],
        "- topics: %d | explicit connections: %d | implicit links: %d" % (
            data["summary"]["topics"], data["summary"]["explicit_connections"],
            data["summary"]["implicit_links"],
        ),
    ]
    if data["topics"]:
        lines.append("")
        lines.append("Topics:")
        for item in data["topics"]:
            lines.append("- [%s] %s (%s)" % (item["domain"], item["name"], item["status"]))
            for field in ("known", "open", "test", "boundary"):
                if item.get(field):
                    lines.append("  %s: %s" % (field, item[field]))
    if data["connections"]:
        lines.append("")
        lines.append("Connections:")
        for item in data["connections"]:
            lines.append("- %s + %s -> %s" % (item["a"], item["b"], item["bridge"]))
            lines.append("  question: %s" % item["question"])
            lines.append("  test: %s" % item["test"])
            lines.append("  boundary: %s" % item["boundary"])
    if data["implicit"]:
        lines.append("")
        lines.append("Implicit links:")
        for item in data["implicit"]:
            lines.append("- %s via %s: %s" % (item["topic"], ", ".join(item["shared"]), item["question"]))
    if data["questions"]:
        lines.append("")
        lines.append("Candidate research questions:")
        for item in data["questions"]:
            lines.append("- %s" % item["question"])
            lines.append("  from: %s | test: %s" % (item["from"], item["test"]))
    lines.append("")
    lines.append(data["boundary"])
    return "\n".join(lines)
