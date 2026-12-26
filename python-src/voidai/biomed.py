"""Bounded biomedical reference for blood, DNA, viruses, disease, and cures.

Educational reference only. Not diagnosis, prescription, dosing, a cure claim,
or a wet-lab protocol. No pathogen, toxin, virulence, or weaponisation help.
"""

from __future__ import annotations

import re

DISCLOSURE = (
    "Bounded biomedical reference. It explains mechanisms, evidence classes, "
    "and treatment categories. It is not diagnosis, prescription, dosing, a "
    "cure claim, or a laboratory protocol. A qualified clinician decides care."
)

BOUNDARY = (
    "No pathogen, toxin, virulence, or weaponisation instructions. No synthesis "
    "route for controlled chemicals. No claim that a symbolic layer can diagnose "
    "or cure disease."
)

CLAIMS = ("science", "medicine", "research", "public-health", "boundary")


def _tokens(value):
    return re.findall(r"[a-z0-9]+", value.lower())


def _e(identifier, domain, title, claim, summary, facts, boundary, url):
    return {
        "id": identifier,
        "domain": domain,
        "title": title,
        "claim": claim,
        "summary": summary,
        "facts": list(facts),
        "boundary": boundary,
        "url": url,
        "keywords": tuple(_tokens(title + " " + summary + " " + " ".join(facts))),
    }


