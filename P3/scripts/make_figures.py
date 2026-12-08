# -*- coding: utf-8 -*-
"""Gera as duas figuras do relatorio em results/plots/.

  fig1_boxplot_uf250.png : distribuicao do melhor fitness nas instancias uf250
  fig2_convergencia.png  : melhor fitness medio ao longo das avaliacoes
                           (uf100-02, uf250-01, uf250-03)
"""

from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

BASE = Path(__file__).resolve().parents[1]
RESULTS = BASE / "results"
PLOTS = RESULTS / "plots"
PLOTS.mkdir(parents=True, exist_ok=True)

plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 8,
                     "axes.edgecolor": "#999", "axes.linewidth": 0.6,
                     "xtick.color": "#444", "ytick.color": "#444"})

ORDER = ["sa", "ga", "msnahc", "msvna", "vna", "nahc"]
LABELS = {"sa": "SA", "ga": "GA memético", "msnahc": "MSNAHC",
          "msvna": "MSVNA", "vna": "VNA", "nahc": "NAHC"}
SHORT = {"sa": "SA", "ga": "GA", "msnahc": "MSN", "msvna": "MSV",
         "vna": "VNA", "nahc": "NAHC"}
COLORS = {"sa": "#257de0", "ga": "#f47230", "msnahc": "#00b894",
          "msvna": "#f2a600", "vna": "#ee7fac", "nahc": "#6a4ce2"}
LINES = {"sa": "-", "ga": "-", "msnahc": "--", "msvna": ":", "vna": "-."}


def clean(ax):
    ax.grid(axis="y", color="#eee", lw=0.5)
    ax.spines[["top", "right"]].set_visible(False)


def box_figure(df):
    insts = ["uf250-01", "uf250-02", "uf250-03"]
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.4))
    for ax, inst in zip(axes, insts):
        data = [df[(df.instance == inst) & (df.algorithm == a)].bestFit.values for a in ORDER]
        bp = ax.boxplot(data, widths=0.55, patch_artist=True,
                        medianprops=dict(color="#191919", lw=1.2),
                        flierprops=dict(marker="o", ms=3, mfc="none", mec="#666"),
                        whiskerprops=dict(color="#666", lw=0.8),
                        capprops=dict(color="#666", lw=0.8))
        for patch, a in zip(bp["boxes"], ORDER):
            patch.set_facecolor(COLORS[a]); patch.set_alpha(0.75)
            patch.set_edgecolor("#444"); patch.set_linewidth(0.6)
        ax.set_xticks(range(1, 7))
        ax.set_xticklabels([SHORT[a] for a in ORDER], fontsize=7)
        ax.axhline(df[df.instance == inst].m.iloc[0], color="#bbb", lw=0.7)
        ax.set_title(inst, fontsize=9)
        clean(ax)
    axes[0].set_ylabel("melhor fitness (30 execuções)")
    fig.tight_layout()
    out = PLOTS / "fig1_boxplot_uf250.png"
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


def conv_figure(conv, df):
    insts = ["uf100-02", "uf250-01", "uf250-03"]
    ylo = {"uf100-02": 424, "uf250-01": 1048, "uf250-03": 1048}
    fig, axes = plt.subplots(1, 3, figsize=(7.2, 2.5))
    for ax, inst in zip(axes, insts):
        s = conv[conv.instance == inst].groupby(["algorithm", "eval"]).bestFit.mean().reset_index()
        for a in ORDER[:-1]:          # NAHC fica abaixo da escala
            t = s[s.algorithm == a]
            ax.plot(t["eval"], t.bestFit, ls=LINES[a], color=COLORS[a], lw=1.6, label=LABELS[a])
        m = df[df.instance == inst].m.iloc[0]
        ax.axhline(m, color="#bbb", lw=0.7)
        ax.set_xscale("log"); ax.set_ylim(ylo[inst], m + 0.6)
        ax.set_title(inst, fontsize=9); ax.set_xlabel("avaliações")
        clean(ax)
    axes[0].set_ylabel("melhor fitness médio")
    h, l = axes[0].get_legend_handles_labels()
    fig.legend(h, l, loc="lower center", ncol=5, frameon=False, fontsize=8,
               bbox_to_anchor=(0.5, -0.02))
    fig.tight_layout(rect=(0, 0.08, 1, 1))
    out = PLOTS / "fig2_convergencia.png"
    fig.savefig(out, dpi=220)
    plt.close(fig)
    return out


def main():
    df = pd.read_csv(RESULTS / "final.csv")
    conv = pd.read_csv(RESULTS / "final_conv.csv")
    print(box_figure(df))
    print(conv_figure(conv, df))


if __name__ == "__main__":
    main()
