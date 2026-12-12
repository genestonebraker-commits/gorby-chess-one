import unittest

from gorby_one import Power, square
from king_actions import KingAction, KingMove, square_is_attacked, try_king_move

ROOK = frozenset({Power.ROOK})


def position(**pieces):
    return {square(cell): piece for cell, piece in pieces.items()}


def move(src, dst, action=KingAction.KING):
    return KingMove(square(src), square(dst), action)


class KingActionTests(unittest.TestCase):
    def test_castle_and_rook_power_yield_two_outcomes_for_same_squares(self):
        board = position(e1="K", h1="R", a8="k", e8="r")
        self.assertTrue(square_is_attacked(board, square("e1"),
                                           by_white=False, powers=frozenset()))
        same_squares = [
            try_king_move(board, move("e1", "g1", action), white=True,
                          white_powers=ROOK, unmoved=frozenset({square("e1"), square("h1")}))
            for action in (KingAction.ROOK, KingAction.CASTLE)
        ]
        slide, castle = same_squares
        self.assertEqual(slide.board[square("g1")], "K")
        self.assertEqual(castle.board[square("g1")], "K")
        self.assertEqual(slide.board[square("h1")], "R")
        self.assertNotIn(square("f1"), slide.board)
        self.assertEqual(castle.board[square("f1")], "R")
        self.assertNotIn(square("h1"), castle.board)

    def test_capturing_last_rook_removes_attack_and_grants_power(self):
        board = position(b4="K", h1="R", a8="k", a4="r")
        result = try_king_move(board, move("b4", "a4"), white=True, black_powers=ROOK)
        self.assertEqual(result.white_powers, ROOK)
        self.assertEqual(result.black_powers, frozenset())
        self.assertEqual(result.board[square("a4")], "K")
        self.assertTrue(square_is_attacked(result.board, square("a8"),
                                           by_white=True, powers=result.white_powers))
        self.assertEqual(board, position(b4="K", h1="R", a8="k", a4="r"))

    def test_surviving_rook_keeps_capture_illegal_and_original_unchanged(self):
        board = position(b4="K", h1="R", a8="k", a4="r", h8="r")
        before = board.copy()
        self.assertIsNone(try_king_move(board, move("b4", "a4"), white=True,
                                       black_powers=ROOK))
        self.assertEqual(board, before)

    def test_black_can_castle_out_of_check_too(self):
        board = position(e8="k", a8="r", e1="R", a1="K")
        result = try_king_move(
            board, move("e8", "c8", KingAction.CASTLE), white=False,
            unmoved=frozenset({square("e8"), square("a8")}),
        )
        self.assertEqual(result.board[square("c8")], "k")
        self.assertEqual(result.board[square("d8")], "r")

    def test_bishop_power_is_one_action_on_either_square_color(self):
        bishop = frozenset({Power.BISHOP})
        for src, dst in (("a1", "c3"), ("a2", "c4")):
            with self.subTest(src=src):
                board = position(**{src: "K", "f1": "B", "h8": "k"})
                self.assertIsNotNone(try_king_move(
                    board, move(src, dst, KingAction.BISHOP), white=True, white_powers=bishop
                ))
                self.assertIsNone(try_king_move(board, move(src, dst, KingAction.BISHOP), white=True))

    def test_castle_denies_attacked_landing_even_with_rook_power(self):
        board = position(e1="K", h1="R", a8="k", g8="r")
        self.assertIsNone(try_king_move(
            board, move("e1", "g1", KingAction.CASTLE), white=True, white_powers=ROOK,
            unmoved=frozenset({square("e1"), square("h1")}),
        ))
