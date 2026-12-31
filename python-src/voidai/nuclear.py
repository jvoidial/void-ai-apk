"""Atomic levels, nuclear binding, fusion and fission arithmetic.

Every value here is computed from published constants (CODATA 2018, AME2020
atomic masses) and can be checked against a handbook. The semi-empirical mass
formula is a model: it reproduces the binding curve to within about 1%, not to
the last digit. Nothing here is a measurement, a reactor, or a claim of gain.
"""

from __future__ import annotations

import math

DISCLOSURE = (
    "Atomic and nuclear arithmetic from published constants. The semi-empirical "
    "mass formula is an approximation, Q-values are mass differences, and none of "
    "this is a reactor design, a measurement, or evidence of net energy gain."
)

RYDBERG_EV = 13.605693122994
RYDBERG_M = 1.0973731568160e7
RYDBERG_H_M = 1.09677583e7
BOHR_RADIUS_M = 5.29177210903e-11
AMU_MEV = 931.49410242
KEV_PER_MEV = 1000.0
COULOMB_MEV_FM = 1.4399645
PLANCK_EV_S = 4.135667696e-15
HC_EV_NM = 1239.841984
WIEN_M_K = 2.897771955e-3
STEFAN_BOLTZMANN = 5.670374419e-8
BOLTZMANN_EV = 8.617333262e-5
EARTH_RADIUS_M = 6.371e6
SPEED_OF_LIGHT = 299792458.0

# Bethe-Weizsaecker coefficients in MeV (Wapstra-style fit).
SEMF = {"volume": 15.75, "surface": 17.8, "coulomb": 0.711, "asymmetry": 23.7,
        "pairing": 12.0}

# Atomic masses in u (AME2020).
MASSES_U = {
    "n": 1.00866491595,
    "p": 1.007276466621,
    "H-1": 1.00782503207,
    "H-2": 2.01410177785,
    "H-3": 3.01604928199,
    "He-3": 3.01602931914,
    "He-4": 4.00260325413,
    "Li-6": 6.015122795,
    "U-235": 235.0439299,
    "Ba-141": 140.914411,
    "Kr-92": 91.926156,
}


def _positive(name: str, value) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        raise ValueError("%s must be a number" % name)
    if number <= 0:
        raise ValueError("%s must be greater than zero" % name)
    return number


def hydrogen_level(n) -> dict:
    """Bohr energy of hydrogen level n, in eV (negative, bound)."""
    n = _positive("n", n)
    if n != int(n):
        raise ValueError("n must be a whole number")
    energy = -RYDBERG_EV / (n * n)
    return {"n": int(n), "energy_ev": energy,
            "binding_ev": -energy,
            "radius_m": BOHR_RADIUS_M * n * n,
            "disclosure": DISCLOSURE}


def hydrogenic_ion(z, n) -> dict:
    """Hydrogen-like ion energy: -13.6 eV * Z^2 / n^2."""
    z = _positive("z", z)
    n = _positive("n", n)
    energy = -RYDBERG_EV * z * z / (n * n)
    return {"z": int(z), "n": int(n), "energy_ev": energy,
            "disclosure": DISCLOSURE}


def rydberg_wavelength(n_lower, n_upper) -> dict:
    """Wavelength in nm for a hydrogen transition n_upper -> n_lower."""
    low = _positive("n_lower", n_lower)
    high = _positive("n_upper", n_upper)
    if high <= low:
        raise ValueError("n_upper must be greater than n_lower")
    inverse = RYDBERG_H_M * (1.0 / (low * low) - 1.0 / (high * high))
    wavelength_m = 1.0 / inverse
    return {
        "n_lower": int(low),
        "n_upper": int(high),
        "wavelength_nm": wavelength_m * 1e9,
        "energy_ev": HC_EV_NM / (wavelength_m * 1e9),
        "series": {1: "Lyman", 2: "Balmer", 3: "Paschen",
                   4: "Brackett", 5: "Pfund"}.get(int(low), "n=%d" % int(low)),
        "disclosure": DISCLOSURE,
    }


