import json, collections, statistics as st, os
import matplotlib.pyplot as plt

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "figures")
C1, C2, INK, MUTED = "#2a78d6", "#eb6834", "#2b2b2b", "#8a8a85"

def series(w, key):
    g = collections.defaultdict(list)
    for x in json.load(open(f"res_{w}.json")): g[x[key]].append(x)
    ks = list(g)
    f = lambda m: ([st.mean(x[m] for x in g[k]) for k in ks], [st.stdev(x[m] for x in g[k]) for k in ks])
    return ks, f("stuck"), f("contact")

plt.rcParams.update({"font.size": 9, "axes.edgecolor": MUTED, "axes.labelcolor": INK,
                     "xtick.color": MUTED, "ytick.color": MUTED})
fig, axs = plt.subplots(1, 2, figsize=(7, 2.6), sharey=True)
ks, s, c = series("angle", "angle")
xa = [22.5, 45, 90, 135, 180]
ks2, s2, c2 = series("length", "length")
for ax, x, (sm, ss), (cm, cs), xl in [(axs[0], xa, s, c, "ANGLE_THRESHOLD (deg)"),
                                      (axs[1], ks2, s2, c2, "LENGTH_THRESHOLD")]:
    ax.errorbar(x, sm, yerr=ss, color=C1, lw=2, marker="o", ms=5, capsize=2, label="stuck")
    ax.errorbar(x, cm, yerr=cs, color=C2, lw=2, marker="s", ms=5, capsize=2, label="touching a robot")
    ax.set_xlabel(xl); ax.grid(axis="y", color="#e6e6e3", lw=0.6); ax.set_axisbelow(True)
    for sp in ("top", "right"): ax.spines[sp].set_visible(False)
axs[0].set_xticks(xa); axs[0].set_xticklabels(["22.5", "45", "90", "135", "180"])
axs[1].set_xticks(ks2)
axs[1].set_xticklabels([str(k) for k in ks2])
axs[0].set_ylabel("fraction of robot-time"); axs[0].set_ylim(-0.03, 0.85)
axs[0].legend(frameon=False, loc="upper right")
fig.tight_layout()
fig.savefig(os.path.join(OUT, "thresholds.png"), dpi=200)
