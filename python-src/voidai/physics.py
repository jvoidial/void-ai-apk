"""Deterministic SI physics calculator for VOIDAI.

This module is a calculator, not a simulator, measurement device, or
professional engineering/safety analysis. Results assume ideal conditions,
consistent SI units, and the stated formula.
"""

from __future__ import annotations

import math
from typing import Any

DISCLOSURE = (
    "Deterministic SI calculator. Results assume ideal conditions, consistent "
    "units, and the stated formula. This is not a physical simulation, "
    "measurement, or professional engineering/safety analysis."
)

STANDARD_GRAVITY = 9.80665
GRAVITATIONAL_CONSTANT = 6.67430e-11
SPEED_OF_LIGHT = 299792458.0
PLANCK_CONSTANT = 6.62607015e-34
GAS_CONSTANT = 8.314462618


class PhysicsError(ValueError):
    """Raised when a formula, argument, or result is invalid."""


def _number(name: str, value: Any) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise PhysicsError("%s must be a number" % name)
    number = float(value)
    if not math.isfinite(number):
        raise PhysicsError("%s must be finite" % name)
    return number


def _nonzero(name: str, value: float) -> float:
    if value == 0:
        raise PhysicsError("%s must be non-zero" % name)
    return value


FORMULAS: dict[str, dict[str, Any]] = {}


def _formula(name, args, units, result_unit, description, aliases=(), defaults=None):
    def register(fn):
        entry = {
            "name": name,
            "args": tuple(args),
            "units": dict(units),
            "result_unit": result_unit,
            "description": description,
            "aliases": tuple(aliases),
            "defaults": dict(defaults or {}),
            "fn": fn,
        }
        FORMULAS[name] = entry
        for alias in aliases:
            FORMULAS[alias] = entry
        return fn

    return register


@_formula("force", ("mass", "acceleration"), {"mass": "kg", "acceleration": "m/s^2"}, "N", "F = m * a.", aliases=("newton", "f_ma"))
def _force(mass, acceleration):
    return mass * acceleration


@_formula("acceleration", ("initial_velocity", "final_velocity", "time"), {"initial_velocity": "m/s", "final_velocity": "m/s", "time": "s"}, "m/s^2", "a = (v - u) / t.")
def _acceleration(initial_velocity, final_velocity, time):
    return (final_velocity - initial_velocity) / _nonzero("time", time)


@_formula("velocity", ("initial_velocity", "acceleration", "time"), {"initial_velocity": "m/s", "acceleration": "m/s^2", "time": "s"}, "m/s", "v = u + a * t.")
def _velocity(initial_velocity, acceleration, time):
    return initial_velocity + acceleration * time


@_formula("displacement", ("initial_velocity", "time", "acceleration"), {"initial_velocity": "m/s", "time": "s", "acceleration": "m/s^2"}, "m", "s = u * t + 0.5 * a * t^2.")
def _displacement(initial_velocity, time, acceleration):
    return initial_velocity * time + 0.5 * acceleration * time * time


@_formula("velocity_squared", ("initial_velocity", "acceleration", "displacement"), {"initial_velocity": "m/s", "acceleration": "m/s^2", "displacement": "m"}, "m/s", "v = sqrt(u^2 + 2 * a * s).")
def _velocity_squared(initial_velocity, acceleration, displacement):
    squared = initial_velocity * initial_velocity + 2 * acceleration * displacement
    if squared < 0:
        raise PhysicsError("u^2 + 2*a*s is negative; check the direction of acceleration")
    return math.sqrt(squared)


@_formula("weight", ("mass",), {"mass": "kg"}, "N", "W = m * g with g = 9.80665 m/s^2.", aliases=("weight_force",))
def _weight(mass):
    return mass * STANDARD_GRAVITY


@_formula("weight_custom_g", ("mass", "gravity"), {"mass": "kg", "gravity": "m/s^2"}, "N", "W = m * g.")
def _weight_custom_g(mass, gravity):
    return mass * gravity


