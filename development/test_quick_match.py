import unittest

from demo_quick_match import OPENING_LINE, ORDINARY_LINE, replay
from gorby_one import Power, square
from king_actions import KingAction
from quick_match import Move, Position, UnresolvedRule, play, status


def pieces(**board):
    return {square(cell): piece for cell, piece in board.items()}


def m(start, end, action=None, *, restore=None, promotion=None):
    return Move(square(start), square(end), action, promotion,
                square(restore) if restore else None)


class MatchTests(unittest.TestCase):
    def test_scripted_opening_reaches_checkmate(self):
        final = replay()
        self.assertEqual(status(final), "checkmate")
        self.assertFalse(final.white)
        self.assertEqual(final.white_powers, frozenset({Power.KNIGHT}))
        self.assertEqual(final.black_powers, frozenset({Power.KNIGHT}))

    def test_black_could_escape_mate_if_it_did_not_block_its_king(self):
        open_escape = (*OPENING_LINE[:-2], "a7a6", OPENING_LINE[-1])
        checked = replay(open_escape)
        self.assertEqual(status(checked), "check")
        escaped = play(checked, m("e8", "d6", KingAction.KNIGHT))
        self.assertFalse(escaped.in_check(False))

    def test_ordinary_line_works_as_a_smoke_test(self):
        self.assertEqual(status(replay(ORDINARY_LINE)), "checkmate")

    def test_no_en_passant(self):
        position = Position(pieces(e1="K", e8="k", e5="P", d7="p"), white=False)
        position = play(position, m("d7", "d5"))
        with self.assertRaises(ValueError):
            play(position, m("e5", "d6"))

    def test_normal_capture_can_grant_power_and_remove_it_from_other_king(self):
        black_rook_power = frozenset({Power.ROOK})
        position = Position(pieces(h1="R", e1="K", b3="N", c5="r", a8="k"),
                            black_powers=black_rook_power)
        after = play(position, m("b3", "c5"))
        self.assertEqual(after.white_powers, black_rook_power)
        self.assertFalse(after.black_powers)

    def test_castle_is_considered_before_declaring_checkmate(self):
        board = pieces(e1="K", h1="R", a8="k", d8="q", e8="r", f8="r")
        self.assertEqual(status(Position(board)), "check")
        board[square("h3")] = "n"
        self.assertEqual(status(Position(board)), "checkmate")

    def test_castle_out_of_check_does_not_skip_the_next_turn(self):
        position = Position(pieces(e1="K", h1="R", a8="k", d8="q", e8="r", f8="r"))
        position = play(position, m("e1", "g1", KingAction.CASTLE))
        self.assertFalse(position.white)
        position = play(position, m("d8", "d7"))
        self.assertTrue(position.white)

    def test_restoration_gives_two_replies_and_power_can_be_stripped(self):
        start = Position(pieces(e1="K", c2="N", e8="k", d4="b", c8="r", c7="n"))
        position = play(start, m("c2", "d4", restore="c3"))
        self.assertEqual(position.white_powers, frozenset({Power.BISHOP}))
        self.assertFalse(position.white)
        self.assertEqual(position.replies, 2)
        position = play(position, m("c7", "b5"))
        self.assertFalse(position.white)
        self.assertEqual(position.replies, 1)
        position = play(position, m("c8", "c3"))
        self.assertFalse(position.white_powers)
        self.assertTrue(position.white)

    def test_declining_restoration_leaves_one_reply(self):
        start = Position(pieces(e1="K", c2="N", e8="k", d4="b", c8="r", c7="n"))
        position = play(start, m("c2", "d4"))
        self.assertFalse(position.white_powers)
        position = play(position, m("c7", "b5"))
        self.assertTrue(position.white)

    def test_check_interrupts_first_reply_but_two_moves_remain_after_defense(self):
        start = Position(pieces(e1="K", c2="N", e8="k", d4="b", a5="r"))
        restored = play(start, m("c2", "d4", restore="c3"))
        self.assertEqual((restored.white, restored.replies), (False, 2))
        checked = play(restored, m("a5", "e5"))
        self.assertEqual((checked.white, checked.replies, checked.resume_after_check),
                         (True, 1, 2))
        self.assertEqual(status(checked), "check")
        with self.assertRaises(ValueError):
            play(checked, m("c3", "b4"))  # Does not get White out of check.
        safe = play(checked, m("e1", "f1"))
        self.assertEqual((safe.white, safe.replies, safe.resume_after_check), (False, 2, 0))
        owed = play(safe, m("e5", "e6"))
        self.assertEqual((owed.white, owed.replies), (False, 1))
        normal = play(owed, m("e6", "e7"))
        self.assertEqual((normal.white, normal.replies), (True, 1))

    def test_castling_to_answer_interrupted_check_keeps_restoration_reply_order(self):
        start = Position(pieces(e1="K", h1="R", c2="N", e8="k", d4="b", a5="r"))
        position = play(start, m("c2", "d4", restore="c3"))
        position = play(position, m("a5", "e5"))
        self.assertTrue(position.white)
        self.assertTrue(position.in_check(True))
        position = play(position, m("e1", "g1", KingAction.CASTLE))
        self.assertEqual((position.white, position.replies), (False, 2))
        self.assertEqual(position.board[square("f1")], "R")
        position = play(position, m("e5", "e6"))
        self.assertEqual((position.white, position.replies), (False, 1))
        position = play(position, m("e6", "e7"))
        self.assertTrue(position.white)

    def test_standard_queen_promotion_and_unresolved_power_piece(self):
        start = Position(pieces(e1="K", a8="k", h7="P"))
        self.assertEqual(play(start, m("h7", "h8", promotion="Q")).board[square("h8")], "Q")
        with self.assertRaises(UnresolvedRule):
            play(start, m("h7", "h8", promotion="B"))

    def test_a_rook_returning_home_does_not_restore_castling_rights(self):
        start = Position(pieces(e1="K", h1="R", a8="k"))
        position = play(start, m("h1", "h2"))
        position = play(position, m("a8", "a7"))
        position = play(position, m("h2", "h1"))
        position = play(position, m("a7", "a8"))
        with self.assertRaises(ValueError):
            play(position, m("e1", "g1", KingAction.CASTLE))
