"""
mmas_skeleton.py
================
Part 2: MAX-MIN Ant System (Stützle & Hoos, 2000).

This file extends aco_scaffold.py.  Import the scaffold classes, then
define MaxMinAntSystem as a subclass of AntSystem, overriding only the
parts that change.

The three MMAS changes vs. vanilla AS
--------------------------------------
(i)  Pheromone is clamped to [τ_min, τ_max] after every update.
(ii) Only the iteration-best ant deposits pheromone.
(iii) Pheromone is initialised at τ_max to encourage early exploration.

Bound initialisation (dynamic, as described in the homework)
-------------------------------------------------------------
    τ_max = 1 / (ρ · L*)        where L* = best-so-far tour length
    τ_min = τ_max / (2 · n)

L* is initialised from the nearest-neighbour heuristic and updated
whenever a better tour is found.

Reference
---------
Stützle, T. & Hoos, H.H. (2000). MAX-MIN Ant System.
Future Generation Computer Systems, 16(8), 889-914.
"""

import os
import importlib
import numpy as np
import matplotlib.pyplot as plt

# Re-use everything from as.py ("from as import" is invalid since "as" is a keyword)
_as = importlib.import_module("as")
AntSystem               = _as.AntSystem
compute_distance_matrix = _as.compute_distance_matrix
nearest_neighbour_tour  = _as.nearest_neighbour_tour
tour_length             = _as.tour_length
run_experiment          = _as.run_experiment
plot_convergence        = _as.plot_convergence
plot_pheromone_entropy  = _as.plot_pheromone_entropy
CITIES                  = _as.CITIES
OPT_LENGTH              = _as.OPT_LENGTH


# ---------------------------------------------------------------------------
# MAX-MIN Ant System
# ---------------------------------------------------------------------------

class MaxMinAntSystem(AntSystem):
    """
    MMAS: three targeted changes over vanilla AS.

    All parameters are identical to AntSystem; no new hyperparameters
    need to be set by hand — τ_max and τ_min are computed automatically.
    """

    def __init__(self, D: np.ndarray, **kwargs):
        # Call parent constructor (sets self.tau, self.tau0, etc.)
        super().__init__(D, **kwargs)

        # ----- initialise bounds from nearest-neighbour tour -----
        _, L_nn          = nearest_neighbour_tour(D)
        self.L_star      = L_nn            # best-known tour length; updated every iter

        tau_max, tau_min = self._compute_bounds(self.L_star)
        self.tau_max     = tau_max
        self.tau_min     = tau_min

        # Change (iii): initialise pheromone at τ_max
        self.tau = np.full((self.n, self.n), self.tau_max)

    # ------------------------------------------------------------------
    def _compute_bounds(self, L_star: float) -> tuple[float, float]:
        """
        τ_max = 1 / (ρ · L*)
        τ_min = τ_max / (2 · n)
        """
        tau_max = 1.0 / (self.rho * L_star)
        tau_min = tau_max / (2.0 * self.n)
        return tau_max, tau_min

    # ------------------------------------------------------------------
    def _clamp_pheromone(self) -> None:
        """Apply [τ_min, τ_max] bounds to the whole pheromone matrix."""
        np.clip(self.tau, self.tau_min, self.tau_max, out=self.tau)

    # ------------------------------------------------------------------
    def _update_pheromone(self, tours: list, lengths: list) -> None:
        """
        MMAS pheromone update:
          1. Evaporate all edges.
          2. Only the iteration-best ant deposits.
          3. Clamp to [τ_min, τ_max].
          4. Update bounds if a new best was found.
        """
        # Step 1: evaporation (same as AS)
        self.tau *= (1.0 - self.rho)
        self._clamp_pheromone()

        # Step 2: Change (ii) — iteration-best deposit only
        best_idx    = int(np.argmin(lengths))
        best_tour   = tours[best_idx]
        best_length = lengths[best_idx]

        # Update global best and recompute bounds if improved
        # (run() already updates self.best_length, so compare against L_star)
        if best_length < self.L_star:
            self.best_length = best_length
            self.best_tour   = best_tour
            self.L_star      = best_length
            self.tau_max, self.tau_min = self._compute_bounds(self.L_star)

        # Deposit for iteration-best tour
        delta = 1.0 / best_length
        for i in range(self.n):
            a, b = best_tour[i], best_tour[(i + 1) % self.n]
            self.tau[a, b] += delta
            self.tau[b, a] += delta

        # Step 3: Change (i) — clamp
        self._clamp_pheromone()


