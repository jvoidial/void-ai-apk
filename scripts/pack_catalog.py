"""Curated science, paper, patent, and pseudoscience catalog entries."""

from __future__ import annotations


def _pack_entry(pack, slug, kind, title, summary, url, **extra):
    entry = {
        "id": "%s-%s" % (pack, slug),
        "kind": kind,
        "title": title,
        "summary": summary,
        "url": url,
    }
    entry.update(extra)
    return entry


def science_entries():
    rows = [
        ("physics", "Physics", "NIST CODATA fundamental constants", "Authoritative values of the physical constants, with uncertainties and adjustment history.", "https://physics.nist.gov/cuu/Constants/", "reference"),
        ("physics", "Physics", "NIST Digital Library of Mathematical Functions", "Reference formulas, identities, and numerical methods used across physics and engineering.", "https://dlmf.nist.gov/", "reference"),
        ("physics", "Physics", "CERN", "Particle-physics research, experiments, and open data from the European laboratory.", "https://home.cern/", "laboratory"),
        ("physics", "Physics", "arXiv physics", "Preprint archive for physics and related mathematical sciences; not peer review.", "https://arxiv.org/archive/physics", "preprint-index"),
        ("physics", "Physics", "Nobel Prize in Physics", "Official prize records, lectures, and scientific background.", "https://www.nobelprize.org/prizes/physics/", "award"),
        ("chemistry", "Chemistry", "IUPAC", "International authority for chemical nomenclature, terminology, and standards.", "https://iupac.org/", "standards"),
        ("chemistry", "Chemistry", "PubChem", "NCBI database of chemical compounds, properties, bioassays, and safety data.", "https://pubchem.ncbi.nlm.nih.gov/", "database"),
        ("chemistry", "Chemistry", "NIST Chemistry WebBook", "Thermochemical, spectroscopic, and thermophysical data for chemical species.", "https://webbook.nist.gov/chemistry/", "database"),
        ("chemistry", "Chemistry", "arXiv chemical physics", "Preprints in chemical physics and related areas; not peer review.", "https://arxiv.org/archive/physics.chem-ph", "preprint-index"),
        ("chemistry", "Chemistry", "Nobel Prize in Chemistry", "Official prize records and scientific background.", "https://www.nobelprize.org/prizes/chemistry/", "award"),
        ("biology", "Biology", "NCBI", "GenBank, PubMed, BLAST, taxonomy, and other public biomedical databases.", "https://www.ncbi.nlm.nih.gov/", "database"),
        ("biology", "Biology", "UniProt", "Curated protein sequences, function annotations, and proteomes.", "https://www.uniprot.org/", "database"),
        ("biology", "Biology", "Ensembl", "Genome browsers and comparative genomics resources.", "https://www.ensembl.org/", "database"),
        ("biology", "Biology", "PubMed", "Biomedical literature index from the U.S. National Library of Medicine.", "https://pubmed.ncbi.nlm.nih.gov/", "paper-index"),
        ("biology", "Biology", "Nobel Prize in Physiology or Medicine", "Official prize records and scientific background.", "https://www.nobelprize.org/prizes/medicine/", "award"),
        ("medicine", "Medicine", "WHO", "Global health guidance, fact sheets, and surveillance data.", "https://www.who.int/", "guidance"),
        ("medicine", "Medicine", "NIH", "U.S. biomedical research agency; funding, trials, and health information.", "https://www.nih.gov/", "guidance"),
        ("medicine", "Medicine", "CDC", "U.S. public-health guidance, surveillance, and prevention information.", "https://www.cdc.gov/", "guidance"),
        ("medicine", "Medicine", "Cochrane Library", "Systematic reviews and meta-analyses of health interventions.", "https://www.cochranelibrary.com/", "systematic-review"),
        ("medicine", "Medicine", "ClinicalTrials.gov", "Registry of clinical studies and results.", "https://clinicaltrials.gov/", "registry"),
        ("earth", "Earth science", "USGS", "Geology, hydrology, hazards, maps, and Earth-observation data.", "https://www.usgs.gov/", "database"),
        ("earth", "Earth science", "NOAA", "Ocean, atmosphere, weather, climate, and satellite data.", "https://www.noaa.gov/", "database"),
        ("space", "Astronomy", "NASA Science", "NASA science missions, data, and explanatory material.", "https://science.nasa.gov/", "database"),
        ("space", "Astronomy", "ESA", "European Space Agency missions and science data.", "https://www.esa.int/", "database"),
        ("space", "Astronomy", "NASA ADS", "Astrophysics literature and citation search.", "https://ui.adsabs.harvard.edu/", "paper-index"),
        ("math", "Mathematics", "arXiv mathematics", "Preprint archive for mathematics; not peer review.", "https://arxiv.org/archive/math", "preprint-index"),
        ("math", "Mathematics", "OEIS", "Integer-sequence encyclopedia with formulas, references, and programs.", "https://oeis.org/", "database"),
        ("math", "Mathematics", "MathWorld", "Mathematical reference with definitions, formulas, and references.", "https://mathworld.wolfram.com/", "reference"),
        ("math", "Mathematics", "Lean mathlib", "Formalized mathematics library for the Lean proof assistant.", "https://leanprover-community.github.io/mathlib4_docs/", "formal-library"),
        ("math", "Mathematics", "OpenAI Mathematics Manuscript Collection", "Catalog of manuscripts and Lean artifacts; some results are unformalized.", "https://github.com/openai/math", "manuscript-collection"),
        ("cs", "Computer science", "arXiv computer science", "Preprint archive for computer science; not peer review.", "https://arxiv.org/archive/cs", "preprint-index"),
        ("cs", "Computer science", "ACM Digital Library", "Computer-science papers, proceedings, and magazines.", "https://dl.acm.org/", "paper-index"),
        ("cs", "Computer science", "IEEE Xplore", "Engineering and computer-science papers and standards.", "https://ieeexplore.ieee.org/", "paper-index"),
        ("cs", "Computer science", "NIST", "Measurement standards, cybersecurity guidance, and reference data.", "https://www.nist.gov/", "standards"),
        ("cs", "Computer science", "NASA Technical Reports Server", "Aerospace and engineering technical reports.", "https://ntrs.nasa.gov/", "paper-index"),
        ("academia", "Academia", "OpenAlex", "Open catalog of scholarly works, authors, institutions, and citations.", "https://openalex.org/", "paper-index"),
        ("academia", "Academia", "Crossref", "DOI registration and scholarly metadata.", "https://www.crossref.org/", "paper-index"),
        ("academia", "Academia", "DOAJ", "Directory of open-access journals and articles.", "https://doaj.org/", "paper-index"),
        ("academia", "Academia", "Semantic Scholar", "AI-assisted scholarly search and citation graph.", "https://www.semanticscholar.org/", "paper-index"),
        ("academia", "Academia", "OpenStax", "Peer-reviewed open textbooks for university courses.", "https://openstax.org/", "textbook"),
        ("academia", "Academia", "MIT OpenCourseWare", "Free MIT course materials across science and engineering.", "https://ocw.mit.edu/", "courseware"),
        ("academia", "Academia", "OSSU", "Open Source Society University computer-science curriculum.", "https://ossu.dev/", "curriculum"),
        ("academia", "Academia", "Retraction Watch", "Database and reporting on retracted research.", "https://retractionwatch.com/", "research-integrity"),
        ("academia", "Academia", "PubPeer", "Post-publication discussion of research papers.", "https://pubpeer.com/", "research-integrity"),
        ("academia", "Academia", "Unpaywall", "Legal open-access copies of scholarly articles.", "https://unpaywall.org/", "open-access"),
        ("social", "Social science", "ICPSR", "Social-science data archive for research and teaching.", "https://www.icpsr.umich.edu/", "database"),
        ("social", "Social science", "World Bank Open Data", "Global development indicators and country data.", "https://data.worldbank.org/", "database"),
        ("social", "Social science", "Our World in Data", "Research-backed charts and data on global development.", "https://ourworldindata.org/", "database"),
        ("social", "Social science", "Pew Research Center", "Public-opinion and social-trend research.", "https://www.pewresearch.org/", "survey"),
        ("social", "Social science", "National Academies", "Independent scientific and medical consensus reports.", "https://www.nationalacademies.org/", "consensus"),
        ("patents", "Patents", "USPTO Patent Public Search", "Official U.S. patent search interface.", "https://ppubs.uspto.gov/pubwebapp/", "patent-index"),
        ("patents", "Patents", "Google Patents", "Patent search with full-text and family links.", "https://patents.google.com/", "patent-index"),
        ("patents", "Patents", "Espacenet", "European Patent Office worldwide patent search.", "https://worldwide.espacenet.com/", "patent-index"),
        ("patents", "Patents", "WIPO PATENTSCOPE", "World Intellectual Property Organization patent search.", "https://patentscope.wipo.int/", "patent-index"),
        ("patents", "Patents", "USPTO Open Data Portal", "USPTO bulk data, APIs, and patent datasets.", "https://data.uspto.gov/", "patent-data"),
    ]
    return [
        _pack_entry(
            "science", slug, kind, title, summary, url,
            field=field, license="See source",
            keywords=[field, kind, "science", "academic", "portal"],
            note="Portal or reference index. Check the linked source for current data and terms.",
        )
        for slug, field, title, summary, url, kind in rows
    ]


