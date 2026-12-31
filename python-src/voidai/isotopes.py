"""Bounded isotope and atomic-weight reference.

The isotope index covers a small set of common isotopes. The atomic-weight
index covers all 118 elements: the CIAAW standard atomic weight where one is
published, and otherwise the mass number of the longest-lived isotope, marked
with `standard: False`. Neither is a complete nuclear database and no isotope
is a key or an unlock.
"""

from __future__ import annotations

SOURCE = "https://www.nist.gov/pml/atomic-weights-and-isotopic-compositions"
WEIGHTS_SOURCE = "https://www.ciaaw.org/atomic-weights.htm"
DISCLOSURE = (
    "Bounded isotope reference. It is not a complete nuclear database, not a "
    "key, not an unlock, and not a claim about biological or medical effects. "
    "Tritium is hydrogen-3 (3H). The spelling 'trithuim' is not a standard "
    "isotope name."
)

SYNONYMS = {
    "trithuim": "tritium",
    "trithium": "tritium",
}

# z,symbol,element,weight,standard. The standard flag marks a CIAAW standard
# atomic weight; 0 means no standard value exists and the number is the mass
# number of the longest-lived isotope.
_WEIGHTS = """
1,H,hydrogen,1.008,1
2,He,helium,4.0026,1
3,Li,lithium,6.94,1
4,Be,beryllium,9.0122,1
5,B,boron,10.81,1
6,C,carbon,12.011,1
7,N,nitrogen,14.007,1
8,O,oxygen,15.999,1
9,F,fluorine,18.998,1
10,Ne,neon,20.18,1
11,Na,sodium,22.99,1
12,Mg,magnesium,24.305,1
13,Al,aluminium,26.982,1
14,Si,silicon,28.085,1
15,P,phosphorus,30.974,1
16,S,sulfur,32.06,1
17,Cl,chlorine,35.45,1
18,Ar,argon,39.95,1
19,K,potassium,39.098,1
20,Ca,calcium,40.078,1
21,Sc,scandium,44.956,1
22,Ti,titanium,47.867,1
23,V,vanadium,50.942,1
24,Cr,chromium,51.996,1
25,Mn,manganese,54.938,1
26,Fe,iron,55.845,1
27,Co,cobalt,58.933,1
28,Ni,nickel,58.693,1
29,Cu,copper,63.546,1
30,Zn,zinc,65.38,1
31,Ga,gallium,69.723,1
32,Ge,germanium,72.63,1
33,As,arsenic,74.922,1
34,Se,selenium,78.971,1
35,Br,bromine,79.904,1
36,Kr,krypton,83.798,1
37,Rb,rubidium,85.468,1
38,Sr,strontium,87.62,1
39,Y,yttrium,88.906,1
40,Zr,zirconium,91.224,1
41,Nb,niobium,92.906,1
42,Mo,molybdenum,95.95,1
43,Tc,technetium,98,0
44,Ru,ruthenium,101.07,1
45,Rh,rhodium,102.91,1
46,Pd,palladium,106.42,1
47,Ag,silver,107.87,1
48,Cd,cadmium,112.41,1
49,In,indium,114.82,1
50,Sn,tin,118.71,1
51,Sb,antimony,121.76,1
52,Te,tellurium,127.6,1
53,I,iodine,126.9,1
54,Xe,xenon,131.29,1
55,Cs,caesium,132.91,1
56,Ba,barium,137.33,1
57,La,lanthanum,138.91,1
58,Ce,cerium,140.12,1
59,Pr,praseodymium,140.91,1
60,Nd,neodymium,144.24,1
61,Pm,promethium,145,0
62,Sm,samarium,150.36,1
63,Eu,europium,151.96,1
64,Gd,gadolinium,157.25,1
65,Tb,terbium,158.93,1
66,Dy,dysprosium,162.5,1
67,Ho,holmium,164.93,1
68,Er,erbium,167.26,1
69,Tm,thulium,168.93,1
70,Yb,ytterbium,173.05,1
71,Lu,lutetium,174.97,1
72,Hf,hafnium,178.49,1
73,Ta,tantalum,180.95,1
74,W,tungsten,183.84,1
75,Re,rhenium,186.21,1
76,Os,osmium,190.23,1
77,Ir,iridium,192.22,1
78,Pt,platinum,195.08,1
79,Au,gold,196.97,1
80,Hg,mercury,200.59,1
81,Tl,thallium,204.38,1
82,Pb,lead,207.2,1
83,Bi,bismuth,208.98,1
84,Po,polonium,209,0
85,At,astatine,210,0
86,Rn,radon,222,0
87,Fr,francium,223,0
88,Ra,radium,226,0
89,Ac,actinium,227,0
90,Th,thorium,232.04,1
91,Pa,protactinium,231.04,1
92,U,uranium,238.03,1
93,Np,neptunium,237,0
94,Pu,plutonium,244,0
95,Am,americium,243,0
96,Cm,curium,247,0
97,Bk,berkelium,247,0
98,Cf,californium,251,0
99,Es,einsteinium,252,0
100,Fm,fermium,257,0
101,Md,mendelevium,258,0
102,No,nobelium,259,0
103,Lr,lawrencium,266,0
104,Rf,rutherfordium,267,0
105,Db,dubnium,268,0
106,Sg,seaborgium,269,0
107,Bh,bohrium,270,0
108,Hs,hassium,269,0
109,Mt,meitnerium,278,0
110,Ds,darmstadtium,281,0
111,Rg,roentgenium,282,0
112,Cn,copernicium,285,0
113,Nh,nihonium,286,0
114,Fl,flerovium,289,0
115,Mc,moscovium,290,0
116,Lv,livermorium,293,0
117,Ts,tennessine,294,0
118,Og,oganesson,294,0
"""

