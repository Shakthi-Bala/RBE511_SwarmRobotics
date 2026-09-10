import numpy as np
from collections import deque
from typing import Tuple, List, Set
import matplotlib.pyplot as plt

class SchellingModel:
    def __init__(self, size: int = 150, num_agents: int = 20000, threshold: float = 0.5):
        self.size = size
        self.num_agents = num_agents
        self.threshold = threshold
        self.current = np.full((size, size), ' ', dtype=str)
        self.past = np.full((size, size), ' ', dtype=str)
        self.initialize_grid()
        
    def initialize_grid(self):
        """Initialize grid with X and O agents randomly distributed"""
        pass

    def get_neighbors(self, pos: Tuple[int, int]) -> List[Tuple[int, int]]:
        """Get Moore neighborhood (8 adjacent cells)"""
        pass

    def is_satisfied(self, pos: Tuple[int, int], grid: np.ndarray) -> bool:
        """Check if agent at position is satisfied with its neighborhood"""
        pass

    def find_satisfaction(self, pos: Tuple[int, int], agent_type: str) -> Tuple[int, int]:
        """Find closest satisfying position using BFS"""
        pass

    def step(self):
        """Perform one simulation step"""
        # Find unsatisfied agents
        # Move unsatisfied agents
        # Swap grids
        self.past, self.current = self.current.copy(), self.past.copy()

    def visualize(self, title: str = ''):
        """Visualize current state of the grid"""
        plt.figure(figsize=(10, 10))
        grid = np.where(self.current == 'X', 1, np.where(self.current == 'O', 0, 0.5))
        plt.imshow(grid, cmap='coolwarm')
        plt.title(title)
        plt.axis('off')
        plt.show()

def run_simulation(threshold: float, iterations: List[int]):
    """Run simulation for given threshold and save visualizations at specified iterations"""
    model = SchellingModel(threshold=threshold)
    for step in range(max(iterations)):
        print("Step = ", step)
        model.step()
        if step + 1 in iterations:
            model.visualize(f'T={threshold}, Step {step+1}')

# Run simulations for different thresholds
thresholds = [0.25, 0.375, 0.5]
iterations = [100, 1000, 5000, 10000]

for t in thresholds:
    print(f"\nRunning simulation for threshold {t}")
    run_simulation(t, iterations)