def paper_entries():
    rows = [
        ("planck-1901", "Physics", 1901, "On the law of distribution of energy in the normal spectrum", "Planck introduces energy quantization and the black-body radiation law.", "https://doi.org/10.1002/andp.19013090310"),
        ("einstein-photoelectric-1905", "Physics", 1905, "On a heuristic point of view concerning the production and transformation of light", "Einstein explains the photoelectric effect with light quanta.", "https://doi.org/10.1002/andp.19053220607"),
        ("einstein-brownian-1905", "Physics", 1905, "On the motion of small particles suspended in liquids at rest", "Einstein models Brownian motion and estimates Avogadro's number.", "https://doi.org/10.1002/andp.19053220806"),
        ("einstein-relativity-1905", "Physics", 1905, "On the electrodynamics of moving bodies", "Special relativity introduces the invariant speed of light and time dilation.", "https://doi.org/10.1002/andp.19053221004"),
        ("einstein-gr-1915", "Physics", 1915, "The field equations of gravitation", "Einstein presents the field equations of general relativity.", "https://doi.org/10.1002/andp.19163540702"),
        ("bohr-1913", "Physics", 1913, "On the constitution of atoms and molecules", "Bohr proposes quantized electron orbits and the hydrogen spectrum.", "https://doi.org/10.1080/14786441308634955"),
        ("schrodinger-1926", "Physics", 1926, "Quantization as an eigenvalue problem", "Schrodinger formulates wave mechanics.", "https://doi.org/10.1002/andp.19263840404"),
        ("heisenberg-1927", "Physics", 1927, "On the perceptual content of quantum theoretical kinematics and mechanics", "Heisenberg states the uncertainty principle.", "https://doi.org/10.1007/BF01397280"),
        ("dirac-1928", "Physics", 1928, "The quantum theory of the electron", "Dirac's equation predicts antimatter.", "https://doi.org/10.1098/rspa.1928.0023"),
        ("godel-1931", "Mathematics", 1931, "On formally undecidable propositions of Principia Mathematica and related systems", "Godel proves incompleteness for sufficiently expressive formal systems.", "https://doi.org/10.1007/BF01700692"),
        ("turing-1936", "Computer science", 1936, "On computable numbers, with an application to the Entscheidungsproblem", "Turing defines computability and the universal machine.", "https://doi.org/10.1112/plms/s2-42.1.230"),
        ("shannon-1948", "Computer science", 1948, "A mathematical theory of communication", "Shannon founds information theory.", "https://doi.org/10.1002/j.1538-7305.1948.tb01338.x"),
        ("nash-1950", "Mathematics", 1950, "Equilibrium points in n-person games", "Nash proves existence of equilibrium in finite games.", "https://doi.org/10.1073/pnas.36.1.48"),
        ("watson-crick-1953", "Biology", 1953, "Molecular structure of nucleic acids", "Watson and Crick propose the DNA double helix.", "https://doi.org/10.1038/171737a0"),
        ("bell-1964", "Physics", 1964, "On the Einstein Podolsky Rosen paradox", "Bell derives inequalities that test local hidden-variable theories.", "https://doi.org/10.1103/PhysicsPhysiqueFizika.1.195"),
        ("higgs-1964", "Physics", 1964, "Broken symmetries and the masses of gauge bosons", "Higgs describes the mechanism behind gauge-boson masses.", "https://doi.org/10.1103/PhysRevLett.13.508"),
        ("crick-1970", "Biology", 1970, "Central dogma of molecular biology", "Crick states the flow of sequence information.", "https://doi.org/10.1038/227561a0"),
        ("diffie-hellman-1976", "Computer science", 1976, "New directions in cryptography", "Diffie and Hellman introduce public-key cryptography.", "https://doi.org/10.1109/TIT.1976.1055638"),
        ("sanger-1977", "Biology", 1977, "DNA sequencing with chain-terminating inhibitors", "Sanger introduces a widely used sequencing method.", "https://doi.org/10.1073/pnas.74.12.5463"),
        ("rsa-1978", "Computer science", 1978, "A method for obtaining digital signatures and public-key cryptosystems", "RSA introduces practical public-key encryption and signatures.", "https://doi.org/10.1145/359340.359342"),
        ("aspect-1982", "Physics", 1982, "Experimental test of Bell's inequalities using time-varying analyzers", "Aspect and collaborators test Bell inequalities with photon pairs.", "https://doi.org/10.1103/PhysRevLett.49.91"),
        ("backprop-1986", "Computer science", 1986, "Learning representations by back-propagating errors", "Rumelhart, Hinton, and Williams popularize backpropagation.", "https://doi.org/10.1038/323533a0"),
        ("wiles-1995", "Mathematics", 1995, "Modular elliptic curves and Fermat's Last Theorem", "Wiles proves Fermat's Last Theorem for semistable elliptic curves.", "https://doi.org/10.2307/2118559"),
        ("svm-1995", "Computer science", 1995, "Support-vector networks", "Cortes and Vapnik introduce support-vector machines.", "https://doi.org/10.1007/BF00994018"),
        ("pagerank-1999", "Computer science", 1999, "The PageRank citation ranking", "Page and Brin describe the PageRank ranking method.", "https://doi.org/10.1016/S0169-7552(98)00110-X"),
        ("human-genome-2001", "Biology", 2001, "Initial sequencing and analysis of the human genome", "The Human Genome Project publishes a draft human genome.", "https://doi.org/10.1038/35057062"),
        ("perelman-2002", "Mathematics", 2002, "The entropy formula for the Ricci flow and its geometric applications", "Perelman's work leads to a proof of the Poincare conjecture.", "https://arxiv.org/abs/math/0211159"),
        ("crispr-2012", "Biology", 2012, "A programmable dual-RNA-guided DNA endonuclease in adaptive bacterial immunity", "Jinek et al. demonstrate programmable CRISPR-Cas9 cleavage.", "https://doi.org/10.1126/science.1225829"),
        ("alexnet-2012", "Computer science", 2012, "ImageNet classification with deep convolutional neural networks", "AlexNet drives the modern deep-learning era in vision.", "https://doi.org/10.1145/3065386"),
        ("gan-2014", "Computer science", 2014, "Generative adversarial nets", "Goodfellow et al. introduce generative adversarial networks.", "https://arxiv.org/abs/1406.2661"),
        ("alphago-2016", "Computer science", 2016, "Mastering the game of Go with deep neural networks and tree search", "AlphaGo combines deep learning with Monte Carlo tree search.", "https://doi.org/10.1038/nature16961"),
        ("gw150914-2016", "Physics", 2016, "Observation of gravitational waves from a binary black hole merger", "LIGO reports the first direct detection of gravitational waves.", "https://doi.org/10.1103/PhysRevLett.116.061102"),
        ("resnet-2016", "Computer science", 2016, "Deep residual learning for image recognition", "ResNet introduces residual connections for very deep networks.", "https://doi.org/10.1109/CVPR.2016.90"),
        ("transformer-2017", "Computer science", 2017, "Attention is all you need", "The Transformer replaces recurrence with self-attention.", "https://arxiv.org/abs/1706.03762"),
        ("bert-2019", "Computer science", 2019, "BERT: Pre-training of deep bidirectional transformers", "BERT popularizes masked-language-model pretraining.", "https://arxiv.org/abs/1810.04805"),
        ("gpt3-2020", "Computer science", 2020, "Language models are few-shot learners", "GPT-3 shows strong few-shot performance at scale.", "https://arxiv.org/abs/2005.14165"),
        ("alphafold-2021", "Biology", 2021, "Highly accurate protein structure prediction with AlphaFold", "AlphaFold2 predicts protein structures with high accuracy.", "https://doi.org/10.1038/s41586-021-03819-2"),
        ("mrna-2005", "Biology", 2005, "Suppression of RNA recognition by Toll-like receptors", "Kariko and Weissman show modified nucleosides reduce innate immune activation.", "https://doi.org/10.1016/j.immuni.2005.06.008"),
        ("bitcoin-2008", "Computer science", 2008, "Bitcoin: A peer-to-peer electronic cash system", "Nakamoto describes a proof-of-work electronic cash system.", "https://bitcoin.org/bitcoin.pdf"),
        ("www-1989", "Computer science", 1989, "Information management: A proposal", "Berners-Lee proposes the World Wide Web.", "https://www.w3.org/History/1989/proposal.html"),
    ]
    return [
        _pack_entry(
            "papers", slug, "paper", title, summary, url,
            field=field, year=year,
            keywords=[field, "paper", "landmark paper", slug],
            license="See publisher",
            note="Landmark-paper index. Metadata and links only; check the publisher for the full text and license.",
        )
        for slug, field, year, title, summary, url in rows
    ]