ATOMIC_WEIGHTS = tuple(
    {"z": int(z), "symbol": symbol, "element": element,
     "weight": float(weight), "standard": standard == "1"}
    for z, symbol, element, weight, standard in (
        line.split(",") for line in _WEIGHTS.strip().splitlines()
    )
)

WEIGHTS_DISCLOSURE = (
    "Standard atomic weights are published chemistry references. They are not "
    "measurements taken here and not a key or an unlock."
)

ISOTOPES = (
    {
        "id": "protium",
        "title": "Protium (1H)",
        "element": "hydrogen",
        "mass_number": 1,
        "half_life": "stable",
        "decay": "stable",
        "use": "the ordinary hydrogen isotope",
    },
    {
        "id": "deuterium",
        "title": "Deuterium (2H)",
        "element": "hydrogen",
        "mass_number": 2,
        "half_life": "stable",
        "decay": "stable",
        "use": "heavy hydrogen; NMR solvent and fusion research",
    },
    {
        "id": "tritium",
        "title": "Tritium (3H)",
        "element": "hydrogen",
        "mass_number": 3,
        "half_life": "12.32 years",
        "decay": "beta minus",
        "use": "fusion research, radioluminescence, and tracing",
    },
    {
        "id": "carbon-14",
        "title": "Carbon-14 (14C)",
        "element": "carbon",
        "mass_number": 14,
        "half_life": "5,700 years",
        "decay": "beta minus",
        "use": "radiocarbon dating",
    },
    {
        "id": "nitrogen-15",
        "title": "Nitrogen-15 (15N)",
        "element": "nitrogen",
        "mass_number": 15,
        "half_life": "stable",
        "decay": "stable",
        "use": "isotopic labelling and NMR",
    },
    {
        "id": "oxygen-18",
        "title": "Oxygen-18 (18O)",
        "element": "oxygen",
        "mass_number": 18,
        "half_life": "stable",
        "decay": "stable",
        "use": "isotopic tracing and palaeoclimate studies",
    },
    {
        "id": "cobalt-60",
        "title": "Cobalt-60 (60Co)",
        "element": "cobalt",
        "mass_number": 60,
        "half_life": "5.27 years",
        "decay": "beta minus and gamma",
        "use": "industrial radiography and radiotherapy sources",
    },
    {
        "id": "iodine-131",
        "title": "Iodine-131 (131I)",
        "element": "iodine",
        "mass_number": 131,
        "half_life": "8.02 days",
        "decay": "beta minus and gamma",
        "use": "thyroid imaging and therapy research",
    },
    {
        "id": "technetium-99m",
        "title": "Technetium-99m (99mTc)",
        "element": "technetium",
        "mass_number": 99,
        "half_life": "6.0 hours",
        "decay": "isomeric transition and gamma",
        "use": "medical imaging tracer",
    },
    {
        "id": "strontium-90",
        "title": "Strontium-90 (90Sr)",
        "element": "strontium",
        "mass_number": 90,
        "half_life": "28.8 years",
        "decay": "beta minus",
        "use": "fission product research and beta sources",
    },
    {
        "id": "uranium-235",
        "title": "Uranium-235 (235U)",
        "element": "uranium",
        "mass_number": 235,
        "half_life": "704 million years",
        "decay": "alpha",
        "use": "fissile isotope used in nuclear fission research",
    },
    {
        "id": "uranium-238",
        "title": "Uranium-238 (238U)",
        "element": "uranium",
        "mass_number": 238,
        "half_life": "4.468 billion years",
        "decay": "alpha",
        "use": "fertile isotope and geological dating",
    },
)


def _weight(element: str):
    for row in ATOMIC_WEIGHTS:
        if row["element"] == element:
            return row["weight"]
    return None


