"""Deterministic science toolkit for VOIDAI.

Constants, unit conversion, molar mass, pH, orbital mechanics, and DNA/RNA
helpers. It is a calculator and reference table, not a laboratory, medical, or
safety instrument.
"""

from __future__ import annotations

import math
from typing import Any

DISCLOSURE = (
    "Deterministic science calculator. Values use standard reference constants "
    "and assume ideal conditions. It is not a laboratory measurement, medical "
    "device, or professional safety analysis."
)

CONSTANTS = {
    "c": 299792458.0,
    "G": 6.67430e-11,
    "h": 6.62607015e-34,
    "hbar": 1.054571817e-34,
    "k_B": 1.380649e-23,
    "N_A": 6.02214076e23,
    "R": 8.314462618,
    "e": 1.602176634e-19,
    "m_e": 9.1093837015e-31,
    "m_p": 1.67262192369e-27,
    "g": 9.80665,
    "atm": 101325.0,
    "AU": 1.495978707e11,
    "M_earth": 5.9722e24,
    "R_earth": 6.371e6,
    "M_sun": 1.98847e30,
}

ELEMENTS = {
    "H": 1.008, "He": 4.002602, "Li": 6.94, "Be": 9.0121831, "B": 10.81,
    "C": 12.011, "N": 14.007, "O": 15.999, "F": 18.998403163, "Ne": 20.1797,
    "Na": 22.98976928, "Mg": 24.305, "Al": 26.9815385, "Si": 28.085,
    "P": 30.973761998, "S": 32.06, "Cl": 35.45, "Ar": 39.948, "K": 39.0983,
    "Ca": 40.078, "Sc": 44.955908, "Ti": 47.867, "V": 50.9415, "Cr": 51.9961,
    "Mn": 54.938044, "Fe": 55.845, "Co": 58.933194, "Ni": 58.6934,
    "Cu": 63.546, "Zn": 65.38, "Ga": 69.723, "Ge": 72.630, "As": 74.921595,
    "Se": 78.971, "Br": 79.904, "Kr": 83.798, "Rb": 85.4678, "Sr": 87.62,
    "Y": 88.90584, "Zr": 91.224, "Nb": 92.90637, "Mo": 95.95, "Tc": 98.0,
    "Ru": 101.07, "Rh": 102.90550, "Pd": 106.42, "Ag": 107.8682, "Cd": 112.414,
    "In": 114.818, "Sn": 118.710, "Sb": 121.760, "Te": 127.60, "I": 126.90447,
    "Xe": 131.293, "Cs": 132.90545196, "Ba": 137.327, "La": 138.90547,
    "Ce": 140.116, "Pr": 140.90766, "Nd": 144.242, "Pm": 145.0, "Sm": 150.36,
    "Eu": 151.964, "Gd": 157.25, "Tb": 158.92535, "Dy": 162.500,
    "Ho": 164.93033, "Er": 167.259, "Tm": 168.93422, "Yb": 173.045,
    "Lu": 174.9668, "Hf": 178.49, "Ta": 180.94788, "W": 183.84, "Re": 186.207,
    "Os": 190.23, "Ir": 192.217, "Pt": 195.084, "Au": 196.966569,
    "Hg": 200.592, "Tl": 204.38, "Pb": 207.2, "Bi": 208.98040, "Po": 209.0,
    "At": 210.0, "Rn": 222.0, "Fr": 223.0, "Ra": 226.0, "Ac": 227.0,
    "Th": 232.0377, "Pa": 231.03588, "U": 238.02891,
}

_LENGTH = {"m": 1.0, "km": 1000.0, "cm": 0.01, "mm": 0.001, "mi": 1609.344,
           "ft": 0.3048, "in": 0.0254, "yd": 0.9144, "nmi": 1852.0}
_MASS = {"kg": 1.0, "g": 0.001, "mg": 1e-6, "lb": 0.45359237, "oz": 0.028349523125, "t": 1000.0}
_TIME = {"s": 1.0, "min": 60.0, "h": 3600.0, "day": 86400.0, "week": 604800.0, "year": 31557600.0}
_SPEED = {"m/s": 1.0, "km/h": 1000.0 / 3600.0, "mph": 1609.344 / 3600.0, "knot": 1852.0 / 3600.0}
_ENERGY = {"J": 1.0, "kJ": 1000.0, "cal": 4.184, "kcal": 4184.0, "Wh": 3600.0, "kWh": 3.6e6, "eV": 1.602176634e-19}
_PRESSURE = {"Pa": 1.0, "kPa": 1000.0, "bar": 1e5, "atm": 101325.0, "psi": 6894.757293, "mmHg": 133.322387415}
_VOLUME = {"m3": 1.0, "L": 0.001, "mL": 1e-6, "gal": 0.003785411784, "ft3": 0.028316846592}
_CATEGORIES = {
    "length": _LENGTH, "mass": _MASS, "time": _TIME, "speed": _SPEED,
    "energy": _ENERGY, "pressure": _PRESSURE, "volume": _VOLUME,
}
_TEMPERATURE = {"C", "F", "K"}
_ALIASES = {
    "meter": "m", "meters": "m", "metre": "m", "metres": "m",
    "kilometer": "km", "kilometers": "km", "kilometre": "km", "kilometres": "km",
    "centimeter": "cm", "centimeters": "cm", "centimetre": "cm", "centimetres": "cm",
    "millimeter": "mm", "millimeters": "mm", "mile": "mi", "miles": "mi",
    "foot": "ft", "feet": "ft", "inch": "in", "inches": "in", "yard": "yd", "yards": "yd",
    "kilogram": "kg", "kilograms": "kg", "gram": "g", "grams": "g",
    "milligram": "mg", "milligrams": "mg", "pound": "lb", "pounds": "lb",
    "ounce": "oz", "ounces": "oz", "tonne": "t", "tonnes": "t",
    "second": "s", "seconds": "s", "minute": "min", "minutes": "min",
    "hour": "h", "hours": "h", "day": "day", "days": "day",
    "week": "week", "weeks": "week", "year": "year", "years": "year",
    "celsius": "C", "centigrade": "C", "fahrenheit": "F", "kelvin": "K",
    "joule": "J", "joules": "J", "kilojoule": "kJ", "kilojoules": "kJ",
    "calorie": "cal", "calories": "cal", "kilocalorie": "kcal", "kilocalories": "kcal",
    "watt_hour": "Wh", "kilowatt_hour": "kWh",
    "pascal": "Pa", "kilopascal": "kPa", "bar": "bar", "atmosphere": "atm", "atmospheres": "atm",
    "liter": "L", "liters": "L", "litre": "L", "litres": "L",
    "milliliter": "mL", "milliliters": "mL", "millilitre": "mL", "millilitres": "mL",
    "gallon": "gal", "gallons": "gal",
}

