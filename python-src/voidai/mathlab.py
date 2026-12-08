"""Safe deterministic math engine for VOIDAI.

Expressions are parsed with ast and evaluated against a whitelist. There is no
eval(), no attribute access, no imports, no network, and no file writes.
"""

from __future__ import annotations

import ast
import math
import statistics
from typing import Any

MAX_EXPRESSION = 2000
MAX_EXPONENT = 10000
MAX_FACTORIAL = 1000
MAX_MATRIX = 8

DISCLOSURE = (
    "Deterministic math engine. Numeric results depend on the expression, "
    "variables, and floating-point arithmetic. It is not a symbolic proof "
    "assistant or a computer algebra system."
)


class MathError(ValueError):
    """Raised when an expression or operation is invalid."""


_FUNCTIONS = {
    "sin": math.sin,
    "cos": math.cos,
    "tan": math.tan,
    "asin": math.asin,
    "acos": math.acos,
    "atan": math.atan,
    "sinh": math.sinh,
    "cosh": math.cosh,
    "tanh": math.tanh,
    "sqrt": math.sqrt,
    "log": math.log,
    "ln": math.log,
    "log10": math.log10,
    "log2": math.log2,
    "exp": math.exp,
    "abs": abs,
    "floor": math.floor,
    "ceil": math.ceil,
    "round": round,
    "min": min,
    "max": max,
    "factorial": math.factorial,
    "gcd": math.gcd,
    "lcm": math.lcm,
    "hypot": math.hypot,
}

_CONSTANTS = {"pi": math.pi, "e": math.e, "tau": math.tau, "phi": (1 + 5 ** 0.5) / 2}


def _finite(value, label="result") -> float:
    number = float(value)
    if not math.isfinite(number):
        raise MathError("%s is not finite" % label)
    return number


