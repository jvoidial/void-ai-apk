"""Epidemic and viral kinetics arithmetic, plus the standard genetic code.

These are the textbook relations: the herd-immunity threshold from R0, the
exponential growth rate from R0 and the serial interval, multiplicity of
infection, exponential decay of a viral load, and codon translation under the
standard code. Nothing here is a clinical prediction or medical advice.
"""

from __future__ import annotations

import math

DISCLOSURE = (
    "Epidemic and viral arithmetic from standard relations. R0 and half-lives "
    "are inputs, not measurements; results describe a model, not an outbreak, "
    "and are not medical advice."
)

BASES = "UCAG"
AMINO_ACIDS = "FFLLSSSSYY**CC*WLLLLPPPPHHQQRRRRIIIMTTTTNNKKSSRRVVVVAAAADDEEGGGG"
CODON_TABLE = {
    a + b + c: AMINO_ACIDS[i * 16 + j * 4 + k]
    for i, a in enumerate(BASES)
    for j, b in enumerate(BASES)
    for k, c in enumerate(BASES)
}
COMPLEMENT = {"A": "U", "U": "A", "G": "C", "C": "G"}


def _positive(name: str, value) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError("%s must be a number" % name)
    if number <= 0:
        raise ValueError("%s must be greater than zero" % name)
    return number


def herd_immunity(r0) -> dict:
    """Fraction of a population that must be immune to stop sustained spread."""
    basic = _positive("r0", r0)
    if basic <= 1.0:
        return {"r0": basic, "threshold": 0.0, "percent": 0.0,
                "note": "R0 at or below 1 does not sustain an outbreak",
                "disclosure": DISCLOSURE}
    threshold = 1.0 - 1.0 / basic
    return {"r0": basic, "threshold": threshold, "percent": threshold * 100.0,
            "disclosure": DISCLOSURE}


def growth(r0, serial_interval_days) -> dict:
    """Exponential growth rate and doubling time from R0."""
    basic = _positive("r0", r0)
    serial = _positive("serial_interval_days", serial_interval_days)
    rate = math.log(basic) / serial
    doubling = math.log(2.0) / rate if rate else None
    return {"r0": basic, "serial_interval_days": serial,
            "growth_rate_per_day": rate, "doubling_time_days": doubling,
            "disclosure": DISCLOSURE}


def multiplicity(moi) -> dict:
    """Poisson infection: fraction of cells infected at a given MOI."""
    value = float(moi)
    if value < 0:
        raise ValueError("moi must not be negative")
    infected = 1.0 - math.exp(-value)
    return {"moi": value, "infected_fraction": infected,
            "uninfected_fraction": math.exp(-value),
            "disclosure": DISCLOSURE}


def load_decay(initial, half_life_hours, hours) -> dict:
    """Viral load after a time, given a half-life."""
    start = _positive("initial", initial)
    half = _positive("half_life_hours", half_life_hours)
    elapsed = float(hours)
    if elapsed < 0:
        raise ValueError("hours must not be negative")
    remaining = start * 0.5 ** (elapsed / half)
    return {"initial": start, "half_life_hours": half, "hours": elapsed,
            "remaining": remaining, "fraction": remaining / start,
            "log10_reduction": math.log10(start / remaining) if remaining else None,
            "disclosure": DISCLOSURE}


def translate(sequence, stop_at_stop=False) -> dict:
    """Translate a nucleotide sequence with the standard genetic code."""
    raw = str(sequence or "").upper().replace("T", "U").replace(" ", "")
    if not raw:
        raise ValueError("sequence must not be empty")
    bad = sorted({letter for letter in raw if letter not in "UCAG"})
    if bad:
        raise ValueError("unexpected nucleotides: %s" % ", ".join(bad))
    protein = []
    codons = []
    for index in range(0, len(raw) - 2, 3):
        codon = raw[index:index + 3]
        amino = CODON_TABLE[codon]
        codons.append({"codon": codon, "amino_acid": amino})
        protein.append(amino)
        if amino == "*" and stop_at_stop:
            break
    return {"sequence": raw, "length": len(raw), "codons": codons,
            "protein": "".join(protein), "complete_codons": len(codons),
            "leftover": len(raw) % 3, "disclosure": DISCLOSURE}


def codon_table() -> dict:
    """The code itself, with the counts that make it checkable."""
    amino_acids = sorted(set(AMINO_ACIDS))
    return {
        "codons": dict(sorted(CODON_TABLE.items())),
        "codon_count": len(CODON_TABLE),
        "amino_acid_count": len([item for item in amino_acids if item != "*"]),
        "stop_codons": sorted(codon for codon, amino in CODON_TABLE.items() if amino == "*"),
        "start_codon": "AUG",
        "disclosure": DISCLOSURE,
    }


def reverse_complement(sequence) -> dict:
    """Reverse complement of a nucleotide sequence."""
    raw = str(sequence or "").upper().replace("T", "U").replace(" ", "")
    if not raw:
        raise ValueError("sequence must not be empty")
    bad = sorted({letter for letter in raw if letter not in COMPLEMENT})
    if bad:
        raise ValueError("unexpected nucleotides: %s" % ", ".join(bad))
    return {"sequence": raw,
            "reverse_complement": "".join(COMPLEMENT[letter] for letter in reversed(raw)),
            "disclosure": DISCLOSURE}


def scan() -> dict:
    return {
        "ok": True,
        "herd_immunity_measles_r0_12": herd_immunity(12)["percent"],
        "herd_immunity_r0_2_5": herd_immunity(2.5)["percent"],
        "doubling_days_r0_2_5_serial_5": growth(2.5, 5)["doubling_time_days"],
        "infected_fraction_at_moi_1": multiplicity(1)["infected_fraction"],
        "codons": codon_table()["codon_count"],
        "disclosure": DISCLOSURE,
    }


def text() -> str:
    lines = ["EPIDEMIC AND VIRAL ARITHMETIC", ""]
    for r0 in (1.5, 2.5, 5.0, 12.0):
        row = herd_immunity(r0)
        lines.append("  R0 %5.1f  herd immunity %5.1f%%  doubling %5.2f d at a 5 d serial interval"
                     % (r0, row["percent"], growth(r0, 5)["doubling_time_days"]))
    lines.append("")
    lines.append("  MOI 1.0 infects %.1f%% of cells" % (multiplicity(1)["infected_fraction"] * 100))
    lines.append("  %d codons, %d amino acids, stops %s"
                 % (codon_table()["codon_count"], codon_table()["amino_acid_count"],
                    ", ".join(codon_table()["stop_codons"])))
    lines.append("  AUG GCU UAA translates to %s"
                 % translate("AUGGCUUAA", stop_at_stop=True)["protein"])
    lines.append("boundary: " + DISCLOSURE)
    return "\n".join(lines)
