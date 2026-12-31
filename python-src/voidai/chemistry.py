"""Chemistry arithmetic: formulas, moles, balancing, gases, pH and energy.

Every number comes from IUPAC 2021 atomic weights and CODATA constants, so a
result can be checked against a textbook. Balancing solves an integer null
space exactly, which means an unbalanced equation is an error rather than a
guess.
"""

from __future__ import annotations

import math
import re
from fractions import Fraction

DISCLOSURE = (
    "Chemistry arithmetic from IUPAC atomic weights. Molar masses are for "
    "natural isotopic abundance, pH assumes ideal behaviour, and no result is "
    "a safety, dosage, or laboratory instruction."
)

ATOMIC_MASS = {
    "H": 1.008, "He": 4.002602, "Li": 6.94, "Be": 9.0121831, "B": 10.81,
    "C": 12.011, "N": 14.007, "O": 15.999, "F": 18.998403163, "Ne": 20.1797,
    "Na": 22.98976928, "Mg": 24.305, "Al": 26.9815385, "Si": 28.085,
    "P": 30.973761998, "S": 32.06, "Cl": 35.45, "Ar": 39.948, "K": 39.0983,
    "Ca": 40.078, "Sc": 44.955908, "Ti": 47.867, "V": 50.9415, "Cr": 51.9961,
    "Mn": 54.938044, "Fe": 55.845, "Co": 58.933194, "Ni": 58.6934,
    "Cu": 63.546, "Zn": 65.38, "Ga": 69.723, "Ge": 72.630, "As": 74.921595,
    "Se": 78.971, "Br": 79.904, "Kr": 83.798, "Rb": 85.4678, "Sr": 87.62,
    "Y": 88.90584, "Zr": 91.224, "Nb": 92.90637, "Mo": 95.95, "Ag": 107.8682,
    "Cd": 112.414, "In": 114.818, "Sn": 118.710, "Sb": 121.760, "Te": 127.60,
    "I": 126.90447, "Xe": 131.293, "Cs": 132.90545196, "Ba": 137.327,
    "La": 138.90547, "Ce": 140.116, "Pt": 195.084, "Au": 196.966569,
    "Hg": 200.592, "Tl": 204.38, "Pb": 207.2, "Bi": 208.98040, "Th": 232.0377,
    "U": 238.02891,
}

GAS_CONSTANT_J = 8.314462618
GAS_CONSTANT_L_ATM = 0.082057366080960
FARADAY = 96485.33212
KW_25C = 1.0e-14
STP_MOLAR_VOLUME_L = 22.41396954


def _tokenise(formula: str):
    text = str(formula or "").strip()
    if not text:
        raise ValueError("formula must not be empty")
    return re.findall(r"[A-Z][a-z]?|\d+|\(|\)|\.|·|\*", text)


def _parse_group(tokens, index, multiplier=1):
    counts = {}
    while index < len(tokens):
        token = tokens[index]
        if token == ")":
            return counts, index + 1
        if token == "(":
            inner, index = _parse_group(tokens, index + 1)
            factor = 1
            if index < len(tokens) and tokens[index].isdigit():
                factor = int(tokens[index])
                index += 1
            for element, count in inner.items():
                counts[element] = counts.get(element, 0) + count * factor
            continue
        if token in (".", "·", "*"):
            index += 1
            factor = 1
            if index < len(tokens) and tokens[index].isdigit():
                factor = int(tokens[index])
                index += 1
            inner, index = _parse_group(tokens, index)
            for element, count in inner.items():
                counts[element] = counts.get(element, 0) + count * factor
            continue
        if re.fullmatch(r"[A-Z][a-z]?", token):
            if token not in ATOMIC_MASS:
                raise ValueError("unknown element: %s" % token)
            index += 1
            count = 1
            if index < len(tokens) and tokens[index].isdigit():
                count = int(tokens[index])
                index += 1
            counts[token] = counts.get(token, 0) + count
            continue
        raise ValueError("unexpected token in formula: %s" % token)
    return counts, index


def composition(formula) -> dict:
    """Element counts for a formula, including nested groups and hydrates."""
    tokens = _tokenise(formula)
    counts, index = _parse_group(tokens, 0)
    if index != len(tokens):
        raise ValueError("trailing text in formula: %s" % str(formula))
    if not counts:
        raise ValueError("formula has no elements: %s" % str(formula))
    return counts


def molar_mass(formula) -> dict:
    """Molar mass in g/mol from natural-abundance atomic weights."""
    counts = composition(formula)
    total = sum(ATOMIC_MASS[element] * count for element, count in counts.items())
    return {
        "formula": str(formula),
        "molar_mass_g_mol": total,
        "elements": dict(sorted(counts.items())),
        "mass_percent": {element: ATOMIC_MASS[element] * count / total * 100.0
                         for element, count in sorted(counts.items())},
        "disclosure": DISCLOSURE,
    }


