import json
import unittest

from browser_bridge import Game
from demo_quick_match import OPENING_LINE


class BrowserBridgeTests(unittest.TestCase):
    def test_click_choices_reach_checkmate(self):
        game = Game()
        for i, entry in enumerate(OPENING_LINE):
            if i == 8:
                choices = json.loads(game.choices("e1"))
                self.assertIn("Knight", {choice["action"] for choice in choices})
            moves = json.loads(game.choices(entry[:2]))
            move, = [choice for choice in moves if choice["end"] == entry[2:]]
            state = json.loads(game.choose(move["id"]))
        self.assertEqual(state["status"], "checkmate")
        self.assertEqual(state["history"][-1]["shownEnd"], "j11")

    def test_computer_replies_after_a_human_move(self):
        game = Game()
        choices = json.loads(game.choices("e2"))
        self.assertEqual({move["name"] for move in choices}, {"i7", "i8"})
        advance = next(move for move in choices if move["end"] == "e4")
        self.assertFalse(json.loads(game.choose(advance["id"]))["white"])
        result = json.loads(game.computer())
        self.assertTrue(result["white"])
        self.assertEqual(len(result["history"]), 2)

    def test_king_keeps_rook_mode_after_first_supporting_rook_is_lost(self):
        from gorby_one import Power, square
        from quick_match import Position

        game = Game()
        game.position = Position(
            {square(s): p for s, p in {"e2": "K", "a1": "R", "a2": "R", "b2": "r", "h8": "k"}.items()},
            white=False, white_powers=frozenset({Power.ROOK}), rights=frozenset(),
        )
        game.moves = None
        capture = next(c for c in json.loads(game.choices("b2")) if c["end"] == "a2")
        after_capture = json.loads(game.choose(capture["id"]))
        self.assertEqual(after_capture["whitePowers"], ["Rook"])
        self.assertNotIn({"side": "White", "change": "lost", "power": "Rook"},
                         after_capture["history"][-1]["powerChanges"])
        advance = next(c for c in json.loads(game.choices("e2"))
                       if c["action"] == "Rook" and c["end"] == "e6")
        after_advance = json.loads(game.choose(advance["id"]))
        self.assertEqual(after_advance["board"]["e6"], "K")
        self.assertEqual(after_advance["whitePowers"], ["Rook"])

    def test_rook_power_can_cross_attack_but_cannot_land_in_check(self):
        from gorby_one import Power, square
        from quick_match import Position

        game = Game()
        game.position = Position(
            {square(s): p for s, p in {"e2": "K", "a1": "R", "a4": "r", "h8": "k"}.items()},
            white_powers=frozenset({Power.ROOK}), rights=frozenset(),
        )
        game.moves = None
        modes = json.loads(game.choices("e2"))
        rook_destinations = {c["end"] for c in modes if c["action"] == "Rook"}
        self.assertIn("e6", rook_destinations)
        self.assertNotIn("e4", rook_destinations)
