"""Geomagnetic field arithmetic and the Schumann cavity.

Field strength, dip angle, L-shell, gyrofrequencies and cutoff rigidity follow
the standard dipole formulas and agree with surface measurements to a few
percent. The Schumann block reports the simple cavity model next to the
measured resonances, because the simple model does not reproduce them: it
overestimates the fundamental by about 35%, and that gap is the interesting
part rather than something to hide.
"""

from __future__ import annotations

import math

DISCLOSURE = (
    "Dipole geomagnetic arithmetic and a spherical-cavity model. The Schumann "
    "model overestimates the measured fundamental, so the measured values are "
    "reported alongside it. Nothing here is a measurement, a prediction, or an "
    "effect on a person."
)

EARTH_RADIUS_M = 6.371e6
SPEED_OF_LIGHT = 299792458.0
# mu0 * m / (4*pi) for the Earth dipole, T m^3 (m = 7.94e22 A m^2).
DIPOLE_T_M3 = 7.94e15
PROTON_MHZ_PER_T = 42.577478518
ELECTRON_GHZ_PER_T = 28.02495164
STORMER_GV = 14.9

MEASURED_SCHUMANN_HZ = (7.83, 14.3, 20.8, 27.3, 33.8)


def _latitude(value) -> float:
    try:
        lat = float(value)
    except (TypeError, ValueError):
        raise ValueError("latitude must be a number of degrees")
    if not -90.0 <= lat <= 90.0:
        raise ValueError("latitude must be between -90 and 90 degrees")
    return lat


def dipole_field(latitude_deg=0.0, radius_m=EARTH_RADIUS_M) -> dict:
    """Total field strength of a centred dipole, in tesla and microtesla."""
    lat = _latitude(latitude_deg)
    radius = float(radius_m)
    if radius <= 0:
        raise ValueError("radius must be greater than zero")
    horizontal = DIPOLE_T_M3 / radius ** 3
    total = horizontal * math.sqrt(1.0 + 3.0 * math.sin(math.radians(lat)) ** 2)
    return {"latitude_deg": lat, "radius_m": radius,
            "field_t": total, "field_ut": total * 1e6,
            "horizontal_t": horizontal,
            "vertical_t": 2.0 * horizontal * math.sin(math.radians(lat)),
            "disclosure": DISCLOSURE}


def dip_angle(latitude_deg) -> dict:
    """Inclination of the field: tan(I) = 2 tan(latitude)."""
    lat = _latitude(latitude_deg)
    angle = math.degrees(math.atan(2.0 * math.tan(math.radians(lat))))
    return {"latitude_deg": lat, "dip_deg": angle, "disclosure": DISCLOSURE}


def l_shell(latitude_deg) -> dict:
    """McIlwain L for a dipole field line through this latitude."""
    lat = _latitude(latitude_deg)
    cosine = math.cos(math.radians(lat))
    if abs(cosine) < 1e-9:
        raise ValueError("L-shell is unbounded at the pole")
    return {"latitude_deg": lat, "l_shell": 1.0 / cosine ** 2,
            "disclosure": DISCLOSURE}


def gyrofrequency(field_t, particle="proton") -> dict:
    """Cyclotron frequency of a charged particle in a magnetic field."""
    field = float(field_t)
    if field < 0:
        raise ValueError("field must not be negative")
    key = str(particle or "proton").strip().lower()
    if key in ("p", "proton", "h+"):
        hz = PROTON_MHZ_PER_T * 1e6 * field
        name = "proton"
    elif key in ("e", "electron"):
        hz = ELECTRON_GHZ_PER_T * 1e9 * field
        name = "electron"
    else:
        raise ValueError("particle must be proton or electron")
    return {"particle": name, "field_t": field, "frequency_hz": hz,
            "period_s": 1.0 / hz if hz else None, "disclosure": DISCLOSURE}


def cutoff_rigidity(latitude_deg) -> dict:
    """Stormer vertical cutoff rigidity in GV."""
    lat = _latitude(latitude_deg)
    rigidity = STORMER_GV * math.cos(math.radians(lat)) ** 4
    return {"latitude_deg": lat, "rigidity_gv": rigidity,
            "disclosure": DISCLOSURE}


def schumann(n=1) -> dict:
    """Simple spherical-cavity resonance, next to the measured value."""
    try:
        order = int(n)
    except (TypeError, ValueError):
        raise ValueError("n must be a whole number")
    if order < 1:
        raise ValueError("n must be at least 1")
    base = SPEED_OF_LIGHT / (2.0 * math.pi * EARTH_RADIUS_M)
    model = base * math.sqrt(order * (order + 1))
    measured = MEASURED_SCHUMANN_HZ[order - 1] if order <= len(MEASURED_SCHUMANN_HZ) else None
    return {"n": order, "model_hz": model, "measured_hz": measured,
            "deviation_percent": None if measured is None else (model / measured - 1.0) * 100.0,
            "disclosure": DISCLOSURE}


def schumann_table() -> dict:
    rows = [schumann(n) for n in range(1, len(MEASURED_SCHUMANN_HZ) + 1)]
    ratios = []
    first_measured = MEASURED_SCHUMANN_HZ[0]
    for row in rows:
        theory = math.sqrt(row["n"] * (row["n"] + 1)) / math.sqrt(2.0)
        ratios.append({"n": row["n"],
                       "measured_ratio": row["measured_hz"] / first_measured,
                       "theory_ratio": theory})
    return {"rows": rows, "harmonic_ratios": ratios,
            "note": "the simple model assumes perfectly conducting boundaries; "
                    "the real cavity has a lossy lower ionosphere, which shifts "
                    "every mode and makes the measured harmonics run a few "
                    "percent above sqrt(n(n+1))",
            "disclosure": DISCLOSURE}


def scan() -> dict:
    equator = dipole_field(0.0)
    pole = dipole_field(90.0)
    return {
        "ok": True,
        "equator_ut": equator["field_ut"],
        "pole_ut": pole["field_ut"],
        "dip_at_45": dip_angle(45.0)["dip_deg"],
        "l_shell_at_60": l_shell(60.0)["l_shell"],
        "proton_hz_at_equator": gyrofrequency(equator["field_t"], "proton")["frequency_hz"],
        "electron_hz_at_equator": gyrofrequency(equator["field_t"], "electron")["frequency_hz"],
        "schumann": schumann_table(),
        "disclosure": DISCLOSURE,
    }


def text() -> str:
    lines = ["GEOMAGNETIC ARITHMETIC", ""]
    lines.append("dipole field at the surface:")
    for lat in (0.0, 30.0, 45.0, 60.0, 75.0):
        row = dipole_field(lat)
        lines.append("  lat %5.1f deg  B = %5.1f uT  dip = %6.1f deg  L = %5.2f" % (
            lat, row["field_ut"], dip_angle(lat)["dip_deg"], l_shell(lat)["l_shell"]))
    lines.append("  lat  90.0 deg  B = %5.1f uT  (L-shell unbounded at the pole)"
                 % dipole_field(90.0)["field_ut"])
    lines.append("")
    lines.append("Schumann cavity: model vs measured")
    for row in schumann_table()["rows"]:
        lines.append("  n=%d  model %6.2f Hz   measured %5.2f Hz   deviation %+6.1f%%" % (
            row["n"], row["model_hz"], row["measured_hz"], row["deviation_percent"]))
    lines.append("")
    lines.append("boundary: " + DISCLOSURE)
    return "\n".join(lines)