_CODONS = {
    "UUU": "F", "UUC": "F", "UUA": "L", "UUG": "L",
    "CUU": "L", "CUC": "L", "CUA": "L", "CUG": "L",
    "AUU": "I", "AUC": "I", "AUA": "I", "AUG": "M",
    "GUU": "V", "GUC": "V", "GUA": "V", "GUG": "V",
    "UCU": "S", "UCC": "S", "UCA": "S", "UCG": "S",
    "CCU": "P", "CCC": "P", "CCA": "P", "CCG": "P",
    "ACU": "T", "ACC": "T", "ACA": "T", "ACG": "T",
    "GCU": "A", "GCC": "A", "GCA": "A", "GCG": "A",
    "UAU": "Y", "UAC": "Y", "UAA": "*", "UAG": "*",
    "CAU": "H", "CAC": "H", "CAA": "Q", "CAG": "Q",
    "AAU": "N", "AAC": "N", "AAA": "K", "AAG": "K",
    "GAU": "D", "GAC": "D", "GAA": "E", "GAG": "E",
    "UGU": "C", "UGC": "C", "UGA": "*", "UGG": "W",
    "CGU": "R", "CGC": "R", "CGA": "R", "CGG": "R",
    "AGU": "S", "AGC": "S", "AGA": "R", "AGG": "R",
    "GGU": "G", "GGC": "G", "GGA": "G", "GGG": "G",
}


class ScienceError(ValueError):
    """Raised when a science input is invalid."""


def _positive(name: str, value: Any) -> float:
    number = float(value)
    if not math.isfinite(number) or number <= 0:
        raise ScienceError("%s must be a positive finite number" % name)
    return number


def _normalize_unit(unit: str) -> str:
    text = str(unit or "").strip()
    if not text:
        raise ScienceError("unit is empty")
    lower = text.lower()
    if lower in _ALIASES:
        return _ALIASES[lower]
    for table in _CATEGORIES.values():
        for key in table:
            if lower == key.lower():
                return key
    for key in _TEMPERATURE:
        if lower == key.lower():
            return key
    return text


def _to_kelvin(value: float, unit: str) -> float:
    if unit == "C":
        return value + 273.15
    if unit == "F":
        return (value - 32.0) * 5.0 / 9.0 + 273.15
    return value


def _from_kelvin(value: float, unit: str) -> float:
    if unit == "C":
        return value - 273.15
    if unit == "F":
        return (value - 273.15) * 9.0 / 5.0 + 32.0
    return value


def constants() -> dict[str, Any]:
    return {"ok": True, "constants": dict(CONSTANTS), "disclosure": DISCLOSURE}


def convert(value, from_unit, to_unit) -> dict[str, Any]:
    source = _normalize_unit(from_unit)
    target = _normalize_unit(to_unit)
    number = float(value)
    if source in _TEMPERATURE and target in _TEMPERATURE:
        result = _from_kelvin(_to_kelvin(number, source), target)
        category = "temperature"
    else:
        category = None
        result = None
        for name, table in _CATEGORIES.items():
            if source in table and target in table:
                category = name
                result = number * table[source] / table[target]
                break
        if result is None:
            raise ScienceError("incompatible units: %s -> %s" % (from_unit, to_unit))
    if not math.isfinite(result):
        raise ScienceError("result is not finite")
    return {
        "ok": True,
        "value": number,
        "from": source,
        "to": target,
        "result": result,
        "category": category,
        "disclosure": DISCLOSURE,
    }


def _parse_formula(formula: str) -> dict[str, int]:
    text = str(formula or "").replace(" ", "")
    if not text:
        raise ScienceError("formula is empty")
    position = 0

    def parse_number() -> int:
        nonlocal position
        start = position
        while position < len(text) and text[position].isdigit():
            position += 1
        return int(text[start:position]) if position > start else 1

    def parse_group(stop=None) -> dict[str, int]:
        nonlocal position
        counts: dict[str, int] = {}
        while position < len(text):
            char = text[position]
            if stop and char == stop:
                break
            if char == "(":
                position += 1
                inner = parse_group(")")
                if position >= len(text) or text[position] != ")":
                    raise ScienceError("unbalanced parentheses")
                position += 1
                multiplier = parse_number()
                for element, count in inner.items():
                    counts[element] = counts.get(element, 0) + count * multiplier
            elif char.isupper():
                start = position
                position += 1
                while position < len(text) and text[position].islower():
                    position += 1
                element = text[start:position]
                if element not in ELEMENTS:
                    raise ScienceError("unknown element: %s" % element)
                multiplier = parse_number()
                counts[element] = counts.get(element, 0) + multiplier
            else:
                raise ScienceError("unexpected character in formula: %s" % char)
        return counts

    counts = parse_group()
    if position != len(text):
        raise ScienceError("unbalanced parentheses")
    return counts


