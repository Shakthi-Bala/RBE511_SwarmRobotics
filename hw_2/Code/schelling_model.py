import os
import numpy as np
from collections import deque
from typing import Tuple, List, Set
import matplotlib.pyplot as plt


class SchellingModel:
    def __init__(self, size: int = 150, num_agents: int = 20000, threshold: int = 3):
        """
        threshold: minimum number of same-type neighbors (out of up to 8)
                   an agent needs to be satisfied. This is the "t" from the
                   assignment (t = 2, 3, or 4).
        """
        self.size = size
        self.num_agents = num_agents
        self.threshold = threshold
        self.past = np.full((size, size), ' ', dtype=str)
        self.current = np.full((size, size), ' ', dtype=str)
        self.initialize_grid()

    def initialize_grid(self):
        """Place num_agents/2 'X' and num_agents/2 'O' on random cells."""
        positions = [(x, y) for x in range(self.size) for y in range(self.size)]
        np.random.shuffle(positions)

        half = self.num_agents // 2
        for (x, y) in positions[:half]:
            self.past[x, y] = 'X'
        for (x, y) in positions[half:self.num_agents]:
            self.past[x, y] = 'O'

        self.current = self.past.copy()

    def get_neighbors(self, pos: Tuple[int, int]) -> List[Tuple[int, int]]:
        """Moore neighborhood (up to 8 adjacent cells, fewer at the edges)."""
        x, y = pos
        neighbors = []
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                nx, ny = x + dx, y + dy
                if 0 <= nx < self.size and 0 <= ny < self.size:
                    neighbors.append((nx, ny))
        return neighbors

    def is_satisfied(self, pos: Tuple[int, int], grid: np.ndarray, agent_type: str = None) -> bool:
        """
        Check whether an agent of type `agent_type` is satisfied at `pos`
        in `grid`. If agent_type is not given, it is read from grid[pos]
        (an empty cell is always considered satisfied).
        """
        if agent_type is None:
            agent_type = grid[pos]
            if agent_type == ' ':
                return True

        same_type_neighbors = sum(
            1 for n in self.get_neighbors(pos) if grid[n] == agent_type
        )
        return same_type_neighbors >= self.threshold

    def find_satisfaction(self, pos: Tuple[int, int], agent_type: str, taken: Set[Tuple[int, int]]) -> Tuple[int, int]:
        """
        BFS outward from pos over the past grid, returning the closest
        empty cell where agent_type would be satisfied. `taken` holds
        empty cells already claimed by other agents moving this step.
        Falls back to pos itself if nothing is found.
        """
        visited = {pos}
        queue = deque([pos])

        while queue:
            current_pos = queue.popleft()
            for n in self.get_neighbors(current_pos):
                if n in visited:
                    continue
                visited.add(n)

                if self.past[n] == ' ' and n not in taken:
                    if self.is_satisfied(n, self.past, agent_type):
                        return n

                queue.append(n)

        return pos

    def step(self):
        """Perform one simulation step."""
        # 1. Find all unsatisfied agents in the past grid.
        unsatisfied = [
            (x, y)
            for x in range(self.size)
            for y in range(self.size)
            if self.past[x, y] != ' ' and not self.is_satisfied((x, y), self.past)
        ]

        # 2. Move unsatisfied agents into the current grid.
        self.current = self.past.copy()
        taken: Set[Tuple[int, int]] = set()

        for pos in unsatisfied:
            agent_type = self.past[pos]
            new_pos = self.find_satisfaction(pos, agent_type, taken)
            if new_pos != pos:
                self.current[pos] = ' '
                self.current[new_pos] = agent_type
                taken.add(new_pos)

        # 3. Swap: current becomes past for the next iteration.
        self.past = self.current

    def visualize(self, title: str = '', save_path: str = None):
        """Save (and optionally show) the current state of the grid."""
        plt.figure(figsize=(8, 8))
        grid = np.where(self.current == 'X', 1, np.where(self.current == 'O', 0, 0.5))
        plt.imshow(grid, cmap='coolwarm')
        plt.title(title)
        plt.axis('off')
        if save_path:
            plt.savefig(save_path, dpi=150, bbox_inches='tight')
        plt.close()


def run_simulation(threshold: int, iterations: List[int], out_dir: str):
    """Run one simulation for a given threshold t and save grid images
    at the requested iteration numbers."""
    model = SchellingModel(threshold=threshold)
    for step in range(max(iterations)):
        model.step()
        if step + 1 in iterations:
            print(f"t={threshold}: saving snapshot at step {step + 1}")
            save_path = os.path.join(out_dir, f"t{threshold}_step{step + 1}.png")
            model.visualize(f'T={threshold}, Step {step + 1}', save_path=save_path)


if __name__ == '__main__':
    out_dir = os.path.join(os.path.dirname(__file__), 'results')
    os.makedirs(out_dir, exist_ok=True)

    thresholds = [2, 3, 4]
    iterations = [100, 1000, 5000, 10000]

    for t in thresholds:
        print(f"\nRunning simulation for t = {t}")
        run_simulation(t, iterations, out_dir)