ENTRIES = (
    _e("blood-components", "blood", "Blood components", "science",
       "Blood transports oxygen, nutrients, hormones, heat, and immune cells, and removes carbon dioxide and waste.",
       ("Plasma is mostly water with proteins, electrolytes, and nutrients.",
        "Red blood cells carry oxygen using hemoglobin.",
        "White blood cells mediate innate and adaptive immunity.",
        "Platelets and clotting factors limit blood loss."),
       "Blood counts and tests are clinical measurements, not symbolic state.",
       "https://en.wikipedia.org/wiki/Blood"),
    _e("hemoglobin", "blood", "Hemoglobin and oxygen transport", "science",
       "Hemoglobin is a tetramer with heme groups that bind oxygen cooperatively.",
       ("Each heme holds one Fe2+ ion that binds one O2 molecule.",
        "Cooperative binding produces a sigmoid oxygen-dissociation curve.",
        "Carbon monoxide binds heme much more strongly than oxygen.",
        "Fetal hemoglobin has a higher oxygen affinity than adult hemoglobin."),
       "This is physiology, not a treatment plan for anemia or poisoning.",
       "https://en.wikipedia.org/wiki/Hemoglobin"),
    _e("dna-central-dogma", "dna", "DNA, RNA, and the central dogma", "science",
       "DNA stores sequence information; transcription makes RNA; translation makes protein.",
       ("DNA replication is semi-conservative.",
        "RNA polymerase makes mRNA from a DNA template.",
        "Ribosomes read codons with transfer RNA.",
        "Mutations can be silent, missense, nonsense, or frameshift."),
       "Sequence tools are reference calculations, not clinical genetic diagnosis.",
       "https://en.wikipedia.org/wiki/Central_dogma_of_molecular_biology"),
    _e("dna-repair", "dna", "DNA repair", "science",
       "Cells repair DNA damage through mismatch, base-excision, nucleotide-excision, and double-strand-break repair.",
       ("Mismatch repair corrects replication errors.",
        "Base excision repair removes small damaged bases.",
        "Nucleotide excision repair removes bulky lesions such as UV damage.",
        "Homologous recombination and non-homologous end joining repair double-strand breaks."),
       "Repair defects can raise cancer risk; testing and counselling are clinical.",
       "https://en.wikipedia.org/wiki/DNA_repair"),
    _e("virus-structure", "viruses", "Virus structure and replication", "science",
       "Viruses are obligate intracellular parasites with a genome packaged in protein and sometimes a lipid envelope.",
       ("Genomes can be DNA or RNA, single- or double-stranded, and segmented or non-segmented.",
        "Attachment, entry, replication, assembly, and release are the usual stages.",
        "Enveloped viruses often enter by membrane fusion or endocytosis.",
        "Viruses are not cells and do not replicate without a host."),
       "Replication is explained at a high level, not as lab instructions.",
       "https://en.wikipedia.org/wiki/Virus"),
    _e("influenza", "viruses", "Influenza", "medicine",
       "Influenza is a segmented RNA virus that causes seasonal respiratory illness and can reassort.",
       ("Influenza A and B cause seasonal epidemics; A also has animal reservoirs.",
        "Hemagglutinin and neuraminidase are major surface antigens.",
        "Vaccines are updated for circulating strains.",
        "Antiviral classes include neuraminidase inhibitors and polymerase inhibitors."),
       "Not diagnosis or dosing. Severe breathing difficulty needs urgent care.",
       "https://en.wikipedia.org/wiki/Influenza"),
    _e("sars-cov-2", "viruses", "SARS-CoV-2 and COVID-19", "medicine",
       "SARS-CoV-2 is an enveloped RNA virus that binds ACE2 and causes COVID-19.",
       ("Spike protein binds ACE2 on host cells.",
        "Transmission is mainly by respiratory aerosols and droplets.",
        "Vaccines reduce severe disease and death.",
        "Antivirals and monoclonal antibodies are selected by clinicians and variant context."),
       "Not diagnosis, prescription, or a cure claim.",
       "https://en.wikipedia.org/wiki/COVID-19"),
    _e("hiv", "viruses", "HIV and antiretroviral therapy", "medicine",
       "HIV infects CD4 T cells and, without treatment, can progress to AIDS.",
       ("gp120 binds CD4 and a coreceptor; gp41 drives fusion.",
        "Reverse transcriptase converts RNA to DNA, which integrase inserts into the host genome.",
        "Combination antiretroviral therapy suppresses viral load.",
        "Suppressed HIV is not transmitted sexually, but treatment is lifelong."),
       "Not diagnosis or dosing. HIV testing and care are clinical.",
       "https://en.wikipedia.org/wiki/HIV"),
    _e("hepatitis-b", "viruses", "Hepatitis B", "medicine",
       "Hepatitis B is a DNA virus transmitted by blood and body fluids; chronic infection can cause cirrhosis and liver cancer.",
       ("A vaccine prevents infection.",
        "Antiviral classes include nucleos(t)ide analogues.",
        "Chronic infection needs monitoring for liver disease.",
        "Pregnancy and needle exposure have specific prevention pathways."),
       "Not diagnosis or dosing; liver care is clinical.",
       "https://en.wikipedia.org/wiki/Hepatitis_B"),
    _e("hepatitis-c", "viruses", "Hepatitis C", "medicine",
       "Hepatitis C is an RNA virus transmitted mainly by blood; direct-acting antivirals can cure most infections.",
       ("Sustained virological response means the virus is undetectable after treatment.",
        "Direct-acting antivirals target protease, polymerase, or NS5A.",
        "Cure does not create immunity; reinfection is possible.",
        "Liver fibrosis may persist after cure and needs follow-up."),
       "Cure here means clinical cure of the infection, not a universal cure claim.",
       "https://en.wikipedia.org/wiki/Hepatitis_C"),
    _e("hpv", "viruses", "Human papillomavirus", "medicine",
       "HPV is a DNA virus spread by skin contact; some types cause cancers.",
       ("Vaccines prevent the main cancer-causing types.",
        "Most infections clear without treatment.",
        "Screening detects cervical precancer.",
        "Lesions are treated by clinical procedures, not by symbolic methods."),
       "Not diagnosis or a cure claim; screening is clinical.",
       "https://en.wikipedia.org/wiki/Human_papillomavirus_infection"),
    _e("tuberculosis", "diseases", "Tuberculosis", "medicine",
       "Tuberculosis is a bacterial infection, usually of the lungs, caused by Mycobacterium tuberculosis.",
       ("It spreads by airborne droplets from people with active lung disease.",
        "Latent infection is not active disease.",
        "Treatment uses multi-drug regimens because resistance emerges easily.",
        "Drug-resistant TB needs specialised regimens."),
       "Not diagnosis or dosing. Persistent cough, fever, and weight loss need clinical review.",
       "https://en.wikipedia.org/wiki/Tuberculosis"),
    _e("malaria", "diseases", "Malaria", "medicine",
       "Malaria is caused by Plasmodium parasites transmitted by Anopheles mosquitoes.",
       ("Fever, chills, and anemia are common.",
        "Species and resistance determine treatment choice.",
        "Bed nets and vector control reduce transmission.",
        "Severe malaria is a medical emergency."),
       "Not diagnosis or dosing; fever after travel needs urgent assessment.",
       "https://en.wikipedia.org/wiki/Malaria"),
    _e("diabetes", "diseases", "Diabetes", "medicine",
       "Diabetes is a group of metabolic disorders marked by high blood glucose.",
       ("Type 1 is autoimmune beta-cell loss.",
        "Type 2 involves insulin resistance and relative insulin deficiency.",
        "Monitoring, diet, activity, and medication reduce complications.",
        "Hypoglycemia and diabetic ketoacidosis are emergencies."),
       "Not diagnosis, dosing, or a cure claim.",
       "https://en.wikipedia.org/wiki/Diabetes"),
    _e("hypertension", "diseases", "Hypertension", "medicine",
       "Hypertension is persistently high arterial blood pressure and a major stroke and heart-disease risk factor.",
       ("It often has no symptoms.",
        "Diagnosis uses repeated measurements.",
        "Lifestyle and medication classes lower risk.",
        "Very high pressure with symptoms is an emergency."),
       "Not diagnosis or dosing; blood pressure care is clinical.",
       "https://en.wikipedia.org/wiki/Hypertension"),
    _e("cancer-basics", "diseases", "Cancer basics", "medicine",
       "Cancer is uncontrolled cell growth driven by accumulated genetic and epigenetic changes.",
       ("Cancers are classified by tissue and molecular features.",
        "Treatment can include surgery, radiation, chemotherapy, targeted therapy, and immunotherapy.",
        "Screening aims to find some cancers earlier.",
        "Not every cancer has a cure; many are controlled for years."),
       "No universal cure claim. Treatment decisions are clinical.",
       "https://en.wikipedia.org/wiki/Cancer"),
    _e("antibiotics", "cures", "Antibiotics and resistance", "medicine",
       "Antibiotics treat bacterial infections, not viral infections.",
       ("Classes include beta-lactams, macrolides, tetracyclines, aminoglycosides, and fluoroquinolones.",
        "Resistance can arise by mutation or horizontal gene transfer.",
        "Appropriate use and infection control slow resistance.",
        "Antibiotic choice depends on the organism, site, and susceptibility."),
       "Not a prescribing guide or a synthesis route.",
       "https://en.wikipedia.org/wiki/Antibiotic"),
    _e("antivirals", "cures", "Antiviral classes", "medicine",
       "Antivirals target viral entry, replication, assembly, or release.",
       ("Examples include polymerase inhibitors, protease inhibitors, integrase inhibitors, and neuraminidase inhibitors.",
        "Resistance can emerge rapidly because viral replication is error-prone.",
        "Combination therapy is common for HIV and hepatitis C.",
        "Antivirals are not interchangeable across viruses."),
       "Not diagnosis, dosing, or a synthesis route.",
       "https://en.wikipedia.org/wiki/Antiviral_drug"),
    _e("vaccines", "cures", "Vaccines", "public-health",
       "Vaccines train adaptive immunity to recognise a pathogen or antigen.",
       ("Platforms include inactivated, live-attenuated, subunit, viral-vector, and mRNA vaccines.",
        "Adjuvants can strengthen the immune response.",
        "Vaccines reduce disease and transmission depending on the pathogen.",
        "Adverse events are monitored through pharmacovigilance."),
       "Not a personal medical recommendation or a guarantee of immunity.",
       "https://en.wikipedia.org/wiki/Vaccine"),
    _e("monoclonal-antibodies", "cures", "Monoclonal antibodies", "medicine",
       "Monoclonal antibodies bind one epitope and can block signalling, mark cells for immunity, or deliver payloads.",
       ("They are used in cancer, autoimmune disease, infection, and migraine.",
        "Humanisation reduces immune reactions.",
        "Engineered formats include antibody-drug conjugates and bispecifics.",
        "Cost, infusion, and immunogenicity limit use."),
       "Not diagnosis or a prescribing guide.",
       "https://en.wikipedia.org/wiki/Monoclonal_antibody"),
    _e("gene-therapy", "cures", "Gene therapy and gene editing", "research",
       "Gene therapy adds, replaces, or edits genetic material to treat disease.",
       ("Viral and non-viral vectors deliver cargo.",
        "CRISPR-Cas9 makes targeted double-strand breaks.",
        "Base and prime editing change DNA without a double-strand break.",
        "Approved therapies are narrow and long-term follow-up matters."),
       "Experimental and approved uses are disease-specific; no DIY protocols.",
       "https://en.wikipedia.org/wiki/Gene_therapy"),
    _e("drug-discovery", "discovery", "Drug discovery pipeline", "research",
       "Drug discovery moves from target identification through assays, lead optimisation, preclinical safety, and clinical trials.",
       ("Target validation asks whether modulating a molecule changes disease.",
        "High-throughput screening and structure-based design find hits.",
        "Lead optimisation balances potency, selectivity, ADMET, and safety.",
        "Most candidates fail; success rates are low."),
       "Research process only; no synthesis route for controlled or dangerous compounds.",
       "https://en.wikipedia.org/wiki/Drug_discovery"),
    _e("clinical-trials", "discovery", "Clinical trials", "research",
       "Clinical trials test interventions in phases with increasing evidence and scale.",
       ("Phase 1 studies safety and dosing in a small group.",
        "Phase 2 studies efficacy and side effects.",
        "Phase 3 compares against standard care in larger groups.",
        "Randomisation and blinding reduce bias."),
       "A trial result is evidence for a population, not a personal prescription.",
       "https://en.wikipedia.org/wiki/Clinical_trial"),
    _e("lab-safety", "chemistry", "Laboratory safety", "boundary",
       "Laboratory work requires risk assessment, engineering controls, PPE, and waste rules.",
       ("Read the safety data sheet before handling a chemical.",
        "Use a fume hood for volatile or toxic materials.",
        "Separate incompatible reagents and label every container.",
        "Know spill, exposure, and emergency procedures."),
       "No synthesis instructions, quantities, or improvised equipment.",
       "https://en.wikipedia.org/wiki/Laboratory_safety"),
    _e("cure-boundary", "boundary", "What a cure claim means", "boundary",
       "A cure removes or permanently controls a disease; many diseases have treatments but no established cure.",
       ("Evidence levels range from case reports to randomised trials and systematic reviews.",
        "A mechanism is not a cure.",
        "A preprint is not a clinical recommendation.",
        "Symbolic coherence, voxels, and energy are not medical measurements."),
       "No product here can diagnose, treat, or cure disease.",
       "https://en.wikipedia.org/wiki/Cure"),
)


