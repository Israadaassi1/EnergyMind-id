"""Report figure of the robust balance (protocol 17, SIMULATED): missed outages and coverage, version 1 against the
robust balance. Reads results/paper/robust_pooled.json, writes docs/figures/robust_balance.pdf.
Run from the repository root: python -I scripts/paper_robust_figure.py"""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch

OUT = "docs/figures/robust_balance.pdf"
GREY, BLUE, ORANGE = "#8a929c", "#1f5fa8", "#c8641b"
FAMILIES = [("nominal", "Nominal"), ("mid_interval", "Onset inside\nan interval"), ("theft_5kW", "Theft, 5 kW"),
            ("theft_10kW", "Theft, 10 kW"), ("missing_3", "3 customers\nmissing"), ("foreign_3", "3 foreign\ncustomers")]


def main():
    plt.rcParams.update({"font.family": "STIXGeneral", "font.size": 8, "pdf.fonttype": 42, "axes.linewidth": 0.6,
                         "axes.spines.top": False, "axes.spines.right": False})
    s = json.load(open("results/paper/robust_pooled.json"))["summary"]
    fig, (a, b) = plt.subplots(1, 2, figsize=(3.45, 2.75), sharey=True)
    for i, (fam, _) in enumerate(FAMILIES):
        for ax, key, digits in ((a, "missed_outage_rate", 3), (b, "coverage", 2)):
            for variant, colour, dy in (("v1", GREY, -0.2), ("robust", BLUE, 0.2)):
                x = s[fam][variant][key]
                ax.barh(i + dy, x, 0.38, color=colour)
                ax.text(x + (0.006 if ax is a else 0.015), i + dy, f"{x:.{digits}f}", va="center", fontsize=6.5,
                        bbox={"facecolor": "white", "edgecolor": "none", "pad": 0.6})
    a.axvline(0.05, color=ORANGE, lw=0.8, ls="--", zorder=0)
    a.text(0.056, -0.75, "limit 0.05", fontsize=6.5, color=ORANGE, va="center")
    a.set_yticks(range(len(FAMILIES)), [n for _, n in FAMILIES])
    a.set_ylim(5.6, -1.05)
    a.set(xlabel="Missed-outage rate", xlim=(0, 0.32))
    b.set(xlabel="Coverage", xlim=(0, 0.8))
    for ax in (a, b):
        ax.tick_params(length=2)
    fig.legend(handles=[Patch(color=GREY, label="Version 1"), Patch(color=BLUE, label="Robust balance")],
               loc="upper center", ncol=2, frameon=False, fontsize=7.5)
    fig.text(0.995, 0.005, "SIMULATED (SimBench grids)", ha="right", fontsize=5.5, color="#666666")
    fig.tight_layout(pad=0.3, rect=(0, 0.02, 1, 0.94))
    fig.savefig(OUT, metadata={"CreationDate": None})


if __name__ == "__main__":
    main()