def weights() -> dict:
    return {
        "ok": True,
        "count": len(ATOMIC_WEIGHTS),
        "standard_count": sum(1 for row in ATOMIC_WEIGHTS if row["standard"]),
        "elements": [dict(row) for row in ATOMIC_WEIGHTS],
        "source": WEIGHTS_SOURCE,
        "disclosure": WEIGHTS_DISCLOSURE,
    }


def _element(query: str):
    """Resolve an atomic number, symbol, or element name to its weight row."""
    if not query:
        return None
    if query.isdigit():
        for row in ATOMIC_WEIGHTS:
            if row["z"] == int(query):
                return row
        return None
    for row in ATOMIC_WEIGHTS:
        if query == row["symbol"].lower() or query == row["element"]:
            return row
    for row in ATOMIC_WEIGHTS:
        if row["element"].startswith(query) or query in row["element"]:
            return row
    return None


def weights_text() -> str:
    data = weights()
    lines = ["ATOMIC WEIGHTS", "- elements: %d" % data["count"]]
    for row in data["elements"]:
        lines.append("  %3d %-3s %-12s %.4f%s" % (
            row["z"], row["symbol"], row["element"], row["weight"],
            "" if row["standard"] else "  *"))
    lines.append("- standard atomic weights: %d of %d" % (
        data["standard_count"], data["count"]))
    lines.append("- * no CIAAW standard value; the number is the longest-lived isotope mass number")
    lines.append("- source: " + data["source"])
    lines.append("- boundary: " + data["disclosure"])
    return "\n".join(lines)


def scan() -> dict:
    elements = sorted({item["element"] for item in ISOTOPES})
    return {
        "ok": True,
        "count": len(ISOTOPES),
        "atomic_weights": len(ATOMIC_WEIGHTS),
        "elements": elements,
        "isotopes": list(ISOTOPES),
        "synonyms": dict(SYNONYMS),
        "note": "Tritium is 3H; 'trithuim' is not a standard isotope name.",
        "source": SOURCE,
        "disclosure": DISCLOSURE,
    }


def lookup(query: str, limit: int = 20) -> dict:
    text = str(query or "").strip().lower()
    resolved = SYNONYMS.get(text, text)
    element = _element(resolved)
    matches = []
    if resolved:
        for item in ISOTOPES:
            haystack = " ".join((
                item["id"], item["title"], item["element"],
                str(item["mass_number"]), item["use"],
            )).lower()
            if resolved in haystack:
                match = dict(item)
                element_match = _weight(item["element"])
                if element_match is not None:
                    match["atomic_weight"] = element_match
                matches.append(match)
    note = ""
    if text in SYNONYMS:
        note = "No standard isotope named %s; %s is not a standard isotope name; resolved to tritium (3H)." % (text, text)
    if element is not None and not matches:
        matches.append({
            "id": element["symbol"].lower(),
            "title": "%s (%s)" % (element["element"].capitalize(), element["symbol"]),
            "element": element["element"],
            "mass_number": None,
            "half_life": "n/a",
            "decay": "n/a",
            "use": "element, not a specific isotope",
            "atomic_weight": element["weight"],
            "standard": element["standard"],
        })
    return {
        "ok": True,
        "query": text,
        "resolved": resolved,
        "element": dict(element) if element is not None else None,
        "count": len(matches),
        "matches": matches[: max(1, int(limit))],
        "note": note,
        "source": SOURCE,
        "disclosure": DISCLOSURE,
    }


def text(query: str = "") -> str:
    if str(query or "").strip().lower() in ("weights", "weight", "atomic", "table"):
        return weights_text()
    if str(query or "").strip():
        data = lookup(query)
        lines = [
            "ISOTOPES: %s" % data["query"],
            "- resolved: %s" % data["resolved"],
            "- matches: %d" % data["count"],
        ]
        if data["note"]:
            lines.append("- note: " + data["note"])
        if data.get("element"):
            row = data["element"]
            lines.append("  element: Z=%d %s %s, weight %.4f%s" % (
                row["z"], row["symbol"], row["element"], row["weight"],
                "" if row["standard"] else " (no CIAAW standard value; longest-lived isotope mass number)",
            ))
        for item in data["matches"]:
            if item["mass_number"] is None:
                continue
            lines.append(
                "  %s: A=%d, half-life %s, decay %s; %s" % (
                    item["title"], item["mass_number"], item["half_life"],
                    item["decay"], item["use"],
                )
            )
    else:
        data = scan()
        lines = [
            "ISOTOPES",
            "- isotopes: %d" % data["count"],
            "- elements: " + ", ".join(data["elements"]),
            "- note: " + data["note"],
        ]
        for item in data["isotopes"]:
            lines.append(
                "  %s: half-life %s, decay %s" % (
                    item["title"], item["half_life"], item["decay"],
                )
            )
    lines.append("- source: " + SOURCE)
    lines.append("- boundary: " + DISCLOSURE)
    return "\n".join(lines)