def _eval(node, variables, depth=0):
    if depth > 50:
        raise MathError("expression is too deeply nested")
    if isinstance(node, ast.Expression):
        return _eval(node.body, variables, depth + 1)
    if isinstance(node, ast.Constant):
        if isinstance(node.value, bool) or not isinstance(node.value, (int, float)):
            raise MathError("only numeric constants are allowed")
        return float(node.value)
    if isinstance(node, ast.Name):
        if node.id in variables:
            return _finite(variables[node.id], node.id)
        if node.id in _CONSTANTS:
            return _CONSTANTS[node.id]
        raise MathError("unknown name: %s" % node.id)
    if isinstance(node, ast.UnaryOp):
        value = _eval(node.operand, variables, depth + 1)
        if isinstance(node.op, ast.UAdd):
            return value
        if isinstance(node.op, ast.USub):
            return -value
        raise MathError("unsupported unary operator")
    if isinstance(node, ast.BinOp):
        left = _eval(node.left, variables, depth + 1)
        right = _eval(node.right, variables, depth + 1)
        if isinstance(node.op, ast.Add):
            return left + right
        if isinstance(node.op, ast.Sub):
            return left - right
        if isinstance(node.op, ast.Mult):
            return left * right
        if isinstance(node.op, ast.Div):
            if right == 0:
                raise MathError("division by zero")
            return left / right
        if isinstance(node.op, ast.FloorDiv):
            if right == 0:
                raise MathError("division by zero")
            return float(left // right)
        if isinstance(node.op, ast.Mod):
            if right == 0:
                raise MathError("division by zero")
            return left % right
        if isinstance(node.op, ast.Pow):
            if abs(right) > MAX_EXPONENT:
                raise MathError("exponent is too large")
            try:
                return left ** right
            except OverflowError as exc:
                raise MathError("result is too large") from exc
        raise MathError("unsupported binary operator")
    if isinstance(node, ast.Call):
        if not isinstance(node.func, ast.Name) or node.func.id not in _FUNCTIONS:
            raise MathError("unsupported function")
        if node.keywords:
            raise MathError("keyword arguments are not allowed")
        args = [_eval(arg, variables, depth + 1) for arg in node.args]
        if node.func.id == "factorial":
            if not args or args[0] < 0 or args[0] > MAX_FACTORIAL or args[0] != int(args[0]):
                raise MathError("factorial expects an integer between 0 and %d" % MAX_FACTORIAL)
            return float(math.factorial(int(args[0])))
        try:
            return float(_FUNCTIONS[node.func.id](*args))
        except (TypeError, ValueError, ZeroDivisionError) as exc:
            raise MathError("function %s failed: %s" % (node.func.id, exc)) from exc
    raise MathError("unsupported expression")


def evaluate(expression, variables=None) -> float:
    text = str(expression or "").strip()
    if not text:
        raise MathError("expression is empty")
    if len(text) > MAX_EXPRESSION:
        raise MathError("expression is too long")
    variables = variables or {}
    if not isinstance(variables, dict):
        raise MathError("variables must be a mapping")
    try:
        tree = ast.parse(text, mode="eval")
    except SyntaxError as exc:
        raise MathError("invalid expression: %s" % exc.msg) from exc
    return _finite(_eval(tree, variables))


def solve_linear(a, b) -> dict[str, Any]:
    a = float(a)
    b = float(b)
    if a == 0:
        raise MathError("a must be non-zero")
    return {"ok": True, "a": a, "b": b, "x": -b / a}


def solve_quadratic(a, b, c) -> dict[str, Any]:
    a = float(a)
    b = float(b)
    c = float(c)
    if a == 0:
        return solve_linear(b, c)
    discriminant = b * b - 4 * a * c
    if discriminant >= 0:
        root = math.sqrt(discriminant)
        return {
            "ok": True,
            "discriminant": discriminant,
            "roots": [(-b + root) / (2 * a), (-b - root) / (2 * a)],
            "complex_roots": [],
        }
    root = math.sqrt(-discriminant)
    real = -b / (2 * a)
    imag = root / (2 * a)
    return {
        "ok": True,
        "discriminant": discriminant,
        "roots": [],
        "complex_roots": [
            {"real": real, "imag": imag},
            {"real": real, "imag": -imag},
        ],
    }


def derivative(expression, x, h=1e-6) -> float:
    x = float(x)
    h = float(h)
    if h <= 0:
        raise MathError("h must be positive")
    f = lambda value: evaluate(expression, {"x": value})
    return (f(x + h) - f(x - h)) / (2 * h)


def integral(expression, a, b, n=1000) -> float:
    a = float(a)
    b = float(b)
    n = max(2, int(n))
    if n % 2:
        n += 1
    h = (b - a) / n
    total = 0.0
    for index in range(n + 1):
        x = a + index * h
        weight = 1 if index in (0, n) else (4 if index % 2 else 2)
        total += evaluate(expression, {"x": x}) * weight
    return total * h / 3


def stats(values) -> dict[str, Any]:
    data = [float(value) for value in values]
    if not data:
        raise MathError("values are empty")
    return {
        "ok": True,
        "count": len(data),
        "sum": sum(data),
        "min": min(data),
        "max": max(data),
        "mean": statistics.fmean(data),
        "median": statistics.median(data),
        "mode": statistics.multimode(data),
        "variance": statistics.variance(data) if len(data) > 1 else 0.0,
        "stdev": statistics.stdev(data) if len(data) > 1 else 0.0,
    }


def linear_regression(xs, ys) -> dict[str, Any]:
    x = [float(value) for value in xs]
    y = [float(value) for value in ys]
    if len(x) != len(y) or len(x) < 2:
        raise MathError("xs and ys must have the same length of at least 2")
    mean_x = statistics.fmean(x)
    mean_y = statistics.fmean(y)
    denominator = sum((value - mean_x) ** 2 for value in x)
    if denominator == 0:
        raise MathError("xs must not all be equal")
    slope = sum((a - mean_x) * (b - mean_y) for a, b in zip(x, y)) / denominator
    intercept = mean_y - slope * mean_x
    total = sum((b - mean_y) ** 2 for b in y)
    residual = sum((b - (slope * a + intercept)) ** 2 for a, b in zip(x, y))
    r_squared = 1 - residual / total if total else 1.0
    return {"ok": True, "slope": slope, "intercept": intercept, "r_squared": r_squared}


def _matrix(rows):
    matrix = [[float(value) for value in row] for row in rows]
    if not matrix or any(len(row) != len(matrix[0]) for row in matrix):
        raise MathError("matrix must be rectangular")
    if len(matrix) > MAX_MATRIX or len(matrix[0]) > MAX_MATRIX:
        raise MathError("matrix is too large")
    return matrix


def _det(matrix):
    size = len(matrix)
    if size == 1:
        return matrix[0][0]
    if size == 2:
        return matrix[0][0] * matrix[1][1] - matrix[0][1] * matrix[1][0]
    total = 0.0
    for column in range(size):
        minor = [row[:column] + row[column + 1:] for row in matrix[1:]]
        total += ((-1) ** column) * matrix[0][column] * _det(minor)
    return total


def matrix_det(rows) -> dict[str, Any]:
    matrix = _matrix(rows)
    if len(matrix) != len(matrix[0]):
        raise MathError("determinant needs a square matrix")
    return {"ok": True, "determinant": _det(matrix)}


def matrix_transpose(rows) -> dict[str, Any]:
    matrix = _matrix(rows)
    return {"ok": True, "matrix": [list(column) for column in zip(*matrix)]}


def matrix_multiply(left, right) -> dict[str, Any]:
    a = _matrix(left)
    b = _matrix(right)
    if len(a[0]) != len(b):
        raise MathError("left columns must equal right rows")
    result = [[sum(a[i][k] * b[k][j] for k in range(len(b))) for j in range(len(b[0]))] for i in range(len(a))]
    return {"ok": True, "matrix": result}


def matrix_inverse(rows) -> dict[str, Any]:
    matrix = _matrix(rows)
    size = len(matrix)
    if size != len(matrix[0]):
        raise MathError("inverse needs a square matrix")
    determinant = _det(matrix)
    if abs(determinant) < 1e-12:
        raise MathError("matrix is singular")
    augmented = [row[:] + [1.0 if i == j else 0.0 for j in range(size)] for i, row in enumerate(matrix)]
    for column in range(size):
        pivot = max(range(column, size), key=lambda row: abs(augmented[row][column]))
        if abs(augmented[pivot][column]) < 1e-12:
            raise MathError("matrix is singular")
        augmented[column], augmented[pivot] = augmented[pivot], augmented[column]
        divisor = augmented[column][column]
        augmented[column] = [value / divisor for value in augmented[column]]
        for row in range(size):
            if row != column:
                factor = augmented[row][column]
                augmented[row] = [a - factor * b for a, b in zip(augmented[row], augmented[column])]
    return {"ok": True, "inverse": [row[size:] for row in augmented], "determinant": determinant}


def primes(limit) -> list[int]:
    value = int(limit)
    if value < 2:
        return []
    if value > 1_000_000:
        raise MathError("limit is too large")
    sieve = bytearray(b"\x01") * (value + 1)
    sieve[0:2] = b"\x00\x00"
    for candidate in range(2, int(value ** 0.5) + 1):
        if sieve[candidate]:
            sieve[candidate * candidate:value + 1:candidate] = b"\x00" * (((value - candidate * candidate) // candidate) + 1)
    return [index for index in range(value + 1) if sieve[index]]


def factorize(n) -> dict[str, Any]:
    value = int(n)
    if value < 2:
        raise MathError("n must be at least 2")
    if value > 10 ** 12:
        raise MathError("n is too large")
    factors: dict[int, int] = {}
    divisor = 2
    while divisor * divisor <= value:
        while value % divisor == 0:
            factors[divisor] = factors.get(divisor, 0) + 1
            value //= divisor
        divisor += 1 if divisor == 2 else 2
    if value > 1:
        factors[value] = factors.get(value, 0) + 1
    return {"ok": True, "n": int(n), "factors": {str(key): count for key, count in sorted(factors.items())}}


def gcd_lcm(a, b) -> dict[str, Any]:
    first = int(a)
    second = int(b)
    if first == 0 and second == 0:
        raise MathError("at least one value must be non-zero")
    divisor = math.gcd(first, second)
    return {"ok": True, "gcd": divisor, "lcm": abs(first * second) // divisor if divisor else 0}


def text() -> str:
    lines = [
        "VOIDAI math (safe deterministic engine):",
        "- evaluate EXPR [x=...]",
        "- solve_linear A B",
        "- solve_quadratic A B C",
        "- derivative EXPR X",
        "- integral EXPR A B",
        "- stats V1 V2 ...",
        "- regression X1,Y1 X2,Y2 ...",
        "- matrix_det ROWS_JSON | matrix_inverse ROWS_JSON",
        "- primes LIMIT | factor N | gcd_lcm A B",
        "",
        DISCLOSURE,
    ]
    return "\n".join(lines)
