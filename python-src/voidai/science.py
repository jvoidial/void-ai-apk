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
