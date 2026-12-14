"""Bounded health, disability, treatment, and science-frontier index.

This is a reference map, not a medical encyclopedia, diagnosis, prescription,
or treatment plan. It names what is generally known, what is open, what care
usually involves, and where the evidence is limited.
"""

from __future__ import annotations

from typing import Any

VERSION = "1.0.0"

DISCLOSURE = (
    "Bounded health and science reference index. Not medical advice, diagnosis, "
    "prescription, or a treatment plan. Not all medicine or science is included. "
    "For personal symptoms or treatment decisions, consult a qualified clinician."
)

MEDICAL_TOPICS: tuple[dict[str, str], ...] = (
    {"name": "Cardiovascular disease", "known": "Heart attack, stroke, heart failure, and arrhythmia are major causes of death and disability.", "open": "Why plaques rupture in some people and not others, and how to reverse advanced disease.", "care": "Prevention, blood-pressure and lipid management, procedures, surgery, and rehabilitation; a clinician chooses.", "boundary": "Reference only; not diagnosis or treatment advice."},
    {"name": "Stroke", "known": "Blocked or burst blood vessels injure brain tissue; time to treatment matters.", "open": "Better neuroprotection, repair, and recovery for chronic deficits.", "care": "Emergency assessment, clot-dissolving or clot-retrieval where appropriate, rehabilitation, and secondary prevention.", "boundary": "Emergency symptoms need urgent local care, not a chat answer."},
    {"name": "Diabetes", "known": "Type 1, type 2, and gestational diabetes involve insulin action or production problems.", "open": "Cures, beta-cell replacement, and prevention that lasts.", "care": "Monitoring, nutrition, activity, medication, foot and eye checks, and complication screening.", "boundary": "Reference only; doses and targets are clinical decisions."},
    {"name": "Chronic respiratory disease", "known": "Asthma, COPD, and interstitial lung disease narrow or damage airways and lung tissue.", "open": "Reversing fibrosis, curing COPD, and predicting exacerbations.", "care": "Inhalers, pulmonary rehabilitation, oxygen where indicated, and trigger control.", "boundary": "Reference only; not a prescription."},
    {"name": "Cancer", "known": "Cancer is many diseases driven by uncontrolled cell growth; some are curable, many are not.", "open": "Universal cures, early detection for every cancer, and resistance-proof therapy.", "care": "Surgery, radiation, chemotherapy, targeted therapy, immunotherapy, and palliative care.", "boundary": "No universal cancer cure is claimed; treatment depends on type and stage."},
    {"name": "Infectious disease", "known": "Pathogens cause infection; prevention, antimicrobials, and immune responses matter.", "open": "Universal vaccines, broad-spectrum antivirals, and resistance-proof antibiotics.", "care": "Hygiene, vaccination, antimicrobials when indicated, isolation, and supportive care.", "boundary": "Reference only; not a diagnosis or antimicrobial recommendation."},
    {"name": "HIV", "known": "Antiretroviral therapy suppresses HIV and prevents transmission.", "open": "A general cure and a preventive vaccine.", "care": "Testing, antiretroviral therapy, prevention, and monitoring.", "boundary": "No general HIV cure is claimed."},
    {"name": "Tuberculosis", "known": "TB is an airborne bacterial infection; drug-resistant forms need longer treatment.", "open": "Shorter cures, better vaccines, and resistance-proof regimens.", "care": "Multi-drug regimens, ventilation, screening, and adherence support.", "boundary": "Reference only; regimens are clinical decisions."},
    {"name": "Malaria", "known": "Plasmodium parasites cause malaria through mosquito bites.", "open": "Highly effective vaccines, resistance management, and eradication.", "care": "Prevention, rapid testing, antimalarials, and mosquito control.", "boundary": "Reference only; not a travel or treatment prescription."},
    {"name": "Mental health", "known": "Depression, anxiety, psychosis, trauma, and substance use are common and treatable.", "open": "Why treatments work for some people and not others, and how to scale care.", "care": "Psychotherapy, medication, social support, crisis care, and rehabilitation.", "boundary": "Not a diagnosis; crisis symptoms need local emergency support."},
    {"name": "Neurodegeneration", "known": "Alzheimer's, Parkinson's, ALS, and related diseases involve progressive neuron loss.", "open": "Disease-modifying treatment and reliable early detection.", "care": "Symptom management, rehabilitation, caregiver support, and research participation.", "boundary": "No cure is claimed for these diseases."},
    {"name": "Epilepsy", "known": "Recurrent seizures reflect abnormal brain electrical activity.", "open": "Prevention, cure, and seizure prediction for drug-resistant epilepsy.", "care": "Medication, surgery, devices, diet therapy, and safety planning.", "boundary": "Reference only; not a seizure treatment plan."},
    {"name": "Autoimmune disease", "known": "The immune system can attack the body; examples include lupus, rheumatoid arthritis, and MS.", "open": "Antigen-specific tolerance without broad immunosuppression.", "care": "Immunomodulation, rehabilitation, and monitoring for infection and organ damage.", "boundary": "Reference only; not a prescription."},
    {"name": "Chronic kidney disease", "known": "Kidney function can decline slowly; diabetes and hypertension are common drivers.", "open": "Reversal, better dialysis, and durable transplant alternatives.", "care": "Blood-pressure control, diet, medication, dialysis, and transplant.", "boundary": "Reference only; not a treatment plan."},
    {"name": "Liver disease", "known": "Fatty liver, viral hepatitis, alcohol-related disease, and cirrhosis can progress to failure.", "open": "Reversing fibrosis and growing replacement liver tissue.", "care": "Cause-specific treatment, monitoring, transplantation, and complication care.", "boundary": "Reference only; not a prescription."},
    {"name": "Musculoskeletal disease", "known": "Arthritis, osteoporosis, back pain, and injury affect movement and independence.", "open": "Cartilage regeneration and durable joint replacement.", "care": "Exercise, physical therapy, medication, surgery, and assistive devices.", "boundary": "Reference only; not a rehabilitation plan."},
    {"name": "Rare and genetic disease", "known": "Thousands of rare diseases are individually uncommon but collectively significant.", "open": "Diagnosis for the undiagnosed and treatment for most rare diseases.", "care": "Genetic evaluation, specialist care, supportive therapy, and research.", "boundary": "Reference only; not a genetic diagnosis."},
    {"name": "Maternal and child health", "known": "Pregnancy, birth, and early childhood shape lifelong health.", "open": "Preventing preterm birth, preeclampsia, and neonatal injury.", "care": "Antenatal care, safe delivery, vaccination, nutrition, and developmental support.", "boundary": "Reference only; pregnancy symptoms need clinical assessment."},
    {"name": "Aging and frailty", "known": "Aging raises risk of disease, falls, frailty, and loss of independence.", "open": "Which aging interventions extend healthspan rather than only lifespan.", "care": "Exercise, nutrition, medication review, falls prevention, and social support.", "boundary": "No immortality or proven anti-aging cure is claimed."},
    {"name": "Pain and palliative care", "known": "Pain and serious illness can be managed with physical, psychological, and social support.", "open": "Non-opioid pain treatment and better access to palliative care.", "care": "Multimodal pain care, symptom control, advance care planning, and family support.", "boundary": "Reference only; not a prescribing recommendation."},
)

