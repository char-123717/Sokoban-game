import os
import copy

class GameState:
    def __init__(self, level_id, map_dir='map'):
        self.level_id = level_id
        self.map_dir = map_dir
        # Core game components stored as sets for fast lookup (O(1))
        self.walls = set()
        self.goals = set()
        self.boxes = set()
        self.player = None
        self.width = 0
        self.height = 0
        # --- KEY FEATURE: UNDO HISTORY ---
        # Stores deep copies of (player position, boxes positions) before each move.
        self.history = []
        self.load_map()

    def load_map(self):
        """Parses the map file and initializes the game state components."""
        filename = os.path.join(self.map_dir, f"map{self.level_id:03d}.txt")
        if not os.path.exists(filename):
            # Safe fallback if file doesn't exist to prevent crash during menu loading
            self.width = 5
            self.height = 5
            return 
            # raise FileNotFoundError(f"Level {self.level_id} not found.")

        with open(filename, 'r') as f:
            lines = f.readlines()

        self.height = len(lines)
        self.width = max(len(line.rstrip()) for line in lines) if lines else 0

        # Map parsing logic based on character codes
        for y, line in enumerate(lines):
            for x, char in enumerate(line.rstrip()):
                if char == 'H':
                    self.walls.add((x, y))
                elif char == 'D':
                    self.goals.add((x, y))
                elif char == 'B':
                    self.boxes.add((x, y))
                elif char == 'C':
                    self.boxes.add((x, y))
                    self.goals.add((x, y))
                elif char == 'W':
                    self.player = (x, y)
                elif char == 'K': # Worker on goal
                    self.player = (x, y)
                    self.goals.add((x, y))

    def move(self, dx, dy):
        """Attempts to move the player by (dx, dy). Handles box pushing."""
        if not self.player:
            return False

        x, y = self.player
        new_x, new_y = x + dx, y + dy

        if (new_x, new_y) in self.walls:
            return False # Wall collision

        if (new_x, new_y) in self.boxes:
            # Logic for PUSHING A BOX
            box_new_x, box_new_y = new_x + dx, new_y + dy
            # Check for box collision into a wall or another box
            if (box_new_x, box_new_y) in self.walls or (box_new_x, box_new_y) in self.boxes:
                return False
            
            # Record state before the move (for Undo)
            self.history.append(copy.deepcopy((self.player, self.boxes)))
            
            # Execute move: update box and player positions
            self.boxes.remove((new_x, new_y))
            self.boxes.add((box_new_x, box_new_y))
            self.player = (new_x, new_y)
            return True

        # Move player only
        # Record state before the move (for Undo)
        self.history.append(copy.deepcopy((self.player, self.boxes)))
        self.player = (new_x, new_y)
        return True

    def undo(self):
        """Restores the previous game state from the history stack."""
        if self.history:
            # Pop the last saved state
            self.player, self.boxes = self.history.pop()
            return True
        return False

    def is_solved(self):
        """Checks if the game state is solved."""
        # Solved if the set of boxes exactly matches the set of goals
        return self.boxes == self.goals and len(self.goals) > 0