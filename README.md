# 📦 Sokoban Game with AI Solver

A robust implementation of the classic puzzle game Sokoban built with Python and Pygame. This project features a polished UI, an infinite undo system, and an integrated AI Solver capable of solving puzzles autonomously using advanced search algorithms.

## ✨ Key Features

* **Classic Gameplay**: Smooth grid-based movement with keyboard hold support for faster navigation.
* **Intelligent AI Agent**: A multi-strategy solver runs in the background (threaded) to find solutions without freezing the interface.
* **Smart Level Selector**: Grid-based menu system to navigate between 35+ levels.
* **Undo System**: Mistakes happen—step back infinitely with the undo feature.
* **Dynamic Rendering**: Automatically renders simple geometry if image assets are missing, ensuring the game is always playable.

## 🛠️ Installation

### Prerequisites

You need Python 3.x installed on your system.

### 1. Clone the Repository

```bash
git clone https://github.com/char-123717/Sokoban-game.git
cd Sokoban-game
```

### 2. Install Dependencies

The game requires `pygame`. For the AI to perform optimally (using the Hungarian Algorithm for heuristics), `numpy` and `scipy` are highly recommended.

```bash
pip install pygame numpy scipy
```

**Note**: If `numpy` or `scipy` are not installed, the solver will automatically fallback to a simpler "Greedy" heuristic. This is lighter but may be less effective on complex maps.

## 🚀 How to Run

Run the main script to start the game:

```bash
python main.py
```

## 🎮 Controls

| Key / Input | Action |
|------------|--------|
| **Arrow Keys** | Move Player (Hold to move fast) |
| **Backspace** | Undo the last move |
| **Mouse Left Click** | Interact with UI (Menu, Solver, Options) |
| **Scroll Wheel** | Scroll through the level selection menu |

## 🧠 AI Solver Architecture

The project includes a sophisticated solver (`solver.py`) that uses **A\* (A-Star) Search**. To balance speed and capability, it employs a **Multi-Strategy Approach**, attempting to solve the level in three phases:

1. **Fast Greedy**: High heuristic weight (W=3.0). Prioritizes moving boxes closer to goals quickly. Best for simple levels.
2. **Balanced A\***: Standard weight (W=1.5). Balances path cost vs. heuristic. Good for medium difficulty.
3. **Deep Search**: Low weight (W=1.0) with a larger search queue. Necessary for puzzles requiring complex backtracking.

### Technical Algorithms Used:

* **Heuristic**: Uses **Minimum Cost Perfect Matching (MCPM)** via the Hungarian Algorithm (`scipy`) to calculate the true minimal distance of all boxes to goals, plus **Corner Penalties** for boxes pushed into dead corners.
* **Deadlock Detection**:
  * **Static Deadlocks**: Pre-computes unreachable floor tiles.
  * **Dynamic Deadlocks**: Detects "Frozen 2x2" blocks and blocked tunnels during runtime.
* **Canonical States**: Optimizes search space by treating all reachable player positions as a single state.

## 📂 Project Structure

```
Sokoban/
├── main.py              # Entry point: Game loop, Input handling, Thread management
├── game_engine.py       # Core logic: Rules, Movement validation, History (Undo)
├── solver.py            # AI Logic: A* implementation, Heuristics, Deadlock detection
├── ui_components.py     # Custom UI library: Buttons, Scrollable Grid Menu
├── test_logic.py        # Unit tests for game logic
├── map/                 # Level files folder
│   ├── map000.txt       # Individual level files
│   └── ...
|   ├── map035.txt
├── arrival.bmp
├── worker.bmp
├── box.bmp
├── destination.bmp
├── wall.bmp
├── blank.bmp
```

## 🗺️ Level Format

Levels are loaded from `.txt` files in the `map/` directory. The parser supports standard Sokoban characters:

* `H`: Wall
* `W`: Player (Worker)
* `B`: Box
* `D`: Goal (Destination)
* `C`: Box on Goal
* `SPACE`: Empty Floor

## Creating Custom Levels

You can create your own levels by adding new .txt files to the map/ directory following the naming pattern map000.txt, map001.txt, etc.
After adding new levels, update the level count in main.py:

```python
self.max_levels = 35  # Change this to your total number of lev
```

## 🤝 Contributing

Contributions are welcome! The current solver is optimized for Easy to Medium puzzles. Areas for improvement include:

* Implementing **PI-Corral Pruning** for Hard/Expert levels.
* Adding **"Tunnel Macro"** moves to reduce the search branching factor.
* Creating a visual **Level Editor**.

## 📄 License

Distributed under the MIT License. See `LICENSE` for more information.

---

**⭐ If you find this project helpful, please consider giving it a star!**