DISABILITY_TOPICS: tuple[dict[str, str], ...] = (
    {"name": "Physical disability", "known": "Mobility, stamina, or coordination can be limited by injury, disease, or congenital conditions.", "barrier": "Stairs, inaccessible transport, narrow doorways, and weak accommodation.", "support": "Physiotherapy, mobility aids, accessible design, and personal assistance.", "boundary": "Disability is not an illness; support needs vary."},
    {"name": "Spinal cord injury", "known": "Damage to the spinal cord can change movement, sensation, bladder, bowel, and autonomic function.", "barrier": "Inaccessible housing, transport, and care systems.", "support": "Rehabilitation, assistive technology, pressure-injury prevention, and peer support.", "boundary": "Recovery varies; no universal cure is claimed."},
    {"name": "Amputation", "known": "Limb loss affects mobility, sensation, and body image.", "barrier": "Prosthetic cost, fitting, and inaccessible environments.", "support": "Prosthetics, rehabilitation, pain management, and workplace accommodation.", "boundary": "Reference only; not a rehabilitation prescription."},
    {"name": "Cerebral palsy", "known": "A group of movement and posture disorders from early brain injury or atypical development.", "barrier": "Stigma, inaccessible schools, and fragmented therapy.", "support": "Physical, occupational, and speech therapy; assistive technology; inclusive education.", "boundary": "Not a disease to be cured; support is individualized."},
    {"name": "Acquired brain injury", "known": "Trauma, stroke, infection, or hypoxia can change cognition, behavior, and movement.", "barrier": "Invisible disability, return-to-work barriers, and limited rehabilitation.", "support": "Cognitive rehabilitation, therapy, structured return to activity, and family support.", "boundary": "Outcomes vary widely; not a diagnosis."},
    {"name": "Blindness and low vision", "known": "Vision loss ranges from low vision to total blindness.", "barrier": "Print, screens, signage, and transport that assume sight.", "support": "Braille, screen readers, magnification, mobility training, and audio description.", "boundary": "Reference only; not an assistive-technology prescription."},
    {"name": "Deafness and hard of hearing", "known": "Hearing loss ranges in type and degree; sign languages are full languages.", "barrier": "Lack of captions, interpreters, and accessible communication.", "support": "Sign language, captioning, hearing technology, and visual alarms.", "boundary": "Deaf culture is not a deficit; communication needs vary."},
    {"name": "Autism", "known": "Autism affects social communication, sensory processing, and behavior in varied ways.", "barrier": "Sensory overload, inflexible environments, and stigma.", "support": "Accommodation, communication support, sensory regulation, and respect for autonomy.", "boundary": "Not a disease to be cured; support is individual."},
    {"name": "ADHD", "known": "ADHD affects attention regulation, impulse control, and activity level.", "barrier": "Rigid work and school systems, distraction, and stigma.", "support": "Behavioral strategies, accommodation, coaching, and medication where clinically chosen.", "boundary": "Reference only; not a diagnosis or prescription."},
    {"name": "Intellectual disability", "known": "Intellectual disability affects reasoning, learning, and adaptive skills.", "barrier": "Low expectations, inaccessible information, and guardianship overreach.", "support": "Supported decision-making, education, employment support, and community inclusion.", "boundary": "Reference only; not a capability judgment about a person."},
    {"name": "Learning disability", "known": "Specific learning disabilities affect reading, writing, math, or processing despite general ability.", "barrier": "Unrecognized needs and inaccessible instruction.", "support": "Explicit instruction, accommodations, assistive technology, and early support.", "boundary": "Not a measure of intelligence."},
    {"name": "Chronic pain", "known": "Persistent pain can continue after tissue healing and affects sleep, mood, and function.", "barrier": "Stigma, opioid-focused care, and limited multidisciplinary services.", "support": "Multimodal rehabilitation, psychological support, activity pacing, and medication where appropriate.", "boundary": "Reference only; not a pain treatment plan."},
    {"name": "Chronic fatigue", "known": "Persistent fatigue can follow infection, autoimmune disease, or other causes.", "barrier": "Dismissal, unpredictable energy, and lack of effective treatment.", "support": "Pacing, symptom management, sleep support, and careful evaluation of other causes.", "boundary": "Reference only; not a diagnosis."},
    {"name": "Mental health disability", "known": "Severe or persistent mental illness can affect work, relationships, and daily function.", "barrier": "Stigma, crisis-only care, and housing instability.", "support": "Community mental health, psychotherapy, medication, peer support, and supported employment.", "boundary": "Not a prediction about any person's outcome."},
    {"name": "Multiple sclerosis", "known": "MS is an immune-mediated disease of the central nervous system.", "barrier": "Fatigue, heat sensitivity, mobility loss, and unpredictable relapse.", "support": "Disease-modifying therapy, rehabilitation, symptom management, and workplace flexibility.", "boundary": "Reference only; not a treatment plan."},
    {"name": "Muscular dystrophy", "known": "A group of genetic conditions causing progressive muscle weakness.", "barrier": "Mobility loss, respiratory complications, and inaccessible settings.", "support": "Physical therapy, respiratory care, mobility aids, and genetic counseling.", "boundary": "Reference only; no universal cure is claimed."},
    {"name": "Accessibility and assistive technology", "known": "Accessible design and assistive technology can remove barriers to work, school, and daily life.", "barrier": "High cost, poor interoperability, and design that excludes disabled users.", "support": "Screen readers, captioning, switches, wheelchairs, prosthetics, and accessible software.", "boundary": "Reference only; not a product recommendation."},
    {"name": "Inclusive design", "known": "Designing for disabled people often improves usability for everyone.", "barrier": "Late retrofits and compliance-only thinking.", "support": "Universal design, user testing with disabled people, and accessible standards.", "boundary": "Reference only; standards vary by jurisdiction."},
    {"name": "Social model of disability", "known": "The social model separates impairment from the barriers society creates.", "barrier": "Barriers in buildings, information, employment, and attitudes.", "support": "Rights, accommodation, accessibility, and inclusive policy.", "boundary": "A framework, not a complete account of every impairment."},
    {"name": "Caregiver support", "known": "Family and paid caregivers carry heavy practical and emotional loads.", "barrier": "Respite shortages, financial strain, and isolation.", "support": "Respite care, training, counseling, peer groups, and financial support.", "boundary": "Reference only; not a care plan."},
)

