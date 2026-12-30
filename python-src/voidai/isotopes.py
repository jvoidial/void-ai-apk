"""Bounded isotope and atomic-weight reference.

The isotope index covers a small set of common isotopes; the atomic-weight
index covers the 66 elements that have a standard atomic weight. Neither is a
complete nuclear database and no isotope is a key or an unlock.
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

# Standard atomic weights (IUPAC/CIAAW conventional values, 4-6 significant
# figures). Elements without a standard atomic weight, such as technetium,
# promethium, and the transuranics, are deliberately absent.
_WEIGHTS = """
1,H,hydrogen,1.008
2,He,helium,4.0026
3,Li,lithium,6.94
4,Be,beryllium,9.0122
5,B,boron,10.81
6,C,carbon,12.011
7,N,nitrogen,14.007
8,O,oxygen,15.999
9,F,fluorine,18.998
10,Ne,neon,20.180
11,Na,sodium,22.990
12,Mg,magnesium,24.305
13,Al,aluminium,26.982
14,Si,silicon,28.085
15,P,phosphorus,30.974
16,S,sulfur,32.06
17,Cl,chlorine,35.45
18,Ar,argon,39.95
19,K,potassium,39.098
20,Ca,calcium,40.078
21,Sc,scandium,44.956
22,Ti,titanium,47.867
23,V,vanadium,50.942
24,Cr,chromium,51.996
25,Mn,manganese,54.938
26,Fe,iron,55.845
27,Co,cobalt,58.933
28,Ni,nickel,58.693
29,Cu,copper,63.546
30,Zn,zinc,65.38
31,Ga,gallium,69.723
32,Ge,germanium,72.630
33,As,arsenic,74.922
34,Se,selenium,78.971
35,Br,bromine,79.904
36,Kr,krypton,83.798
37,Rb,rubidium,85.468
38,Sr,strontium,87.62
39,Y,yttrium,88.906
40,Zr,zirconium,91.224
41,Nb,niobium,92.906
42,Mo,molybdenum,95.95
44,Ru,ruthenium,101.07
45,Rh,rhodium,102.91
46,Pd,palladium,106.42
47,Ag,silver,107.87
48,Cd,cadmium,112.41
49,In,indium,114.82
50,Sn,tin,118.71
51,Sb,antimony,121.76
52,Te,tellurium,127.60
53,I,iodine,126.90
54,Xe,xenon,131.29
55,Cs,caesium,132.91
56,Ba,barium,137.33
57,La,lanthanum,138.91
58,Ce,cerium,140.12
63,Eu,europium,151.96
64,Gd,gadolinium,157.25
73,Ta,tantalum,180.95
74,W,tungsten,183.84
78,Pt,platinum,195.08
79,Au,gold,196.97
80,Hg,mercury,200.59
82,Pb,lead,207.2
92,U,uranium,238.03
"""

ATOMIC_WEIGHTS = tuple(
    {"z": int(z), "symbol": symbol, "element": element, "weight": float(weight)}
    for z, symbol, element, weight in (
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
        "elements": [dict(row) for row in ATOMIC_WEIGHTS],
        "source": WEIGHTS_SOURCE,
        "disclosure": WEIGHTS_DISCLOSURE,
    }


def weights_text() -> str:
    data = weights()
    lines = ["ATOMIC WEIGHTS", "- elements: %d" % data["count"]]
    for row in data["elements"]:
        lines.append("  %3d %-3s %-12s %.4f" % (
            row["z"], row["symbol"], row["element"], row["weight"]))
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
    return {
        "ok": True,
        "query": text,
        "resolved": resolved,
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
        for item in data["matches"]:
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