def molar_mass(formula) -> dict[str, Any]:
    counts = _parse_formula(formula)
    mass = sum(ELEMENTS[element] * count for element, count in counts.items())
    return {
        "ok": True,
        "formula": str(formula).replace(" ", ""),
        "molar_mass_g_mol": round(mass, 4),
        "composition": dict(sorted(counts.items())),
        "disclosure": DISCLOSURE,
    }


def ph(concentration_mol_l) -> dict[str, Any]:
    concentration = float(concentration_mol_l)
    if concentration <= 0 or concentration > 1:
        raise ScienceError("concentration must be in (0, 1] mol/L")
    return {"ok": True, "concentration_mol_l": concentration, "ph": -math.log10(concentration), "disclosure": DISCLOSURE}


def dilution(c1=None, v1=None, c2=None, v2=None) -> dict[str, Any]:
    known = {"c1": c1, "v1": v1, "c2": c2, "v2": v2}
    missing = [key for key, value in known.items() if value is None]
    if len(missing) != 1:
        raise ScienceError("exactly one of c1, v1, c2, v2 must be omitted")
    values = {key: float(value) for key, value in known.items() if value is not None}
    if any(value <= 0 for value in values.values()):
        raise ScienceError("all values must be positive")
    target = missing[0]
    if target in ("c1", "v1"):
        if target == "c1":
            values["c1"] = values["c2"] * values["v2"] / values["v1"]
        else:
            values["v1"] = values["c2"] * values["v2"] / values["c1"]
    else:
        if target == "c2":
            values["c2"] = values["c1"] * values["v1"] / values["v2"]
        else:
            values["v2"] = values["c1"] * values["v1"] / values["c2"]
    return {"ok": True, "solved": target, "value": values[target], "values": values, "disclosure": DISCLOSURE}


def orbital_period(semi_major_axis_m, central_mass_kg) -> dict[str, Any]:
    axis = _positive("semi_major_axis_m", semi_major_axis_m)
    mass = _positive("central_mass_kg", central_mass_kg)
    seconds = 2 * math.pi * math.sqrt(axis ** 3 / (CONSTANTS["G"] * mass))
    return {
        "ok": True,
        "period_s": seconds,
        "period_days": seconds / 86400.0,
        "period_years": seconds / 31557600.0,
        "disclosure": DISCLOSURE,
    }


def escape_velocity(mass_kg, radius_m) -> dict[str, Any]:
    mass = _positive("mass_kg", mass_kg)
    radius = _positive("radius_m", radius_m)
    return {"ok": True, "escape_velocity_m_s": math.sqrt(2 * CONSTANTS["G"] * mass / radius), "disclosure": DISCLOSURE}


def schwarzschild_radius(mass_kg) -> dict[str, Any]:
    mass = _positive("mass_kg", mass_kg)
    return {"ok": True, "schwarzschild_radius_m": 2 * CONSTANTS["G"] * mass / CONSTANTS["c"] ** 2, "disclosure": DISCLOSURE}


def dna_complement(sequence) -> dict[str, Any]:
    text = str(sequence or "").strip().upper()
    if not text or any(char not in "ACGT" for char in text):
        raise ScienceError("DNA must contain only A, C, G, T")
    return {"ok": True, "dna": text, "complement": text.translate(str.maketrans("ACGT", "TGCA")), "disclosure": DISCLOSURE}


DNA_BINARY = {"A": "00", "C": "01", "G": "10", "T": "11"}
BINARY_DNA = {value: key for key, value in DNA_BINARY.items()}


def dna_binary(sequence) -> dict[str, Any]:
    text = str(sequence or "").strip().upper()
    if not text or any(char not in "ACGT" for char in text):
        raise ScienceError("DNA must contain only A, C, G, T")
    binary = "".join(DNA_BINARY[char] for char in text)
    return {
        "ok": True,
        "dna": text,
        "binary": binary,
        "bases": len(text),
        "bits": len(binary),
        "bytes": len(binary) // 8,
        "disclosure": DISCLOSURE + " Two bits per base; this is a representation, not a genome file format.",
    }


def binary_dna(binary) -> dict[str, Any]:
    text = "".join(str(binary or "").split())
    if not text or any(char not in "01" for char in text):
        raise ScienceError("binary DNA must contain only 0 and 1")
    if len(text) % 2:
        raise ScienceError("binary DNA length must be even")
    dna = "".join(BINARY_DNA[text[index:index + 2]] for index in range(0, len(text), 2))
    return {
        "ok": True,
        "binary": text,
        "dna": dna,
        "bases": len(dna),
        "bits": len(text),
        "disclosure": DISCLOSURE,
    }


def transcribe(dna) -> dict[str, Any]:
    text = str(dna or "").strip().upper()
    if not text or any(char not in "ACGT" for char in text):
        raise ScienceError("DNA must contain only A, C, G, T")
    return {"ok": True, "dna": text, "mrna": text.replace("T", "U"), "disclosure": DISCLOSURE}


def translate(mrna) -> dict[str, Any]:
    text = str(mrna or "").strip().upper().replace("T", "U")
    if not text or any(char not in "ACGU" for char in text):
        raise ScienceError("RNA must contain only A, C, G, U")
    protein = []
    for index in range(0, len(text) - 2, 3):
        codon = text[index:index + 3]
        amino = _CODONS.get(codon)
        if amino is None:
            raise ScienceError("invalid codon: %s" % codon)
        if amino == "*":
            break
        protein.append(amino)
    return {"ok": True, "mrna": text, "protein": "".join(protein), "disclosure": DISCLOSURE}