@_formula("momentum", ("mass", "velocity"), {"mass": "kg", "velocity": "m/s"}, "kg*m/s", "p = m * v.")
def _momentum(mass, velocity):
    return mass * velocity


@_formula("impulse", ("force", "time"), {"force": "N", "time": "s"}, "N*s", "J = F * t.")
def _impulse(force, time):
    return force * time


@_formula("kinetic_energy", ("mass", "velocity"), {"mass": "kg", "velocity": "m/s"}, "J", "KE = 0.5 * m * v^2.", aliases=("ke",))
def _kinetic_energy(mass, velocity):
    return 0.5 * mass * velocity * velocity


@_formula("potential_energy", ("mass", "height"), {"mass": "kg", "height": "m"}, "J", "PE = m * g * h with g = 9.80665 m/s^2.", aliases=("pe",))
def _potential_energy(mass, height):
    return mass * STANDARD_GRAVITY * height


@_formula("potential_energy_custom_g", ("mass", "gravity", "height"), {"mass": "kg", "gravity": "m/s^2", "height": "m"}, "J", "PE = m * g * h.")
def _potential_energy_custom_g(mass, gravity, height):
    return mass * gravity * height


@_formula("work", ("force", "distance", "theta"), {"force": "N", "distance": "m", "theta": "rad"}, "J", "W = F * d * cos(theta).", aliases=("work_done",), defaults={"theta": 0.0})
def _work(force, distance, theta):
    return force * distance * math.cos(theta)


@_formula("power", ("work", "time"), {"work": "J", "time": "s"}, "W", "P = W / t.")
def _power(work, time):
    return work / _nonzero("time", time)


@_formula("density", ("mass", "volume"), {"mass": "kg", "volume": "m^3"}, "kg/m^3", "rho = m / V.")
def _density(mass, volume):
    return mass / _nonzero("volume", volume)


@_formula("pressure", ("force", "area"), {"force": "N", "area": "m^2"}, "Pa", "P = F / A.")
def _pressure(force, area):
    return force / _nonzero("area", area)


@_formula("circular_velocity", ("radius", "period"), {"radius": "m", "period": "s"}, "m/s", "v = 2 * pi * r / T.")
def _circular_velocity(radius, period):
    return 2 * math.pi * radius / _nonzero("period", period)


@_formula("centripetal_acceleration", ("velocity", "radius"), {"velocity": "m/s", "radius": "m"}, "m/s^2", "a = v^2 / r.")
def _centripetal_acceleration(velocity, radius):
    return velocity * velocity / _nonzero("radius", radius)


@_formula("gravitational_force", ("mass1", "mass2", "distance"), {"mass1": "kg", "mass2": "kg", "distance": "m"}, "N", "F = G * m1 * m2 / r^2.")
def _gravitational_force(mass1, mass2, distance):
    return GRAVITATIONAL_CONSTANT * mass1 * mass2 / (_nonzero("distance", distance) ** 2)


@_formula("ohm_voltage", ("current", "resistance"), {"current": "A", "resistance": "ohm"}, "V", "V = I * R.", aliases=("voltage",))
def _ohm_voltage(current, resistance):
    return current * resistance


@_formula("ohm_current", ("voltage", "resistance"), {"voltage": "V", "resistance": "ohm"}, "A", "I = V / R.")
def _ohm_current(voltage, resistance):
    return voltage / _nonzero("resistance", resistance)


@_formula("ohm_resistance", ("voltage", "current"), {"voltage": "V", "current": "A"}, "ohm", "R = V / I.")
def _ohm_resistance(voltage, current):
    return voltage / _nonzero("current", current)


@_formula("electrical_power", ("voltage", "current"), {"voltage": "V", "current": "A"}, "W", "P = V * I.")
def _electrical_power(voltage, current):
    return voltage * current


@_formula("wave_speed", ("frequency", "wavelength"), {"frequency": "Hz", "wavelength": "m"}, "m/s", "v = f * lambda.")
def _wave_speed(frequency, wavelength):
    return frequency * wavelength


