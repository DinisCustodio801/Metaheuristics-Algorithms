# -*- coding: utf-8 -*-
"""Gera as figuras compostas usadas no relatorio."""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RESULTS = BASE / "results"
PLOTS = RESULTS / "plots"
PLOTS.mkdir(parents=True, exist_ok=True)

ALGOS = ["nahc", "msnahc", "vna", "msvna", "sa", "ga"]
LABELS = {
    "nahc": "NAHC", "msnahc": "MSNAHC", "vna": "VNA",
    "msvna": "MSVNA", "sa": "SA", "ga": "GA mem.",
}
COLORS = {
    "nahc": "#9e9e9e", "msnahc": "#607d8b", "vna": "#8d6e63",
    "msvna": "#455a64", "sa": "#1e88e5", "ga": "#43a047",
}
BUDGETED = ["msnahc", "msvna", "sa", "ga"]


def style_axis(ax):
    ax.grid(axis="y", alpha=0.25, linewidth=0.6)
    ax.tick_params(axis="y", labelsize=7.5)
    ax.tick_params(axis="x", labelsize=7.0, rotation=30)
    for spine in ("top", "right"):
        ax.spines[spine].set_visible(False)


def box_figure(df):
    rows = [("uf100-01", "uf100-02", "uf100-03"),
            ("uf250-01", "uf250-02", "uf250-03")]
    fig, axes = plt.subplots(2, 3, figsize=(12.6, 6.4), sharey=False)
    for r, insts in enumerate(rows):
        for c, inst in enumerate(insts):
            ax = axes[r][c]
            data = [df[(df["instance"] == inst) & (df["algorithm"] == a)]["bestFit"].to_numpy()
                    for a in ALGOS]
            bp = ax.boxplot(data, tick_labels=[LABELS[a] for a in ALGOS],
                            patch_artist=True, showmeans=True, widths=0.62,
                            meanprops=dict(marker="^", markerfacecolor="#2e7d32",
                                           markeredgecolor="#2e7d32", markersize=4),
                            medianprops=dict(color="black", linewidth=1.0),
                            flierprops=dict(marker="o", markersize=2.6,
                                            markerfacecolor="none",
                                            markeredgecolor="#424242",
                                            markeredgewidth=0.6))
            for patch, alg in zip(bp["boxes"], ALGOS):
                patch.set_facecolor(COLORS[alg])
                patch.set_alpha(0.55)
                patch.set_edgecolor("#424242")
                patch.set_linewidth(0.7)
            ax.set_title(inst, fontsize=9.5, pad=3)
            if c == 0:
                ax.set_ylabel("Cláusulas satisfeitas", fontsize=8.5)
            style_axis(ax)
    fig.tight_layout(w_pad=1.2, h_pad=1.0)
    out = PLOTS / "box_main.png"
    fig.savefig(out, dpi=240, bbox_inches="tight")
    plt.close(fig)
    return out


def conv_figure(conv):
    insts = ["uf100-01", "uf250-01", "uf250-03"]
    fig, axes = plt.subplots(1, 3, figsize=(12.6, 3.3))
    for ax, inst in zip(axes, insts):
        for alg in BUDGETED:
            s = conv[(conv["instance"] == inst) & (conv["algorithm"] == alg)]
            if s.empty:
                continue
            curve = s.groupby("eval")["bestFit"].mean()
            ax.plot(curve.index, curve.values, label=LABELS[alg],
                    color=COLORS[alg], linewidth=1.35)
        ax.set_xscale("log")
        ax.set_xlabel("Avaliações", fontsize=8)
        if inst == insts[0]:
            ax.set_ylabel("Melhor fitness (média)", fontsize=8)
        ax.set_title(inst, fontsize=9.5, pad=3)
        ax.grid(alpha=0.25, linewidth=0.6)
        ax.tick_params(labelsize=7.2)
        for spine in ("top", "right"):
            ax.spines[spine].set_visible(False)
        ax.legend(fontsize=6.8, ncol=2, frameon=False, loc="lower right",
                  handlelength=1.6, columnspacing=0.8)
    fig.tight_layout(w_pad=1.0)
    out = PLOTS / "conv_main.png"
    fig.savefig(out, dpi=240, bbox_inches="tight")
    plt.close(fig)
    return out


def main():
    df = pd.read_csv(RESULTS / "final.csv")
    conv = pd.read_csv(RESULTS / "final_conv.csv")
    print(box_figure(df))
    print(conv_figure(conv))


if __name__ == "__main__":
    main()