def gc_content(sequence) -> dict[str, Any]:
    text = str(sequence or "").strip().upper()
    if not text or any(char not in "ACGTU" for char in text):
        raise ScienceError("sequence must contain only A, C, G, T, U")
    gc = sum(1 for char in text if char in "GC")
    return {"ok": True, "length": len(text), "gc": gc, "gc_fraction": gc / len(text), "disclosure": DISCLOSURE}


def rf_wavelength(frequency_hz) -> dict[str, Any]:
    frequency = _positive("frequency_hz", frequency_hz)
    return {"ok": True, "frequency_hz": frequency, "wavelength_m": CONSTANTS["c"] / frequency, "disclosure": DISCLOSURE}


def rf_frequency(wavelength_m) -> dict[str, Any]:
    wavelength = _positive("wavelength_m", wavelength_m)
    return {"ok": True, "wavelength_m": wavelength, "frequency_hz": CONSTANTS["c"] / wavelength, "disclosure": DISCLOSURE}


def photon_energy(wavelength_nm) -> dict[str, Any]:
    wavelength = _positive("wavelength_nm", wavelength_nm) * 1e-9
    joules = CONSTANTS["h"] * CONSTANTS["c"] / wavelength
    return {
        "ok": True,
        "wavelength_nm": wavelength_nm,
        "energy_j": joules,
        "energy_ev": joules / CONSTANTS["e"],
        "disclosure": DISCLOSURE,
    }


def friis_path_loss(frequency_hz, distance_m) -> dict[str, Any]:
    frequency = _positive("frequency_hz", frequency_hz)
    distance = _positive("distance_m", distance_m)
    loss = 20 * math.log10(4 * math.pi * distance * frequency / CONSTANTS["c"])
    return {
        "ok": True,
        "frequency_hz": frequency,
        "distance_m": distance,
        "path_loss_db": loss,
        "disclosure": DISCLOSURE + " Free-space far-field model only.",
    }


def power_density(power_w, distance_m, gain=1.0) -> dict[str, Any]:
    power = _positive("power_w", power_w)
    distance = _positive("distance_m", distance_m)
    gain_value = _positive("gain", gain)
    return {
        "ok": True,
        "power_w": power,
        "distance_m": distance,
        "gain": gain_value,
        "power_density_w_m2": power * gain_value / (4 * math.pi * distance * distance),
        "disclosure": DISCLOSURE + " Isotropic far-field estimate; not an exposure compliance measurement.",
    }


def dbm_to_watts(dbm) -> dict[str, Any]:
    value = float(dbm)
    return {"ok": True, "dbm": value, "watts": 10 ** ((value - 30) / 10), "disclosure": DISCLOSURE}


def watts_to_dbm(watts) -> dict[str, Any]:
    value = _positive("watts", watts)
    return {"ok": True, "watts": value, "dbm": 10 * math.log10(value) + 30, "disclosure": DISCLOSURE}


def uv_band(wavelength_nm) -> dict[str, Any]:
    wavelength = _positive("wavelength_nm", wavelength_nm)
    if wavelength < 100:
        band = "vacuum UV"
    elif wavelength < 280:
        band = "UVC"
    elif wavelength < 315:
        band = "UVB"
    elif wavelength < 400:
        band = "UVA"
    elif wavelength < 700:
        band = "visible"
    elif wavelength < 1_000_000:
        band = "infrared"
    else:
        band = "far infrared"
    return {"ok": True, "wavelength_nm": wavelength, "band": band, "disclosure": DISCLOSURE}


def uv_index_category(index) -> dict[str, Any]:
    value = float(index)
    if value < 0:
        raise ScienceError("UV index must be non-negative")
    if value < 3:
        category, guidance = "low", "Minimal protection needed for most people."
    elif value < 6:
        category, guidance = "moderate", "Seek shade at midday and cover exposed skin."
    elif value < 8:
        category, guidance = "high", "Protection needed; reduce midday exposure."
    elif value < 11:
        category, guidance = "very high", "Extra protection; avoid midday sun."
    else:
        category, guidance = "extreme", "Avoid midday sun and use full protection."
    return {
        "ok": True,
        "uv_index": value,
        "category": category,
        "guidance": guidance,
        "disclosure": "Generic UV-index guidance. It is not medical advice; follow local health guidance.",
    }


def bacterial_growth(initial, doubling_time_min, minutes) -> dict[str, Any]:
    population = _positive("initial", initial)
    doubling = _positive("doubling_time_min", doubling_time_min)
    elapsed = float(minutes)
    if elapsed < 0:
        raise ScienceError("minutes must be non-negative")
    return {
        "ok": True,
        "initial": population,
        "doubling_time_min": doubling,
        "minutes": elapsed,
        "population": population * 2 ** (elapsed / doubling),
        "disclosure": DISCLOSURE + " Exponential model with a constant doubling time.",
    }


def cfu_per_ml(colonies, dilution_factor, volume_ml) -> dict[str, Any]:
    count = float(colonies)
    if count < 0:
        raise ScienceError("colonies must be non-negative")
    dilution = _positive("dilution_factor", dilution_factor)
    volume = _positive("volume_ml", volume_ml)
    return {
        "ok": True,
        "colonies": count,
        "dilution_factor": dilution,
        "volume_ml": volume,
        "cfu_per_ml": count / (dilution * volume),
        "disclosure": DISCLOSURE + " Plate-count estimate only.",
    }


def reverse_complement(sequence) -> dict[str, Any]:
    data = dna_complement(sequence)
    return {
        "ok": True,
        "dna": data["dna"],
        "reverse_complement": data["complement"][::-1],
        "disclosure": DISCLOSURE,
    }


