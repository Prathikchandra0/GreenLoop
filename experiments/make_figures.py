"""
Publication figures  (CLAUDE.md stage 11)
=========================================

Reads ONLY files in results/ — never imports the simulation or recomputes
anything — and writes vector PDF + 300-dpi PNG to figures/paper/.

Design rules for IEEE two-column papers:
  * single-column figures are 3.5 in wide, double-column 7.16 in, saved at
    that exact size, so 8 pt in the file is 8 pt on the printed page;
  * every piece of text is >= 8 pt (checked before saving);
  * readable in greyscale: grey levels + hatching + marker/line styles,
    never colour alone; the ward map uses viridis, whose lightness rises
    steadily, so it stays ordered when printed in black and white;
  * fonts are embedded as TrueType (pdf.fonttype 42), as IEEE PDF checks require.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt                 # noqa: E402
import numpy as np                              # noqa: E402
import pandas as pd                             # noqa: E402
from matplotlib.patches import RegularPolygon   # noqa: E402
from matplotlib.text import Text                # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
RES = ROOT / "results"
OUT = ROOT / "figures" / "paper"
SINGLE, DOUBLE = 3.5, 7.16                       # IEEE column / page width, inches
MIN_PT = 8

plt.rcParams.update({
    "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "xtick.labelsize": 8,
    "ytick.labelsize": 8, "legend.fontsize": 8, "font.family": "DejaVu Sans",
    "pdf.fonttype": 42, "ps.fonttype": 42, "axes.spines.top": False, "axes.spines.right": False,
    "hatch.linewidth": 0.6,
})

# Greyscale-safe styles per strategy: fill grey + hatch (bars), line + marker (lines).
STYLE = {
    "random":          dict(fc="#ffffff", hatch="..", ls=":",  marker="v", label="Random"),
    "max_saving":      dict(fc="#bdbdbd", hatch="",   ls="--", marker="s", label="Max-saving"),
    "cost_effective":  dict(fc="#ffffff", hatch="//", ls="-.", marker="^", label="Cost-effective"),
    "greenloop":       dict(fc="#404040", hatch="",   ls="-",  marker="o", label="GreenLoop"),
    "saving_x_padopt": dict(fc="#7f7f7f", hatch="xx", ls="-",  marker="D", label="Saving × P_adopt"),
    "saving_x_gk":     dict(fc="#e0e0e0", hatch="\\\\", ls="-", marker="P", label="Saving × g(k)"),
}


def load(name):
    with open(RES / name, encoding="utf-8") as f:
        return json.load(f)


def check_and_save(fig, name):
    """Refuse to save a figure with any visible text smaller than 8 pt; write PDF + PNG."""
    small = [(t.get_text(), t.get_fontsize()) for t in fig.findobj(Text)
             if t.get_visible() and t.get_text().strip() and t.get_fontsize() < MIN_PT]
    assert not small, f"{name}: text below {MIN_PT} pt: {small}"
    OUT.mkdir(parents=True, exist_ok=True)
    # No creation date in the PDF, so re-running gives byte-identical files (no spurious git changes).
    fig.savefig(OUT / f"{name}.pdf", metadata={"CreationDate": None})
    fig.savefig(OUT / f"{name}.png", dpi=300)
    plt.close(fig)
    return name


def bar(ax, x, h, key, width, err=None, **kw):
    s = STYLE[key]
    kw.setdefault("label", s["label"])          # callers may pass "_nolegend_" to hide repeats
    return ax.bar(x, h, width, yerr=err, color=s["fc"], hatch=s["hatch"], edgecolor="black",
                  linewidth=0.6, capsize=2, error_kw={"elinewidth": 0.7}, **kw)


def ci_err(summary_entry):
    m = summary_entry["mean_realised_kg"]
    lo, hi = summary_entry["ci95_realised"]
    return [[m - lo], [hi - m]]


# --------------------------------------------------------------------------- figures

def fig_strategies():
    """Fig: mean realised saving per household, 4 strategies, B = Rs 10,000 (exp2, H1)."""
    s = load("exp2_summary.json")["strategies"]
    order = ["random", "cost_effective", "max_saving", "greenloop"]
    fig, ax = plt.subplots(figsize=(SINGLE, 2.2), constrained_layout=True)
    for i, k in enumerate(order):
        bar(ax, i, s[k]["mean_realised_kg"], k, 0.65, err=ci_err(s[k]))
        ax.text(i, s[k]["ci95_realised"][1] + 6, f"{s[k]['mean_realised_kg']:.1f}", ha="center", va="bottom")
    # Two-line tick labels so neighbouring names never touch at 3.5 in width.
    ax.set_xticks(range(len(order)), [STYLE[k]["label"].replace("-", "-\n") for k in order])
    ax.set_ylabel("Realised saving\n(kg CO$_2$e/household/yr)")
    ax.set_ylim(0, max(s[k]["ci95_realised"][1] for k in order) * 1.18)
    return check_and_save(fig, "fig_strategy_comparison")


def fig_theory_vs_realised():
    """Fig: theoretical vs realised saving, with budget (exp2) and without (exp2b)."""
    panels = [("Budget Rs 10,000", load("exp2_summary.json")["strategies"]),
              ("No budget", load("exp2b_no_budget_summary.json")["runs"]["no_budget"]["strategies"])]
    order = ["random", "cost_effective", "max_saving", "greenloop"]
    ymax = max(p[k]["mean_theoretical_kg"] for _, p in panels for k in order) * 1.15
    fig, axes = plt.subplots(1, 2, figsize=(DOUBLE, 2.4), sharey=True, constrained_layout=True)
    for ax, (title, s) in zip(axes, panels):
        x = np.arange(len(order))
        ax.bar(x - 0.19, [s[k]["mean_theoretical_kg"] for k in order], 0.38, color="white",
               edgecolor="black", hatch="///", linewidth=0.6, label="Theoretical (on paper)")
        ax.bar(x + 0.19, [s[k]["mean_realised_kg"] for k in order], 0.38, color="#404040",
               edgecolor="black", linewidth=0.6, label="Realised (adopted); % = share of paper saving")
        for i, k in enumerate(order):
            ax.text(i + 0.19, s[k]["mean_realised_kg"] + 15, f"{100 * s[k]['realised_over_theoretical']:.0f}%",
                    ha="center", va="bottom")
        ax.set_xticks(x, [STYLE[k]["label"] for k in order])
        ax.set_title(title)
        ax.set_ylim(0, ymax)
    axes[0].set_ylabel("kg CO$_2$e per household per year")
    axes[0].legend(loc="upper left", frameon=False)
    return check_and_save(fig, "fig_theoretical_vs_realised")


def fig_gain_vs_budget():
    """Fig: realised saving and GreenLoop's gain over max-saving as the budget grows (exp4)."""
    d = pd.read_csv(RES / "exp4_sensitivity.csv")
    d = d[d["sweep"] == "budget"].copy()
    labels = ["5k", "10k", "20k", "50k", "100k", "No limit"]
    x = np.arange(len(d))
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(SINGLE, 3.4), sharex=True, constrained_layout=True,
                                 gridspec_kw={"height_ratios": [1.6, 1]})
    for key, col in [("greenloop", "mean_greenloop"), ("max_saving", "mean_max_saving"),
                     ("cost_effective", "mean_cost_effective")]:
        st = STYLE[key]
        a1.plot(x, d[col], ls=st["ls"], marker=st["marker"], color="black", ms=4, lw=1, label=st["label"])
    # The lines differ by a few percent, so this axis is zoomed in; the label says so.
    a1.set_ylabel("Realised saving, kg/hh/yr\n(axis does not start at 0)")
    a1.legend(frameon=False, loc="center left")
    a2.bar(x, 100 * d["rel_vs_max_saving"], 0.6, color="#404040", edgecolor="black", linewidth=0.6)
    for xi, v in zip(x, 100 * d["rel_vs_max_saving"]):
        a2.text(xi, v + 0.3, f"{v:.1f}%", ha="center", va="bottom")
    a2.set_ylabel("GreenLoop gain vs\nmax-saving (%)")
    a2.set_ylim(0, max(100 * d["rel_vs_max_saving"]) * 1.35)
    a2.set_xticks(x, labels)
    a2.set_xlabel("Budget per household plan (Rs)")
    return check_and_save(fig, "fig_gain_vs_budget")


