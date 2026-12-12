"""Promotion choices from a side's in-play piece counts, not a move validator."""

from dataclasses import dataclass
from collections.abc import Mapping


@dataclass(frozen=True)
class PromotionChoices:
    confirmed: tuple[str, ...]
    requires_ruling: tuple[str, ...]


def promotion_choices(in_play: Mapping[str, int]) -> PromotionChoices:
    """Apply the two-per-power-piece limit across all four Gorby games.

    Call once a legal pawn move reaches its promotion square. Count rook,
    bishop, knight and queen pieces on the promoting player's side. Counts
    use R, B, N and Q. The treatment of a fifth queen is not yet specified.
    This function does not decide whether a promoted piece supports a king.
    """
    if set(in_play) != set("QRBN") or any(
        type(n) is not int or n < 0 for n in in_play.values()
    ):
        raise ValueError("Provide non-negative integer counts for Q, R, B and N.")
    if any(in_play[piece] > 2 for piece in "RBN"):
        raise ValueError("A side cannot have more than two of any power piece.")
    known = tuple(piece for piece in "RBN" if in_play[piece] < 2)
    if in_play["Q"] < 4:
        return PromotionChoices(("Q", *known), ())
    return PromotionChoices(known, ("Q",))