def patent_entries():
    rows = [
        ("us174465", "US174465A", 1876, "Telephone", "Alexander Graham Bell's telephone patent.", "https://patents.google.com/patent/US174465A/en"),
        ("us223898", "US223898A", 1880, "Electric lamp", "Thomas Edison's incandescent electric lamp patent.", "https://patents.google.com/patent/US223898A/en"),
        ("us821393", "US821393A", 1906, "Flying machine", "The Wright brothers' flying-machine patent.", "https://patents.google.com/patent/US821393A/en"),
        ("us2524035", "US2524035A", 1950, "Three-electrode circuit element utilizing semiconductive materials", "The Bell Labs transistor patent.", "https://patents.google.com/patent/US2524035A/en"),
        ("us2668661", "US2668661A", 1954, "Complex computer", "An early electronic computer patent.", "https://patents.google.com/patent/US2668661A/en"),
        ("us2708722", "US2708722A", 1955, "Magnetic memory", "An early magnetic-core memory patent.", "https://patents.google.com/patent/US2708722A/en"),
        ("us2981877", "US2981877A", 1961, "Semiconductor device-and-lead structure", "Robert Noyce's integrated-circuit patent.", "https://patents.google.com/patent/US2981877A/en"),
        ("us3353115", "US3353115A", 1967, "Ruby laser systems", "Theodore Maiman's ruby-laser patent.", "https://patents.google.com/patent/US3353115A/en"),
        ("us6285999", "US6285999B1", 2001, "Method for node ranking in a linked database", "The PageRank patent; check current legal status.", "https://patents.google.com/patent/US6285999B1/en"),
    ]
    portals = [
        ("uspto", "USPTO Patent Public Search", "Official U.S. patent search.", "https://ppubs.uspto.gov/pubwebapp/"),
        ("google", "Google Patents", "Patent search with full-text and family links.", "https://patents.google.com/"),
        ("espacenet", "Espacenet", "European Patent Office worldwide search.", "https://worldwide.espacenet.com/"),
        ("wipo", "WIPO PATENTSCOPE", "World Intellectual Property Organization search.", "https://patentscope.wipo.int/"),
        ("uspto-data", "USPTO Open Data Portal", "USPTO bulk data and APIs.", "https://data.uspto.gov/"),
    ]
    entries = [
        _pack_entry(
            "patents", slug, "patent", title, summary, url,
            patent_id=patent_id, year=year,
            keywords=[patent_id, "patent", slug],
            license="Public patent document",
            note="Patent claims are not independent scientific validation. Check the current legal status before relying on a patent.",
        )
        for slug, patent_id, year, title, summary, url in rows
    ]
    entries.extend(
        _pack_entry(
            "patents", slug, "patent-index", title, summary, url,
            license="See source",
            note="Patent search portal. Check jurisdiction, status, and terms.",
        )
        for slug, title, summary, url in portals
    )
    return entries