def find_orfs(sequence, min_aa=10) -> dict[str, Any]:
    text = str(sequence or "").strip().upper()
    if not text or any(char not in "ACGT" for char in text):
        raise ScienceError("DNA must contain only A, C, G, T")
    minimum = max(1, int(min_aa))
    orfs = []
    for frame in range(3):
        for start in range(frame, len(text) - 2, 3):
            if text[start:start + 3] != "ATG":
                continue
            for end in range(start, len(text) - 2, 3):
                if text[end:end + 3] in ("TAA", "TAG", "TGA"):
                    protein = translate(text[start:end + 3])["protein"]
                    if len(protein) >= minimum:
                        orfs.append({
                            "frame": frame + 1,
                            "start": start + 1,
                            "end": end + 3,
                            "length_aa": len(protein),
                            "protein": protein,
                        })
                    break
    return {"ok": True, "orfs": orfs[:10], "count": len(orfs), "disclosure": DISCLOSURE}


def text() -> str:
    lines = [
        "VOIDAI science (deterministic reference toolkit):",
        "- constants",
        "- convert VALUE FROM TO",
        "- molar FORMULA",
        "- ph CONCENTRATION_MOL_L",
        "- orbit SEMI_MAJOR_AXIS_M CENTRAL_MASS_KG",
        "- escape MASS_KG RADIUS_M",
        "- schwarzschild MASS_KG",
        "- dna SEQUENCE | transcribe DNA | translate MRNA | gc SEQUENCE",
        "- revcomp DNA | orf DNA | binary DNA | unbinary BITS",
        "- rf_wavelength FREQ_HZ | rf_frequency WAVELENGTH_M",
        "- photon WAVELENGTH_NM | uv WAVELENGTH_NM | uv_index INDEX",
        "- friis FREQ_HZ DISTANCE_M",
        "- power_density POWER_W DISTANCE_M [GAIN]",
        "- dbm VALUE (dBm <-> watts)",
        "- growth N0 DOUBLING_MIN MINUTES",
        "- cfu COLONIES DILUTION_FRACTION VOLUME_ML",
        "",
        DISCLOSURE,
    ]
    return "\n".join(lines)


# --- Verifiable index -------------------------------------------------------
#
# The functions above calculate. This section indexes what is known, with a
# `compute` expression on every numeric entry so `verify_index()` can catch a
# typo in this file, and a `status` on every non-numeric entry so a claim cannot
# drift into sounding settled.

INDEX_DOC_URL = "https://github.com/jvoidial/void-ai-apk/blob/main/docs/ATLAS.md"

_EPS0 = 8.8541878128e-12
_INDEX_NS = dict(CONSTANTS)
_INDEX_NS.update({"eps0": _EPS0, "pi": math.pi, "sqrt": math.sqrt})


def _index_entry(entry_id, title, category, claim, summary, keywords, source,
                 value=None, unit=None, compute=None, tol=None, status=None):
    row = {
        "id": entry_id,
        "title": title,
        "category": category,
        "claim": claim,
        "summary": summary,
        "keywords": tuple(keywords),
        "source": source,
        "url": INDEX_DOC_URL,
    }
    if value is not None:
        row["value"] = value
    if unit:
        row["unit"] = unit
    if compute:
        row["compute"] = compute
    if tol is not None:
        row["tol"] = tol
    if status:
        row["status"] = status
    return row


EXACT = "SI defining constant, exact by definition (BIPM SI brochure, 9th edition)"
MEASURED = "CODATA 2018 recommended value"

