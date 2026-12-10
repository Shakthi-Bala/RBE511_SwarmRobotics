#!/usr/bin/env python3
"""
Plots the results of sweep.sh.

Usage:
   python3 plot_sweep.py results_orca.tsv [more_results.tsv ...]

For each results file, makes a figure (same name, .png extension) with four
panels, each showing the mean over the seeds (error bars: min and max) as a
function of the parameter (tau for ORCA, gamma for CBF), one line per swarm
size:
  - fraction of robots that reached their goal
  - makespan (s): time of the last arrival
  - mean arrival time (s): flowtime divided by the number of robots
  - minimum center-to-center distance (m); bodies touch at 0.17 m

A robot that never arrives counts as arriving at the end of the run, so
makespan and mean arrival time are lower bounds when not all robots arrived.
Those points are drawn with hollow markers.
"""
import csv
import sys
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt


def load(fname):
    with open(fname) as f:
        return list(csv.DictReader(f, delimiter="\t"))


def plot(fname):
    rows = load(fname)
    if not rows:
        print(f"{fname}: no data")
        return
    methods = sorted(set(r["method"] for r in rows))
    for method in methods:
        param = "tau" if method == "orca" else "gamma"
        # group[(robots, param value)] = list of rows
        group = defaultdict(list)
        for r in rows:
            if r["method"] == method:
                group[(int(r["robots"]), float(r[param]))].append(r)
        sizes = sorted(set(k[0] for k in group))
        metrics = [
            ("arrived (fraction)", lambda r: int(r["arrived"]) / int(r["robots"])),
            ("makespan (s)", lambda r: float(r["makespan"])),
            ("mean arrival time (s)", lambda r: float(r["flowtime"]) / int(r["robots"])),
            ("min distance (m)", lambda r: float(r["min_dist"])),
        ]
        fig, axes = plt.subplots(1, 4, figsize=(18, 4))
        for ax, (label, fun) in zip(axes, metrics):
            for idx, n in enumerate(sizes):
                color = f"C{idx}"
                xs = sorted(k[1] for k in group if k[0] == n)
                means, lo, hi, complete = [], [], [], []
                for x in xs:
                    vals = [fun(r) for r in group[(n, x)]]
                    m = sum(vals) / len(vals)
                    means.append(m)
                    lo.append(max(m - min(vals), 0))
                    hi.append(max(max(vals) - m, 0))
                    complete.append(all(int(r["arrived"]) == n for r in group[(n, x)]))
                ax.errorbar(xs, means, yerr=[lo, hi], capsize=3, marker="o",
                            color=color, label=f"{n} robots")
                # Hollow markers where some robot did not arrive
                for x, m, c in zip(xs, means, complete):
                    if not c:
                        ax.plot([x], [m], marker="o", markersize=9,
                                markerfacecolor="white", markeredgecolor=color)
            ax.set_xscale("log")
            ax.set_xlabel(param)
            ax.set_title(label)
            ax.grid(True, alpha=0.3)
        axes[3].axhline(0.17, color="red", linestyle="--", linewidth=1, label="contact")
        axes[0].legend()
        axes[3].legend()
        fig.suptitle(f"{method.upper()} ({fname})")
        fig.tight_layout()
        out = fname.rsplit(".", 1)[0] + (f"_{method}" if len(methods) > 1 else "") + ".png"
        fig.savefig(out, dpi=100)
        print(f"Saved {out}")


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print(__doc__)
        sys.exit(1)
    for fname in sys.argv[1:]:
        plot(fname)