TREATMENT_MODALITIES: tuple[dict[str, str], ...] = (
    {"name": "Prevention and vaccination", "what": "Reduce the chance of disease before it starts.", "used_for": "Infectious disease, cancer risk, cardiovascular risk, and injury.", "limit": "Not all diseases are preventable; vaccines are not 100 percent effective.", "boundary": "Reference only; schedules are clinical and public-health decisions."},
    {"name": "Screening", "what": "Test people without symptoms to find disease earlier.", "used_for": "Cancer, diabetes, hypertension, and some genetic conditions.", "limit": "False positives, overdiagnosis, and false reassurance.", "boundary": "Reference only; screening depends on age, risk, and guidelines."},
    {"name": "Diagnosis", "what": "Combine history, examination, tests, and imaging to name a condition.", "used_for": "Nearly every medical decision.", "limit": "Tests are imperfect; diagnostic errors happen.", "boundary": "A chat system cannot diagnose; a clinician must evaluate."},
    {"name": "Pharmacotherapy", "what": "Use medicines to prevent, treat, or manage disease.", "used_for": "Infection, pain, mental health, cardiovascular disease, and many others.", "limit": "Side effects, interactions, resistance, and dosing errors.", "boundary": "No doses or prescriptions are given here."},
    {"name": "Surgery", "what": "Physical intervention to repair, remove, or replace tissue.", "used_for": "Trauma, cancer, obstruction, joint disease, and congenital conditions.", "limit": "Operative risk, recovery burden, and access.", "boundary": "Reference only; surgical decisions need a surgeon."},
    {"name": "Radiation therapy", "what": "Use focused radiation to damage cancer cells.", "used_for": "Many cancers, sometimes with surgery or drugs.", "limit": "Damage to nearby tissue and long-term effects.", "boundary": "Reference only; not a treatment plan."},
    {"name": "Immunotherapy", "what": "Use or modify the immune system to fight disease.", "used_for": "Some cancers, autoimmune disease, and allergy.", "limit": "Immune-related harm and variable response.", "boundary": "Reference only; not a prescription."},
    {"name": "Gene therapy", "what": "Add, edit, or regulate genetic material to treat disease.", "used_for": "Some inherited diseases, cancers, and rare conditions.", "limit": "Delivery, durability, cost, and off-target effects.", "boundary": "Reference only; no germline editing recommendation."},
    {"name": "Cell therapy", "what": "Use living cells as treatment.", "used_for": "Some cancers, blood disorders, and regenerative medicine.", "limit": "Manufacturing, rejection, and long-term safety.", "boundary": "Reference only; not a treatment plan."},
    {"name": "Rehabilitation", "what": "Help people recover function, independence, and participation.", "used_for": "Stroke, injury, surgery, neurological disease, and disability.", "limit": "Access, intensity, and individual variation.", "boundary": "Reference only; therapy is individualized."},
    {"name": "Physical therapy", "what": "Exercise, movement training, and manual therapy for function and pain.", "used_for": "Musculoskeletal, neurological, and postoperative care.", "limit": "Adherence, access, and variable evidence by condition.", "boundary": "Reference only; not an exercise prescription."},
    {"name": "Occupational therapy", "what": "Adapt daily activities, environments, and skills for participation.", "used_for": "Disability, injury, dementia, and mental health.", "limit": "Access and funding.", "boundary": "Reference only; not an assessment."},
    {"name": "Speech and language therapy", "what": "Assess and treat communication and swallowing disorders.", "used_for": "Stroke, developmental conditions, and neurological disease.", "limit": "Access and long-term intensity.", "boundary": "Reference only; not a diagnosis."},
    {"name": "Psychotherapy", "what": "Structured talking treatment for mental health and behavior.", "used_for": "Depression, anxiety, trauma, and some chronic pain.", "limit": "Access, fit, and variable response.", "boundary": "Reference only; not a therapy prescription."},
    {"name": "Assistive technology", "what": "Devices and software that support function and independence.", "used_for": "Mobility, vision, hearing, communication, and cognition.", "limit": "Cost, training, maintenance, and interoperability.", "boundary": "Reference only; not a product recommendation."},
    {"name": "Palliative care", "what": "Relieve symptoms and improve quality of life for serious illness.", "used_for": "Cancer, organ failure, dementia, and other serious conditions.", "limit": "Access and late referral.", "boundary": "Palliative care is not the same as giving up treatment."},
    {"name": "Public health", "what": "Protect populations through sanitation, vaccination, screening, and policy.", "used_for": "Infectious disease, chronic disease, and injury.", "limit": "Political, economic, and behavioral constraints.", "boundary": "Reference only; policy depends on local context."},
    {"name": "Clinical trials", "what": "Test interventions in people under a protocol.", "used_for": "Establishing safety and efficacy.", "limit": "Cost, time, selection bias, and publication bias.", "boundary": "A trial result is evidence, not proof for every patient."},
    {"name": "Regulatory review", "what": "Assess quality, safety, and efficacy before approval.", "used_for": "Drugs, devices, vaccines, and biologics.", "limit": "Approval does not prove universal benefit.", "boundary": "Reference only; rules vary by country."},
    {"name": "Post-market surveillance", "what": "Track rare harms and real-world effectiveness after approval.", "used_for": "Drugs, vaccines, and devices.", "limit": "Underreporting and slow signals.", "boundary": "Reference only; not a safety guarantee."},
)

