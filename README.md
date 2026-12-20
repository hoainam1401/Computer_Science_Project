# Computer_Science_Project

A polished checkers game in Python with AI, built with Pygame and OOP.

## Features

- 8x8 board with classic diagonal movement, mandatory captures, multi-jump chains, and kings
- Two modes: local Player vs Player and Player vs AI (Easy / Medium / Hard)
- Pick your color in both modes: Purple or Green (in PvP the chosen color is Player 1 and moves first; vs AI you control the chosen side)
- Balatro-inspired arcade UI: chunky panels, bold outlined typography, candy palette, CRT scanlines, and poker-chip pieces
- Interactive menu, in-game control sidebar, move history, and game-over screen
- Smooth piece animations, capture particles, shockwaves, floating feedback, and confetti
- Synthesized sound effects (graceful fallback when audio is unavailable)
- Undo, restart, main-menu navigation, mute toggle, and AI thinking indicator
- AI uses minimax with alpha-beta pruning, positional evaluation, capture-first ordering, and background search so the UI stays responsive
- Draw after 40 full moves without a capture or promotion; no legal moves loses

## Preview

<p align="center">
  <img src="preview/demo.gif" alt="Animated gameplay demo showing the menu, capturing a piece, and the game-over screen" width="760">
</p>

| Menu | Gameplay | Game Over |
| --- | --- | --- |
| <img src="preview/menu.png" alt="Main menu with mode, difficulty, and color selection" width="330"> | <img src="preview/gameplay.png" alt="Gameplay with selected piece, valid moves, and sidebar HUD" width="330"> | <img src="preview/gameover.png" alt="Game over screen with confetti and result buttons" width="330"> |

## Installation and Usage

1. Clone the repository:
```bash
git clone https://github.com/hoainam1401/Computer_Science_Project.git
cd Computer_Science_Project
```

2. Install the required libraries:
```bash
pip install -r requirements.txt
```

3. Run the game:
- **Interactive menu** (recommended): `python main.py`
- **Player vs Player**: `python main.py pvp`
- **Player vs AI**: `python main.py cpu [depth] [purple|green]` (default depth 3, color purple)

Difficulty presets in the menu: Easy = depth 2, Medium = depth 3, Hard = depth 4.
Depth controls how many plies the minimax search looks ahead; higher depth is stronger but slower.
Purple always moves first; if you choose Green vs AI, the AI plays Purple and moves first.

## How to Play

- Purple (bottom) moves first against Green (top).
- Click one of your pieces, then click a highlighted square.
- Gold rings mark quiet moves; red rings with an X mark captures. Captures are mandatory.
- After a jump, if the same piece can capture again you must continue jumping with it.
- Pieces reaching the opposite back row become kings (shown with a crown) and can move in all four diagonal directions.
- A player with no legal moves loses; 40 full moves without a capture or promotion is a draw.

## Controls

| Input | Action |
| --- | --- |
| Mouse click | Select/move pieces, navigate buttons |
| `U` / `Ctrl+Z` | Undo (in CPU mode reverts back to your turn) |
| `R` | Restart the current game |
| `M` | Toggle sound |
| `Esc` | Return to the main menu |
| `1` / `2` | Menu: choose PvP / PvAI |
| `3` / `4` / `5` | Menu: Easy / Medium / Hard (AI mode) |
| `C` | Menu: toggle Purple / Green |
| `Enter` | Menu: start game; game over: play again |

## Testing

Run the full test suite:
```bash
python -m unittest discover test
```

Run a single test file:
```bash
python -m unittest test.test_board
```

Run a single test:
```bash
python -m unittest test.test_game.TestGame.test_capture_chain_keeps_turn_until_sequence_completes
```

## Project Structure

```
checkers/          # Core game logic and presentation
├── board.py       # Board state, move generation, mandatory captures, evaluation
├── game.py        # Game state, selection/moves, undo, animations, rendering
├── piece.py       # Piece state and gradient/crown rendering
├── constants.py   # Layout, palette, assets
├── effects.py     # Particles, shockwaves, floating text, confetti
├── sounds.py      # Synthesized sound effects with safe fallback
└── ui.py          # Menu, sidebar HUD, buttons, result screen

minimax/           # AI implementation
└── algorithm.py   # Minimax with alpha-beta pruning

test/              # Unit tests
├── test_board.py  # Board logic and rule tests
├── test_piece.py  # Piece tests
├── test_ai.py     # AI algorithm tests
└── test_game.py   # Game state, capture chains, results, AI application

main.py            # Application state machine, menu/game loop, AI worker
```