def pseudoscience_entries():
    rows = [
        ("astrology", "Astrology", "Claims that celestial positions predict personality or events. Controlled tests do not support predictive power beyond chance.", "https://spaceplace.nasa.gov/astrology/en/", ["astrology", "horoscope", "zodiac"]),
        ("alchemy", "Alchemy", "Historical precursor to chemistry. Its transmutation and elixir claims are not validated chemistry.", "https://www.sciencehistory.org/", ["alchemy", "transmutation", "philosopher's stone"]),
        ("flat-earth", "Flat Earth", "Claims Earth is flat. Geodesy, satellite imaging, navigation, and gravity measurements show a roughly spherical Earth.", "https://earthobservatory.nasa.gov/", ["flat earth", "geodesy", "horizon"]),
        ("homeopathy", "Homeopathy", "Claims highly diluted substances treat illness. Systematic reviews find effects no better than placebo.", "https://www.nccih.nih.gov/health/homeopathy", ["homeopathy", "potentization", "dilution"]),
        ("quantum-healing", "Quantum healing", "Uses quantum terminology for health claims without a testable quantum mechanism or clinical evidence.", "https://www.nccih.nih.gov/health", ["quantum healing", "quantum medicine", "biofield"]),
        ("perpetual-motion", "Perpetual motion and free energy", "Claims machines produce more energy than they consume. This conflicts with thermodynamics and has no verified working device.", "https://www.nist.gov/", ["perpetual motion", "free energy", "over-unity", "zero point"]),
        ("water-memory", "Water memory", "Claims water retains a memory of solutes after extreme dilution. The original claim was not replicated and conflicts with physical chemistry.", "https://doi.org/10.1038/333816a0", ["water memory", "benveniste", "dilution"]),
        ("biofield", "Biofield and aura", "Claims a detectable life-energy field. No reproducible physical measurement establishes such a field.", "https://www.nccih.nih.gov/health", ["biofield", "aura", "life energy", "chakra"]),
        ("detox", "Detox and cleanse claims", "Claims products remove unspecified toxins. The body already clears most substances; marketing claims often lack evidence.", "https://www.nccih.nih.gov/health/detoxes-and-cleanses", ["detox", "cleanse", "toxins"]),
        ("crystal-healing", "Crystal healing", "Claims crystals transmit or store healing energy. No reliable evidence supports clinical effects.", "https://www.nccih.nih.gov/health", ["crystal healing", "crystals", "energy healing"]),
        ("dowsing", "Dowsing", "Claims rods or pendulums detect water, minerals, or objects. Controlled tests do not support detection better than chance.", "https://www.usgs.gov/", ["dowsing", "divining rod", "pendulum"]),
        ("ancient-aliens", "Ancient aliens", "Claims ancient monuments require extraterrestrial builders. Archaeology and history explain them without alien intervention.", "https://www.nationalacademies.org/", ["ancient aliens", "aliens", "pyramids"]),
        ("5g-health", "5G health claims", "Claims 5G causes disease or immune harm. Reviews find no established mechanism at exposure levels within guidelines.", "https://www.who.int/news-room/fact-sheets/detail/5g-mobile-networks-and-health", ["5g", "radiation", "emf"]),
        ("vaccine-autism", "Vaccine-autism claim", "Claims vaccines cause autism. Large epidemiological studies and reviews find no causal link; the original paper was retracted.", "https://www.cdc.gov/vaccinesafety/", ["vaccine", "autism", "mmr"]),
        ("creationism", "Creationism as science", "Presents religious creation accounts as empirical science. It is a belief position, not a testable scientific theory.", "https://www.nationalacademies.org/", ["creationism", "intelligent design", "evolution"]),
        ("phrenology", "Phrenology", "Claims skull shape predicts personality and ability. It is a historical pseudoscience with no valid basis.", "https://www.sciencehistory.org/", ["phrenology", "skull", "bumpology"]),
        ("graphology", "Graphology", "Claims handwriting reveals personality or job performance. Controlled studies find little valid predictive power.", "https://www.apa.org/", ["graphology", "handwriting", "personality"]),
        ("polywater", "Polywater", "A 1960s claim of a stable polymerized form of water. It was traced to contamination and not reproduced.", "https://en.wikipedia.org/wiki/Polywater", ["polywater", "anomalous water"]),
        ("n-rays", "N-rays", "A 1903 claim of a new radiation. The effect vanished under controlled conditions and is a classic case of observer error.", "https://en.wikipedia.org/wiki/N-ray", ["n-rays", "blondlot", "radiation"]),
        ("cold-fusion", "Cold fusion", "A contested claim of nuclear fusion at room temperature. Most replication attempts failed; no accepted mechanism or commercial device exists.", "https://www.energy.gov/", ["cold fusion", "fusion", "palladium"]),
        ("emdrive", "EMDrive", "A contested thruster claim that appears to violate momentum conservation. Independent tests have not established thrust.", "https://www.nasa.gov/", ["emdrive", "reactionless drive", "thruster"]),
        ("facilitated-communication", "Facilitated communication", "A technique claiming to help nonspeaking people communicate. Controlled studies show the facilitator often authors the messages.", "https://www.asha.org/", ["facilitated communication", "fc", "disability"]),
        ("colloidal-silver", "Colloidal silver", "Marketed as a cure-all. It has no established benefit for most conditions and can cause irreversible skin discoloration.", "https://www.nccih.nih.gov/health/colloidal-silver", ["colloidal silver", "silver", "antibiotic"]),
        ("ear-candling", "Ear candling", "Claims a candle removes earwax or toxins. It is ineffective and can cause injury.", "https://www.nccih.nih.gov/health", ["ear candling", "earwax", "candle"]),
        ("conversion-therapy", "Conversion therapy", "Attempts to change sexual orientation or gender identity. Major health bodies oppose it as ineffective and harmful.", "https://www.apa.org/", ["conversion therapy", "reparative therapy"]),
    ]
    return [
        _pack_entry(
            "pseudoscience", slug, "pseudoscience", title, summary, url,
            status="pseudoscience or rejected claim",
            keywords=keywords,
            boundary=(
                "This entry records a claim and its scientific status; it is not a "
                "medical recommendation. Some topics are historical errors or "
                "contested claims rather than settled pseudoscience. Check the "
                "linked source and current consensus."
            ),
            license="See source",
        )
        for slug, title, summary, url, keywords in rows
    ]
