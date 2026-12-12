"""Thin browser interface for the same Python engine used in the tests."""

import json
from collections import Counter
from random import Random

from gorby_one import square
from quick_game import shared_square
from quick_match import Position, play, status
from self_play_quick import DIFFICULTIES, key, label, options, record, select_for_difficulty


class Game:
    def __init__(self):
        self.reset()

    def reset(self, difficulty="Standard"):
        if difficulty not in DIFFICULTIES:
            raise ValueError("Choose Easy, Standard, or Hard.")
        self.difficulty = difficulty
        self.position = Position()
        self.history = []
        self.counts = Counter({key(self.position): 1})
        self.rng = Random(7)
        self.moves = None
        return self.view()

    def _options(self):
        if self.moves is None:
            self.moves = list(options(self.position))
        return self.moves

    @staticmethod
    def _checked(p):
        return [
            {"side": "White" if white else "Black", "square": label(p.king_square(white))}
            for white in (True, False) if p.in_check(white)
        ]

    def view(self):
        p = self.position
        result = status(p)
        if result in ("in play", "check") and not self._options():
            result = "preview limit"
        return json.dumps({
            "white": p.white, "status": result, "checkedKings": self._checked(p),
            "board": {label(cell): piece for cell, piece in p.board.items()},
            "whitePowers": sorted(power.name.title() for power in p.white_powers),
            "blackPowers": sorted(power.name.title() for power in p.black_powers),
            "history": self.history, "replies": p.replies,
            "interrupt": bool(p.resume_after_check), "difficulty": self.difficulty,
        })

    def choices(self, origin):
        start = square(origin)
        return json.dumps([
            {"id": i, "end": label(move.end), "name": shared_square(move.end),
             "action": move.king_action.name.title() if move.king_action else "",
             "restore": label(move.restore) if move.restore else None,
             "restoreName": shared_square(move.restore) if move.restore else None,
             "promotion": move.promotion}
            for i, (move, _) in enumerate(self._options()) if move.start == start
        ])

    def _commit(self, move, after):
        item = record(self.position, move, after)
        item.update({"shownStart": shared_square(move.start), "shownEnd": shared_square(move.end),
                     "shownRestore": shared_square(move.restore) if move.restore else None})
        item["checkedKings"] = self._checked(after)
        item["powerChanges"] = []
        for white in (True, False):
            before_powers = self.position.powers(white)
            after_powers = after.powers(white)
            for change, powers in (("gained", after_powers - before_powers),
                                   ("lost", before_powers - after_powers)):
                for power in sorted(powers, key=lambda item: item.name):
                    item["powerChanges"].append({
                        "side": "White" if white else "Black",
                        "change": change, "power": power.name.title(),
                    })
        self.history.append(item)
        self.position = after
        self.counts[key(after)] += 1
        self.moves = None
        return self.view()

    def choose(self, choice):
        move, _ = self._options()[choice] if type(choice) is int and choice >= 0 else (None, None)
        if move is None:
            raise ValueError("Select one of the legal moves shown.")
        return self._commit(move, play(self.position, move))

    def computer(self):
        chosen = select_for_difficulty(self.position, self.counts, self.rng, self.difficulty)
        if chosen is None:
            return self.view()
        return self._commit(*chosen)