@_formula("wave_frequency", ("speed", "wavelength"), {"speed": "m/s", "wavelength": "m"}, "Hz", "f = v / lambda.")
def _wave_frequency(speed, wavelength):
    return speed / _nonzero("wavelength", wavelength)


@_formula("period", ("frequency",), {"frequency": "Hz"}, "s", "T = 1 / f.")
def _period(frequency):
    return 1.0 / _nonzero("frequency", frequency)


@_formula("ideal_gas_pressure", ("moles", "temperature", "volume"), {"moles": "mol", "temperature": "K", "volume": "m^3"}, "Pa", "P = n * R * T / V.")
def _ideal_gas_pressure(moles, temperature, volume):
    return moles * GAS_CONSTANT * temperature / _nonzero("volume", volume)


@_formula("heat_energy", ("mass", "specific_heat", "delta_temperature"), {"mass": "kg", "specific_heat": "J/(kg*K)", "delta_temperature": "K"}, "J", "Q = m * c * deltaT.")
def _heat_energy(mass, specific_heat, delta_temperature):
    return mass * specific_heat * delta_temperature


@_formula("photon_energy", ("frequency",), {"frequency": "Hz"}, "J", "E = h * f.")
def _photon_energy(frequency):
    return PLANCK_CONSTANT * frequency


@_formula("mass_energy", ("mass",), {"mass": "kg"}, "J", "E = m * c^2.")
def _mass_energy(mass):
    return mass * SPEED_OF_LIGHT ** 2


def _lookup(name: str) -> dict[str, Any]:
    key = str(name or "").strip().lower().replace("-", "_").replace(" ", "_")
    entry = FORMULAS.get(key)
    if entry is None:
        raise PhysicsError("unknown formula: %s" % name)
    return entry


def _metadata(entry: dict[str, Any]) -> dict[str, Any]:
    return {
        "name": entry["name"],
        "args": list(entry["args"]),
        "units": entry["units"],
        "result_unit": entry["result_unit"],
        "description": entry["description"],
        "aliases": list(entry["aliases"]),
        "defaults": entry["defaults"],
    }


def formulas() -> list[dict[str, Any]]:
    seen = set()
    items = []
    for entry in FORMULAS.values():
        if entry["name"] in seen:
            continue
        seen.add(entry["name"])
        items.append(_metadata(entry))
    return sorted(items, key=lambda item: item["name"])


def describe(name: str) -> dict[str, Any]:
    return _metadata(_lookup(name))


def solve(name: str, **values: Any) -> dict[str, Any]:
    entry = _lookup(name)
    converted: dict[str, float] = {}
    missing: list[str] = []
    for arg in entry["args"]:
        if arg in values:
            converted[arg] = _number(arg, values[arg])
        elif arg in entry["defaults"]:
            converted[arg] = _number(arg, entry["defaults"][arg])
        else:
            missing.append(arg)
    if missing:
        raise PhysicsError("missing arguments: %s" % ", ".join(missing))
    try:
        result = entry["fn"](**converted)
    except ZeroDivisionError as exc:
        raise PhysicsError("division by zero") from exc
    result = float(result)
    if not math.isfinite(result):
        raise PhysicsError("result is not finite")
    return {
        "ok": True,
        "formula": entry["name"],
        "result": result,
        "unit": entry["result_unit"],
        "inputs": converted,
        "input_units": entry["units"],
        "description": entry["description"],
        "disclosure": DISCLOSURE,
    }


def text() -> str:
    lines = ["VOIDAI physics (deterministic SI calculator):"]
    for item in formulas():
        args = ", ".join("%s [%s]" % (arg, item["units"][arg]) for arg in item["args"])
        lines.append("- %s(%s) -> %s: %s" % (item["name"], args, item["result_unit"], item["description"]))
    lines.append("")
    lines.append(DISCLOSURE)
    return "\n".join(lines)
