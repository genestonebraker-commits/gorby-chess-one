"""Replay a short scripted game from the opening to checkmate.

This is a check of the rules runner, not a computer opponent or a balance test.
Square names in the move log are the local 8×8 names.
"""

from gorby_one import Power, square
from quick_match import Move, Position, play, status

# This short opening exercises ordinary moves, capture and checkmate.
ORDINARY_LINE = ("e2e4", "e7e5", "f1c4", "b8c6", "d1h5", "g8f6", "h5f7")

# Both sides acquire knight power on turn four. Black's pawn on d6 then
# blocks its own king's knight escape on that square in the final position.
OPENING_LINE = ("e2e4", "e7e5", "g1f3", "b8c6", "f1c4", "c6d4",
                "f3d4", "e5d4", "d1h5", "d7d6", "h5f7")


def replay(line=OPENING_LINE, *, show=False):
    position = Position()
    for number, entry in enumerate(line, 1):
        if status(position) not in ("check", "in play"):
            raise ValueError("The replay contains a move after the game ended.")
        side = "White" if position.white else "Black"
        before = position.powers(position.white)
        actor = position.white
        position = play(position, Move(square(entry[:2]), square(entry[2:])))
        gained = position.powers(actor) - before
        if show:
            notes = [status(position)]
            if Power.KNIGHT in gained:
                notes.append("king gains Knight power")
            print(f"{number:2}. {side:5} {entry[:2]} to {entry[2:]}  ({'; '.join(notes)})")
    return position


if __name__ == "__main__":
    end = replay(show=True)
    if status(end) == "checkmate":
        print(f"{'Black' if end.white else 'White'} wins by checkmate.")
