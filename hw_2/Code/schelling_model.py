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

    def _neighbor_counts(self, mask: np.ndarray) -> np.ndarray:
        """
        Vectorized version of "how many of my 8 neighbors are in mask",
        computed for every cell at once. Equivalent to calling
        sum(mask[n] for n in get_neighbors(pos)) for every pos, but avoids
        a slow Python double-loop over all 22,500 cells.
        """
        padded = np.pad(mask.astype(np.int32), 1)
        counts = np.zeros_like(mask, dtype=np.int32)
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                if dx == 0 and dy == 0:
                    continue
                counts += padded[1 + dx: 1 + dx + self.size, 1 + dy: 1 + dy + self.size]
        return counts

    def find_satisfaction(self, pos: Tuple[int, int], satisfying_empty: np.ndarray, taken: Set[Tuple[int, int]]) -> Tuple[int, int]:
        """
        BFS outward from pos over the past grid, returning the closest
        empty cell where the agent would be satisfied. `satisfying_empty`
        is a boolean grid (precomputed for this step) that is True at
        every empty cell that would satisfy this agent type. `taken`
        holds empty cells already claimed by other agents moving this
        step. Falls back to pos itself if nothing is found.

        This is the "one BFS per unsatisfied agent" approach described in
        the assignment. It is correct but, with thousands of unsatisfied
        agents on a 150x150 grid, far too slow to run 10,000 iterations
        with (each call can end up scanning a large chunk of the grid).
        `_nearest_satisfying_cell` below computes the same answer for
        every cell at once and is what `step()` actually uses.
        """
        visited = {pos}
        queue = deque([pos])

        while queue:
            current_pos = queue.popleft()
            for n in self.get_neighbors(current_pos):
                if n in visited:
                    continue
                visited.add(n)

                if satisfying_empty[n] and n not in taken:
                    return n

                queue.append(n)

        return pos

    def _nearest_satisfying_cell(self, satisfying_empty: np.ndarray):
        """
        Multi-source BFS: instead of searching outward from each
        unsatisfied agent separately (slow), search outward from *all*
        satisfying empty cells at once. This visits every grid cell only
        once and yields, for every position, the nearest satisfying cell
        and its distance -- the same result `find_satisfaction` would
        compute per agent, but for the whole grid in one pass.
        """
        dist = np.full((self.size, self.size), -1, dtype=np.int32)
        nearest = np.empty((self.size, self.size), dtype=object)

        queue = deque()
        for x, y in zip(*np.where(satisfying_empty)):
            pos = (int(x), int(y))
            dist[pos] = 0
            nearest[pos] = pos
            queue.append(pos)

        while queue:
            cx, cy = queue.popleft()
            for n in self.get_neighbors((cx, cy)):
                if dist[n] == -1:
                    dist[n] = dist[cx, cy] + 1
                    nearest[n] = nearest[cx, cy]
                    queue.append(n)

        return nearest, dist

    def step(self):
        """Perform one simulation step."""
        mask_x = self.past == 'X'
        mask_o = self.past == 'O'
        mask_empty = ~(mask_x | mask_o)

        count_x = self._neighbor_counts(mask_x)
        count_o = self._neighbor_counts(mask_o)

        # 1. Find all unsatisfied agents in the past grid.
        unsatisfied_mask = (mask_x & (count_x < self.threshold)) | (mask_o & (count_o < self.threshold))

        # An empty cell satisfies an X (resp. O) agent if it already has
        # enough X (resp. O) neighbors -- placing the agent there doesn't
        # change its own neighbor count, only its neighbors'.
        satisfying_empty = {
            'X': mask_empty & (count_x >= self.threshold),
            'O': mask_empty & (count_o >= self.threshold),
        }

        # 2. For each type, find the nearest satisfying empty cell for
        # every position on the grid in a single multi-source BFS.
        nearest = {}
        for agent_type in ('X', 'O'):
            nearest[agent_type], _ = self._nearest_satisfying_cell(satisfying_empty[agent_type])

        # 3. Move unsatisfied agents into the current grid. If several
        # agents are nearest to the same empty cell, the first one
        # processed claims it; the rest stay put and will retry (BFS
        # again) on the next iteration.
        self.current = self.past.copy()
        taken: Set[Tuple[int, int]] = set()

        rows, cols = np.where(unsatisfied_mask)
        for x, y in zip(rows, cols):
            pos = (int(x), int(y))
            agent_type = self.past[pos]
            new_pos = nearest[agent_type][pos]

            if new_pos is not None and new_pos not in taken:
                self.current[pos] = ' '
                self.current[new_pos] = agent_type
                taken.add(new_pos)

        # 4. Swap: current becomes past for the next iteration.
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