SCIENCE_FRONTIERS: tuple[dict[str, str], ...] = (
    {"name": "Quantum gravity", "status": "frontier", "known": "General relativity and quantum field theory both work in their domains.", "open": "How to reconcile them and what happens at the Planck scale.", "test": "Gravitational-wave, cosmological, and tabletop quantum tests.", "boundary": "No confirmed theory of quantum gravity exists."},
    {"name": "Dark matter", "status": "frontier", "known": "Galaxy rotation and lensing imply missing mass.", "open": "What the dark matter particle is, or whether gravity is modified.", "test": "Direct detection, colliders, and astrophysical probes.", "boundary": "Dark matter is inferred, not directly identified."},
    {"name": "Dark energy", "status": "frontier", "known": "Cosmic expansion is accelerating.", "open": "Whether it is a cosmological constant, a field, or a modified gravity effect.", "test": "Supernovae, baryon acoustic oscillations, and weak lensing.", "boundary": "No usable dark-energy technology is claimed."},
    {"name": "Origin of life", "status": "open", "known": "Life uses carbon chemistry, water, and heredity; early Earth had organic chemistry.", "open": "The exact path from chemistry to self-replicating cells.", "test": "Prebiotic chemistry, protocell experiments, and early-Earth geology.", "boundary": "No origin-of-life mechanism is proven."},
    {"name": "Consciousness", "status": "open", "known": "Consciousness depends on brain activity; many theories exist.", "open": "How subjective experience arises and how to measure it.", "test": "Neural correlates, perturbations, and competing model predictions.", "boundary": "No accepted consciousness meter or proof of machine sentience."},
    {"name": "Fusion power", "status": "frontier", "known": "D-T fusion releases 17.6 MeV and has been demonstrated in laboratories.", "open": "Commercial net energy, materials, tritium supply, and cost.", "test": "Tokamaks, stellarators, inertial confinement, and pilot plants.", "boundary": "Commercial fusion is not proved."},
    {"name": "Room-temperature superconductors", "status": "open", "known": "Many superconductors work only at very low temperatures or high pressure.", "open": "Ambient-pressure, room-temperature superconductivity.", "test": "Reproducible synthesis, resistivity, Meissner effect, and pressure cells.", "boundary": "Extraordinary claims need independent replication."},
    {"name": "Quantum computing", "status": "frontier", "known": "Small quantum processors outperform classical machines on some narrow tasks.", "open": "Fault tolerance, error correction, and useful advantage at scale.", "test": "Logical qubits, error thresholds, and verifiable benchmarks.", "boundary": "Quantum supremacy claims are task-specific, not general intelligence."},
    {"name": "Synthetic biology", "status": "frontier", "known": "Cells can be engineered to make molecules and perform logic.", "open": "Safe, predictable engineering of complex organisms.", "test": "Biosafety, contained trials, and reproducibility.", "boundary": "Pathogen, toxin, and weaponization work is out of scope."},
    {"name": "Gene editing", "status": "frontier", "known": "CRISPR and related tools can change DNA precisely.", "open": "Safe germline editing, delivery, and long-term effects.", "test": "Animal models, somatic trials, and long-term follow-up.", "boundary": "No germline editing recommendation is made."},
    {"name": "Precision medicine", "status": "frontier", "known": "Genomics and biomarkers can guide some treatments.", "open": "Prediction and treatment for complex, polygenic disease.", "test": "Biomarker-stratified trials and real-world evidence.", "boundary": "A biomarker is not a diagnosis."},
    {"name": "Microbiome", "status": "frontier", "known": "Gut microbes affect digestion, immunity, and some drug responses.", "open": "Causal effects and reliable microbiome therapy.", "test": "Controlled diets, probiotics, fecal transplant trials, and metagenomics.", "boundary": "Many microbiome claims are ahead of the evidence."},
    {"name": "Aging and longevity", "status": "frontier", "known": "Aging raises disease risk; some interventions extend healthspan in animals.", "open": "Which interventions extend human healthspan safely.", "test": "Randomized trials with hard outcomes, not only biomarkers.", "boundary": "No immortality or proven anti-aging cure is claimed."},
    {"name": "AI interpretability", "status": "frontier", "known": "Neural networks can be probed and partially explained.", "open": "Reliable understanding of large-model internals and intent.", "test": "Circuit analysis, causal interventions, and red-team evaluations.", "boundary": "Explanations can be incomplete or misleading."},
    {"name": "Neuromorphic computing", "status": "frontier", "known": "Brain-inspired hardware can be energy-efficient for some tasks.", "open": "General-purpose programming, scale, and learning.", "test": "Benchmarks, energy measurements, and real workloads.", "boundary": "Not a brain or a consciousness claim."},
    {"name": "Space biology", "status": "frontier", "known": "Microgravity and radiation affect cells, plants, and astronauts.", "open": "Long-term health on Mars or deep-space missions.", "test": "ISS experiments, analog missions, and radiation studies.", "boundary": "No claim that space is safe or that humans can live there indefinitely."},
    {"name": "Astrobiology", "status": "open", "known": "Exoplanets are common; some sit in habitable zones.", "open": "Whether life exists elsewhere and how to detect it.", "test": "Biosignatures, sample return, and radio/technosignature searches.", "boundary": "No extraterrestrial life is confirmed."},
    {"name": "Climate intervention", "status": "contested", "known": "Emissions reduction is the main lever; some geoengineering ideas are studied.", "open": "Whether solar radiation management or carbon removal can be safe and governable.", "test": "Small-scale field experiments, modeling, and governance review.", "boundary": "No deployment recommendation is made."},
    {"name": "Ocean exploration", "status": "frontier", "known": "Most of the ocean is unmapped and poorly sampled.", "open": "Deep-sea biodiversity, chemistry, and resources.", "test": "Autonomous vehicles, sampling, and bathymetry.", "boundary": "Discovery is not a claim that unknown creatures are confirmed."},
    {"name": "Materials discovery", "status": "frontier", "known": "Computational screening and AI can propose new materials.", "open": "Predicting stable, scalable, cheap materials.", "test": "Synthesis, characterization, and reproducibility.", "boundary": "A predicted material is not a demonstrated material."},
)

