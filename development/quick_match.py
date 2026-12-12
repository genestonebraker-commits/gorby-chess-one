"""Private quick Gorby One match runner; unresolved rules stop the preview."""

from dataclasses import dataclass, field
from types import MappingProxyType
from typing import Mapping

from gorby_one import Power, Square, interior
from king_actions import KingAction, KingMove, Powers, square_is_attacked, try_king_move
from promotion import promotion_choices
from quick_game import starting_board
from restoration import PendingRestoration

CELLS = tuple((file, rank) for rank in range(8) for file in range(8))
HOME_RIGHTS = frozenset((file, rank) for file in (0, 4, 7) for rank in (0, 7))
KINDS = {power.value: power for power in Power}


class UnresolvedRule(ValueError):
    """A potentially legal branch needs a rule decision, not a guess."""


@dataclass(frozen=True)
class Move:
    start: Square
    end: Square
    king_action: KingAction | None = None
    promotion: str | None = None
    restore: Square | None = None


@dataclass(frozen=True)
class Position:
    board: Mapping[Square, str] = field(default_factory=starting_board)
    white: bool = True
    white_powers: Powers = frozenset()
    black_powers: Powers = frozenset()
    rights: frozenset[Square] = HOME_RIGHTS
    replies: int = 1
    # During immediate check defense: moves owed to the other side afterward.
    resume_after_check: int = 0

    def __post_init__(self):
        object.__setattr__(self, "board", MappingProxyType(dict(self.board)))

    def powers(self, white: bool) -> Powers:
        return self.white_powers if white else self.black_powers

    def king_square(self, white: bool) -> Square:
        return next(cell for cell, piece in self.board.items() if piece == ("K" if white else "k"))

    def in_check(self, white: bool) -> bool:
        return square_is_attacked(self.board, self.king_square(white), by_white=not white,
                                  powers=self.powers(not white))


def _ordinary_move(board, move: Move, kind: str, white: bool) -> bool:
    dx, dy = move.end[0] - move.start[0], move.end[1] - move.start[1]
    ax, ay = abs(dx), abs(dy)
    if kind == "P":
        forward = 1 if white else -1
        if move.end in board:
            return ax == 1 and dy == forward
        if dx != 0:
            return False
        if dy == forward:
            return True
        return (dy == 2 * forward and move.start[1] == (1 if white else 6)
                and (move.start[0], move.start[1] + forward) not in board)
    if kind == "N":
        return (ax, ay) in ((1, 2), (2, 1))
    straight, diagonal = dx == 0 or dy == 0, ax == ay
    geometry = (kind in "RQ" and straight) or (kind in "BQ" and diagonal)
    return geometry and all(cell not in board for cell in interior(move.start, move.end))


def _after_move(position: Position, move: Move) -> Position:
    """Validate the board changes before setting the next turn."""
    board, white = position.board, position.white
    if move.start not in CELLS or move.end not in CELLS or move.start == move.end:
        raise ValueError("Choose two distinct board squares.")
    piece, taken = board.get(move.start), board.get(move.end)
    if piece is None or piece.isupper() != white:
        raise ValueError("Move one of the current player's pieces.")
    if taken and (taken.isupper() == white or taken.upper() == "K"):
        raise ValueError("That destination cannot be captured.")
    kind = piece.upper()
    friendly, enemy = position.powers(white), position.powers(not white)
    captured_power = KINDS.get(taken.upper()) if taken else None
    case = str.upper if white else str.lower
    rights = position.rights - {move.start, move.end}
    if kind == "K":
        action = move.king_action or KingAction.KING
        result = try_king_move(board, KingMove(move.start, move.end, action), white=white,
                               white_powers=position.white_powers, black_powers=position.black_powers,
                               unmoved=position.rights)
        if result is None:
            raise ValueError("That king action is not legal.")
        out = result.board
        friendly = result.white_powers if white else result.black_powers
        enemy = result.black_powers if white else result.white_powers
        if action == KingAction.CASTLE:
            rights -= {(7 if move.end[0] == 6 else 0, move.start[1])}
    else:
        if move.king_action is not None or not _ordinary_move(board, move, kind, white):
            raise ValueError("That piece cannot move that way.")
        out = dict(board)
        del out[move.start]
        out[move.end] = piece
        if captured_power:
            if case(captured_power.value) in out.values():
                friendly |= {captured_power}
            if taken not in out.values():
                enemy -= {captured_power}
        if square_is_attacked(out, position.king_square(white), by_white=not white, powers=enemy):
            raise ValueError("That would leave your king in check.")

    promotes = kind == "P" and move.end[1] == (7 if white else 0)
    if promotes:
        choices = promotion_choices({k: sum(p == case(k) for p in out.values()) for k in "QRBN"})
        if move.promotion in choices.requires_ruling or (
            move.promotion in choices.confirmed and move.promotion != "Q"
        ):
            raise UnresolvedRule("This promotion needs a creator ruling before preview play continues.")
        if move.promotion not in choices.confirmed:
            raise ValueError("Select a legal promotion.")
        out[move.end] = case("Q")
    elif move.promotion is not None:
        raise ValueError("There is no promotion on this move.")

    reply_count = 1
    if move.restore is not None:
        if not captured_power:
            raise ValueError("This capture cannot restore a power piece.")
        pending = PendingRestoration(case(captured_power.value), frozenset(CELLS), move.end)
        out, handoff = pending.resolve(out, placement=move.restore)
        friendly |= {captured_power}
        reply_count = handoff.opponent_moves
    return Position(out, white, friendly if white else enemy, enemy if white else friendly,
                    rights, reply_count)


def play(position: Position, move: Move) -> Position:
    """Apply a move atomically; stop at unresolved interactions."""
    after = _after_move(position, move)
    white = position.white
    next_white, next_replies = not white, after.replies
    resume_after_check = 0
    if position.resume_after_check:
        if after.replies > 1:
            raise UnresolvedRule("Restoring a piece while answering an interrupted check needs a ruling.")
        next_white, next_replies = not white, position.resume_after_check
    elif position.replies > 1:
        if after.replies > 1:
            raise UnresolvedRule("Another restoration between reply moves needs a ruling.")
        if after.in_check(not white):
            # Give the defender one legal answer now. Then the checking
            # side takes its remaining reply(s) plus its next regular move.
            next_white, next_replies = not white, 1
            resume_after_check = position.replies
        else:
            next_white, next_replies = white, position.replies - 1
    return Position(after.board, next_white, after.white_powers, after.black_powers,
                    after.rights, next_replies, resume_after_check)


def candidate_moves(position: Position):
    """Enumerate every base move; restoration is optional, not a defense."""
    for start, piece in sorted(position.board.items()):
        if piece.isupper() != position.white:
            continue
        for end in CELLS:
            kind = piece.upper()
            if kind == "K":
                for action in KingAction:
                    yield Move(start, end, king_action=action)
            elif kind == "P" and end[1] == (7 if position.white else 0):
                for promotion in "QRBN":
                    yield Move(start, end, promotion=promotion)
            else:
                yield Move(start, end)


def status(position: Position) -> str:
    """Report check/checkmate only after considering powered moves and castle."""
    for move in candidate_moves(position):
        try:
            _after_move(position, move)
            break
        except UnresolvedRule:
            # Its geometry and king safety have passed; it is not checkmate.
            break
        except ValueError:
            continue
    else:
        return "checkmate" if position.in_check(position.white) else "no legal move (draw review)"
    return "check" if position.in_check(position.white) else "in play"