def fig_ablation():
    """Fig: ablation of the score, at Rs 10,000 and with no budget (exp3, H2)."""
    a = load("exp3_ablation_summary.json")["settings"]
    variants = ["max_saving", "saving_x_gk", "saving_x_padopt", "greenloop"]
    names = {"max_saving": "Saving only", "saving_x_gk": "× g(k)",
             "saving_x_padopt": "× P_adopt", "greenloop": "× P_adopt × g(k)"}
    fig, ax = plt.subplots(figsize=(SINGLE, 2.5), constrained_layout=True)
    w = 0.2
    for j, v in enumerate(variants):
        for i, setting in enumerate(["budget_10000", "no_budget"]):
            e = a[setting]["strategies"][v]
            bar(ax, i + (j - 1.5) * w, e["mean_realised_kg"], v, w, err=ci_err(e),
                **({} if i == 0 else {"label": "_nolegend_"}))
    handles, _ = ax.get_legend_handles_labels()
    ax.legend(handles, [names[v] for v in variants], frameon=False, ncol=2, loc="upper left")
    ax.set_xticks([0, 1], ["Budget Rs 10,000", "No budget"])
    # The y-axis is truncated to show small differences; the label says so.
    ax.set_ylabel("Realised saving, kg CO$_2$e/\nhousehold/yr (axis from 200)")
    top = max(a[s]["strategies"][v]["ci95_realised"][1] for s in a for v in variants)
    ax.set_ylim(200, top * 1.12)
    return check_and_save(fig, "fig_ablation")