INDEX = (
    _index_entry("speed-of-light", "Speed of light in vacuum", "physics", "science",
                 "Exact in SI because the metre is defined from it.",
                 ("light", "c", "exact"), EXACT,
                 value=299792458.0, unit="m/s", compute="c", tol=0.0),
    _index_entry("planck", "Planck constant", "physics", "science",
                 "Exact in SI since 2019; links photon energy to frequency.",
                 ("planck", "quantum", "exact"), EXACT,
                 value=6.62607015e-34, unit="J*s", compute="h", tol=0.0),
    _index_entry("elementary-charge", "Elementary charge", "physics", "science",
                 "Exact in SI; the charge of a proton.",
                 ("charge", "electron", "exact"), EXACT,
                 value=1.602176634e-19, unit="C", compute="e", tol=0.0),
    _index_entry("boltzmann", "Boltzmann constant", "physics", "science",
                 "Exact in SI; converts temperature to energy.",
                 ("boltzmann", "entropy", "exact"), EXACT,
                 value=1.380649e-23, unit="J/K", compute="k_B", tol=0.0),
    _index_entry("avogadro", "Avogadro constant", "chemistry", "science",
                 "Exact in SI; fixes the mole.",
                 ("mole", "avogadro", "exact"), EXACT,
                 value=6.02214076e23, unit="1/mol", compute="N_A", tol=0.0),
    _index_entry("gas-constant", "Molar gas constant", "chemistry", "science",
                 "Derived exactly from Avogadro and Boltzmann.",
                 ("gas", "thermodynamics"), "Derived: R = N_A * k_B",
                 value=8.31446261815324, unit="J/(mol*K)", compute="N_A*k_B", tol=1e-9),
    _index_entry("faraday", "Faraday constant", "chemistry", "science",
                 "Charge of one mole of electrons.",
                 ("faraday", "electrochemistry"), "Derived: F = N_A * e",
                 value=96485.33212331001, unit="C/mol", compute="N_A*e", tol=1e-6),
    _index_entry("gravitational", "Newtonian constant of gravitation", "physics", "science",
                 "Measured, not exact; the least precise constant in common use.",
                 ("gravity", "newton", "measured"), MEASURED,
                 value=6.67430e-11, unit="m^3/(kg*s^2)", compute="G", tol=0.0),
    _index_entry("fine-structure", "Fine-structure constant", "physics", "science",
                 "Dimensionless coupling of electromagnetism.",
                 ("alpha", "coupling"), MEASURED,
                 value=7.2973525693e-3, unit="dimensionless",
                 compute="e**2/(4*pi*eps0*hbar*c)", tol=1e-9),
    _index_entry("fine-structure-inverse", "Inverse fine-structure constant", "physics",
                 "science", "One over alpha, near 137.",
                 ("alpha", "137"), MEASURED,
                 value=137.035999084, unit="dimensionless",
                 compute="1/7.2973525693e-3", tol=1e-6),
    _index_entry("bohr-radius", "Bohr radius", "physics", "science",
                 "Most probable electron distance in the hydrogen ground state.",
                 ("hydrogen", "atom"), MEASURED,
                 value=5.29177210903e-11, unit="m",
                 compute="4*pi*eps0*hbar**2/(m_e*e**2)", tol=1e-12),
    _index_entry("rydberg-energy", "Rydberg energy", "physics", "science",
                 "Ionisation energy of hydrogen; the Hartree is twice this.",
                 ("hydrogen", "ionisation"), MEASURED,
                 value=13.605693122994, unit="eV",
                 compute="m_e*e**3/(8*eps0**2*h**2)", tol=1e-9),
    _index_entry("planck-length", "Planck length", "physics", "science",
                 "Scale where quantum gravity is expected to matter.",
                 ("planck", "quantum gravity"), "Derived from G, hbar, c",
                 value=1.616255e-35, unit="m", compute="sqrt(hbar*G/c**3)", tol=1e-4),
    _index_entry("planck-time", "Planck time", "physics", "science",
                 "Time for light to cross a Planck length.",
                 ("planck", "time"), "Derived from G, hbar, c",
                 value=5.391247e-44, unit="s", compute="sqrt(hbar*G/c**5)", tol=1e-4),
    _index_entry("euler-cube", "Euler characteristic of a cube", "geometry", "science",
                 "Vertices minus edges plus faces is two for every convex polyhedron.",
                 ("euler", "polyhedron", "topology"), "Euler's polyhedron formula",
                 value=2.0, unit="dimensionless", compute="8-12+6", tol=0.0),
    _index_entry("golden-ratio", "Golden ratio", "geometry", "science",
                 "The positive root of x^2 = x + 1.",
                 ("golden", "phi"), "Definition phi = (1+sqrt(5))/2",
                 value=1.618033988749895, unit="dimensionless",
                 compute="(1+sqrt(5))/2", tol=1e-12),
    _index_entry("pi", "Pi", "mathematics", "science",
                 "Circumference over diameter.",
                 ("pi", "circle"), "Definition",
                 value=3.141592653589793, unit="dimensionless", compute="pi", tol=0.0),
    _index_entry("pythagoras", "Pythagorean relation", "geometry", "science",
                 "The squares of the legs of a right triangle add to the square of the hypotenuse.",
                 ("triangle", "pythagoras"), "Euclid, Elements I.47",
                 value=25.0, unit="dimensionless", compute="3**2+4**2", tol=0.0),
    _index_entry("platonic-solids", "Platonic solids", "geometry", "science",
                 "Exactly five convex regular polyhedra exist.",
                 ("platonic", "polyhedra"), "Euclid, Elements XIII",
                 value=5.0, unit="count", compute="5", tol=0.0),
    _index_entry("hydrogen-level-2", "Hydrogen level n=2", "physics", "science",
                 "Bohr levels fall as minus the Rydberg energy over n squared.",
                 ("hydrogen", "bohr", "spectrum"), "Bohr model",
                 value=-3.4014232807485, unit="eV",
                 compute="-13.605693122994/2**2", tol=1e-9),
    _index_entry("shell-capacity", "Electron shell capacity", "chemistry", "science",
                 "Shell n holds at most 2n^2 electrons.",
                 ("shell", "orbital", "periodic"), "Aufbau principle with Pauli exclusion",
                 value=18.0, unit="electrons", compute="2*3**2", tol=0.0),
    _index_entry("kepler-third", "Kepler third law for Earth", "astronomy", "science",
                 "The square of the period scales with the cube of the semi-major axis.",
                 ("kepler", "orbit"), "Kepler, Harmonices Mundi (1619)",
                 value=3.15577e7, unit="s",
                 compute="sqrt(4*pi**2*AU**3/(G*M_sun))", tol=100.0),
    _index_entry("lc-resonance", "LC resonance frequency", "physics", "science",
                 "A 1 mH inductor with a 1 nF capacitor resonates near 159 kHz.",
                 ("resonance", "inductor", "capacitor"), "Thomson's formula",
                 value=159154.94309189535, unit="Hz",
                 compute="1/(2*pi*sqrt(1e-3*1e-9))", tol=1e-6),
    _index_entry("pair-production", "Pair production threshold", "physics", "science",
                 "A photon needs twice the electron rest energy to make an electron pair.",
                 ("photon", "pair", "threshold"), "Special relativity",
                 value=1.021997, unit="MeV", compute="2*m_e*c**2/e/1e6", tol=1e-5),
    _index_entry("absolute-zero", "Absolute zero", "physics", "science",
                 "The lower bound of thermodynamic temperature.",
                 ("zero", "kelvin"), "Thermodynamics",
                 value=-273.15, unit="degC", compute="0-273.15", tol=0.0),
    _index_entry("half-life-law", "Half-life law", "physics", "science",
                 "After one half-life exactly half the sample remains.",
                 ("decay", "half-life"), "Radioactive decay law",
                 value=0.5, unit="fraction", compute="2**(-5730/5730)", tol=0.0),
    _index_entry("carbon-14", "Carbon-14 half-life", "physics", "science",
                 "The basis of radiocarbon dating.",
                 ("carbon", "dating"), "NUBASE evaluation",
                 value=5730.0, unit="years", status="measured: 5730 +/- 40 years"),
    _index_entry("uranium-238", "Uranium-238 half-life", "physics", "science",
                 "Long enough that it is still present in the crust.",
                 ("uranium", "geology"), "NUBASE evaluation",
                 value=4.468e9, unit="years", status="measured"),
    _index_entry("potassium-40", "Potassium-40 half-life", "physics", "science",
                 "Used to date rocks older than radiocarbon allows.",
                 ("potassium", "dating"), "NUBASE evaluation",
                 value=1.248e9, unit="years", status="measured"),
    _index_entry("muon-lifetime", "Muon mean lifetime", "physics", "science",
                 "Short enough that reaching the ground depends on time dilation.",
                 ("muon", "relativity"), "Particle Data Group",
                 value=2.1969811e-6, unit="s", status="measured"),
    _index_entry("bell-bound", "Bell inequality bound", "physics", "science",
                 "No local hidden-variable theory exceeds two in the CHSH combination.",
                 ("bell", "chsh", "locality"), "Bell (1964); CHSH (1969)",
                 value=2.0, unit="CHSH", compute="2", tol=0.0),
    _index_entry("tsirelson", "Tsirelson bound", "physics", "science",
                 "Quantum mechanics tops out at twice the square root of two.",
                 ("tsirelson", "quantum", "bound"), "Tsirelson (1980)",
                 value=2.8284271247461903, unit="CHSH", compute="2*sqrt(2)", tol=0.0),
    _index_entry("aspect-1982", "Aspect experiment", "physics", "science",
                 "Polarisation correlations violated Bell's inequality.",
                 ("aspect", "1982", "experiment"), "Aspect, Grangier, Roger (1982)",
                 status="experiment: violation reported; loophole-free tests in 2015"),
    _index_entry("loophole-free-2015", "Loophole-free Bell tests", "physics", "science",
                 "Three groups closed the detection and locality loopholes in 2015.",
                 ("2015", "bell", "experiment"),
                 "Hensen et al.; Giustina et al.; Shalm et al. (2015)",
                 status="experiment: consistent with quantum mechanics, no signalling"),
    _index_entry("no-cloning", "No-cloning theorem", "physics", "science",
                 "An unknown quantum state cannot be copied exactly.",
                 ("cloning", "quantum information"), "Wootters and Zurek; Dieks (1982)",
                 status="theorem: proved, not an engineering limit"),
    _index_entry("principia", "Principia published", "history", "science",
                 "Newton sets out motion and gravitation.",
                 ("newton", "1687"), "Newton, Principia (1687)", status="1687"),
    _index_entry("annus-mirabilis", "Einstein's annus mirabilis", "history", "science",
                 "Four papers in one year: quanta, Brownian motion, relativity, mass-energy.",
                 ("einstein", "1905"), "Annalen der Physik 17 (1905)", status="1905"),
    _index_entry("general-relativity", "General relativity", "history", "science",
                 "Gravity as curvature, confirmed by the 1919 eclipse.",
                 ("einstein", "1915"), "Einstein (1915); Eddington expedition (1919)",
                 status="1915"),
    _index_entry("matrix-mechanics", "Matrix mechanics", "history", "science",
                 "Heisenberg's paper starts modern quantum theory.",
                 ("heisenberg", "1925"), "Zeitschrift fur Physik (1925)", status="1925"),
    _index_entry("uncertainty", "Uncertainty principle", "history", "science",
                 "Position and momentum cannot both be sharp.",
                 ("heisenberg", "1927"), "Heisenberg (1927)", status="1927"),
    _index_entry("godel", "Incompleteness theorems", "history", "science",
                 "Any consistent formal system strong enough for arithmetic has true statements it cannot prove.",
                 ("godel", "1931", "logic"), "Godel (1931)", status="1931"),
    _index_entry("turing", "Turing machine", "history", "science",
                 "Computation defined abstractly; halting shown undecidable.",
                 ("turing", "1936"), "Turing (1936)", status="1936"),
    _index_entry("shannon", "Information theory", "history", "science",
                 "The bit is defined and channel capacity proved.",
                 ("shannon", "1948"), "Bell System Technical Journal (1948)", status="1948"),
    _index_entry("dna-structure", "DNA double helix", "history", "science",
                 "The structure is published, building on Franklin's diffraction data.",
                 ("dna", "1953"), "Watson and Crick (1953)", status="1953"),
    _index_entry("bell-1964", "Bell's inequality paper", "history", "science",
                 "Locality and quantum predictions become experimentally separable.",
                 ("bell", "1964"), "Physics 1, 195 (1964)", status="1964"),
    _index_entry("arpanet", "First ARPANET link", "history", "science",
                 "Two nodes exchange the first message.",
                 ("internet", "1969"), "UCLA to Stanford Research Institute (1969)",
                 status="1969"),
    _index_entry("www", "World Wide Web proposal", "history", "science",
                 "Berners-Lee proposes hypertext over the internet.",
                 ("web", "1989"), "CERN (1989)", status="1989"),
    _index_entry("higgs", "Higgs boson announced", "history", "science",
                 "ATLAS and CMS report a new boson.",
                 ("higgs", "2012"), "CERN (4 July 2012)", status="2012"),
    _index_entry("gravitational-waves", "Gravitational waves detected", "history", "science",
                 "LIGO observes a binary black hole merger.",
                 ("ligo", "2015"), "LIGO and Virgo (announced 2016)", status="2015"),
    _index_entry("black-hole-image", "First black hole image", "history", "science",
                 "The Event Horizon Telescope images M87*.",
                 ("eht", "2019"), "Event Horizon Telescope (2019)", status="2019"),
    _index_entry("alphafold", "AlphaFold2 at CASP14", "history", "science",
                 "Protein structure prediction reaches experimental accuracy.",
                 ("protein", "2020"), "CASP14 assessment (2020); Jumper et al. (2021)",
                 status="2020"),
    _index_entry("riemann", "Riemann hypothesis", "mathematics", "hypothesis",
                 "All non-trivial zeros of the zeta function have real part one half. Unproved.",
                 ("riemann", "zeta", "millennium"), "Millennium Prize, Clay Institute (2000)",
                 status="open"),
    _index_entry("p-vs-np", "P versus NP", "mathematics", "hypothesis",
                 "Whether every efficiently checkable problem is efficiently solvable. Unresolved.",
                 ("complexity", "millennium"), "Millennium Prize, Clay Institute (2000)",
                 status="open"),
    _index_entry("navier-stokes", "Navier-Stokes existence and smoothness", "mathematics",
                 "hypothesis",
                 "Whether smooth solutions exist for all time in three dimensions. Unresolved.",
                 ("fluid", "pde", "millennium"), "Millennium Prize, Clay Institute (2000)",
                 status="open"),
    _index_entry("yang-mills", "Yang-Mills existence and mass gap", "physics", "hypothesis",
                 "Whether a quantum Yang-Mills theory exists with a positive mass gap. Unresolved.",
                 ("gauge", "millennium"), "Millennium Prize, Clay Institute (2000)",
                 status="open"),
    _index_entry("birch-swinnerton-dyer", "Birch and Swinnerton-Dyer conjecture",
                 "mathematics", "hypothesis",
                 "Relates the rank of an elliptic curve to the order of its L-function zero. Unresolved.",
                 ("elliptic", "millennium"), "Millennium Prize, Clay Institute (2000)",
                 status="open"),
    _index_entry("hodge", "Hodge conjecture", "mathematics", "hypothesis",
                 "Whether certain cohomology classes are algebraic. Unresolved.",
                 ("hodge", "geometry", "millennium"), "Millennium Prize, Clay Institute (2000)",
                 status="open"),
    _index_entry("poincare", "Poincare conjecture", "mathematics", "science",
                 "Every simply connected closed three-manifold is a sphere. Proved by Perelman.",
                 ("poincare", "topology", "millennium"), "Perelman (2002-2003); prize declined",
                 status="solved: Perelman, 2002-2003, verified 2006"),
    _index_entry("collatz", "Collatz conjecture", "mathematics", "hypothesis",
                 "Whether the 3n+1 map always reaches one. Checked far, not proved.",
                 ("collatz", "conjecture"), "Collatz (1937)", status="open"),
    _index_entry("goldbach", "Goldbach conjecture", "mathematics", "hypothesis",
                 "Whether every even number above two is a sum of two primes. Unresolved.",
                 ("goldbach", "primes"), "Goldbach (1742)", status="open"),
    _index_entry("twin-primes", "Twin prime conjecture", "mathematics", "hypothesis",
                 "Whether infinitely many prime pairs differ by two. Unresolved.",
                 ("primes", "twin"), "Bounded gaps proved by Zhang (2013); infinitude open",
                 status="open"),
    _index_entry("fermat", "Fermat's last theorem", "mathematics", "science",
                 "No positive integers satisfy a^n + b^n = c^n for n above two.",
                 ("fermat", "wiles"), "Wiles (1994), with Taylor",
                 status="solved: Wiles, 1994"),
    _index_entry("four-colour", "Four colour theorem", "mathematics", "science",
                 "Four colours suffice for any planar map.",
                 ("colour", "graph"), "Appel and Haken (1976); Robertson et al. (1996)",
                 status="solved: Appel and Haken, 1976"),
)

