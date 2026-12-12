import unittest

from gorby_one import square
from quick_match import Move, Position, play
from self_play_quick import options, record, replay, simulate


class SelfPlayTests(unittest.TestCase):
    def test_opening_is_deterministic_and_replayable(self):
        game = simulate(1, 2)
        self.assertEqual(game, simulate(1, 2))
        self.assertEqual([row["side"] for row in game["moves"]], ["White", "Black"])
        self.assertTrue(replay(game["moves"]).white)
        self.assertEqual(game["outcome"], "preview move limit")

    def test_restoration_appears_as_a_separate_replay_choice(self):
        board = {"e1": "K", "c2": "N", "e8": "k", "d4": "b", "c8": "r", "c7": "n"}
        start = Position({square(cell): piece for cell, piece in board.items()})
        choices = {move.restore: (move, after) for move, after in options(start)
                   if move.start == square("c2") and move.end == square("d4")}
        self.assertIn(None, choices)
        self.assertIn(square("c3"), choices)
        move, after = choices[square("c3")]
        entry = record(start, move, after)
        self.assertEqual(replay([entry], start), after)
        self.assertEqual(entry["remaining_replies"], 2)
        with self.assertRaises(ValueError):
            replay([{**entry, "remaining_replies": 1}], start)


    def test_check_interruption_is_preserved_in_replay(self):
        board = {"e1": "K", "c2": "N", "e8": "k", "d4": "b", "a5": "r"}
        start = Position({square(cell): piece for cell, piece in board.items()})
        position, entries = start, []
        for origin, destination, restore in (
            ("c2", "d4", "c3"), ("a5", "e5", None), ("e1", "f1", None),
            ("e5", "e6", None), ("e6", "e7", None),
        ):
            move = Move(square(origin), square(destination),
                        restore=square(restore) if restore else None)
            after = play(position, move)
            entries.append(record(position, move, after))
            position = after
        self.assertEqual(entries[1]["replies_owed_after_check"], 2)
        self.assertEqual(replay(entries, start), position)
