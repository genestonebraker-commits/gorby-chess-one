import unittest

from gorby_one import square
from restoration import PendingRestoration


class RestorationTests(unittest.TestCase):
    def setUp(self):
        self.capture = {square("e1"): "K", square("e8"): "k", square("d5"): "P"}
        self.restore = PendingRestoration("N", frozenset({square("c3"), square("e1")}))

    def test_restored_piece_on_board_before_opponent_gets_two_moves(self):
        new_board, reply = self.restore.resolve(self.capture, placement=square("c3"))
        self.assertEqual(new_board[square("c3")], "N")
        self.assertNotIn(square("c3"), self.capture)
        self.assertEqual(reply.restored_at, square("c3"))
        self.assertEqual(reply.opponent_moves, 2)

    def test_declining_gives_one_move_and_no_restored_piece(self):
        new_board, reply = self.restore.resolve(self.capture, placement=None)
        self.assertEqual(new_board, self.capture)
        self.assertIsNone(reply.restored_at)
        self.assertEqual(reply.opponent_moves, 1)

    def test_illegal_placement_does_not_hand_over_play(self):
        for bad in ("e1", "h8"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                self.restore.resolve(self.capture, placement=square(bad))
        self.assertEqual(len(self.capture), 3)

    def test_applies_to_either_side(self):
        board = {square("e1"): "K", square("e8"): "k"}
        restore = PendingRestoration("r", frozenset({square("a8")}))
        new_board, reply = restore.resolve(board, placement=square("a8"))
        self.assertEqual(new_board[square("a8")], "r")
        self.assertEqual(reply.opponent_moves, 2)

    def test_mirrored_half_boundaries(self):
        for piece, on_own_half, across_boundary in (("N", "a4", "a5"), ("n", "a5", "a4")):
            own, across = square(on_own_half), square(across_boundary)
            attempt = PendingRestoration(piece, frozenset({own, across}))
            with self.subTest(piece=piece):
                restored, _ = attempt.resolve(self.capture, placement=own)
                self.assertEqual(restored[own], piece)
                with self.assertRaisesRegex(ValueError, "capturing player's half"):
                    attempt.resolve(self.capture, placement=across)

    def test_an_empty_square_on_own_half_still_has_to_qualify(self):
        with self.assertRaisesRegex(ValueError, "empty, eligible square"):
            self.restore.resolve(self.capture, placement=square("a1"))

    def test_rejects_restoration_if_a_friendly_piece_of_the_class_remains(self):
        self.capture[square("b1")] = "N"
        with self.assertRaises(ValueError):
            self.restore.resolve(self.capture, placement=square("c3"))


if __name__ == "__main__":
    unittest.main()
