"""Quick Gorby One king actions with original pieces, before match integration.

Replay must distinguish a castle from a rook-powered move, even if both
send the king to the same square. Power changes take effect before the
moving king's landing square is judged. Restoration and turn scheduling
are not handled here.
"""

from dataclasses import dataclass
from enum import Enum
from typing import Mapping

from gorby_one import Board, Power, Square, interior

Powers = frozenset[Power]


class KingAction(str, Enum):
    KING = "king"
    BISHOP = "bishop"
    KNIGHT = "knight"
    ROOK = "rook"
    CASTLE = "castle"


@dataclass(frozen=True)
class KingMove:
    origin: Square
    destination: Square
    action: KingAction


@dataclass
class KingOutcome:
    board: Board
    white_powers: Powers
    black_powers: Powers


def _fits(piece: str, origin: Square, destination: Square, white: bool) -> bool:
    dx, dy = destination[0] - origin[0], destination[1] - origin[1]
    if not (dx or dy):
        return False
    ax, ay = abs(dx), abs(dy)
    if piece == "P":
        return ax == 1 and dy == (1 if white else -1)
    if piece == "K":
        return max(ax, ay) == 1
    if piece == "N":
        return (ax, ay) in ((1, 2), (2, 1))
    return (piece in ("R", "Q") and (ax == 0 or ay == 0)) or (
        piece in ("B", "Q") and ax == ay
    )


def square_is_attacked(
    board: Mapping[Square, str], target: Square, *, by_white: bool, powers: Powers
) -> bool:
    """Use the attacking side's powers in this position, not a prior one."""
    for origin, piece in board.items():
        if piece.isupper() != by_white:
            continue
        kinds = [piece.upper()]
        if piece.upper() == "K":
            kinds += [power.value for power in powers]
        for kind in kinds:
            if _fits(kind, origin, target, by_white) and (
                kind not in ("R", "B", "Q") or
                all(cell not in board for cell in interior(origin, target))
            ):
                return True
    return False


def _supported(board: Board, powers: Powers, *, white: bool) -> Powers:
    # This slice uses original pieces only; promoted/restored provenance
    # must be incorporated before using it for arbitrary match positions.
    pieces = set(board.values())
    return frozenset(power for power in powers
                     if (power.value if white else power.value.lower()) in pieces)


def try_king_move(
    board: Mapping[Square, str],
    move: KingMove,
    *,
    white: bool,
    white_powers: Powers = frozenset(),
    black_powers: Powers = frozenset(),
    unmoved: frozenset[Square] = frozenset(),
) -> KingOutcome | None:
    """Return a new position or reject the move without changing its inputs.

    For a castle, the caller identifies never-moved eligible originals in
    `unmoved`. For other moves, an eligible capture can change both powers.
    """
    origin, destination = move.origin, move.destination
    if any(not 0 <= n < 8 for n in (*origin, *destination)):
        return None
    king, rook = ("K", "R") if white else ("k", "r")
    if origin == destination or board.get(origin) != king:
        return None
    friendly = white_powers if white else black_powers
    enemy = black_powers if white else white_powers
    after = dict(board)
    if move.action == KingAction.CASTLE:
        rank = 0 if white else 7
        if origin != (4, rank) or destination not in ((2, rank), (6, rank)):
            return None
        kingside = destination[0] == 6
        rook_from = (7 if kingside else 0, rank)
        rook_to = (5 if kingside else 3, rank)
        if (board.get(rook_from) != rook or origin not in unmoved or
                rook_from not in unmoved or
                any(cell in board for cell in interior(origin, rook_from))):
            return None
        del after[rook_from]
        after[rook_to] = rook
    else:
        kind = {
            KingAction.KING: "K", KingAction.BISHOP: "B",
            KingAction.KNIGHT: "N", KingAction.ROOK: "R",
        }[move.action]
        if kind != "K" and Power(kind) not in friendly:
            return None
        if not _fits(kind, origin, destination, white):
            return None
        if kind in ("R", "B") and any(cell in board for cell in interior(origin, destination)):
            return None
        occupant = board.get(destination)
        if occupant:
            if occupant.isupper() == white or occupant.upper() == "K":
                return None
            if occupant.upper() in ("R", "B", "N"):
                friendly = friendly | {Power(occupant.upper())}
    del after[origin]
    after[destination] = king
    friendly = _supported(after, friendly, white=white)
    enemy = _supported(after, enemy, white=not white)
    if square_is_attacked(after, destination, by_white=not white, powers=enemy):
        return None
    return KingOutcome(after, friendly if white else enemy,
                       enemy if white else friendly)
