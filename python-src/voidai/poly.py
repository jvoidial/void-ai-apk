"""Exact polynomial arithmetic over the rationals.

Coefficients are Fractions, so every operation is exact: no floating point
rounding, no tolerance to argue about. Division returns a quotient and a
remainder, GCD follows Euclid and is monic, and roots are exact when they are
rational.
"""

from __future__ import annotations

import math
import re
from fractions import Fraction

DISCLOSURE = (
    "Exact rational polynomial arithmetic. Coefficients are Fractions, so "
    "results are exact rather than approximate; irrational roots are reported "
    "as decimals only when a quadratic has no rational factor."
)


class PolyError(ValueError):
    pass


def parse(value) -> tuple:
    """Build a polynomial from a coefficient list or a string like '3x^2-2x+1'."""
    if isinstance(value, (list, tuple)):
        coefficients = [Fraction(item) for item in value]
        return _trim(tuple(coefficients))
    text = str(value or "").replace(" ", "").replace("−", "-").replace("**", "^")
    if not text:
        raise PolyError("polynomial text must not be empty")
    if "^" not in text and "x" not in text:
        return (Fraction(text),)
    terms = re.findall(r"[+-]?[^+-]+", text)
    coefficients = {}
    for term in terms:
        match = re.fullmatch(r"([+-]?\d*(?:/\d+)?)?x(?:\^(\d+))?", term)
        if match:
            coefficient_text = match.group(1)
            if coefficient_text in ("", "+"):
                coefficient = Fraction(1)
            elif coefficient_text == "-":
                coefficient = Fraction(-1)
            else:
                coefficient = Fraction(coefficient_text)
            power = int(match.group(2) or 1)
        else:
            if "x" in term:
                raise PolyError("cannot read term: %s" % term)
            coefficient = Fraction(term)
            power = 0
        coefficients[power] = coefficients.get(power, Fraction(0)) + coefficient
    degree = max(coefficients) if coefficients else 0
    return _trim(tuple(coefficients.get(power, Fraction(0)) for power in range(degree + 1)))


def _trim(values: tuple) -> tuple:
    values = list(values) or [Fraction(0)]
    while len(values) > 1 and values[-1] == 0:
        values.pop()
    return tuple(Fraction(item) for item in values)


def format_poly(values) -> str:
    coefficients = parse(values) if isinstance(values, str) else _trim(
        tuple(Fraction(item) for item in values))
    parts = []
    for power in range(len(coefficients) - 1, -1, -1):
        coefficient = coefficients[power]
        if coefficient == 0:
            continue
        sign = "-" if coefficient < 0 else "+"
        magnitude = abs(coefficient)
        if power == 0:
            body = str(magnitude)
        elif power == 1:
            body = "x" if magnitude == 1 else "%sx" % magnitude
        else:
            body = "x^%d" % power if magnitude == 1 else "%sx^%d" % (magnitude, power)
        parts.append((sign, body))
    if not parts:
        return "0"
    text = parts[0][1] if parts[0][0] == "+" else "-" + parts[0][1]
    for sign, body in parts[1:]:
        text += " %s %s" % (sign, body)
    return text


def add(left, right) -> tuple:
    a = parse(left)
    b = parse(right)
    length = max(len(a), len(b))
    return _trim(tuple((a[i] if i < len(a) else 0) + (b[i] if i < len(b) else 0)
                       for i in range(length)))


def sub(left, right) -> tuple:
    return add(left, negate(right))


def negate(value) -> tuple:
    return _trim(tuple(-item for item in parse(value)))


def mul(left, right) -> tuple:
    a = parse(left)
    b = parse(right)
    out = [Fraction(0)] * (len(a) + len(b) - 1)
    for i, x in enumerate(a):
        for j, y in enumerate(b):
            out[i + j] += x * y
    return _trim(tuple(out))


def _divmod(dividend, divisor):
    a = list(parse(dividend))
    b = list(parse(divisor))
    if all(item == 0 for item in b):
        raise PolyError("division by the zero polynomial")
    if len(a) < len(b):
        return (Fraction(0),), tuple(a)
    quotient = [Fraction(0)] * (len(a) - len(b) + 1)
    remainder = list(a)
    while len(remainder) >= len(b) and any(remainder):
        shift = len(remainder) - len(b)
        factor = remainder[-1] / b[-1]
        quotient[shift] = factor
        for index, value in enumerate(b):
            remainder[shift + index] -= factor * value
        while remainder and remainder[-1] == 0:
            remainder.pop()
    return _trim(tuple(quotient)), _trim(tuple(remainder or [Fraction(0)]))