# ---------------------------------------------------------------------------
# Main: run both algorithms and produce comparison plots
# ---------------------------------------------------------------------------

if __name__ == "__main__":

    N_RUNS = 10
    N_ITER = 300
    COMMON_KWARGS = dict(n_ants=20, alpha=1.0, beta=2.0, rho=0.1)

    D = compute_distance_matrix(CITIES)

    # --- Vanilla AS ---
    print("Running vanilla Ant System ...")
    as_results = run_experiment(
        AntSystem, n_runs=N_RUNS, n_iter=N_ITER, **COMMON_KWARGS
    )

    # --- MMAS ---
    print("Running MAX-MIN Ant System ...")
    mmas_results = run_experiment(
        MaxMinAntSystem, n_runs=N_RUNS, n_iter=N_ITER, **COMMON_KWARGS
    )

    # --- Summary statistics ---
    for label, res in [("Vanilla AS", as_results), ("MMAS", mmas_results)]:
        final = res["best_lengths"][:, -1]
        print(f"\n{label}  (iteration {N_ITER}):")
        print(f"  Mean ± Std : {final.mean():.1f} ± {final.std():.1f}")
        print(f"  Best / Worst: {final.min():.1f} / {final.max():.1f}")
        print(f"  Optimality gap (mean): "
              f"{100*(final.mean()-OPT_LENGTH)/OPT_LENGTH:.1f}%")

    # --- Comparison plots ---
    results = {"Vanilla AS": as_results, "MMAS": mmas_results}

    fig, axes = plt.subplots(1, 2, figsize=(13, 4))
    plot_convergence(     results, ax=axes[0])
    plot_pheromone_entropy(results, ax=axes[1])

    plt.suptitle("Vanilla AS vs. MAX-MIN Ant System on eil51", fontsize=12)
    plt.tight_layout()
    os.makedirs("figures", exist_ok=True)
    plt.savefig("figures/comparison_results.png", dpi=150)
    print("\nSaved figures/comparison_results.png")
    plt.show()

    # --- Sensitivity experiment: vary τ_min and τ_max by ±2x (Part 3.3) ---
    class MMAS_HighTauMin(MaxMinAntSystem):
        def _compute_bounds(self, L_star):
            tau_max, tau_min = super()._compute_bounds(L_star)
            return tau_max, tau_min * 2

    class MMAS_LowTauMin(MaxMinAntSystem):
        def _compute_bounds(self, L_star):
            tau_max, tau_min = super()._compute_bounds(L_star)
            return tau_max, tau_min / 2

    class MMAS_HighTauMax(MaxMinAntSystem):
        def _compute_bounds(self, L_star):
            tau_max, tau_min = super()._compute_bounds(L_star)
            return tau_max * 2, tau_min

    class MMAS_LowTauMax(MaxMinAntSystem):
        def _compute_bounds(self, L_star):
            tau_max, tau_min = super()._compute_bounds(L_star)
            return tau_max / 2, tau_min

    print("\nRunning sensitivity experiments ...")
    def run(cls):
        return run_experiment(cls, n_runs=N_RUNS, n_iter=N_ITER, **COMMON_KWARGS)

    tau_min_runs = {
        "MMAS (default)":   mmas_results,
        "MMAS (2× τ_min)": run(MMAS_HighTauMin),
        "MMAS (½ τ_min)":  run(MMAS_LowTauMin),
    }
    tau_max_runs = {
        "MMAS (default)":   mmas_results,
        "MMAS (2× τ_max)": run(MMAS_HighTauMax),
        "MMAS (½ τ_max)":  run(MMAS_LowTauMax),
    }

    for name, sensitivity in [("tau_min", tau_min_runs), ("tau_max", tau_max_runs)]:
        for label, res in sensitivity.items():
            final = res["best_lengths"][:, -1]
            print(f"  {label:18s}: {final.mean():.1f} ± {final.std():.1f}  "
                  f"(best {final.min():.0f}), final H = {res['tau_entropy'][:, -1].mean():.2f}")

        fig, axes = plt.subplots(1, 2, figsize=(13, 4))
        plot_convergence(sensitivity, ax=axes[0])
        plot_pheromone_entropy(sensitivity, ax=axes[1])
        plt.tight_layout()
        plt.savefig(f"figures/sensitivity_{name}.png", dpi=150)
        print(f"Saved figures/sensitivity_{name}.png")
    plt.show()