def entries():
    return ENTRIES


def domains():
    return sorted({item["domain"] for item in ENTRIES})


def get(identifier):
    key = (identifier or "").strip().lower()
    for item in ENTRIES:
        if item["id"] == key:
            return item
    return None


def lookup(query, limit=5, min_score=1):
    words = set(_tokens(query))
    scored = []
    for item in ENTRIES:
        score = len(words & set(item["keywords"]))
        if score >= min_score:
            scored.append((score, item["id"], item))
    scored.sort(key=lambda row: (-row[0], row[1]))
    return [dict(item, score=score) for score, _, item in scored[:limit]]


def text(query=""):
    if query.strip():
        rows = lookup(query)
        if not rows:
            return "No local biomedical entry matched %r.\n%s" % (query, DISCLOSURE)
        lines = []
        for item in rows:
            lines.append("%s [%s] (%s)" % (item["title"], item["domain"], item["claim"]))
            lines.append("  " + item["summary"])
            for fact in item["facts"]:
                lines.append("  - " + fact)
            lines.append("  boundary: " + item["boundary"])
            lines.append("  " + item["url"])
        lines.append(DISCLOSURE)
        return "\n".join(lines)
    lines = ["VOIDAI BIOMED", "- entries: %d" % len(ENTRIES),
             "- domains: " + ", ".join(domains())]
    for item in ENTRIES:
        lines.append("  %-24s %s" % (item["id"], item["title"]))
    lines.append(DISCLOSURE)
    return "\n".join(lines)


def context(query, limit=2):
    rows = lookup(query, limit=limit, min_score=2)
    if not rows:
        return ""
    lines = ["[BIOMED]"]
    for item in rows:
        lines.append("%s: %s" % (item["title"], item["summary"]))
    lines.append("Reference only; not diagnosis or dosing.")
    return "\n".join(lines)[:1200]


def audit():
    ids = [item["id"] for item in ENTRIES]
    duplicate = sorted({item for item in ids if ids.count(item) > 1})
    invalid = [
        item["id"] for item in ENTRIES
        if not item["summary"].strip() or item["claim"] not in CLAIMS
        or not str(item["url"]).startswith("https://")
    ]
    return {
        "ok": not duplicate and not invalid,
        "count": len(ENTRIES),
        "domains": domains(),
        "duplicate": duplicate,
        "invalid": invalid,
        "disclosure": DISCLOSURE,
        "boundary": BOUNDARY,
    }
