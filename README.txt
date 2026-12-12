GORBY CHESS ONE | BROWSER BUILD FROM SOURCE
Original game by Gene and Ely Stonebraker - first designed in 1990.
Programming and testing assistance: Dot, an AI copilot.

Extract the whole archive. These commands use Python 3.10+ and only its
standard library; they do not download anything. Use py or python3 in
place of python if that is the command on your computer.

From the extracted folder:
  python development/click-preview/build_preview.py
  python build_offline.py

Open 'Play Gorby Chess One.html' in the new offline-playtest
folder. Use that file, not the editable HTML template.

To run the Python tests, open a terminal in the development folder:
  python -m unittest -v

To change the pieces, start with development/click-preview/sculptures.js.
Game rules are in development/quick_match.py and the modules it imports.
The included browser test harness needs Playwright and Chromium; the game
and build scripts do not. Bundled third-party notices are included.
Public preview. The original game code is licensed under MIT-0; see LICENSE. The bundled runtime retains its own terms.

Playtest 6.2: The current game mode is highlighted and labeled Active.
Choose Easy, Standard, or Hard and start a new computer game.
Standard keeps the previous computer opponent. Rules of Play opens
without interrupting the match. Browser choice testing:
  node development/click-preview/verify_difficulty.cjs /absolute/path/to/game.html

Have fun with the code
 Fix something, change the game, or use the code in a lawful project of your own, even one that has nothing to do with Gorby Chess. Name it yourself. The original work you create is 100% yours, and you don’t owe us a contribution back. If you reuse existing code or assets, follow the terms and notices that apply to them.

On first open, use FIRST START NEW GAME to play the computer, or New two-player game for local play. The board prompt disappears after either choice.
