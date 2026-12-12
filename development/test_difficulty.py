import json
from random import Random
import unittest

from browser_bridge import Game
from gorby_one import square
from quick_match import Position
from self_play_quick import DIFFICULTIES, options, select, select_for_difficulty


class DifficultyTests(unittest.TestCase):
    def test_standard_is_original_policy_and_seed(self):
        g = Game()
        for _ in range(5):
            state = g.rng.getstate()
            original_rng = Random()
            original_rng.setstate(state)
            expected = select(g.position, g.counts, original_rng)
            self.assertIsNotNone(expected)
            after = json.loads(g.computer())
            self.assertEqual(g.position, expected[1])
            self.assertEqual(g.rng.getstate(), original_rng.getstate())
            self.assertEqual(after["difficulty"], "Standard")

    def test_difficulty_round_trip_and_playable_reply(self):
        for level in DIFFICULTIES:
            with self.subTest(level=level):
                g = Game()
                self.assertEqual(json.loads(g.reset(level))["difficulty"], level)
                first = next(m for m in json.loads(g.choices("e2")) if m["end"] == "e4")
                g.choose(first["id"])
                legal_states = [after for _, after in options(g.position)]
                view = json.loads(g.computer())
                self.assertIn(g.position, legal_states)
                self.assertEqual(len(view["history"]), 2)
                self.assertEqual(view["difficulty"], level)
                self.assertEqual(json.loads(g.reset())["difficulty"], "Standard")

    def test_invalid_level_does_not_reset_current_match(self):
        g = Game()
        g.reset("Easy")
        g.computer()
        saved = g.view()
        with self.assertRaises(ValueError):
            g.reset("Expert")
        self.assertEqual(g.view(), saved)

    def test_all_levels_take_immediate_mate(self):
        # White to play g6-g7 with Black's ordinary king trapped on h8.
        pieces = {"f7": "K", "f6": "N", "g6": "P", "h8": "k", "a1": "r"}
        for level in DIFFICULTIES:
            g = Game()
            g.reset(level)
            g.position = Position({square(cell): piece for cell, piece in pieces.items()}, rights=frozenset())
            g.moves = None
            v = json.loads(g.computer())
            self.assertEqual(v["status"], "checkmate")
            self.assertEqual(v["history"][0]["end"], "g7")


if __name__ == "__main__":
    unittest.main()
