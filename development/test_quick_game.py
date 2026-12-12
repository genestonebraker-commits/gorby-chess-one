import unittest
from collections import Counter

from four_way_board import reserve_corner, square_color
from gorby_one import square
from quick_game import opening_diagram, shared_square, starting_board


class OpeningTests(unittest.TestCase):
    def test_piece_counts_without_reserves(self):
        self.assertEqual(
            Counter(starting_board().values()),
            Counter("RNBQKBNRPPPPPPPPrnbqkbnrpppppppp"),
        )

    def test_back_ranks_and_pawns(self):
        board = starting_board()
        for rank, row in {0: "RNBQKBNR", 1: "PPPPPPPP",
                          6: "pppppppp", 7: "rnbqkbnr"}.items():
            self.assertEqual("".join(board[(file, rank)] for file in range(8)), row)
        self.assertEqual([board[square(cell)] for cell in ("d1", "e1", "d8", "e8")],
                         ["Q", "K", "q", "k"])

    def test_boards_are_independent(self):
        board = starting_board()
        board.pop(square("a1"))
        self.assertEqual(starting_board()[square("a1")], "R")

    def test_shared_center_is_one_to_one_and_preserves_square_color(self):
        mapped = set()
        for file in range(8):
            for rank in range(8):
                label = shared_square((file, rank))
                mapped.add(label)
                sf, sr = ord(label[0]) - ord("a"), int(label[1:]) - 1
                self.assertIsNone(reserve_corner(sf, sr))
                self.assertEqual(square_color(file, rank), square_color(sf, sr))
        self.assertEqual(mapped, {f"{f}{r}" for f in "efghijkl" for r in range(5, 13)})

    def test_rejects_coordinates_outside_the_center(self):
        for position in ((-1, 0), (0, -1), (8, 0), (0, 8)):
            with self.subTest(position=position), self.assertRaises(ValueError):
                shared_square(position)

    def test_diagram_orientation(self):
        lines = opening_diagram().splitlines()
        self.assertEqual(lines[0], "12  r n b q k b n r")
        self.assertEqual(lines[7], " 5  R N B Q K B N R")
        self.assertEqual(lines[8], "    e f g h i j k l")
