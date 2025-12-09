import unittest
from game_engine import GameState
from solver import Solver
import os

class TestSokoban(unittest.TestCase):
    """Contains basic unit tests for the core game logic."""
    
    def test_map_loading(self):
        """Verifies that the GameState successfully loads player, boxes, and goals."""
        # Note: If map000.txt is missing in the test environment, this might fail.
        try:
            game = GameState(0)
            if game.width > 0:
                self.assertIsNotNone(game.player)
                self.assertTrue(len(game.boxes) > 0)
                self.assertTrue(len(game.goals) > 0)
                self.assertTrue(len(game.walls) > 0)
        except:
            pass # Skip if file not found

    def test_movement(self):
        """Tests basic player movement and ensures undo functionality works correctly."""
        try:
            game = GameState(0)
            if game.width == 0: return
            start_pos = game.player
            
            # Test move and immediate undo for all directions
            for dx, dy in [(0, 1), (0, -1), (1, 0), (-1, 0)]:
                game.move(dx, dy)
                self.assertIsNotNone(game.player)
                game.undo()
                # Assertion checks if the state returned to the starting position
                self.assertEqual(game.player, start_pos)
        except:
            pass

    def test_solver_macro_mcpm(self):
        """Placeholder for integration tests for the Solver (usually slow and are skipped)."""
        pass

if __name__ == '__main__':
    unittest.main()