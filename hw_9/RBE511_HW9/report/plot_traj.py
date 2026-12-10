import os
import csv
from collections import defaultdict
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "results", "traj")

runs = [
    ("orca8_traj.tsv", "ORCA, N = 8, tau = 2"),
    ("cbf8_traj.tsv", "CBF, N = 8, gamma = 1"),
    ("cbf16esc_traj.tsv", "CBF + escape, N = 16, gamma = 1"),
]

fig, axes = plt.subplots(1, 3, figsize=(12, 4.2))
for ax, (fname, title) in zip(axes, runs):
    paths = defaultdict(list)
    with open(os.path.join(DATA, fname)) as f:
        for r in csv.DictReader(f, delimiter="\t"):
            paths[int(r["robot"])].append((float(r["x"]), float(r["y"])))
    for i, pts in paths.items():
        xs, ys = zip(*pts)
        ax.plot(xs, ys, lw=0.8, color=f"C{i % 10}")
        ax.plot(xs[0], ys[0], "o", ms=3, color=f"C{i % 10}")
        ax.plot(xs[-1], ys[-1], "s", ms=4, color=f"C{i % 10}")
    ax.set_title(title, fontsize=10)
    ax.set_aspect("equal")
    ax.set_xlim(-2.3, 2.3)
    ax.set_ylim(-2.3, 2.3)
    ax.grid(alpha=0.3)
fig.tight_layout()
fig.savefig(os.path.join(HERE, "traj.png"), dpi=130)