def moles(mass_g, formula) -> dict:
    mass = float(mass_g)
    if mass < 0:
        raise ValueError("mass must not be negative")
    molar = molar_mass(formula)
    return {"mass_g": mass, "moles": mass / molar["molar_mass_g_mol"],
            "molar_mass_g_mol": molar["molar_mass_g_mol"],
            "particles": mass / molar["molar_mass_g_mol"] * 6.02214076e23,
            "disclosure": DISCLOSURE}


def _split_equation(equation: str):
    text = str(equation or "").replace("=>", "->").replace("=", "->")
    if "->" not in text:
        raise ValueError("equation needs '->' between reactants and products")
    left, right = text.split("->", 1)
    sides = []
    for side in (left, right):
        species = [part.strip() for part in side.split("+") if part.strip()]
        if not species:
            raise ValueError("each side of the equation needs at least one species")
        sides.append(species)
    return sides


def _parse_term(species: str):
    match = re.match(r"^(\d+)?\s*(.+)$", species.strip())
    if not match:
        raise ValueError("cannot read species: %s" % species)
    return int(match.group(1) or 1), match.group(2).strip()


def balance(equation) -> dict:
    """Balance an equation exactly over the rationals, then scale to integers."""
    left, right = _split_equation(equation)
    species = []
    signs = []
    for side, sign in ((left, 1), (right, -1)):
        for item in side:
            coefficient, formula = _parse_term(item)
            counts = composition(formula)
            species.append((formula, coefficient, counts))
            signs.append(sign)

    elements = sorted({element for _, _, counts in species for element in counts})
    rows = [[signs[i] * species[i][2].get(element, 0) for i in range(len(species))]
            for element in elements]
    matrix = [[Fraction(value) for value in row] for row in rows]

    # Null space of the composition matrix: free variables set to 1 in turn.
    pivot_rows = []
    row_count = len(matrix)
    column_count = len(species)
    pivot_column = 0
    for row in range(row_count):
        if pivot_column >= column_count:
            break
        candidate = next((r for r in range(row, row_count) if matrix[r][pivot_column] != 0), None)
        if candidate is None:
            pivot_column += 1
            row -= 1
            continue
        matrix[row], matrix[candidate] = matrix[candidate], matrix[row]
        factor = matrix[row][pivot_column]
        matrix[row] = [value / factor for value in matrix[row]]
        for other in range(row_count):
            if other != row and matrix[other][pivot_column] != 0:
                multiplier = matrix[other][pivot_column]
                matrix[other] = [a - multiplier * b for a, b in zip(matrix[other], matrix[row])]
        pivot_rows.append(pivot_column)
        pivot_column += 1

    free_columns = [c for c in range(column_count) if c not in pivot_rows]
    if not free_columns:
        raise ValueError("equation has only the trivial solution; check the species")
    if len(free_columns) > 1:
        raise ValueError("equation is underdetermined: %d free species" % len(free_columns))

    solution = [Fraction(0)] * column_count
    solution[free_columns[0]] = Fraction(1)
    for row, column in enumerate(pivot_rows):
        solution[column] = -matrix[row][free_columns[0]]

    if any(value <= 0 for value in solution):
        solution = [-value for value in solution]
    if any(value <= 0 for value in solution):
        raise ValueError("no positive integer solution found")

    scale = 1
    for value in solution:
        scale = scale * value.denominator // math.gcd(scale, value.denominator)
    integers = [int(value * scale) for value in solution]
    divisor = 0
    for value in integers:
        divisor = math.gcd(divisor, value)
    if divisor:
        integers = [value // divisor for value in integers]

    balanced = []
    cursor = 0
    for side_name, side in (("reactants", left), ("products", right)):
        for item in side:
            coefficient, formula = _parse_term(item)
            balanced.append({"side": side_name, "formula": formula,
                             "coefficient": integers[cursor]})
            cursor += 1
    return {
        "equation": str(equation),
        "coefficients": integers,
        "species": balanced,
        "balanced": " + ".join(
            ("%d %s" % (item["coefficient"], item["formula"])) if item["coefficient"] != 1
            else item["formula"]
            for item in balanced if item["side"] == "reactants") + " -> " + " + ".join(
            ("%d %s" % (item["coefficient"], item["formula"])) if item["coefficient"] != 1
            else item["formula"]
            for item in balanced if item["side"] == "products"),
        "disclosure": DISCLOSURE,
    }


def ideal_gas(pressure_atm=None, volume_l=None, moles_n=None, temperature_k=None) -> dict:
    """Solve the ideal gas law for whichever variable is missing."""
    given = {"pressure_atm": pressure_atm, "volume_l": volume_l,
             "moles": moles_n, "temperature_k": temperature_k}
    missing = [name for name, value in given.items() if value is None]
    if len(missing) != 1:
        raise ValueError("leave exactly one of pressure, volume, moles, temperature unset")
    p, v, n, t = pressure_atm, volume_l, moles_n, temperature_k
    target = missing[0]
    if target == "pressure_atm":
        p = n * GAS_CONSTANT_L_ATM * t / v
    elif target == "volume_l":
        v = n * GAS_CONSTANT_L_ATM * t / p
    elif target == "moles":
        n = p * v / (GAS_CONSTANT_L_ATM * t)
    else:
        t = p * v / (n * GAS_CONSTANT_L_ATM)
    for name, value in (("pressure_atm", p), ("volume_l", v), ("moles", n), ("temperature_k", t)):
        if value is not None and float(value) <= 0:
            raise ValueError("%s must be greater than zero" % name)
    return {"pressure_atm": p, "volume_l": v, "moles": n, "temperature_k": t,
            "solved_for": target, "disclosure": DISCLOSURE}


def ph(concentration_m, ka=None) -> dict:
    """pH of a strong acid/base or a weak acid, ideal solution."""
    concentration = float(concentration_m)
    if concentration <= 0:
        raise ValueError("concentration must be greater than zero")
    if ka is None:
        hydrogen = concentration
        kind = "strong"
    else:
        ka_value = float(ka)
        if ka_value <= 0:
            raise ValueError("ka must be greater than zero")
        hydrogen = (-ka_value + math.sqrt(ka_value ** 2 + 4 * ka_value * concentration)) / 2
        kind = "weak"
    return {"concentration_m": concentration, "ka": ka, "kind": kind,
            "h_m": hydrogen, "ph": -math.log10(hydrogen),
            "oh_m": KW_25C / hydrogen, "poh": -math.log10(KW_25C / hydrogen),
            "disclosure": DISCLOSURE}


def gibbs(delta_h_kj, delta_s_kj_per_k, temperature_k=298.15) -> dict:
    """Gibbs free energy and the temperature where the sign flips."""
    dh = float(delta_h_kj)
    ds = float(delta_s_kj_per_k)
    t = float(temperature_k)
    if t <= 0:
        raise ValueError("temperature must be greater than zero")
    delta_g = dh - t * ds
    crossover = dh / ds if ds else None
    return {"delta_h_kj": dh, "delta_s_kj_per_k": ds, "temperature_k": t,
            "delta_g_kj": delta_g, "spontaneous": delta_g < 0,
            "crossover_k": crossover, "disclosure": DISCLOSURE}


def arrhenius(a, activation_kj, temperature_k) -> dict:
    """Rate constant from the Arrhenius equation."""
    pre_exponential = float(a)
    activation = float(activation_kj) * 1000.0
    t = float(temperature_k)
    if pre_exponential <= 0 or t <= 0:
        raise ValueError("A and temperature must be greater than zero")
    k = pre_exponential * math.exp(-activation / (GAS_CONSTANT_J * t))
    return {"a": pre_exponential, "activation_kj": float(activation_kj),
            "temperature_k": t, "k": k, "disclosure": DISCLOSURE}


def nernst(e0_v, electrons, quotient) -> dict:
    """Cell potential with the Nernst equation at 298.15 K."""
    e0 = float(e0_v)
    n = float(electrons)
    q = float(quotient)
    if n <= 0 or q <= 0:
        raise ValueError("electrons and reaction quotient must be greater than zero")
    potential = e0 - (GAS_CONSTANT_J * 298.15 / (n * FARADAY)) * math.log(q)
    return {"e0_v": e0, "electrons": n, "quotient": q, "e_v": potential,
            "disclosure": DISCLOSURE}


def scan() -> dict:
    return {
        "ok": True,
        "water_g_mol": molar_mass("H2O")["molar_mass_g_mol"],
        "glucose_g_mol": molar_mass("C6H12O6")["molar_mass_g_mol"],
        "methane_combustion": balance("CH4 + O2 -> CO2 + H2O")["balanced"],
        "stp_molar_volume_l": ideal_gas(pressure_atm=1.0, moles_n=1.0,
                                        temperature_k=273.15)["volume_l"],
        "ph_001m_hcl": ph(0.01)["ph"],
        "disclosure": DISCLOSURE,
    }


def text() -> str:
    lines = ["CHEMISTRY ARITHMETIC", ""]
    for formula in ("H2O", "NaCl", "C6H12O6", "Ca(OH)2", "CuSO4.5H2O"):
        try:
            row = molar_mass(formula)
            lines.append("  %-14s %8.3f g/mol" % (formula, row["molar_mass_g_mol"]))
        except ValueError as error:
            lines.append("  %-14s %s" % (formula, error))
    lines.append("")
    for equation in ("CH4 + O2 -> CO2 + H2O", "Fe + O2 -> Fe2O3",
                     "C3H8 + O2 -> CO2 + H2O"):
        try:
            lines.append("  " + balance(equation)["balanced"])
        except ValueError as error:
            lines.append("  %s: %s" % (equation, error))
    lines.append("")
    lines.append("  1 mol gas at STP occupies %.3f L" % STP_MOLAR_VOLUME_L)
    lines.append("  0.01 M HCl has pH %.2f; 0.01 M NaOH has pH %.2f"
                 % (ph(0.01)["ph"], 14 - ph(0.01)["ph"]))
    lines.append("boundary: " + DISCLOSURE)
    return "\n".join(lines)
