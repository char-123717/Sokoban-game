import pygame
import sys
import threading
import time
from game_engine import GameState
from ui_components import Button, Menu
from solver import Solver

# Constants
TILE_SIZE = 64
SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60

class SokobanGame:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        pygame.display.set_caption("Sokoban")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Arial", 20)
        self.title_font = pygame.font.SysFont("Arial", 30)
        
        # --- KEY FEATURE: INPUT HOLD/REPEAT ---
        # Allows player movement to repeat if the key is held down.
        # Parameter 1: Delay before repeat starts (ms)
        # Parameter 2: Interval between repeats (ms)
        pygame.key.set_repeat(250, 100) 
        
        self.load_assets()
        
        self.current_level = 0
        self.max_levels = 35
        self.game_state = None
        self.load_level(self.current_level)
        
        # --- SOLVER MANAGEMENT (THREADED) ---
        self.solving = False # Flag to indicate if the solver is running
        self.solver_thread = None # The thread object
        self.solution_path = [] # Stores the sequence of moves from the solver
        self.auto_move_timer = 0 # Timer for controlling solution playback speed
        
        self.show_menu = False
        self.menu = None
        
        self.create_ui()

    def load_assets(self):
        """Loads visual assets (bitmaps) or sets fallback if files are missing."""
        try:
            # Attempt to load images
            self.images = {
                'wall': pygame.image.load('wall.bmp').convert(),
                'box': pygame.image.load('box.bmp').convert(),
                'destination': pygame.image.load('destination.bmp').convert(),
                'arrival': pygame.image.load('arrival.bmp').convert(), # Box on goal
                'worker': pygame.image.load('worker.bmp').convert(),
                'blank': pygame.image.load('blank.bmp').convert()
            }
            self.tile_size = self.images['wall'].get_width()
        except pygame.error as e:
            # Fallback for testing if images missing, creates colored blocks
            print(f"Warning: Assets not found ({e}). Using colored rects.")
            self.images = {}
            self.tile_size = 64

    def create_ui(self):
        """Sets up buttons and the main Menu object."""
        # Top right buttons setup
        btn_width = 80
        btn_height = 30
        margin = 10
        start_x = SCREEN_WIDTH - margin - btn_width
        start_y = margin
        
        self.btn_options = Button(start_x, start_y, btn_width, btn_height, "Options", self.font, self.toggle_menu)
        
        # Menu class is Grid based, initialized with screen dimensions
        self.menu_levels = list(range(self.max_levels + 1))
        self.menu = Menu(self.screen, self.font, self.menu_levels, self.select_level, self.toggle_menu)
        
        self.show_options_list = False
        self.options_buttons = []
        opts = ["Menu", "Restart", "Solver", "Prev", "Next"]
        opt_y = start_y + btn_height
        for opt in opts:
            action = getattr(self, f"action_{opt.lower()}")
            btn = Button(start_x, opt_y, btn_width, btn_height, opt, self.font, action)
            self.options_buttons.append(btn)
            opt_y += btn_height

    def load_level(self, level_id):
        """Loads a new level by resetting GameState and stopping any running solver."""
        self.current_level = level_id
        try:
            self.game_state = GameState(level_id)
        except Exception as e:
            print(f"Error loading level {level_id}: {e}")
            pass
        self.stop_solver()

    def stop_solver(self):
        """Clears solver flags and the solution path."""
        self.solving = False
        self.solution_path = []

    def action_menu(self):
        self.show_menu = True
        self.show_options_list = False

    def action_restart(self):
        self.load_level(self.current_level)
        self.show_options_list = False

    def action_solver(self):
        """Starts the AI solver in a new, non-blocking thread."""
        self.show_options_list = False
        if self.solving:
            return
        
        print("Starting solver...")
        self.solving = True
        # Run the solver on a separate thread (daemon=True means it closes when main thread closes)
        threading.Thread(target=self.run_solver, daemon=True).start()

    def run_solver(self):
        """The function executed by the solver thread."""
        solver = Solver(self.game_state)
        # Execute the main A* search
        path = solver.solve()
        if path:
            self.solution_path = path
            print(f"Solved in {len(path)} steps.")
        else:
            print("No solution found.")
            self.solving = False

    def action_prev(self):
        if self.current_level > 0:
            self.load_level(self.current_level - 1)
        self.show_options_list = False

    def action_next(self):
        if self.current_level < self.max_levels:
            self.load_level(self.current_level + 1)
        self.show_options_list = False

    def toggle_menu(self):
        self.show_menu = not self.show_menu
        if not self.show_menu:
            self.show_options_list = False

    def toggle_options(self):
        self.show_options_list = not self.show_options_list

    def select_level(self, level_id):
        self.load_level(level_id)
        self.show_menu = False

    def handle_input(self):
        """Handles all user input events."""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            
            # Menu and button input handling
            if self.show_menu:
                if self.menu.handle_event(event):
                    continue
            
            if event.type == pygame.MOUSEBUTTONDOWN:
                if self.btn_options.rect.collidepoint(event.pos):
                    self.toggle_options()
                    continue
                
                if self.show_options_list:
                    handled = False
                    for btn in self.options_buttons:
                        if btn.handle_event(event):
                            handled = True
                            break
                    if handled:
                        continue
                    self.show_options_list = False

            if not self.show_menu and not self.solving:
                # Keydown events are triggered repeatedly because of pygame.key.set_repeat
                if event.type == pygame.KEYDOWN:
                    dx, dy = 0, 0
                    if event.key == pygame.K_UP: dy = -1
                    elif event.key == pygame.K_DOWN: dy = 1
                    elif event.key == pygame.K_LEFT: dx = -1
                    elif event.key == pygame.K_RIGHT: dx = 1
                    elif event.key == pygame.K_BACKSPACE:
                        self.game_state.undo() # Calls the undo history in GameState
                    
                    if dx != 0 or dy != 0:
                        self.game_state.move(dx, dy)

    def update(self):
        """Updates game state, handles automated movement when solution is found."""
        if self.solving and self.solution_path:
            self.auto_move_timer += 1
            # Delay movement for visibility (slows down playback)
            if self.auto_move_timer > 5: 
                self.auto_move_timer = 0
                move = self.solution_path.pop(0) # Get next move (dx, dy)
                self.game_state.move(move[0], move[1])
                if not self.solution_path:
                    self.solving = False

    def draw(self):
        """Renders all game elements and UI components."""
        self.screen.fill((50, 50, 50))
        
        if self.game_state:
            # Calculate offset to center the map on the screen
            map_w = self.game_state.width * self.tile_size
            map_h = self.game_state.height * self.tile_size
            offset_x = (SCREEN_WIDTH - map_w) // 2
            offset_y = (SCREEN_HEIGHT - map_h) // 2
            
            # --- Map and Object Rendering ---
            for y in range(self.game_state.height):
                for x in range(self.game_state.width):
                    pos = (offset_x + x * self.tile_size, offset_y + y * self.tile_size)
                    rect = pygame.Rect(pos[0], pos[1], self.tile_size, self.tile_size)
                    
                    if self.images:
                        # Draw using loaded assets
                        self.screen.blit(self.images['blank'], pos)
                        if (x, y) in self.game_state.walls:
                            self.screen.blit(self.images['wall'], pos)
                        elif (x, y) in self.game_state.goals:
                            self.screen.blit(self.images['destination'], pos)
                        
                        if (x, y) in self.game_state.boxes:
                            if (x, y) in self.game_state.goals:
                                self.screen.blit(self.images['arrival'], pos)
                            else:
                                self.screen.blit(self.images['box'], pos)
                        if (x, y) == self.game_state.player:
                            self.screen.blit(self.images['worker'], pos)
                    else:
                        # Fallback drawing using colored geometric shapes
                        pygame.draw.rect(self.screen, (200,200,200), rect) # Floor
                        if (x, y) in self.game_state.walls:
                            pygame.draw.rect(self.screen, (100,100,100), rect)
                        if (x, y) in self.game_state.goals:
                            pygame.draw.circle(self.screen, (255,0,0), rect.center, 10)
                        if (x, y) in self.game_state.boxes:
                            pygame.draw.rect(self.screen, (150,100,50), rect.inflate(-10,-10))
                        if (x, y) == self.game_state.player:
                             pygame.draw.circle(self.screen, (0,0,255), rect.center, 15)

        self.btn_options.draw(self.screen)
        
        # Draw options list and menu
        if self.show_options_list:
            for btn in self.options_buttons:
                btn.draw(self.screen)
                
        if self.show_menu:
            self.menu.draw()
            
        info_surf = self.font.render(f"Level: {self.current_level}", True, (255, 255, 255))
        self.screen.blit(info_surf, (10, 10))
        
        if self.game_state and self.game_state.is_solved():
            # Display win message
            win_surf = self.title_font.render("LEVEL CLEARED!", True, (0, 255, 0))
            win_rect = win_surf.get_rect(center=(SCREEN_WIDTH // 2, 50))
            self.screen.blit(win_surf, win_rect)

        pygame.display.flip()

    def run(self):
        """The main game loop."""
        while True:
            self.handle_input()
            self.update()
            self.draw()
            self.clock.tick(FPS)

if __name__ == "__main__":
    game = SokobanGame()
    game.run()