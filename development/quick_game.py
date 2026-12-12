"""Starting position for center-only Gorby Chess One, with no reserves.

Rule sources: Working Edition 2.0, Part I §§2 and 17 (ordinary chess
opening), and Gene's December 3 ruling (center 64 squares, no reserves).
The module draws the opening; it does not yet run a complete match.
"""

from four_way_board import CENTER_SIZE, FILES, SIZE
from gorby_one import Board, Square

_CENTER_OFFSET = (SIZE - CENTER_SIZE) // 2
_BACK_RANK = "RNBQKBNR"


def starting_board() -> Board:
    """Return a fresh opening board in local coordinates a1 through h8."""
    ranks = {0: _BACK_RANK, 1: "P" * 8, 6: "p" * 8, 7: _BACK_RANK.lower()}
    return {(file, rank): piece for rank, row in ranks.items()
            for file, piece in enumerate(row)}


def shared_square(local: Square) -> str:
    """Translate local a1–h8 coordinates to shared-board e5–l12 labels."""
    file, rank = local
    if not (0 <= file < CENTER_SIZE and 0 <= rank < CENTER_SIZE):
        raise ValueError("The quick-game square must be in the 8×8 center.")
    return f"{FILES[file + _CENTER_OFFSET]}{rank + _CENTER_OFFSET + 1}"


def opening_diagram() -> str:
    """Show the opening on shared-board labels, without relying on color."""
    board = starting_board()
    rows = []
    for rank in reversed(range(CENTER_SIZE)):
        label = shared_square((0, rank))[1:]
        row = " ".join(board.get((file, rank), ".") for file in range(CENTER_SIZE))
        rows.append(f"{label:>2}  {row}")
    files = " ".join(shared_square((file, 0))[0] for file in range(CENTER_SIZE))
    return "\n".join([*rows, f"    {files}"])


if __name__ == "__main__":
    print("Quick Gorby Chess One: center of the shared 16×16 board")
    print(opening_diagram())
    print("White moves first. No reserve pawns or starting king powers.")
    print("Uppercase = White; lowercase = Black. Opening preview only.")
