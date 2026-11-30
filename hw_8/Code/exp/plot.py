import json, collections, statistics as st, os
import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "..", "figures")
SHADES = {3: "#86b6ef", 5: "#3987e5", 7: "#1c5cab", 9: "#0d366b"}
MARKERS = {3: "o", 5: "s", 7: "^", 9: "D"}
C1, C2, MUTED, GRID = "#2a78d6", "#eb6834", "#8a8a85", "#e6e6e3"


def load(name):
    return json.load(open(os.path.join(HERE, f"res_{name}.json")))


def ratio(r):
    return st.mean(r["counts"]) / r["n"] ** 2


rows = load("sweep") + load("low")
g = collections.defaultdict(list)
for r in rows:
    if r["R"] == 5:
        g[(r["n"], r["P"])].append(ratio(r))

plt.rcParams.update({"font.size": 9, "axes.edgecolor": MUTED,
                     "xtick.color": MUTED, "ytick.color": MUTED})
fig, axs = plt.subplots(1, 2, figsize=(7, 2.7), sharey=True)

ax = axs[0]
Ps = [0.001, 0.002, 0.005, 0.01, 0.02, 0.05]
for n in [3, 5, 7, 9]:
    m = [st.mean(g[(n, P)]) for P in Ps]
    ax.plot(Ps, m, color=SHADES[n], lw=2, marker=MARKERS[n], ms=5, label=f"{n}x{n} ({n * n})")
ax.set_xscale("log")
ax.set_xticks(Ps)
ax.set_xticklabels([str(P) for P in Ps])
ax.minorticks_off()
ax.set_xlabel("P (R = 5)")
ax.set_ylabel("estimate / true size")
ax.legend(frameon=False, loc="lower left", title="grid (N)", title_fontsize=8, fontsize=8)

ax = axs[1]
mv = load("moving")
xs = [0, 1, 2, 3]
for k, (flag, col, lab) in enumerate([(0, C1, "static"), (1, C2, "moving")]):
    vals = [[ratio(r) for r in mv if r["n"] == n and r["moving"] == flag] for n in [3, 5, 7, 9]]
    ax.bar([x + (k - 0.5) * 0.36 for x in xs], [st.mean(v) for v in vals], 0.34,
           yerr=[st.stdev(v) for v in vals], color=col, label=lab, capsize=2,
           error_kw={"ecolor": MUTED, "lw": 0.8}, edgecolor="white", linewidth=1)
ax.set_xticks(xs)
ax.set_xticklabels(["3x3", "5x5", "7x7", "9x9"])
ax.set_xlabel("grid (P = 0.005, R = 5)")
ax.legend(frameon=False, loc="upper left", ncol=2, fontsize=8)

for ax in axs:
    ax.set_ylim(0, 1.2)
    ax.axhline(1, color=MUTED, lw=0.8, ls="--")
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    for sp in ("top", "right"):
        ax.spines[sp].set_visible(False)

fig.tight_layout()
fig.savefig(os.path.join(OUT, "results.png"), dpi=200)
