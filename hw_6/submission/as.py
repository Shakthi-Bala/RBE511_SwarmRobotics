"""
aco_scaffold.py
===============
Scaffold for RBE 511 Homework 4: Ant Colony Optimization.

Implements vanilla Ant System (AS) on the eil51 TSP benchmark
(51 cities, known optimum = 426).

YOUR TASKS
----------
Part 1: Run this code, produce the two diagnostic plots.
Part 2: Implement MAX-MIN Ant System (MMAS) by extending this scaffold.
"""

import os
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

# ---------------------------------------------------------------------------
# 0.  eil51 city coordinates (embedded so no file download is needed)
#     Source: TSPLIB  https://comopt.ifi.uni-heidelberg.de/software/TSPLIB95/
#     Optimal tour length: 426
# ---------------------------------------------------------------------------

CITIES = np.array([
    [37, 52], [49, 49], [52, 64], [20, 26], [40, 30],
    [21, 47], [17, 63], [31, 62], [52, 33], [51, 21],
    [42, 41], [31, 32], [ 5, 25], [12, 42], [36, 16],
    [52, 41], [27, 23], [17, 33], [13, 13], [57, 58],
    [62, 42], [42, 57], [16, 57], [ 8, 52], [ 7, 38],
    [27, 68], [30, 48], [43, 67], [58, 48], [58, 27],
    [37, 69], [38, 46], [46, 10], [61, 33], [62, 63],
    [63, 69], [32, 22], [45, 35], [59, 15], [ 5,  6],
    [10, 17], [21, 10], [ 5, 64], [30, 15], [39, 10],
    [32, 39], [25, 32], [25, 55], [48, 28], [56, 37],
    [30, 40],
], dtype=float)

N_CITIES   = len(CITIES)       # 51
OPT_LENGTH = 426               # known optimum for eil51


# ---------------------------------------------------------------------------
# 1.  Distance matrix
# ---------------------------------------------------------------------------

def compute_distance_matrix(cities: np.ndarray) -> np.ndarray:
    """Return the symmetric Euclidean distance matrix (n x n)."""
    n = len(cities)
    D = np.zeros((n, n))
    for i in range(n):
        for j in range(i + 1, n):
            d = np.linalg.norm(cities[i] - cities[j])
            D[i, j] = d
            D[j, i] = d
    return D


# ---------------------------------------------------------------------------
# 2.  Nearest-neighbour tour (used to initialise τ₀)
# ---------------------------------------------------------------------------

def nearest_neighbour_tour(D: np.ndarray, start: int = 0) -> tuple[list, float]:
    """
    Greedy nearest-neighbour heuristic starting from `start`.
    Returns (tour, length) where tour is a list of city indices.
    """
    n = D.shape[0]
    unvisited = set(range(n))
    tour = [start]
    unvisited.remove(start)

    while unvisited:
        current = tour[-1]
        # find closest unvisited city
        nearest = min(unvisited, key=lambda j: D[current, j])
        tour.append(nearest)
        unvisited.remove(nearest)

    length = tour_length(tour, D)
    return tour, length


def tour_length(tour: list, D: np.ndarray) -> float:
    """Total length of a closed tour."""
    n = len(tour)
    return sum(D[tour[i], tour[(i + 1) % n]] for i in range(n))


# ---------------------------------------------------------------------------
# 3.  Ant System (vanilla AS)
# ---------------------------------------------------------------------------