def fig_adoption():
    """Fig: adoption classifier — ROC with ceilings, and calibration before/after Platt (exp1, exp1b)."""
    m, c = load("exp1_metrics.json"), load("exp1_ceilings.json")
    roc = pd.read_csv(RES / "exp1_roc.csv")
    cal = pd.read_csv(RES / "exp1_calibration.csv")
    fig, (a1, a2) = plt.subplots(1, 2, figsize=(DOUBLE, 2.7), constrained_layout=True)
    a1.plot(roc["fpr"], roc["tpr"], color="black", lw=1.2, label=f"Classifier (test AUC {m['test_final']['roc_auc']:.3f})")
    a1.plot([0, 1], [0, 1], color="grey", ls=":", lw=0.8, label="Chance (AUC 0.5)")
    a1.set_xlabel("False positive rate")
    a1.set_ylabel("True positive rate")
    a1.set_title("ROC, test split")
    a1.text(0.98, 0.04,
            f"Ceilings (validation):\noracle without noise {c['oracle_auc_without_noise']:.3f}\n"
            f"oracle with noise {c['oracle_auc_with_noise']:.3f}",
            ha="right", va="bottom", transform=a1.transAxes)
    a1.legend(frameon=False, loc="upper left")
    for setname, st, lab in [("test_before", dict(ls="--", marker="s", mfc="white"), "Before calibration"),
                             ("test_after", dict(ls="-", marker="o", mfc="black"), "After Platt calibration")]:
        p = cal[cal["set"] == setname]
        a2.plot(p["mean_predicted"], p["observed_rate"], color="black", ms=4, lw=1, label=lab, **st)
    lim = max(cal[cal["set"].str.startswith("test")][["mean_predicted", "observed_rate"]].max()) * 1.1
    a2.plot([0, lim], [0, lim], color="grey", ls=":", lw=0.8, label="Perfect calibration")
    a2.set_xlim(0, lim); a2.set_ylim(0, lim)
    a2.set_xlabel("Mean predicted probability")
    a2.set_ylabel("Observed adoption rate")
    e = m["test_ece_before_after"]
    a2.set_title(f"Calibration, test split (ECE {e['before']:.4f} → {e['after']:.4f})")
    a2.legend(frameon=False, loc="upper left")
    return check_and_save(fig, "fig_adoption_model")


def fig_ward_map():
    """Fig: stylised ward map coloured by per-capita footprint (exp5). Same layout as svgmap.py."""
    t = pd.read_csv(RES / "exp5_ward_table.csv").set_index("ward_id")
    vals = t["total_kg_pc"] / 1000
    cmap = plt.get_cmap("viridis_r", 5)                      # light = low, dark = high
    vmin, vmax = vals.min(), vals.max()
    edges = np.linspace(vmin, vmax, 6)
    fig, ax = plt.subplots(figsize=(SINGLE, 2.6), constrained_layout=True)
    r = 1.0
    w = math.sqrt(3) * r
    for wid, v in vals.items():
        row, col = divmod(int(wid), 4)
        cx = col * w + (w / 2 if row % 2 else 0)
        cy = -row * 1.5 * r
        k = min(int((v - vmin) / (vmax - vmin) * 5), 4)
        ax.add_patch(RegularPolygon((cx, cy), 6, radius=r * 0.97, orientation=0,
                                    facecolor=cmap(k), edgecolor="white", lw=1.2))
        colour = "black" if k < 2 else "white"
        ax.text(cx, cy + 0.22, f"W{wid}", ha="center", va="center", fontweight="bold", color=colour)
        ax.text(cx, cy - 0.28, f"{v:.2f}", ha="center", va="center", color=colour)
    ax.set_xlim(-w / 2 - 0.1, 4 * w + 0.1)
    ax.set_ylim(-2 * 1.5 * r - r - 0.1, r + 0.1)
    ax.set_aspect("equal")
    ax.axis("off")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(facecolor=cmap(i), edgecolor="grey", label=f"{edges[i]:.2f}–{edges[i + 1]:.2f}")
                       for i in range(5)],
              title="t CO$_2$e/person/yr", frameon=False, loc="center left", bbox_to_anchor=(1.0, 0.5))
    return check_and_save(fig, "fig_ward_map")


def main():
    made = [fig_strategies(), fig_theory_vs_realised(), fig_gain_vs_budget(),
            fig_ablation(), fig_adoption(), fig_ward_map()]
    print("wrote", ", ".join(f"{m}.pdf/.png" for m in made), "to", OUT)


if __name__ == "__main__":
    main()