UNKNOWN_FIELDS: tuple[dict[str, str], ...] = (
    {"name": "UAP studies", "status": "contested", "claim": "Some unidentified aerial phenomena remain unexplained.", "evidence": "Sensor data, pilot reports, and official reviews exist; no confirmed non-human technology.", "boundary": "Unexplained is not evidence of aliens; keep the question open."},
    {"name": "Parapsychology", "status": "pseudoscience", "claim": "Claims of telepathy, precognition, and psychokinesis.", "evidence": "Decades of tests have not produced reliable, replicated effects.", "boundary": "Not accepted as science; do not present as established."},
    {"name": "Cryptids", "status": "folklore", "claim": "Unconfirmed animals such as Bigfoot or the Loch Ness Monster.", "evidence": "Anecdotes and ambiguous images; no verified specimen.", "boundary": "Folklore and speculation, not zoology."},
    {"name": "Ghost phenomena", "status": "folklore", "claim": "Reports of apparitions, hauntings, and after-death contact.", "evidence": "Anecdotes; no reliable controlled evidence.", "boundary": "Label as belief or story, not measured fact."},
    {"name": "Astrology", "status": "pseudoscience", "claim": "Celestial positions influence personality and events.", "evidence": "Controlled tests fail to support predictive claims.", "boundary": "Cultural and symbolic use only; not science."},
    {"name": "Alchemy", "status": "historical", "claim": "Transmutation and elixirs of life.", "evidence": "Historically important; modern chemistry replaced its claims.", "boundary": "Historical and symbolic, not a current chemistry claim."},
    {"name": "Homeopathy", "status": "pseudoscience", "claim": "Highly diluted substances treat disease.", "evidence": "Systematic reviews do not show effects beyond placebo.", "boundary": "Not a substitute for evidence-based care."},
    {"name": "Quantum mysticism", "status": "pseudoscience", "claim": "Quantum physics explains consciousness, healing, or manifestation.", "evidence": "Quantum mechanics is real; the mystical claims are not supported.", "boundary": "Do not use quantum language as proof of metaphysics."},
    {"name": "Creation science", "status": "pseudoscience", "claim": "Religious creation accounts are scientific alternatives to evolution.", "evidence": "Not accepted by mainstream science; evolution is supported by multiple lines.", "boundary": "Religion and science are different domains; label belief."},
    {"name": "Flat Earth", "status": "pseudoscience", "claim": "Earth is flat and space agencies hide it.", "evidence": "Contradicted by navigation, astronomy, and direct observation.", "boundary": "Do not present as a legitimate scientific debate."},
    {"name": "Ancient astronaut theory", "status": "pseudoscience", "claim": "Ancient monuments were built by extraterrestrials.", "evidence": "Archaeology explains the monuments without aliens.", "boundary": "Speculation, not evidence."},
    {"name": "Telepathy", "status": "pseudoscience", "claim": "Direct mind-to-mind communication without known physical channels.", "evidence": "Controlled tests have not produced reliable effects.", "boundary": "Not established; do not claim a measured channel."},
)