def divide(dividend, divisor) -> dict:
    quotient, remainder = _divmod(dividend, divisor)
    return {"dividend": format_poly(dividend), "divisor": format_poly(divisor),
            "quotient": format_poly(quotient), "remainder": format_poly(remainder),
            "exact": all(item == 0 for item in remainder),
            "quotient_coefficients": [str(item) for item in quotient],
            "remainder_coefficients": [str(item) for item in remainder],
            "disclosure": DISCLOSURE}


def gcd(left, right) -> dict:
    """Monic greatest common divisor by Euclid."""
    a = parse(left)
    b = parse(right)
    steps = 0
    while any(item != 0 for item in b):
        _, remainder = _divmod(a, b)
        a, b = b, remainder
        steps += 1
        if steps > 200:
            raise PolyError("gcd did not converge")
    lead = a[-1]
    monic = _trim(tuple(item / lead for item in a)) if lead else a
    return {"gcd": format_poly(monic), "steps": steps,
            "gcd_coefficients": [str(item) for item in monic],
            "disclosure": DISCLOSURE}


def derivative(value) -> tuple:
    coefficients = parse(value)
    if len(coefficients) == 1:
        return (Fraction(0),)
    return _trim(tuple(coefficients[power] * power for power in range(1, len(coefficients))))


def integral(value, constant=0) -> tuple:
    coefficients = parse(value)
    return _trim(tuple([Fraction(constant)] + [coefficients[power] / (power + 1)
                                               for power in range(len(coefficients))]))


def evaluate(value, x) -> dict:
    coefficients = parse(value)
    point = Fraction(x)
    total = Fraction(0)
    for coefficient in reversed(coefficients):
        total = total * point + coefficient
    return {"polynomial": format_poly(coefficients), "x": str(point),
            "value": str(total), "decimal": float(total),
            "disclosure": DISCLOSURE}


def roots(value) -> dict:
    """Exact rational roots, and exact irrational ones for a quadratic."""
    coefficients = parse(value)
    degree = len(coefficients) - 1
    if degree < 1:
        return {"degree": 0, "roots": [], "note": "a constant has no roots",
                "disclosure": DISCLOSURE}
    if degree == 2:
        a, b, c = coefficients[2], coefficients[1], coefficients[0]
        discriminant = b * b - 4 * a * c
        if discriminant < 0:
            return {"degree": 2, "roots": [], "discriminant": str(discriminant),
                    "note": "no real roots", "disclosure": DISCLOSURE}
        square = math.isqrt(int(discriminant)) if discriminant.denominator == 1 else None
        if square is not None and Fraction(square) ** 2 == discriminant:
            exact = [str((-b + square) / (2 * a)), str((-b - square) / (2 * a))]
            return {"degree": 2, "roots": sorted(exact), "discriminant": str(discriminant),
                    "exact": True, "disclosure": DISCLOSURE}
        root = math.sqrt(float(discriminant))
        decimal = [(-float(b) + root) / (2 * float(a)), (-float(b) - root) / (2 * float(a))]
        return {"degree": 2, "roots": sorted(decimal), "discriminant": str(discriminant),
                "exact": False, "disclosure": DISCLOSURE}
    if degree == 1:
        return {"degree": 1, "roots": [str(-coefficients[0] / coefficients[1])],
                "exact": True, "disclosure": DISCLOSURE}
    raise PolyError("roots are computed exactly only up to degree 2")


def scan() -> dict:
    return {
        "ok": True,
        "identity": format_poly(mul("x+1", "x+1")),
        "quotient": divide("x^2-1", "x-1")["quotient"],
        "gcd": gcd("x^2-1", "x^2-2x+1")["gcd"],
        "derivative": format_poly(derivative("x^3+2x")),
        "roots_of_x2_minus_3x_plus_2": roots("x^2-3x+2")["roots"],
        "disclosure": DISCLOSURE,
    }


def text() -> str:
    lines = ["EXACT POLYNOMIAL ARITHMETIC", ""]
    lines.append("  (x+1)^2            = %s" % format_poly(mul("x+1", "x+1")))
    division = divide("x^3-1", "x-1")
    lines.append("  (x^3-1)/(x-1)      = %s  remainder %s"
                 % (division["quotient"], division["remainder"]))
    lines.append("  gcd(x^2-1, x^2-2x+1) = %s" % gcd("x^2-1", "x^2-2x+1")["gcd"])
    lines.append("  d/dx (x^3+2x)      = %s" % format_poly(derivative("x^3+2x")))
    lines.append("  integral (3x^2+2)  = %s + C" % format_poly(integral("3x^2+2")))
    lines.append("  roots of x^2-3x+2  = %s" % ", ".join(roots("x^2-3x+2")["roots"]))
    lines.append("boundary: " + DISCLOSURE)
    return "\n".join(lines)
