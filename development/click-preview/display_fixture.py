"""Export legal engine positions for the browser acceptance test.

From development/: python click-preview/display_fixture.py > /tmp/gorby-cases.json
"""
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from gorby_one import square
from king_actions import KingAction
from quick_game import shared_square
from quick_match import Move, Position, play, status
from self_play_quick import replay


def case(path):
    records = json.loads(path.read_text())["moves"]
    replay(records)
    previous = Position()
    output = []
    for row in records:
        move = Move(
            square(row["start"]), square(row["end"]),
            KingAction(row["king_action"]) if row["king_action"] else None,
            row["promotion"], square(row["restore"]) if row["restore"] else None,
        )
        current = play(previous, move)
        changes = []
        checks = []
        for white, name in ((True, "White"), (False, "Black")):
            if current.in_check(white):
                checks.append((name, shared_square(current.king_square(white))))
            old, new = previous.powers(white), current.powers(white)
            for verb, powers in (("gained", new - old), ("lost", old - new)):
                changes.extend((name, verb, power.name.title()) for power in powers)
        output.append({
            "start": shared_square(move.start), "end": shared_square(move.end),
            "action": row["king_action"], "actor": row["side"], "capture": row["capture"],
            "restore": shared_square(move.restore) if move.restore else None,
            "promotion": move.promotion, "turn": row["next_side"],
            "powers": [[v.title() for v in row[k]] for k in ("white_powers", "black_powers")],
            "changes": changes, "checked": checks, "status": status(current),
        })
        previous = current
    return output


if __name__ == "__main__":
    print(json.dumps({"seed-9": case(ROOT / "playtest/seed-9.json")}))
