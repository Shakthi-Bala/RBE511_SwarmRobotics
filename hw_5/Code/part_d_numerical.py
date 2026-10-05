"""RBE511 HW5 (d): first-mover ratio R(N, p) on a log-log scale.

R(N, p) = (N^q - 1) / (2^q - 1),  q = 1 - p
"""
import os

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

P_VALUES = [0.1, 0.3, 0.7, 0.9]
HERE = os.path.dirname(os.path.abspath(__file__))
PLOT_PATH = os.path.join(HERE, "plots", "hw5_d_first_mover_ratio.png")


def ratio(N, p):
    q = 1 - p
    return (N**q - 1) / (2**q - 1)


def local_slope(N, p):
    """Exact d(log R)/d(log N) = q / (1 - N^-q)."""
    q = 1 - p
    return q / (1 - N**(-q))


def main():
    N = np.logspace(1, 4, 600)

    plt.figure(figsize=(8, 5))
    for p in P_VALUES:
        plt.loglog(N, ratio(N, p), label=f"p = {p}  (limiting slope 1-p = {1 - p:.1f})")
    plt.xlabel("Final number of pages, N")
    plt.ylabel("First-mover ratio, R(N, p)")
    plt.title("First-mover advantage in preferential attachment")
    plt.legend()
    plt.tight_layout()
    os.makedirs(os.path.dirname(PLOT_PATH), exist_ok=True)
    plt.savefig(PLOT_PATH, dpi=150)
    print(f"Plot saved to {PLOT_PATH}\n")

    # Fitted slope from the plotted data vs. the 1-p prediction
    logN = np.log10(N)
    print(f"{'p':>4} {'1-p':>5} {'R(1e4)':>9} {'fit slope':>10} "
          f"{'slope@10':>9} {'slope@1e4':>10}")
    for p in P_VALUES:
        fit = np.polyfit(logN, np.log10(ratio(N, p)), 1)[0]
        print(f"{p:>4} {1 - p:>5.1f} {ratio(1e4, p):>9.2f} {fit:>10.3f} "
              f"{local_slope(10, p):>9.3f} {local_slope(1e4, p):>10.3f}")

    print("\nVerdict: each curve is ~linear on log-log axes, so R ~ N^(1-p).")
    print("Slope approaches 1-p from above; smaller p (stronger preferential")
    print("attachment) -> steeper curve -> larger first-mover advantage.")
    print("Curvature at small N is most visible for p near 1 (slow convergence).")


if __name__ == "__main__":
    main()