class AntSystem:
    """
    Vanilla Ant System as in Dorigo, Maniezzo & Colorni (1996).

    Parameters
    ----------
    n_ants  : number of ants (default: n_cities)
    alpha   : pheromone weight (default: 1.0)
    beta    : heuristic weight (default: 2.0)
    rho     : evaporation rate in (0, 1)  (default: 0.1)
    seed    : random seed for reproducibility
    """

    def __init__(
        self,
        D: np.ndarray,
        n_ants: int  = None,
        alpha: float = 1.0,
        beta:  float = 2.0,
        rho:   float = 0.1,
        seed:  int   = None,
    ):
        self.D      = D
        self.n      = D.shape[0]
        self.n_ants = n_ants if n_ants is not None else self.n
        self.alpha  = alpha
        self.beta   = beta
        self.rho    = rho
        self.rng    = np.random.default_rng(seed)

        # Heuristic matrix η_ij = 1 / d_ij  (avoid division by zero on diagonal)
        with np.errstate(divide="ignore"):
            self.eta = np.where(D > 0, 1.0 / D, 0.0)

        # Initialise pheromone at τ₀ = 1 / (n · L_nn)
        _, L_nn    = nearest_neighbour_tour(D)
        self.tau0  = 1.0 / (self.n * L_nn)
        self.tau   = np.full((self.n, self.n), self.tau0)

        # ---- tracking ---
        self.best_tour   : list  = None
        self.best_length : float = np.inf

    # ------------------------------------------------------------------
    @staticmethod
    def _pheromone_entropy(tau: np.ndarray) -> float:
        """
        Shannon entropy of the normalised pheromone matrix.

            ĥ_ij  = τ_ij / Σ_{k≠l} τ_kl
            H(τ)  = -Σ_{i≠j} ĥ_ij · ln(ĥ_ij)

        High entropy  → pheromone nearly uniform (no learned preference).
        Low entropy   → pheromone concentrated on a few edges.
        Stagnation shows as entropy that plateaus at a low value while
        the optimality gap remains large.

        Note: entropy is scale-invariant, making it a meaningful
        diagnostic for comparing algorithms whose pheromone matrices
        operate on very different absolute scales (e.g. AS vs. MMAS).
        """
        flat = tau.flatten()
        total = flat.sum()
        if total == 0:
            return 0.0
        p = flat / total
        # Avoid log(0): only sum over positive entries
        mask = p > 0
        return float(-np.sum(p[mask] * np.log(p[mask])))

    # ------------------------------------------------------------------
    def _build_tour(self) -> tuple[list, float]:
        """Construct one ant's tour using the AS probability rule."""
        start  = int(self.rng.integers(0, self.n))
        visited = [start]
        visited_set = {start}

        for _ in range(self.n - 1):
            current = visited[-1]

            # Compute unnormalised probabilities for unvisited cities
            probs = np.zeros(self.n)
            for j in range(self.n):
                if j not in visited_set:
                    probs[j] = (self.tau[current, j] ** self.alpha *
                                self.eta[current, j] ** self.beta)

            total = probs.sum()
            if total == 0:
                # Fallback: uniform over unvisited (rare, but safe)
                unvisited = [j for j in range(self.n) if j not in visited_set]
                next_city = self.rng.choice(unvisited)
            else:
                probs /= total
                next_city = int(self.rng.choice(self.n, p=probs))

            visited.append(next_city)
            visited_set.add(next_city)

        length = tour_length(visited, self.D)
        return visited, length

    # ------------------------------------------------------------------
    def _update_pheromone(self, tours: list, lengths: list) -> None:
        """
        AS pheromone update:
            τ_ij ← (1 - ρ) · τ_ij + Σ_k Δτ_ij^k
        where Δτ_ij^k = 1/L^k if ant k used edge (i,j), else 0.
        """
        # Evaporation
        self.tau *= (1.0 - self.rho)

        # All ants deposit
        for tour, length in zip(tours, lengths):
            delta = 1.0 / length
            for i in range(self.n):
                a, b       = tour[i], tour[(i + 1) % self.n]
                self.tau[a, b] += delta
                self.tau[b, a] += delta

    # ------------------------------------------------------------------
    def run(self, n_iter: int = 300) -> dict:
        """
        Run AS for `n_iter` iterations.

        Returns
        -------
        history : dict with keys
            'best_lengths'    : best-so-far tour length at each iteration
            'tau_entropy'     : pheromone entropy at each iteration
        """
        best_lengths  = []
        tau_entropies = []

        for _ in range(n_iter):
            # --- construction phase ---
            tours, lengths = [], []
            for _ in range(self.n_ants):
                tour, length = self._build_tour()
                tours.append(tour)
                lengths.append(length)

                if length < self.best_length:
                    self.best_length = length
                    self.best_tour   = tour

            # --- pheromone update ---
            self._update_pheromone(tours, lengths)

            # --- tracking ---
            best_lengths.append(self.best_length)
            tau_entropies.append(self._pheromone_entropy(self.tau))

        return {"best_lengths": best_lengths, "tau_entropy": tau_entropies}


# ---------------------------------------------------------------------------
# 4.  Experiment runner — multiple seeds
# ---------------------------------------------------------------------------

def run_experiment(
    AlgorithmClass,
    n_runs: int  = 10,
    n_iter: int  = 300,
    seeds:  list = None,
    **kwargs,
) -> dict:
    """
    Run `AlgorithmClass` for `n_runs` independent runs.

    Returns arrays of shape (n_runs, n_iter) for best_lengths and tau_entropy.
    Keyword arguments are forwarded to the algorithm constructor.
    """
    D = compute_distance_matrix(CITIES)
    if seeds is None:
        seeds = list(range(n_runs))

    all_best = []
    all_ent  = []

    for seed in seeds:
        algo    = AlgorithmClass(D=D, seed=seed, **kwargs)
        history = algo.run(n_iter=n_iter)
        all_best.append(history["best_lengths"])
        all_ent.append(history["tau_entropy"])

    return {
        "best_lengths": np.array(all_best),   # (n_runs, n_iter)
        "tau_entropy":  np.array(all_ent),     # (n_runs, n_iter)
    }


