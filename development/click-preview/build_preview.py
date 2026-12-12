"""Bundle the local click-to-play preview into one downloadable HTML file."""
from pathlib import Path
import json

HERE = Path(__file__).resolve().parent
MODULES = (
    "gorby_one", "four_way_board", "quick_game", "king_actions", "promotion",
    "restoration", "quick_match", "self_play_quick", "browser_bridge",
)
source = json.dumps({module + ".py": (HERE.parent / (module + ".py")).read_text()
                     for module in MODULES}).replace("<", "\\u003c")
html = (HERE / "board.html").read_text().replace("__SOURCE__", source).replace(
    "__UI__", (HERE / "sculptures.js").read_text() + "\n" + (HERE / "ui.js").read_text())
(HERE / "dist" / "index.html").write_text(html)
(HERE / "dist" / "Gorby Chess One - Private Playtest.html").write_text(html)