_STOPWORDS = {
    "what", "the", "and", "for", "with", "how", "why", "who", "are", "does",
    "did", "can", "you", "tell", "about", "explain", "please", "give", "from",
    "that", "this", "have", "has", "was", "were", "will", "would", "should",
    "could", "life",
}


def _tokens(text: str) -> list[str]:
    return [
        token for token in str(text or "").lower().replace("-", " ").split()
        if len(token) > 2 and token not in _STOPWORDS
    ]


def _matches(query: str, item: dict[str, str]) -> bool:
    tokens = _tokens(query)
    if not tokens:
        return False
    haystack = " ".join(item.values()).lower()
    return all(token in haystack for token in tokens)


def coverage() -> dict[str, Any]:
    return {
        "ok": True,
        "version": VERSION,
        "medical_topics": len(MEDICAL_TOPICS),
        "disability_topics": len(DISABILITY_TOPICS),
        "treatment_modalities": len(TREATMENT_MODALITIES),
        "science_frontiers": len(SCIENCE_FRONTIERS),
        "unknown_fields": len(UNKNOWN_FIELDS),
        "boundary": DISCLOSURE,
    }


def lookup(query, limit=8) -> dict[str, Any]:
    text = str(query or "").strip()
    if not text:
        raise ValueError("query is required")
    size = max(1, min(20, int(limit)))
    broad = text.lower() in ("everything", "all", "health", "medicine", "science", "unknown")
    return {
        "ok": True,
        "version": VERSION,
        "query": text,
        "medical": [dict(item) for item in MEDICAL_TOPICS if broad or _matches(text, item)][:size],
        "disability": [dict(item) for item in DISABILITY_TOPICS if broad or _matches(text, item)][:size],
        "treatments": [dict(item) for item in TREATMENT_MODALITIES if broad or _matches(text, item)][:size],
        "frontiers": [dict(item) for item in SCIENCE_FRONTIERS if broad or _matches(text, item)][:size],
        "unknown": [dict(item) for item in UNKNOWN_FIELDS if broad or _matches(text, item)][:size],
        "boundary": DISCLOSURE,
    }