def hydrogen_series() -> dict:
    """First line of each hydrogen series, plus the series limit."""
    rows = []
    for low in (1, 2, 3, 4, 5):
        first = rydberg_wavelength(low, low + 1)
        limit_m = 1.0 / (RYDBERG_H_M * (1.0 / (low * low)))
        rows.append({
            "series": first["series"],
            "first_transition": "%d->%d" % (low + 1, low),
            "wavelength_nm": first["wavelength_nm"],
            "limit_nm": limit_m * 1e9,
        })
    return {"series": rows, "rydberg_constant_m": RYDBERG_H_M,
            "disclosure": DISCLOSURE}


def binding_energy(z, a) -> dict:
    """Semi-empirical (Bethe-Weizsaecker) binding energy in MeV."""
    z = _positive("z", z)
    a = _positive("a", a)
    if z > a:
        raise ValueError("z cannot exceed a")
    volume = SEMF["volume"] * a
    surface = SEMF["surface"] * a ** (2.0 / 3.0)
    coulomb = SEMF["coulomb"] * z * (z - 1) / a ** (1.0 / 3.0)
    asymmetry = SEMF["asymmetry"] * (a - 2 * z) ** 2 / a
    if int(a) % 2 == 0 and int(z) % 2 == 0:
        pairing = SEMF["pairing"] / math.sqrt(a)
    elif int(a) % 2 == 1 and int(z) % 2 == 1:
        pairing = -SEMF["pairing"] / math.sqrt(a)
    else:
        pairing = 0.0
    total = volume - surface - coulomb - asymmetry + pairing
    return {
        "z": int(z), "a": int(a),
        "binding_mev": total,
        "per_nucleon_mev": total / a,
        "terms": {"volume": volume, "surface": -surface, "coulomb": -coulomb,
                  "asymmetry": -asymmetry, "pairing": pairing},
        "disclosure": DISCLOSURE,
    }


def binding_curve(step: int = 4) -> dict:
    """Binding energy per nucleon across the valley of stability."""
    rows = []
    for a in range(4, 240, step):
        z = round(a / (1.98 + 0.0155 * a ** (2.0 / 3.0)))
        if z < 1 or z > a:
            continue
        rows.append({"a": a, "z": z,
                     "per_nucleon_mev": binding_energy(z, a)["per_nucleon_mev"]})
    peak = max(rows, key=lambda row: row["per_nucleon_mev"])
    return {"points": rows, "peak": peak, "disclosure": DISCLOSURE}


def mass_defect(reactants, products) -> dict:
    """Mass difference of two nuclide lists, in u and MeV."""
    def total(items):
        mass = 0.0
        for name in items or []:
            key = str(name)
            if key not in MASSES_U:
                raise ValueError("unknown nuclide %s; known: %s" % (
                    key, ", ".join(sorted(MASSES_U))))
            mass += MASSES_U[key]
        return mass
    left = total(reactants)
    right = total(products)
    if not left or not right:
        raise ValueError("both sides need at least one nuclide")
    delta_u = left - right
    return {"delta_u": delta_u, "q_mev": delta_u * AMU_MEV,
            "disclosure": DISCLOSURE}


def fusion_dt() -> dict:
    """D + T -> He-4 + n, the easiest fusion reaction."""
    result = mass_defect(["H-2", "H-3"], ["He-4", "n"])
    result.update({
        "reaction": "H-2 + H-3 -> He-4 + n",
        "energy_split_mev": {"neutron": 14.1, "alpha": 3.5},
        "disclosure": DISCLOSURE,
    })
    return result


def fusion_dd() -> dict:
    """D + D -> He-3 + n (one of the two D-D branches)."""
    result = mass_defect(["H-2", "H-2"], ["He-3", "n"])
    result.update({"reaction": "H-2 + H-2 -> He-3 + n", "disclosure": DISCLOSURE})
    return result


def fission_u235() -> dict:
    """U-235 + n -> Ba-141 + Kr-92 + 3n, one representative split."""
    result = mass_defect(["U-235", "n"], ["Ba-141", "Kr-92", "n", "n", "n"])
    result.update({"reaction": "U-235 + n -> Ba-141 + Kr-92 + 3n",
                   "disclosure": DISCLOSURE})
    return result


def coulomb_barrier(z1, z2, radius_fm=5.0) -> dict:
    """Classical Coulomb barrier between two nuclei, in MeV."""
    z1 = _positive("z1", z1)
    z2 = _positive("z2", z2)
    radius = _positive("radius_fm", radius_fm)
    barrier = COULOMB_MEV_FM * z1 * z2 / radius
    return {"z1": int(z1), "z2": int(z2), "radius_fm": radius,
            "barrier_mev": barrier,
            "note": "fusion below the barrier happens by tunnelling; the D-T "
                    "cross-section peaks near 64 keV in the lab frame",
            "disclosure": DISCLOSURE}


