# Classic UNO - Terminal Game

A dependency-free Python implementation of the classic UNO card game for the
terminal. Play against 1-3 computer opponents with a full 108-card deck,
action cards, wild cards and UNO announcements.

## Features

- Complete 108-card UNO deck: four colors, one 0 and two each of 1-9, two each
  of Skip / Reverse / Draw Two per color, plus 4 Wild and 4 Wild Draw Four.
- 2-4 players: you plus 1-3 bots (default 2 bots).
- Rules implemented:
  - Match by color or number/symbol; wild cards can be played on anything.
  - Skip skips the next player; Draw Two and Wild Draw Four make the next
    player draw and lose their turn.
  - Reverse changes direction (acts like Skip in a two-player game).
  - Wild lets the player choose the active color.
  - Drawing when you have no playable card, with the option to play the drawn card immediately.
  - Automatic "UNO!" announcement when a player is down to one card.
  - Reshuffles the discard pile into the draw pile when the deck runs out.
- Simple bot AI: prefers action cards and breaks ties toward the color it holds most of.
- Colored terminal output using ANSI escape codes.

## Requirements

- Python 3.8+ (tested with Python 3.10.13 on Windows). Uses only the standard library.

## Run

```bash
python main.py
```

Choose the number of computer opponents (1-3), then follow the on-screen
prompts:

- Enter a card number from the playable list to play it.
- Enter `d` to draw a card, `h` to show your hand.
- When prompted for a color, enter `0`-`3` (Red, Yellow, Green, Blue).

## Tests

The `unittest` suite in `test_main.py` covers deck composition, card matching,
every action/wild effect, turn order (including two-player Reverse), win
detection, discard reshuffling, bot heuristics, human prompts and a complete
bot-only game smoke test.

```bash
python -m unittest -v test_main.py
```

Result at audit time: **21 tests passed** (Python 3.10.13). `python -m py_compile main.py test_main.py` also passed. Interactive play in a real terminal was not exercised beyond mocked-input tests.

## Known Limitations / House Rules

- No stacking of Draw Two / Wild Draw Four (the next player simply draws and is skipped).
- Wild Draw Four can be played at any time; the official "only when you have no matching color" restriction is not enforced.
- No scoring across rounds and no challenge mechanic for Wild Draw Four.
- Bot AI is intentionally simple and does not look ahead.
- The "UNO!" call is automatic rather than a player action.
- ANSI colors depend on the terminal supporting them; on legacy Windows `cmd.exe` colors may show as escape codes.

## Project Structure

```
main.py        Game logic, bots and terminal interface
test_main.py   unittest test suite
```

## License

No license file is included; all rights reserved by the author. The game rules
are generic, but the code may not be reused without permission.