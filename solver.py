import heapq
import time
import sys
import collections

# Increase recursion limit for deep search scenarios
sys.setrecursionlimit(20000)

# Try to import numpy and scipy for optimal Hungarian algorithm
# Falls back to greedy heuristic if not available
try:
    import numpy as np
    from scipy.optimize import linear_sum_assignment
    USE_SCIPY = True
except ImportError:
    print("WARNING: numpy/scipy not found. Using Greedy heuristic.")
    USE_SCIPY = False

class Solver:
    def __init__(self, game_state):
        """
        Initialize the Sokoban solver with the game state.
        Converts coordinates from (x, y) to (row, col) for internal processing.
        """
        self.height = game_state.height
        self.width = game_state.width
        
        # Convert walls from (x,y) to (row,col) format
        self.walls = set()
        for x, y in game_state.walls:
            self.walls.add((y, x))
            
        # Convert goals from (x,y) to (row,col) format
        self.goals = set()
        for x, y in game_state.goals:
            self.goals.add((y, x))
        self.goal_list = sorted(list(self.goals))
        
        # Convert boxes from (x,y) to (row,col) format
        self.boxes = []
        for x, y in game_state.boxes:
            self.boxes.append((y, x))
        self.boxes = frozenset(self.boxes)
        
        # Convert player position from (x,y) to (row,col) format
        if game_state.player:
            self.player = (game_state.player[1], game_state.player[0])
        else:
            self.player = None

        # Define movement directions: up, down, left, right
        self.directions = [(-1, 0), (1, 0), (0, -1), (0, 1)]
        self.dir_names = ['u', 'd', 'l', 'r']
        
        # Precompute various lookup tables for efficiency
        self.valid_box_squares = self.build_static_deadlocks()
        self.dist_matrix = self.precompute_distances()
        self.corner_penalty_cache = self.precompute_corner_penalties()
        self.tunnel_positions = self.detect_tunnels()

    def detect_tunnels(self):
        """
        Detect tunnel positions where a box can only move in 2 directions.
        Tunnels are dangerous because boxes can get stuck if blocked on both ends.
        Returns a set of (row, col) positions that are tunnels.
        """
        tunnels = set()
        for r in range(self.height):
            for c in range(self.width):
                # Skip walls and invalid positions
                if (r, c) in self.walls or (r, c) not in self.valid_box_squares:
                    continue
                
                # Count how many directions are open (not walls)
                open_count = 0
                for dr, dc in self.directions:
                    nr, nc = r + dr, c + dc
                    if (nr, nc) not in self.walls and 0 <= nr < self.height and 0 <= nc < self.width:
                        open_count += 1
                
                # If exactly 2 directions are open, it's a tunnel
                if open_count == 2:
                    tunnels.add((r, c))
        return tunnels

    def build_static_deadlocks(self):
        """
        Identify all squares where a box can potentially reach a goal.
        Uses reverse BFS from goal positions to find all reachable squares.
        Any position not reached is a static deadlock (box stuck forever).
        
        Algorithm:
        1. Start from all goal positions
        2. For each position, try to "unpush" a box backward (reverse push)
        3. Mark that backward position as valid
        4. Continue until no new positions can be reached
        """
        valid = set(self.goals)
        queue = collections.deque(self.goals)
        
        while queue:
            r, c = queue.popleft()
            
            # Try all 4 directions to "unpush" a box
            for dr, dc in self.directions:
                # Where the box would have been before pushing
                prev_box_r, prev_box_c = r + dr, c + dc
                # Where the player would have been to push it
                player_r, player_c = r + 2 * dr, c + 2 * dc
                
                # Check if previous box position is valid
                if not (0 <= prev_box_r < self.height and 0 <= prev_box_c < self.width): continue
                if (prev_box_r, prev_box_c) in self.walls: continue
                if (prev_box_r, prev_box_c) in valid: continue  # Already processed
                
                # Check if player position would be valid
                if not (0 <= player_r < self.height and 0 <= player_c < self.width): continue
                if (player_r, player_c) in self.walls: continue
                
                # Mark this position as valid and continue searching
                valid.add((prev_box_r, prev_box_c))
                queue.append((prev_box_r, prev_box_c))
                
        return valid

    def precompute_distances(self):
        """
        Precompute distances from every valid box position to each goal.
        Used for the heuristic function (minimum cost perfect matching).
        
        For each goal, runs BFS to find distance to all reachable positions.
        Returns a dict: (row, col) -> [dist_to_goal_0, dist_to_goal_1, ...]
        """
        INF = 100000
        dist_matrix = {}

        # Initialize distance matrix for all valid positions
        for r in range(self.height):
            for c in range(self.width):
                if (r, c) in self.walls: continue
                if (r, c) not in self.valid_box_squares: continue
                dist_matrix[(r, c)] = [INF] * len(self.goal_list)

        # For each goal, run BFS to compute distances
        for gi, goal in enumerate(self.goal_list):
            q = collections.deque([(goal[0], goal[1], 0)])
            visited = {goal}
            while q:
                cr, cc, d = q.popleft()
                if (cr, cc) in dist_matrix:
                    dist_matrix[(cr, cc)][gi] = d
                # Explore neighbors
                for dr, dc in self.directions:
                    nr, nc = cr + dr, cc + dc
                    if (nr, nc) in self.walls or (nr, nc) in visited:
                        continue
                    if not (0 <= nr < self.height and 0 <= nc < self.width):
                        continue
                    visited.add((nr, nc))
                    q.append((nr, nc, d + 1))
        return dist_matrix

    def precompute_corner_penalties(self):
        """
        Penalize positions near corners or walls.
        Boxes near corners are harder to manipulate, so we add penalties
        to discourage the heuristic from placing boxes there.
        
        Returns dict: (row, col) -> penalty value
        """
        penalties = {}
        for r in range(self.height):
            for c in range(self.width):
                # No penalty for walls or goals
                if (r, c) in self.walls or (r, c) in self.goals:
                    penalties[(r, c)] = 0
                    continue
                
                # Count adjacent walls
                wall_count = 0
                for dr, dc in self.directions:
                    nr, nc = r + dr, c + dc
                    if (nr, nc) in self.walls or not (0 <= nr < self.height and 0 <= nc < self.width):
                        wall_count += 1
                
                # Heavy penalty for corners (2+ adjacent walls)
                if wall_count >= 2:
                    penalties[(r, c)] = 80 * wall_count
                else:
                    penalties[(r, c)] = 0
                    
        return penalties

    def check_dynamic_deadlock(self, boxes):
        """
        Check for dynamic deadlocks that occur during gameplay:
        1. 2x2 frozen blocks: Four boxes forming a square, with at least one not on a goal
        2. Tunnel blocks: Box in tunnel blocked on both ends by non-goal boxes
        
        Returns True if deadlock detected, False otherwise.
        """
        # Check for 2x2 frozen blocks around each box
        for br, bc in boxes:
            if (br, bc) in self.goals: continue
            # Check all possible 2x2 configurations around this box
            if self.is_frozen_2x2(br, bc, boxes): return True
            if self.is_frozen_2x2(br, bc-1, boxes): return True
            if self.is_frozen_2x2(br-1, bc, boxes): return True
            if self.is_frozen_2x2(br-1, bc-1, boxes): return True
        
        # Check for tunnel deadlocks
        for box in boxes:
            if box in self.goals: continue
            if box in self.tunnel_positions:
                if self.is_tunnel_blocked(box, boxes):
                    return True
        
        return False

    def is_tunnel_blocked(self, box, boxes):
        """
        Check if a box in a tunnel is blocked by other boxes on 2+ sides.
        A tunnel only has 2 open directions, so if both are blocked, box is stuck.
        """
        r, c = box
        blocked_dirs = 0
        for dr, dc in self.directions:
            nr, nc = r + dr, c + dc
            # Count non-goal boxes adjacent to this tunnel box
            if (nr, nc) in boxes and (nr, nc) not in self.goals:
                blocked_dirs += 1
        return blocked_dirs >= 2

    def is_frozen_2x2(self, r, c, boxes):
        """
        Check if a 2x2 block starting at (r, c) forms a frozen deadlock.
        A 2x2 block is frozen if all 4 squares are boxes or walls,
        and at least one box is not on a goal.
        
        Returns True if frozen deadlock detected.
        """
        points = [(r, c), (r+1, c), (r, c+1), (r+1, c+1)]
        has_dead_box = False
        
        for pr, pc in points:
            if not (0 <= pr < self.height and 0 <= pc < self.width):
                pass  # Out of bounds treated as wall
            elif (pr, pc) in self.walls:
                pass  # Wall is okay
            elif (pr, pc) in boxes:
                # Box found, check if it's not on a goal
                if (pr, pc) not in self.goals:
                    has_dead_box = True
            else:
                # Empty space means not a frozen block
                return False 
        
        return has_dead_box

    def get_reachable_area(self, player, boxes):
        """
        Find all squares the player can walk to using BFS.
        Player can move to any square that is not a wall or box.
        
        Returns a set of (row, col) positions the player can reach.
        """
        if player is None: return set()
        reachable = set()
        q = collections.deque([player])
        reachable.add(player)
        box_set = set(boxes)
        
        while q:
            r, c = q.popleft()
            # Try all 4 directions
            for dr, dc in self.directions:
                nr, nc = r + dr, c + dc
                # Skip if out of bounds, wall, box, or already visited
                if not (0 <= nr < self.height and 0 <= nc < self.width): continue
                if (nr, nc) in self.walls or (nr, nc) in box_set or (nr, nc) in reachable: continue
                reachable.add((nr, nc))
                q.append((nr, nc))
        return reachable

    def get_canonical_state(self, player, boxes):
        """
        Normalize the player position to canonical form.
        Since the player can be at any reachable position, we use the
        lexicographically smallest position to represent the state.
        This reduces duplicate states in the search.
        
        Returns (canonical_position, reachable_set).
        """
        reachable = self.get_reachable_area(player, boxes)
        if not reachable: return None, None
        canonical_pos = min(reachable)  # Smallest (row, col) position
        return canonical_pos, reachable

    def heuristic(self, boxes):
        """
        Estimate cost to reach goal state using minimum cost perfect matching.
        
        If scipy available:
          - Use Hungarian algorithm to find optimal box-to-goal assignment
          - Add corner penalties to discourage bad positions
        
        If scipy not available:
          - Use greedy matching (each box to nearest goal)
        
        Returns estimated remaining cost (lower = closer to goal).
        """
        # Greedy fallback when scipy not available
        if not USE_SCIPY:
            total = 0
            for box in boxes:
                vec = self.dist_matrix.get(box, [100000] * len(self.goal_list))
                total += min(vec)  # Distance to nearest goal
                total += self.corner_penalty_cache.get(box, 0)
            return total

        # Optimal matching using Hungarian algorithm
        cost_matrix = []
        corner_penalty = 0
        
        for box in boxes:
            if box in self.dist_matrix:
                cost_matrix.append(self.dist_matrix[box])
                corner_penalty += self.corner_penalty_cache.get(box, 0)
            else:
                # Box in invalid position (deadlock)
                return float('inf')
        
        if not cost_matrix: return 0
        
        cost_matrix = np.array(cost_matrix)
        try:
            # Find optimal assignment of boxes to goals
            row_ind, col_ind = linear_sum_assignment(cost_matrix)
            val = cost_matrix[row_ind, col_ind].sum()
            return val + corner_penalty
        except ValueError:
             return float('inf')

    def solve_with_strategy(self, weight, max_queue, timeout, strategy_name):
        """
        Core A* search algorithm with configurable parameters.
        
        Parameters:
        - weight: Heuristic weight (higher = greedier, faster but less optimal)
        - max_queue: Maximum nodes in priority queue (memory limit)
        - timeout: Maximum time in seconds
        - strategy_name: Name for logging
        
        Algorithm:
        1. Use A* search: f(n) = g(n) + weight * h(n)
           - g(n) = actual cost from start (number of pushes)
           - h(n) = estimated cost to goal (MCPM heuristic)
        2. Explore states by pushing boxes
        3. Use canonical player positions to reduce duplicates
        4. Prune queue when it gets too large (beam search)
        5. Detect deadlocks and skip those states
        """
        print(f"\n=== Strategy: {strategy_name} ===")
        print(f"Weight={weight}, MaxQueue={max_queue}, Timeout={timeout}s")
        
        start_time = time.time()
        
        # Normalize initial player position
        initial_canonical, _ = self.get_canonical_state(self.player, self.boxes)
        if initial_canonical is None:
            return None

        # Check if initial state has static deadlocks
        for b in self.boxes:
            if b not in self.valid_box_squares:
                return None

        # Initialize A* search
        start_node = (initial_canonical, self.boxes)
        h0 = self.heuristic(self.boxes)
        g0 = 0
        f0 = g0 + weight * h0
        
        # Priority queue: (f_score, h_score, g_score, state)
        queue = [(f0, h0, g0, start_node)]
        g_scores = {start_node: 0}  # Best known g-score for each state
        came_from = {start_node: None}  # Parent pointers for path reconstruction
        in_queue = {start_node}  # Fast lookup for queue membership
        
        nodes_expanded = 0
        prune_count = 0
        last_log = time.time()

        print(f"Initial H = {h0:.1f}")

        while queue:
            # Check timeout
            if time.time() - start_time > timeout:
                print(f"Timeout after {nodes_expanded} nodes")
                return None
            
            # Beam pruning: keep only best states when queue gets too large
            if len(queue) > max_queue:
                queue = heapq.nsmallest(max_queue // 2, queue)
                heapq.heapify(queue)
                prune_count += 1
                in_queue = {state for _, _, _, state in queue}
            
            # Pop state with lowest f-score
            current_f, current_h, current_g, current_state = heapq.heappop(queue)
            in_queue.discard(current_state)
            
            # Skip if we found a better path to this state
            if current_g > g_scores.get(current_state, float('inf')):
                continue

            nodes_expanded += 1
            
            # Periodic logging
            if nodes_expanded % 5000 == 0 and time.time() - last_log > 3:
                elapsed = time.time() - start_time
                print(f"  Nodes: {nodes_expanded}, Queue: {len(queue)}, H: {current_h:.0f}, G: {current_g}, Time: {elapsed:.1f}s")
                last_log = time.time()

            current_player, current_boxes = current_state
            
            # Goal test: all boxes on goals
            if current_boxes == self.goals:
                elapsed = time.time() - start_time
                print(f"✓ SOLVED! Nodes: {nodes_expanded}, Steps: {current_g}, Time: {elapsed:.1f}s")
                return self.reconstruct_path(current_state, came_from)

            # Check for dynamic deadlocks (2x2 blocks, tunnel blocks)
            if self.check_dynamic_deadlock(current_boxes):
                continue
            
            # Find where player can walk
            reachable = self.get_reachable_area(current_player, current_boxes)
            
            # Try pushing each box in each direction
            for box in current_boxes:
                for i, (dr, dc) in enumerate(self.directions):
                    # To push a box, player must be on opposite side
                    push_from = (box[0] - dr, box[1] - dc)
                    push_to = (box[0] + dr, box[1] + dc)
                    
                    # Check if push is valid
                    if push_from not in reachable: continue  # Player can't reach push position
                    if push_to in self.walls or push_to in current_boxes: continue  # Can't push into wall/box
                    if push_to not in self.valid_box_squares: continue  # Would be static deadlock
                    
                    # Create new state
                    new_boxes = set(current_boxes)
                    new_boxes.remove(box)
                    new_boxes.add(push_to)
                    new_boxes_frozen = frozenset(new_boxes)
                    
                    # Normalize new player position (now at box's old position)
                    new_player, _ = self.get_canonical_state(box, new_boxes_frozen)
                    if new_player is None: continue 
                    
                    new_state = (new_player, new_boxes_frozen)
                    new_g = current_g + 1  # Cost of one push
                    
                    # Update if this is a better path
                    if new_g < g_scores.get(new_state, float('inf')):
                        g_scores[new_state] = new_g
                        came_from[new_state] = (current_state, (box, i))
                        
                        new_h = self.heuristic(new_boxes_frozen)
                        new_f = new_g + weight * new_h
                        
                        # Add to queue if not already there
                        if new_state not in in_queue:
                            heapq.heappush(queue, (new_f, new_h, new_g, new_state))
                            in_queue.add(new_state)
        
        print("No solution found")
        return None

    def solve(self, timeout=600):
        """
        Multi-strategy solver that tries different approaches in sequence.
        
        Strategy 1: Fast Greedy (weight=3.0)
          - High heuristic weight = very greedy
          - Good for easy levels with clear paths
          - Uses 20% of total timeout
        
        Strategy 2: Balanced A* (weight=1.5)
          - Medium heuristic weight = balanced exploration
          - Good for medium difficulty levels
          - Uses 30% of total timeout
        
        Strategy 3: Deep A* (weight=1.0)
          - Classic A* with optimal heuristic weight
          - Best for hard levels requiring backtracking
          - Uses 50% of total timeout
        
        Returns solution path if found, None otherwise.
        """
        print(f"Solver: Multi-Strategy Mode (Total timeout={timeout}s)")
        print(f"Map: {self.width}x{self.height}, Boxes: {len(self.boxes)}")
        
        self.print_deadlock_map()
        
        # Strategy 1: Fast Greedy (good for easy levels)
        result = self.solve_with_strategy(
            weight=3.0,
            max_queue=20000,
            timeout=timeout * 0.2,  # 20% of time
            strategy_name="Fast Greedy"
        )
        if result: return result
        
        # Strategy 2: Balanced A* (medium difficulty)
        result = self.solve_with_strategy(
            weight=1.5,
            max_queue=50000,
            timeout=timeout * 0.3,  # 30% of time
            strategy_name="Balanced A*"
        )
        if result: return result
        
        # Strategy 3: Deep Search (hard levels needing backtracking)
        result = self.solve_with_strategy(
            weight=1.0,
            max_queue=100000,
            timeout=timeout * 0.5,  # 50% of time
            strategy_name="Deep A* (Classic)"
        )
        if result: return result
        
        print("\n✗ All strategies failed")
        return None

    def find_path(self, start, end, boxes, reachable):
        """
        Find walking path from start to end position using BFS.
        Used to convert macro-level pushes into micro-level moves.
        
        Returns string of moves ('u', 'd', 'l', 'r') or None if unreachable.
        """
        if start == end: return ""
        q = collections.deque([(start, "")])
        visited = {start}
        
        while q:
            curr, path = q.popleft()
            if curr == end: return path
            
            # Try all 4 directions
            for i, (dr, dc) in enumerate(self.directions):
                nr, nc = curr[0] + dr, curr[1] + dc
                if (nr, nc) in reachable and (nr, nc) not in visited:
                    visited.add((nr, nc))
                    q.append(((nr, nc), path + self.dir_names[i]))
        return None

    def reconstruct_path(self, end_state, came_from):
        """
        Reconstruct full solution path from A* search results.
        
        Process:
        1. Follow came_from pointers to build macro-level push sequence
        2. For each push, compute walking path to reach push position
        3. Combine walking moves + push move into final move sequence
        4. Convert from (row, col) back to (dx, dy) format
        
        Returns list of (dx, dy) moves.
        """
        # Build list of (box_position, direction) pushes
        macro_path = []
        curr = end_state
        while came_from[curr] is not None:
            prev, move_info = came_from[curr]
            macro_path.append(move_info) 
            curr = prev
        
        macro_path.reverse()
        
        # Convert macro pushes to detailed moves
        full_moves = []
        curr_player = self.player
        curr_boxes = set(self.boxes)
        
        for box_pos, dir_idx in macro_path:
            dr, dc = self.directions[dir_idx]
            push_from = (box_pos[0] - dr, box_pos[1] - dc)
            
            # Find walking path to push position
            reachable = self.get_reachable_area(curr_player, curr_boxes)
            walk_path = self.find_path(curr_player, push_from, curr_boxes, reachable)
            
            if walk_path is None: 
                print("Error reconstructing walk path")
                continue

            # Add walking moves
            for move_char in walk_path:
                idx = self.dir_names.index(move_char)
                wr, wc = self.directions[idx]
                full_moves.append((wc, wr))  # Convert to (dx, dy)
             
            # Add push move
            full_moves.append((dc, dr))  # Convert to (dx, dy)
            
            # Update state
            curr_boxes.discard(box_pos)
            curr_boxes.add((box_pos[0] + dr, box_pos[1] + dc))
            curr_player = box_pos
            
        return full_moves

    def print_deadlock_map(self):
        """
        Visualize the deadlock map for debugging.
        Shows which squares are valid vs static deadlocks.
        
        Legend:
        X = Static deadlock (box here can never reach a goal)
        . = Valid position
        # = Wall
        D = Goal position
        """
        print("\n--- DEADLOCK MAP ---")
        print("X=Dead . =Valid #=Wall D=Goal\n")
        
        col_header = "   " + "".join([str(c % 10) for c in range(self.width)])
        print(col_header)

        for r in range(self.height):
            line = f"{r:2} " 
            for c in range(self.width):
                if (r, c) in self.walls:
                    line += "#"
                elif (r, c) in self.goals:
                    line += "D"
                elif (r, c) in self.valid_box_squares:
                    line += "."
                else:
                    line += "X"
            print(line)
        print("-" * 40 + "\n")