# ---------------------------------------------------------------------------
# 5.  Plotting utilities
# ---------------------------------------------------------------------------

def plot_convergence(results_dict: dict, ax: plt.Axes = None) -> plt.Axes:
    """
    Convergence plot: best tour length vs. iteration.

    `results_dict` is a mapping  label → experiment_results
    (as returned by run_experiment).
    """
    if ax is None:
        _, ax = plt.subplots(figsize=(7, 4))

    colors = ["#1f77b4", "#d62728", "#2ca02c", "#ff7f0e"]
    for idx, (label, res) in enumerate(results_dict.items()):
        c    = colors[idx % len(colors)]
        data = res["best_lengths"]          # (n_runs, n_iter)
        mean = data.mean(axis=0)
        std  = data.std(axis=0)
        iters = np.arange(1, len(mean) + 1)

        ax.plot(iters, mean, color=c, label=label)
        ax.fill_between(iters, mean - std, mean + std, color=c, alpha=0.2)

    ax.axhline(OPT_LENGTH, color="black", linestyle="--",
               linewidth=1.5, label=f"Optimum ({OPT_LENGTH})")
    ax.set_xlabel("Iteration")
    ax.set_ylabel("Best tour length (so far)")
    ax.set_title("Convergence")
    ax.legend()
    ax.grid(True, alpha=0.3)
    return ax


def plot_pheromone_entropy(results_dict: dict, ax: plt.Axes = None) -> plt.Axes:
    """
    Pheromone entropy plot: H(τ) vs. iteration.

    Entropy is scale-invariant: it measures how concentrated the
    pheromone distribution is, regardless of the absolute pheromone
    scale.  This makes it a meaningful comparison between AS and MMAS,
    which operate on very different absolute pheromone scales.

    High entropy  → pheromone nearly uniform (broad exploration).
    Low entropy   → pheromone concentrated on a few edges.

    Stagnation signature: entropy decays and plateaus at a low value
    while the optimality gap (convergence plot) remains large.
    """
    if ax is None:
        _, ax = plt.subplots(figsize=(7, 4))

    colors = ["#1f77b4", "#d62728", "#2ca02c", "#ff7f0e"]
    for idx, (label, res) in enumerate(results_dict.items()):
        c    = colors[idx % len(colors)]
        data = res["tau_entropy"]               # (n_runs, n_iter)
        mean = data.mean(axis=0)
        std  = data.std(axis=0)
        iters = np.arange(1, len(mean) + 1)

        ax.plot(iters, mean, color=c, label=label)
        ax.fill_between(iters, mean - std, mean + std, color=c, alpha=0.2)

    ax.set_xlabel("Iteration")
    ax.set_ylabel(r"$H(\tau)$ — pheromone entropy (nats)")
    ax.set_title("Pheromone Entropy (stagnation diagnostic)")
    ax.legend()
    ax.grid(True, alpha=0.3)
    return ax


# ---------------------------------------------------------------------------
# 6.  Main: run vanilla AS and produce both plots
# ---------------------------------------------------------------------------

if __name__ == "__main__":

    print("Running vanilla Ant System on eil51 ...")
    print("(10 runs × 300 iterations — should take ~30 seconds)\n")

    as_results = run_experiment(
        AntSystem,
        n_runs = 10,
        n_iter = 300,
        n_ants = 20,
        alpha  = 1.0,
        beta   = 2.0,
        rho    = 0.1,
    )

    final_best = as_results["best_lengths"][:, -1]
    print(f"Vanilla AS results (best-so-far at iteration 300):")
    print(f"  Mean   : {final_best.mean():.1f}")
    print(f"  Std    : {final_best.std():.1f}")
    print(f"  Best   : {final_best.min():.1f}")
    print(f"  Worst  : {final_best.max():.1f}")
    print(f"  Optimum: {OPT_LENGTH}\n")

    fig, axes = plt.subplots(1, 2, figsize=(13, 4))
    plot_convergence(      {"Vanilla AS": as_results}, ax=axes[0])
    plot_pheromone_entropy({"Vanilla AS": as_results}, ax=axes[1])

    plt.tight_layout()
    os.makedirs("figures", exist_ok=True)
    plt.savefig("figures/as_results.png", dpi=150)
    print("Saved figures/as_results.png")
    plt.show()