def decay(initial, half_life_s, time_s) -> dict:
    """Radioactive decay and activity."""
    n0 = _positive("initial", initial)
    half = _positive("half_life_s", half_life_s)
    t = float(time_s)
    if t < 0:
        raise ValueError("time must not be negative")
    lam = math.log(2.0) / half
    remaining = n0 * math.exp(-lam * t)
    return {"initial": n0, "half_life_s": half, "time_s": t,
            "remaining": remaining, "fraction": remaining / n0,
            "decayed": n0 - remaining, "decay_constant_per_s": lam,
            "activity_bq": lam * remaining,
            "disclosure": DISCLOSURE}


def lawson_dt() -> dict:
    """Lawson triple product and ignition temperature for D-T."""
    return {
        "triple_product_kev_s_m3": 3.0e21,
        "ignition_temperature_kev": 15.0,
        "reaction": "H-2 + H-3 -> He-4 + n",
        "note": "n*T*tau at ignition; the ITER target is Q=10, not ignition",
        "disclosure": DISCLOSURE,
    }


def energy_states(levels_ev, temperature_k) -> dict:
    """Boltzmann populations of a set of energy levels."""
    levels = [float(x) for x in (levels_ev or [])]
    if not levels:
        raise ValueError("at least one level is required")
    t = _positive("temperature_k", temperature_k)
    kt = BOLTZMANN_EV * t
    weights = [math.exp(-(e - min(levels)) / kt) for e in levels]
    total = sum(weights)
    populations = [w / total for w in weights]
    mean = sum(p * e for p, e in zip(populations, levels))
    return {"levels_ev": levels, "temperature_k": t,
            "kt_ev": kt, "partition_function": total,
            "populations": populations, "mean_energy_ev": mean,
            "disclosure": DISCLOSURE}


def planck_peak(temperature_k) -> dict:
    """Wien peak wavelength and Stefan-Boltzmann radiance."""
    t = _positive("temperature_k", temperature_k)
    peak_m = WIEN_M_K / t
    return {"temperature_k": t, "peak_m": peak_m, "peak_nm": peak_m * 1e9,
            "radiance_w_m2": STEFAN_BOLTZMANN * t ** 4,
            "photon_energy_ev": HC_EV_NM / (peak_m * 1e9),
            "disclosure": DISCLOSURE}


def scan() -> dict:
    return {
        "ok": True,
        "constants": {"rydberg_ev": RYDBERG_EV, "amu_mev": AMU_MEV,
                      "bohr_radius_m": BOHR_RADIUS_M},
        "hydrogen": hydrogen_series(),
        "fusion_dt_mev": fusion_dt()["q_mev"],
        "fusion_dd_mev": fusion_dd()["q_mev"],
        "fission_u235_mev": fission_u235()["q_mev"],
        "binding_peak": binding_curve()["peak"],
        "disclosure": DISCLOSURE,
    }


def text() -> str:
    lines = ["NUCLEAR AND ATOMIC ARITHMETIC", ""]
    lines.append("hydrogen series (vacuum):")
    for row in hydrogen_series()["series"]:
        lines.append("  %-8s %-7s first line %8.2f nm   limit %8.2f nm" % (
            row["series"], row["first_transition"], row["wavelength_nm"],
            row["limit_nm"]))
    lines.append("")
    lines.append("reactions:")
    for name, item in (("D-T", fusion_dt()), ("D-D", fusion_dd()),
                       ("U-235 fission", fission_u235())):
        lines.append("  %-14s %-28s Q = %6.2f MeV" % (
            name, item["reaction"], item["q_mev"]))
    peak = binding_curve()["peak"]
    lines.append("")
    lines.append("binding energy per nucleon peaks near A=%d at %.2f MeV" % (
        peak["a"], peak["per_nucleon_mev"]))
    lines.append("D-T Coulomb barrier at 5 fm: %.2f MeV" % coulomb_barrier(1, 1)["barrier_mev"])
    lines.append("boundary: " + DISCLOSURE)
    return "\n".join(lines)
