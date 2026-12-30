"""The kameas must be real magic squares and the trace must be deterministic."""

from unittest import TestCase

from voidai import sigils


class KameaTests(TestCase):
    def test_every_planet_has_a_magic_square(self):
        for order in sorted(sigils.KAMEA):
            grid = sigils.kamea(order)
            self.assertTrue(sigils.is_magic(grid), order)
            self.assertEqual(order * (order * order + 1) // 2,
                             sum(grid[0]), "sum for order %d" % order)

    def test_the_historical_sums(self):
        sums = {order: sum(sigils.kamea(order)[0]) for order in sigils.KAMEA}
        self.assertEqual({3: 15, 4: 34, 5: 65, 6: 111, 7: 175, 8: 260, 9: 369}, sums)

    def test_a_broken_grid_is_not_magic(self):
        grid = sigils.kamea(3)
        grid[0][0], grid[0][1] = grid[0][1], grid[0][0]
        self.assertFalse(sigils.is_magic(grid))

    def test_unknown_order_is_refused(self):
        with self.assertRaises(ValueError):
            sigils.kamea(2)


class TraceTests(TestCase):
    def test_a_letter_seats_on_its_number(self):
        self.assertEqual(sigils.cell_of(sigils.kamea(3), 1), sigils.seat("A", 3))
        self.assertEqual(sigils.cell_of(sigils.kamea(7), 7), sigils.seat("G", 7))

    def test_letters_wrap_past_the_grid(self):
        grid = sigils.kamea(3)
        self.assertEqual(sigils.cell_of(grid, 1), sigils.seat("J", 3))

    def test_a_trace_is_one_segment_per_gap(self):
        self.assertEqual(6, sigils.trace("SOLOMON", 7).segments())
        self.assertEqual(0, sigils.trace("A", 7).segments())

    def test_the_rendering_marks_visits(self):
        drawn = sigils.render(sigils.trace("AGLA", 3)).splitlines()
        self.assertEqual(3, len(drawn))
        self.assertTrue(any("*" in line for line in drawn))
        self.assertTrue(any("+" in line for line in drawn))

    def test_the_same_name_traces_the_same_way(self):
        self.assertEqual(sigils.trace("AGLA", 3).points, sigils.trace("agla", 3).points)

    def test_a_name_needs_a_letter(self):
        with self.assertRaises(ValueError):
            sigils.trace("123", 7)

    def test_the_boundary_says_what_it_is_not(self):
        described = sigils.describe("AGLA", 3)
        self.assertIn("not", described["boundary"])
        self.assertEqual("Saturn", described["planet"])
        self.assertEqual(3, described["segments"])
