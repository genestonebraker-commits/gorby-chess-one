"""Additional fixture tests from Working Edition 2.0, Part I, §§5–7 and 9."""

import unittest

from gorby_one import ExtendedResult as Result, Power, check_extended_move, square


class ExtendedPowersTests(unittest.TestCase):
    def move(self, position, target, *acquired):
        board = {square(name): piece for name, piece in position.items()}
        return check_extended_move(board, square("a1"), square(target), acquired=frozenset(acquired))

    def test_bishop_crosses_an_attacked_square(self):
        self.assertEqual(
            self.move({"a1": "K", "h2": "B", "g8": "k", "b8": "r"}, "c3", Power.BISHOP),
            Result.ALLOWED,
        )

    def test_bishop_cannot_cross_a_piece(self):
        self.assertEqual(
            self.move({"a1": "K", "h2": "B", "b2": "P", "g8": "k"}, "c3", Power.BISHOP),
            Result.BLOCKED,
        )

    def test_knight_jumps_pieces(self):
        self.assertEqual(
            self.move({"a1": "K", "h2": "N", "a2": "P", "b1": "P", "g8": "k"}, "b3", Power.KNIGHT),
            Result.ALLOWED,
        )

    def test_knight_cannot_land_in_check(self):
        self.assertEqual(
            self.move({"a1": "K", "h2": "N", "g8": "k", "b8": "r"}, "b3", Power.KNIGHT),
            Result.DESTINATION_ATTACKED,
        )

    def test_support_for_wrong_power_does_not_count(self):
        self.assertEqual(
            self.move({"a1": "K", "h2": "R", "g8": "k"}, "b3", Power.ROOK, Power.KNIGHT),
            Result.NO_POWER,
        )

    def test_multiple_powers_do_not_combine_into_one_move(self):
        self.assertEqual(
            self.move({"a1": "K", "h2": "R", "h3": "B", "h4": "N", "g8": "k"}, "d3", *Power),
            Result.OUTSIDE_SCOPE,
        )


if __name__ == "__main__":
    unittest.main()
