"""Deterministic Markov-chain arithmetic.

This module computes transition probabilities, stationary distributions,
sample paths, and entropy rates. It is arithmetic and simulation only: it does
not predict a real system, infer causality, or claim that a chain models a
mind, market, disease, or language.
"""

from __future__ import annotations

import json
import math
import random
from typing import Any, Iterable

DISCLOSURE = (
    "Deterministic Markov-chain arithmetic. Results depend on the supplied "
    "transition matrix. This is not a forecast, causal model, or measurement "
    "of a real system."
)


class MarkovError(ValueError):
    pass


def parse_matrix(value: Any) -> list[list[float]]:
    """Accept a nested list, a JSON matrix string, or rows separated by ';'."""
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise MarkovError("matrix is empty")
        if text.startswith("["):
            try:
                value = json.loads(text)
            except json.JSONDecodeError as exc:
                raise MarkovError("invalid JSON matrix: %s" % exc) from exc
        else:
            rows = []
            for row in text.split(";"):
                row = row.strip()
                if not row:
                    continue
                rows.append([float(item) for item in row.split(",")])
            value = rows
    if not isinstance(value, (list, tuple)) or not value:
        raise MarkovError("matrix must be a non-empty list of rows")
    matrix = []
    for row in value:
        if not isinstance(row, (list, tuple)) or not row:
            raise MarkovError("every row must be a non-empty list")
        numbers = [float(item) for item in row]
        if any(item < 0 or not math.isfinite(item) for item in numbers):
            raise MarkovError("probabilities must be finite and non-negative")
        if sum(numbers) <= 0:
            raise MarkovError("every row must have a positive sum")
        matrix.append(numbers)
    width = len(matrix[0])
    if any(len(row) != width for row in matrix):
        raise MarkovError("matrix must be square")
    if len(matrix) != width:
        raise MarkovError("matrix must be square")
    return matrix


def normalize(matrix: Any) -> list[list[float]]:
    rows = parse_matrix(matrix)
    return [[item / sum(row) for item in row] for row in rows]


def stationary(matrix: Any, tol: float = 1e-12, max_iter: int = 10000) -> dict[str, Any]:
    rows = normalize(matrix)
    size = len(rows)
    dist = [1.0 / size] * size
    for iteration in range(1, max_iter + 1):
        nxt = [0.0] * size
        for source, row in enumerate(rows):
            for target, probability in enumerate(row):
                nxt[target] += dist[source] * probability
        if max(abs(a - b) for a, b in zip(nxt, dist)) <= tol:
            total = sum(nxt)
            return {
                "ok": True,
                "stationary": [item / total for item in nxt],
                "iterations": iteration,
                "converged": True,
                "disclosure": DISCLOSURE,
            }
        dist = nxt
    return {
        "ok": True,
        "stationary": dist,
        "iterations": max_iter,
        "converged": False,
        "note": "power iteration did not converge; the chain may be periodic or reducible",
        "disclosure": DISCLOSURE,
    }


def simulate(matrix: Any, start: int = 0, steps: int = 20, seed: int = 0) -> dict[str, Any]:
    rows = normalize(matrix)
    size = len(rows)
    if not 0 <= start < size:
        raise MarkovError("start index is outside the chain")
    if steps < 1 or steps > 1000000:
        raise MarkovError("steps must be between 1 and 1000000")
    rng = random.Random(seed)
    state = start
    path = [state]
    counts = [0] * size
    counts[state] += 1
    for _ in range(steps):
        threshold = rng.random()
        cumulative = 0.0
        for target, probability in enumerate(rows[state]):
            cumulative += probability
            if threshold <= cumulative:
                state = target
                break
        path.append(state)
        counts[state] += 1
    return {
        "ok": True,
        "path": path,
        "visits": counts,
        "steps": steps,
        "seed": seed,
        "disclosure": DISCLOSURE,
    }


def entropy_rate(matrix: Any, distribution: Iterable[float] | None = None) -> dict[str, Any]:
    rows = normalize(matrix)
    if distribution is None:
        distribution = stationary(rows)["stationary"]
    weights = [float(item) for item in distribution]
    if len(weights) != len(rows):
        raise MarkovError("distribution length must match the chain")
    total = sum(weights)
    if total <= 0:
        raise MarkovError("distribution must have a positive sum")
    weights = [item / total for item in weights]
    rate = 0.0
    for weight, row in zip(weights, rows):
        for probability in row:
            if probability > 0:
                rate -= weight * probability * math.log2(probability)
    return {
        "ok": True,
        "entropy_rate_bits": rate,
        "distribution": weights,
        "disclosure": DISCLOSURE,
    }


def text() -> str:
    return "\n".join([
        "VOIDAI MARKOV",
        "  stationary MATRIX [--tol N]     stationary distribution by power iteration",
        "  simulate MATRIX [--start N] [--steps N] [--seed N]  deterministic sample path",
        "  entropy MATRIX                  entropy rate in bits per step",
        "  MATRIX: \"0.9,0.1;0.5,0.5\" or a JSON array of rows",
        DISCLOSURE,
    ])