MILLENNIUM = ("riemann", "p-vs-np", "navier-stokes", "yang-mills",
              "birch-swinnerton-dyer", "hodge", "poincare")


def index_by_id(entry_id):
    for entry in INDEX:
        if entry["id"] == entry_id:
            return entry
    return None


def _index_value(expression):
    return float(eval(expression, {"__builtins__": {}}, dict(_INDEX_NS)))


def verify_index():
    """Recompute every numeric entry and return the ones that disagree."""
    problems = []
    for entry in INDEX:
        if "compute" not in entry or "value" not in entry:
            continue
        try:
            computed = _index_value(entry["compute"])
        except Exception as error:
            problems.append({"id": entry["id"], "error": str(error)})
            continue
        tolerance = entry.get("tol", 1e-9)
        if abs(computed - entry["value"]) > tolerance:
            problems.append({"id": entry["id"], "stated": entry["value"],
                             "computed": computed,
                             "difference": abs(computed - entry["value"]),
                             "tolerance": tolerance})
    return problems


def open_problems():
    return [entry for entry in INDEX if entry.get("status") == "open"]


def solved_problems():
    return [entry for entry in INDEX if str(entry.get("status", "")).startswith("solved")]


def millennium():
    return [index_by_id(entry_id) for entry_id in MILLENNIUM]


def index_summary():
    numeric = [entry for entry in INDEX if "compute" in entry]
    return {
        "entries": len(INDEX),
        "numeric": len(numeric),
        "open": len(open_problems()),
        "solved": len(solved_problems()),
        "millennium": len(MILLENNIUM),
        "problems": verify_index(),
        "doc": INDEX_DOC_URL,
    }


def atlas_rows():
    """Rows shaped for atlas._entry()."""
    return tuple({
        "id": entry["id"],
        "title": entry["title"],
        "category": entry["category"],
        "claim": entry["claim"],
        "summary": entry["summary"],
        "keywords": entry["keywords"],
        "url": entry["url"],
    } for entry in INDEX)


def index_text():
    lines = ["%d entries, %d numeric, %d open, %d solved"
             % (len(INDEX), len([e for e in INDEX if "compute" in e]),
                len(open_problems()), len(solved_problems()))]
    for entry in INDEX:
        lines.append("%-22s %-12s %s" % (entry["id"], entry["category"], entry["title"]))
    return "\n".join(lines)
