"""Sigil geometry from planetary magic squares, with provenance and no claims.

The construction is historical: a name's letters are traced through the numbered
cells of a kamea, the magic square Renaissance sources attribute to each planet.
Tracing a name on a grid is a drawing procedure. It does not summon, bind, or
influence anything, and this module never says otherwise.
"""

from __future__ import annotations

from dataclasses import dataclass, field

BOUNDARY = (
    "Sigils are drawings produced by a deterministic grid trace. They are not "
    "spells, they have no measured effect, and nothing here is a physical claim."
)

TRADITION = "Western ceremonial magic, kamea tracing (Agrippa, 1533)"
SOURCE = "https://en.wikipedia.org/wiki/Magic_square"


def _siamese(n: int) -> list[list[int]]:
    """Odd orders: de la Loubère's method, the construction Agrippa's plates use."""
    grid = [[0] * n for _ in range(n)]
    row, col = 0, n // 2
    for value in range(1, n * n + 1):
        grid[row][col] = value
        next_row, next_col = (row - 1) % n, (col + 1) % n
        if grid[next_row][next_col]:
            row = (row + 1) % n
        else:
            row, col = next_row, next_col
    return grid


def _doubly_even(n: int) -> list[list[int]]:
    """Orders divisible by four: the complement method."""
    grid = [[row * n + col + 1 for col in range(n)] for row in range(n)]
    for row in range(n):
        for col in range(n):
            r, c = row % 4, col % 4
            if r in (0, 3) and c in (0, 3) or r in (1, 2) and c in (1, 2):
                grid[row][col] = n * n + 1 - grid[row][col]
    return grid


# Order six has no Siamese shortcut; this arrangement has the magic invariant.
_SUN = (
    (6, 32, 3, 34, 35, 1),
    (7, 11, 27, 28, 8, 30),
    (19, 14, 16, 15, 23, 24),
    (18, 20, 22, 21, 17, 13),
    (25, 29, 10, 9, 26, 12),
    (36, 5, 33, 4, 2, 31),
)

KAMEA = {
    3: ("Saturn", lambda: _siamese(3)),
    4: ("Jupiter", lambda: _doubly_even(4)),
    5: ("Mars", lambda: _siamese(5)),
    6: ("Sun", lambda: [list(row) for row in _SUN]),
    7: ("Venus", lambda: _siamese(7)),
    8: ("Mercury", lambda: _doubly_even(8)),
    9: ("Moon", lambda: _siamese(9)),
}


def kamea(order: int) -> list[list[int]]:
    if order not in KAMEA:
        raise ValueError("order must be one of %s" % (sorted(KAMEA),))
    return KAMEA[order][1]()


def is_magic(grid: list[list[int]]) -> bool:
    """Rows, columns and both diagonals carry the same sum, and 1..n² appear once."""
    n = len(grid)
    target = n * (n * n + 1) // 2
    flat = sorted(value for row in grid for value in row)
    if flat != list(range(1, n * n + 1)):
        return False
    rows = all(sum(row) == target for row in grid)
    cols = all(sum(grid[r][c] for r in range(n)) == target for c in range(n))
    down = sum(grid[i][i] for i in range(n)) == target
    up = sum(grid[i][n - 1 - i] for i in range(n)) == target
    return rows and cols and down and up


def cell_of(grid: list[list[int]], value: int) -> tuple[int, int]:
    for row, line in enumerate(grid):
        if value in line:
            return row, line.index(value)
    raise ValueError("%d is outside the square" % value)


def seat(letter: str, order: int) -> tuple[int, int]:
    """Where a letter sits: A is the cell holding 1, B the cell holding 2, and so on."""
    if not letter.isalpha():
        raise ValueError("letters only, got %r" % letter)
    index = ord(letter.upper()) - ord("A") + 1
    return cell_of(kamea(order), (index - 1) % (order * order) + 1)


@dataclass
class Sigil:
    name: str
    order: int
    planet: str
    points: list[tuple[int, int]] = field(default_factory=list)
    boundary: str = BOUNDARY
    tradition: str = TRADITION
    source: str = SOURCE

    def segments(self) -> int:
        return max(0, len(self.points) - 1)


def trace(name: str, order: int = 7) -> Sigil:
    letters = [c for c in name if c.isalpha()]
    if not letters:
        raise ValueError("a sigil needs at least one letter")
    return Sigil(
        name=name,
        order=order,
        planet=KAMEA[order][0],
        points=[seat(c, order) for c in letters],
    )


def render(sigil: Sigil) -> str:
    """Draw the grid, one row per line: `*` on a visited cell, `+` on a crossing."""
    grid = kamea(sigil.order)
    seen: dict[tuple[int, int], int] = {}
    for point in sigil.points:
        seen[point] = seen.get(point, 0) + 1
    lines = []
    for row in range(sigil.order):
        cells = []
        for col in range(sigil.order):
            visits = seen.get((row, col), 0)
            cells.append("*" if visits == 1 else "+" if visits > 1 else ".")
        lines.append(" ".join(cells))
    return "\n".join(lines)


def describe(name: str, order: int = 7) -> dict:
    sigil = trace(name, order)
    return {
        "name": sigil.name,
        "planet": sigil.planet,
        "order": sigil.order,
        "points": sigil.points,
        "segments": sigil.segments(),
        "tradition": sigil.tradition,
        "source": sigil.source,
        "boundary": sigil.boundary,
    }
