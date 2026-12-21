from robustness import *
from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MultipleLocator

plt.rcParams.update({"font.size": 10, "pdf.fonttype": 42, "font.family": "DejaVu Sans"})
fig, ax = plt.subplots(figsize=(7, 3.65))
ax.axvline(0, color="#59636e", lw=0.9)
for i, arms in enumerate(
    [("D0", "E0"), ("D0", "E1"), ("D0", "E2"), ("D0", "E3"), ("E3", "E5")], 4
):
    groups = [
        [r for r in runs if r["arm"] == a and r["file"].startswith("cb" + str(i))]
        for a in arms
    ]
    ids = set(r["task"] for r in groups[0])
    subset = {t for t in ids if set(mutants[t]) == {"fail"}}
    y = 8 - i
    if i % 2 == 0:
        ax.axhspan(y - 0.5, y + 0.5, color="#f1f4f7", zorder=-2)
    for field, tasks, marker, offset, color, label in [
        ("verified_pass", ids, "o", 0.21, "#123857", "Original endpoint"),
        ("verified_pass", subset, "D", 0, "#b04c15", "Mutation subset"),
        ("audited_pass", ids, "s", -0.21, "#127464", "Trace requirement"),
    ]:
        est, lo, hi = estimate(groups, field, tasks)
        ax.errorbar(
            est,
            y + offset,
            xerr=[[est - lo], [hi - est]],
            fmt=marker,
            color=color,
            ms=5,
            capsize=2,
            lw=1.3,
            label=label if i == 4 else None,
        )
    ax.text(74, y, f"{len(subset)}/40", va="center", ha="left", fontsize=9)
ax.set_yticks(range(5), ["E5 vs E3", "E3 vs D0", "E2 vs D0", "E1 vs D0", "E0 vs D0"])
ax.set_xlim(-20, 86)
ax.set_ylim(-0.5, 4.5)
ax.set_xticks([-20, 0, 20, 40, 60])
ax.tick_params(length=0, pad=5)
ax.set_xlabel("Change in accepted passes (percentage points)", labelpad=8)
ax.spines[:].set_visible(False)
ax.legend(
    frameon=False,
    loc="lower left",
    bbox_to_anchor=(-0.13, 1.02),
    ncol=3,
    fontsize=9,
    handletextpad=0.25,
    columnspacing=1,
)
ax.text(74, 4.88, "Subset", fontsize=9)
fig.tight_layout()
fig.savefig("sensitivity.pdf", bbox_inches="tight")