def context(query, limit=2) -> str:
    text = str(query or "").strip()
    if not text:
        return ""
    tokens = _tokens(text)
    if not tokens:
        return ""
    sections = (
        ("medical", MEDICAL_TOPICS),
        ("disability", DISABILITY_TOPICS),
        ("treatment", TREATMENT_MODALITIES),
        ("frontier", SCIENCE_FRONTIERS),
        ("unknown", UNKNOWN_FIELDS),
    )
    matched = []
    for label, rows in sections:
        found = [
            item for item in rows
            if any(token in " ".join(item.values()).lower() for token in tokens)
        ][:limit]
        if found:
            matched.append((label, found))
    if not matched:
        return ""
    lines = [
        "[HEALTH AND SCIENCE INDEX]",
        "Use as bounded reference. Never diagnose, prescribe, or claim a cure.",
    ]
    for label, rows in matched:
        for item in rows:
            lines.append("- [%s] %s" % (label, item["name"]))
            for field in ("known", "open", "care", "barrier", "support", "what", "used_for", "status", "claim", "evidence", "boundary"):
                if item.get(field):
                    lines.append("  %s: %s" % (field, item[field]))
    lines.append("Boundary: " + DISCLOSURE)
    return "\n".join(lines)


def text(data: dict[str, Any]) -> str:
    lines = [
        "VOIDAI HEALTH AND SCIENCE INDEX",
        "- query: %s" % data["query"],
        "- medical: %d | disability: %d | treatments: %d | frontiers: %d | unknown: %d" % (
            len(data["medical"]), len(data["disability"]), len(data["treatments"]),
            len(data["frontiers"]), len(data["unknown"]),
        ),
    ]
    for section, key in (
        ("Medical", "medical"), ("Disability", "disability"),
        ("Treatment", "treatments"), ("Science frontier", "frontiers"),
        ("Unknown or contested", "unknown"),
    ):
        if not data[key]:
            continue
        lines.append("")
        lines.append(section + ":")
        for item in data[key]:
            lines.append("- %s" % item["name"])
            for field in ("known", "open", "care", "barrier", "support", "what", "used_for", "limit", "status", "claim", "evidence", "test", "boundary"):
                if item.get(field):
                    lines.append("  %s: %s" % (field, item[field]))
    lines.append("")
    lines.append(data["boundary"])
    return "\n".join(lines)
