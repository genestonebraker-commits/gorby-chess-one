"""Sequence a confirmed restoration opportunity; not a capture validator."""

from dataclasses import dataclass

from gorby_one import Board, Power, Square


@dataclass(frozen=True)
class CaptureHandoff:
    """A summary for the next rules layer, not a turn or checkmate engine."""

    restored_at: Square | None
    opponent_moves: int


@dataclass(frozen=True)
class PendingRestoration:
    """An already validated capture has just made restoration available.

    No opponent moves are scheduled until the capturing player decides. The
    caller supplies piece-specific qualifying squares, which are intersected
    with the capturing player's half of the board. We do not validate check, promotion, or special response events.
    """

    piece: str
    piece_qualified_squares: frozenset[Square]
    captured_at: Square | None = None

    def __post_init__(self):
        if self.piece.upper() not in {power.value for power in Power}:
            raise ValueError("Only a rook, bishop, or knight can be restored.")
        if self.piece.upper() == "B" and (
            self.captured_at is None
            or any(not 0 <= coordinate < 8 for coordinate in self.captured_at)
        ):
            raise ValueError("Record the captured bishop's square.")

    def resolve(
        self, after_capture: Board, *, placement: Square | None
    ) -> tuple[Board, CaptureHandoff]:
        """Place immediately, or explicitly decline, before handing over play."""
        if self.piece in after_capture.values():
            raise ValueError("The capturing player still has a piece of that class.")
        if placement is None:
            return after_capture.copy(), CaptureHandoff(None, 1)
        if not all(0 <= coordinate < 8 for coordinate in placement):
            raise ValueError("The restored piece must be placed on the board.")
        # Zero-based rows: White 0–3 (ranks 1–4), Black 4–7 (ranks 5–8).
        own_half = (placement[1] < 4) == self.piece.isupper()
        if not own_half:
            raise ValueError("Restore the piece on the capturing player's half.")
        if placement not in self.piece_qualified_squares or placement in after_capture:
            raise ValueError("The restored piece needs an empty, eligible square.")
        if self.piece.upper() == "B":
            assert self.captured_at is not None
            if sum(placement) % 2 != sum(self.captured_at) % 2:
                raise ValueError("The restored bishop must match the captured bishop's square color.")
        restored = after_capture.copy()
        restored[placement] = self.piece
        return restored, CaptureHandoff(placement, 2)
