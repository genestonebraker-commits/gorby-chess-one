"""Deterministic computer-versus-computer preview of quick Gorby Chess One."""

import argparse
from collections import Counter
from dataclasses import replace
import json
from pathlib import Path
from random import Random

from gorby_one import square
from king_actions import KingAction
from quick_match import CELLS, Move, Position, candidate_moves, play, status

VALUES = {"P": 100, "N": 320, "B": 330, "R": 510, "Q": 930, "K": 0}


def options(position):
    """Yield confirmed legal moves and include optional restoration choices."""
    board = position.board
    for move in candidate_moves(position):
        try:
            after = play(position, move)
        except ValueError:
            continue
        yield move, after
        captured = board.get(move.end, "").upper()
        if captured not in ("R", "B", "N"):
            continue
        friendly_kind = captured if position.white else captured.lower()
        if friendly_kind in after.board.values():
            continue
        for cell in CELLS:
            if cell in after.board or (cell[1] < 4) != position.white:
                continue
            choice = replace(move, restore=cell)
            try:
                restored = play(position, choice)
            except ValueError:
                continue
            yield choice, restored


def key(position):
    return (tuple(sorted(position.board.items())), position.white,
            position.white_powers, position.black_powers, position.rights,
            position.replies, position.resume_after_check)


def evaluate(position, white):
    score = 0
    endgame = sum(p.upper() not in ("K", "P") for p in position.board.values()) <= 4
    for (file, rank), piece in position.board.items():
        side, kind = piece.isupper(), piece.upper()
        progress = rank if side else 7 - rank
        center = 14 - abs(2 * file - 7) - abs(2 * rank - 7)
        bonus = (progress ** 2 * 3 + center if kind == "P" else
                 4 * center if kind in ("B", "N") else
                 3 * center if kind == "K" and endgame else
                 2 * center if kind != "K" else -center)
        score += (1 if side == white else -1) * (VALUES[kind] + bonus)
    score += 65 * (len(position.powers(white)) - len(position.powers(not white)))
    if position.replies > 1:
        score += 45 if position.white == white else -45
    if position.in_check(position.white):
        score += -35 if position.white == white else 35
    return score


def select(position, count, rng):
    """Rank legal options, then look one confirmed action ahead on a shortlist."""
    ranked = []
    actor = position.white
    for move, after in options(position):
        visits = count[key(after)]
        if after.white != actor and after.in_check(after.white) and status(after) == "checkmate":
            return move, after
        ranked.append((evaluate(after, actor) - 50 * visits, rng.random(), move, after, visits))
    ranked.sort(key=lambda item: item[:2], reverse=True)
    best = None
    for current, tie, move, after, visits in ranked[:8]:
        replies = [evaluate(reply, actor) for _, reply in options(after)]
        if replies:
            future = max(replies) if after.white == actor else min(replies)
        else:
            future = current
        value = (3 * future + current - 150 * visits, tie)
        if best is None or value > best[0]:
            best = value, move, after
    return None if best is None else best[1:]


DIFFICULTIES = ("Easy", "Standard", "Hard")


def select_for_difficulty(position, count, rng, difficulty):
    """Use the same legal options at every level; only the chooser changes."""
    if difficulty == "Standard":
        return select(position, count, rng)
    if difficulty not in DIFFICULTIES:
        raise ValueError("Choose Easy, Standard, or Hard.")
    actor = position.white
    ranked = []
    for move, after in options(position):
        visits = count[key(after)]
        # Still recognize an immediate winning move at every level.
        if after.white != actor and after.in_check(after.white) and status(after) == "checkmate":
            return move, after
        ranked.append((evaluate(after, actor) - 50 * visits, rng.random(), move, after))
    ranked.sort(key=lambda item: item[:2], reverse=True)
    if not ranked:
        return None
    if difficulty == "Easy":
        # A plausible one-move heuristic, with no search for the opponent's reply.
        pool = ranked[:6]
        return rng.choices(pool, weights=list(range(6, 6 - len(pool), -1)), k=1)[0][2:]

    def reply_value(reply):
        if reply.in_check(reply.white) and status(reply) == "checkmate":
            return -100000 if reply.white == actor else 100000
        return evaluate(reply, actor) - 50 * count[key(reply)]

    def hard_value(entry):
        current, tie, _, after = entry
        replies = [reply_value(reply) for _, reply in options(after)]
        # Restoration sometimes lets the same side move again.
        future = (max if after.white == actor else min)(replies) if replies else current
        return 5 * future + current, tie

    return max(ranked[:14], key=hard_value)[2:]


def label(cell):
    return f"{'abcdefgh'[cell[0]]}{cell[1] + 1}"


def record(position, move, after):
    board = position.board
    entry = {
        "side": "White" if position.white else "Black",
        "piece": board[move.start].upper(),
        "start": label(move.start), "end": label(move.end),
        "king_action": move.king_action.value if move.king_action else None,
        "promotion": move.promotion,
        "restore": label(move.restore) if move.restore else None,
        "capture": board.get(move.end),
        "white_powers": sorted(p.name for p in after.white_powers),
        "black_powers": sorted(p.name for p in after.black_powers),
        "next_side": "White" if after.white else "Black",
        "remaining_replies": after.replies,
        "forfeit_pending": [],  # Retain compatibility with earlier logs without forfeits.
    }

    if after.resume_after_check:
        entry["replies_owed_after_check"] = after.resume_after_check
    return entry


def replay(records, start=None):
    position = Position() if start is None else start
    for number, entry in enumerate(records, 1):
        if status(position) not in ("in play", "check"):
            raise ValueError(f"Move {number} occurs after the game ended.")
        move = Move(
            square(entry["start"]), square(entry["end"]),
            KingAction(entry["king_action"]) if entry["king_action"] else None,
            entry["promotion"],
            square(entry["restore"]) if entry["restore"] else None,
        )
        after = play(position, move)
        if entry != record(position, move, after):
            raise ValueError(f"Move {number} does not reproduce the saved position details.")
        position = after
    return position


def simulate(seed, limit):
    position, rng = Position(), Random(seed)
    count, log = Counter({key(position): 1}), []
    outcome = "preview move limit"
    for _ in range(limit):
        chosen = select(position, count, rng)
        if chosen is None:
            board_status = status(position)
            outcome = (board_status if board_status not in ("in play", "check")
                       else "only unresolved branches available")
            break
        move, after = chosen
        log.append(record(position, move, after))
        position = after
        if position.in_check(position.white) and status(position) == "checkmate":
            outcome = "checkmate"
            break
        count[key(position)] += 1
        if count[key(position)] >= 3:
            outcome = "repeated position (preview stop; not a draw ruling)"
            break
    reproduced = replay(log)
    if key(reproduced) != key(position):
        raise RuntimeError("The move log did not reproduce the final position.")
    return {
        "seed": seed, "preview_limit": limit, "outcome": outcome,
        "winner": ("Black" if position.white else "White") if outcome == "checkmate" else None,
        "restorations": sum(entry["restore"] is not None for entry in log),
        "castles": sum(entry["king_action"] == "castle" for entry in log),
        "moves": log,
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=1)
    parser.add_argument("--limit", type=int, default=140)
    parser.add_argument("--output", type=Path, default=Path("quick-self-play.json"))
    args = parser.parse_args()
    result = simulate(args.seed, args.limit)
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(f"{len(result['moves'])} individual moves; outcome: {result['outcome']}; "
          f"winner: {result['winner']}; restorations: {result['restorations']}; "
          f"castles: {result['castles']}. Replay verified.")
