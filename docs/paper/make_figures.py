"""Figures of the paper. methods.pdf from results/cp7_heldout.json and iforest.json; robust.pdf from results/paper/robust_pooled.json.
Run from the repository root: python docs/paper/make_figures.py"""
import json, sys
from pathlib import Path
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
OUT = Path(__file__).resolve().parent / "figures"
plt.rcParams.update({"font.family": "STIXGeneral", "mathtext.fontset": "stix", "font.size": 8, "pdf.fonttype": 42,
                     "axes.spines.top": False, "axes.spines.right": False, "axes.linewidth": 0.6})
BLUE, ORANGE, GREY = "#1f5fa8", "#c8641b", "#7a828c"

def methods():
    r = json.load(open("results/cp7_heldout.json"))["targets"]["heldout_urban6"]["results"]
    pts = {n: (1 - r[k]["abstention_rate"], r[k]["false_outage_rate"]) for k, n in
           {"ztest": "z-test", "lr": "Likelihood ratio", "share": "Visible share", "naive": "Naive share", "step": "Step",
            "count": "Count", "structure": "Structure", "bayes": "SHAHID"}.items()}
    pts["Isolation Forest"] = (1.0, 0.923)  # results/iforest.json, Table III
    off = {"z-test": (-6, 9, "right"), "Likelihood ratio": (16, 12, "left"), "Visible share": (-10, 20, "right"), "Naive share": (6, 7, "left"),
           "Step": (-7, 0, "right"), "Count": (-7, 0, "right"), "Structure": (-7, 4, "right"), "SHAHID": (7, -1.5, "left"), "Isolation Forest": (-7, 0, "right")}
    f, a = plt.subplots(figsize=(3.45, 2.25))
    a.axhspan(-0.05, 0.05, color="#e3efe9", lw=0); a.text(0.915, -0.02, "safety limit", fontsize=7, color="#3d7a5f", va="center")
    for n, (x, y) in pts.items():
        s = n == "SHAHID"
        a.plot(x, y, "D" if s else "o", ms=5 if s else 3.6, color=BLUE if s else GREY, zorder=3)
        dx, dy, ha = off[n]
        a.annotate(n, (x, y), xytext=(dx, dy), textcoords="offset points", ha=ha, va="center", fontsize=7.5,
                   weight="bold" if s else "normal", color=BLUE if s else "#333",
                   arrowprops=dict(arrowstyle="-", lw=0.4, color=GREY) if abs(dy) > 10 else None)
    a.set(xlim=(0.55, 1.03), ylim=(-0.05, 1.0), xlabel="Coverage (share of events decided)", ylabel="False-outage rate")
    f.tight_layout(pad=0.3); f.savefig(OUT / "methods.pdf"); plt.close(f)

def robust():
    s = json.load(open("results/paper/robust_pooled.json"))["summary"]
    fam = [("nominal", "Nominal"), ("mid_interval", "Starts inside interval"), ("theft_5kW", "Theft, 5 kW"), ("theft_10kW", "Theft, 10 kW"),
           ("missing_3", "3 customers missing"), ("foreign_3", "3 foreign customers")]
    f, (a, b) = plt.subplots(1, 2, figsize=(3.45, 2.4), sharey=True)
    for i, (k, _) in enumerate(fam):
        for ax, key in ((a, "missed_outage_rate"), (b, "coverage")):
            for v, c, d in (("v1", GREY, -0.19), ("robust", BLUE, 0.19)):
                x = s[k][v][key]; ax.barh(i + d, x, 0.36, color=c)
                ax.text(x + (0.006 if ax is a else 0.015), i + d, f"{x:.3f}" if ax is a else f"{x:.2f}", va="center", fontsize=6.3, color="#333",
                        bbox=dict(fc="white", ec="none", pad=0.4))
    a.axvline(0.05, color=ORANGE, lw=0.8, ls="--", zorder=0); a.text(0.053, -0.72, "limit", fontsize=6.5, color=ORANGE, va="center")
    a.set_yticks(range(len(fam)), [n for _, n in fam]); a.invert_yaxis(); a.set_ylim(5.5, -0.95)
    a.set_xlabel("Missed outages"); b.set_xlabel("Coverage"); a.set_xlim(0, max(s[k]["v1"]["missed_outage_rate"] for k, _ in fam) * 1.3); b.set_xlim(0, 0.95)
    from matplotlib.patches import Patch
    f.legend(handles=[Patch(color=GREY, label="Version 1"), Patch(color=BLUE, label="Robust balance")], loc="upper center", ncol=2, frameon=False, fontsize=7.5)
    for ax in (a, b): ax.tick_params(length=2)
    f.tight_layout(pad=0.3, rect=(0, 0, 1, 0.93)); f.savefig(OUT / "robust.pdf"); plt.close(f)

if __name__ == "__main__":
    OUT.mkdir(exist_ok=True); methods()
    if Path("results/paper/robust_pooled.json").exists(): robust()
