"""Gorby Chess One: extended king movement on an 8-by-8 teaching board."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum

Square = tuple[int, int]
# The examples use original pieces and a conventional (unempowered) Black king.
Board = dict[Square, str]


def square(name: str) -> Square:
    """Convert a two-character chess coordinate to a zero-based pair."""
    if len(name) != 2 or name[0] not in "abcdefgh" or name[1] not in "12345678":
        raise ValueError("Use a square such as a1 or c1.")
    return ord(name[0]) - ord("a"), int(name[1]) - 1


def interior(start: Square, end: Square) -> list[Square]:
    """Squares between endpoints on a straight rank, file, or diagonal."""
    dx, dy = (end[0] - start[0], end[1] - start[1])
    sx, sy = (dx > 0) - (dx < 0), (dy > 0) - (dy < 0)
    return [
        (start[0] + k * sx, start[1] + k * sy)
        for k in range(1, max(abs(dx), abs(dy)))
    ]


def attacked_by_black(board: Board, target: Square) -> bool:
    """Test conventional Black attacks; no Black king powers in this demo."""
    for origin, piece in board.items():
        if not piece.islower() or origin == target:
            continue
        dx, dy = target[0] - origin[0], target[1] - origin[1]
        ax, ay = abs(dx), abs(dy)
        if piece == "p" and ax == 1 and dy == -1:
            return True
        if piece == "n" and (ax, ay) in ((1, 2), (2, 1)):
            return True
        if piece == "k" and max(ax, ay) == 1:
            return True
        straight = dx == 0 or dy == 0
        diagonal = ax == ay
        slides = (piece in "rq" and straight) or (piece in "bq" and diagonal)
        if slides and all(cell not in board for cell in interior(origin, target)):
            return True
    return False


class Result(Enum):
    ALLOWED = "allowed"
    NO_POWER = "rook movement has not been acquired or has no supporting rook"
    NOT_EXTENDED_ROOK_MOVE = "outside this demo: choose an extended rook move"
    BLOCKED = "an intervening square is occupied"
    FRIENDLY_DESTINATION = "a White piece occupies the destination"
    KING_DESTINATION = "a king is never captured"
    DESTINATION_ATTACKED = "the destination is attacked after the move"


class Power(Enum):
    ROOK = "R"
    BISHOP = "B"
    KNIGHT = "N"


class ExtendedResult(Enum):
    ALLOWED = "allowed"
    NO_POWER = "the required power is not acquired and supported"
    OUTSIDE_SCOPE = "this is not an extended king move"
    BLOCKED = "an intervening square is occupied"
    FRIENDLY_DESTINATION = "a White piece occupies the destination"
    KING_DESTINATION = "a king is never captured"
    DESTINATION_ATTACKED = "the destination is attacked after the move"


def check_extended_move(
    board: Board,
    start: Square,
    end: Square,
    *,
    acquired: frozenset[Power],
) -> ExtendedResult:
    """Check an extended move with original White supporters only.

    Black uses conventional threats. Restoration, promotion, castling, and
    turn processing belong in higher layers once their rules are confirmed.
    """
    if any(not 0 <= n < 8 for n in (*start, *end)):
        raise ValueError("Both squares must be on the 8-by-8 board.")
    if board.get(start) != "K":
        raise ValueError("The starting square must hold the White king.")
    ax, ay = abs(end[0] - start[0]), abs(end[1] - start[1])
    if max(ax, ay) < 2:
        return ExtendedResult.OUTSIDE_SCOPE
    if (ax, ay) in ((1, 2), (2, 1)):
        needed = Power.KNIGHT
    elif ax == ay:
        needed = Power.BISHOP
    elif ax == 0 or ay == 0:
        needed = Power.ROOK
    else:
        return ExtendedResult.OUTSIDE_SCOPE
    if needed not in acquired or needed.value not in board.values():
        return ExtendedResult.NO_POWER
    if needed != Power.KNIGHT and any(cell in board for cell in interior(start, end)):
        return ExtendedResult.BLOCKED
    occupant = board.get(end, "")
    if occupant.isupper():
        return ExtendedResult.FRIENDLY_DESTINATION
    if occupant == "k":
        return ExtendedResult.KING_DESTINATION
    after = board.copy()
    del after[start]
    after[end] = "K"
    return (
        ExtendedResult.DESTINATION_ATTACKED
        if attacked_by_black(after, end)
        else ExtendedResult.ALLOWED
    )


def check_extended_rook_move(
    board: Board, start: Square, end: Square, *, already_acquired: bool
) -> Result:
    """Keep the original rook-only demonstration's results and scope."""
    if any(not 0 <= n < 8 for n in (*start, *end)):
        raise ValueError("Both squares must be on the 8-by-8 board.")
    if board.get(start) != "K":
        raise ValueError("The starting square must hold the White king.")
    dx, dy = end[0] - start[0], end[1] - start[1]
    if (dx and dy) or max(abs(dx), abs(dy)) < 2:
        return Result.NOT_EXTENDED_ROOK_MOVE
    acquired = frozenset({Power.ROOK}) if already_acquired else frozenset()
    return Result[check_extended_move(board, start, end, acquired=acquired).name]


@dataclass(frozen=True)
class Example:
    name: str
    black_rook: str
    white_bishop: str | None = None

    def board(self) -> Board:
        pieces = {"a1": "K", "h2": "R", "g8": "k", self.black_rook: "r"}
        if self.white_bishop:
            pieces[self.white_bishop] = "B"
        return {square(name): piece for name, piece in pieces.items()}


EXAMPLES = {
    "cross": Example("Cross an attacked square", "b8"),
    "land": Example("Land on an attacked square", "c8"),
    "blocked": Example("Cross an occupied square", "b8", "b1"),
}


def diagram(board: Board) -> str:
    ranks = [
        f"{row + 1}  " + " ".join(board.get((col, row), ".") for col in range(8))
        for row in reversed(range(8))
    ]
    return "\n".join(ranks + ["   a b c d e f g h"])
