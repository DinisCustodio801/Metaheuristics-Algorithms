#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analise dos resultados do trabalho 3.

Le results/final.csv e results/final_conv.csv, produz:
  - tabelas resumo (CSV)
  - testes de Kruskal-Wallis e Mann-Whitney (por instancia)
  - testes de Friedman e Wilcoxon (global, sobre as medias por instancia)
  - figuras (boxplots e curvas de convergencia)
  - analysis.txt com os principais resultados
"""

from pathlib import Path
import re
import numpy as np
import pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

BASE = Path(__file__).resolve().parents[1]
RESULTS = BASE / "results"
PLOTS = RESULTS / "plots"
PLOTS.mkdir(parents=True, exist_ok=True)

ALGOS = ["nahc", "msnahc", "vna", "msvna", "sa", "ga"]
LABELS = {
    "nahc": "NAHC",
    "msnahc": "MSNAHC",
    "vna": "VNA",
    "msvna": "MSVNA",
    "sa": "SA",
    "ga": "GA mem.",
}
INSTANCES = [
    "uf20-01", "uf20-02", "uf20-03",
    "uf100-01", "uf100-02", "uf100-03",
    "uf250-01", "uf250-02", "uf250-03",
]
BUDGETED = ["msnahc", "msvna", "sa", "ga"]
BUDGET = 10_000_000
COLORS = {
    "nahc": "#9e9e9e",
    "msnahc": "#607d8b",
    "vna": "#8d6e63",
    "msvna": "#455a64",
    "sa": "#1e88e5",
    "ga": "#43a047",
}


def holm_adjust(pvals):
    """Correcao de Holm (step-down), devolvendo p-valores ajustados."""
    p = np.asarray(pvals, dtype=float)
    m = len(p)
    order = np.argsort(p)
    adj = np.empty(m, dtype=float)
    prev = 0.0
    for rank, idx in enumerate(order):
        val = min(1.0, (m - rank) * p[idx])
        val = max(val, prev)
        adj[idx] = val
        prev = val
    return adj


def cliffs_delta(x, y):
    """Delta de Cliff: P(x>y)-P(x<y). >0 significa x tende a ser maior."""
    x = np.asarray(x, dtype=float)
    y = np.asarray(y, dtype=float)
    gt = int((x[:, None] > y[None, :]).sum())
    lt = int((x[:, None] < y[None, :]).sum())
    return (gt - lt) / (len(x) * len(y))


def rank_biserial(x, y):
    """Tamanho de efeito r para o Wilcoxon signed-rank (x-y)."""
    d = np.asarray(x, dtype=float) - np.asarray(y, dtype=float)
    d = d[d != 0]
    if len(d) == 0:
        return 0.0
    ranks = stats.rankdata(np.abs(d))
    rp = ranks[d > 0].sum()
    rm = ranks[d < 0].sum()
    return float((rp - rm) / (rp + rm)) if (rp + rm) > 0 else 0.0


def bootstrap_mean_ci(x, reps=10000, seed=20261205):
    """IC bootstrap percentil a 95% para a media (descritivo)."""
    x = np.asarray(x, dtype=float)
    rng = np.random.default_rng(seed)
    means = rng.choice(x, size=(reps, len(x)), replace=True).mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(lo), float(hi)


def load_tuning_ga(limit=8):
    """Resume as 36 combinacoes da grelha GA (1 execucao, uf250-01, 1M)."""
    rows = []
    pattern = re.compile(r"tune_ga_pop(\d+)_(one|two|uniform)_pm([0-9.]+)$")
    for f in sorted(RESULTS.glob("tune_ga_*.csv")):
        if f.name.endswith("_conv.csv"):
            continue
        m = pattern.match(f.stem)
        if not m:
            continue
        d = pd.read_csv(f)
        if len(d) != 1:
            continue
        rows.append({
            "pop": int(m.group(1)),
            "xover": m.group(2),
            "pm": float(m.group(3)),
            "bestFit": int(d["bestFit"].iloc[0]),
            "m": int(d["m"].iloc[0]),
            "evalsAtBest": int(d["evalsAtBest"].iloc[0]),
            "totalCpuMs": float(d["totalCpuMs"].iloc[0]),
        })
    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df.sort_values(["bestFit", "evalsAtBest", "totalCpuMs"],
                        ascending=[False, True, True]).reset_index(drop=True)
    df.to_csv(RESULTS / "tuning_ga.csv", index=False)
    return df.head(limit)


def main():
    df = pd.read_csv(RESULTS / "final.csv")
    df["gap"] = df["m"] - df["bestFit"]
    load_tuning_ga()          # escreve tuning_ga.csv a partir da grelha de 36 ensaios

    # ---------- resumo por instancia/algoritmo ----------
    rows = []
    for inst in INSTANCES:
        for alg in ALGOS:
            s = df[(df["instance"] == inst) & (df["algorithm"] == alg)]
            if s.empty:
                continue
            m = int(s["m"].iloc[0])
            vals = s["bestFit"].to_numpy()
            rows.append({
                "instance": inst,
                "algorithm": alg,
                "n": len(s),
                "m": m,
                "best": int(vals.max()),
                "mean": float(vals.mean()),
                "std": float(vals.std(ddof=1)) if len(vals) > 1 else 0.0,
                "median": float(np.median(vals)),
                "q1": float(np.quantile(vals, 0.25)),
                "q3": float(np.quantile(vals, 0.75)),
                "min": int(vals.min()),
                "max": int(vals.max()),
                "n_best": int((vals == vals.max()).sum()),
                "n_opt": int((vals == m).sum()),
                "mean_gap": float((m - vals).mean()),
                "mean_evals_best": float(s["evalsAtBest"].mean()),
                "mean_cpu_best": float(s["cpuMsAtBest"].mean()),
                "mean_evals": float(s["totalEvals"].mean()),
                "max_evals": int(s["totalEvals"].max()),
                "mean_budget_pct": float(100.0 * s["totalEvals"].mean() / BUDGET),
                "mean_cpu": float(s["totalCpuMs"].mean()),
            })
    summary = pd.DataFrame(rows)
    summary.to_csv(RESULTS / "summary.csv", index=False)

    def pivot(col):
        return (summary.pivot(index="instance", columns="algorithm", values=col)
                .reindex(INSTANCES)[ALGOS])

    p_mean = pivot("mean")
    p_std = pivot("std")
    p_best = pivot("best")
    p_nbest = pivot("n_best")
    p_nopt = pivot("n_opt")
    p_evals = pivot("mean_evals_best")
    p_cpu = pivot("mean_cpu_best")
    p_gap = pivot("mean_gap")

    p_mean.to_csv(RESULTS / "pivot_mean.csv")
    p_std.to_csv(RESULTS / "pivot_std.csv")
    p_best.to_csv(RESULTS / "pivot_best.csv")
    p_nbest.to_csv(RESULTS / "pivot_nbest.csv")
    p_nopt.to_csv(RESULTS / "pivot_nopt.csv")
    p_evals.to_csv(RESULTS / "pivot_evals.csv")
    p_cpu.to_csv(RESULTS / "pivot_cpu.csv")
    p_gap.to_csv(RESULTS / "pivot_gap.csv")

    # ---------- AUC e consistencia das curvas de convergencia ----------
    conv_path = RESULTS / "final_conv.csv"
    run_metrics = None
    conv_check = None
    if conv_path.exists():
        conv = pd.read_csv(conv_path)
        meta = (df[["algorithm", "instance", "run", "bestFit", "m", "evalsAtBest"]]
                .rename(columns={"bestFit": "finalBest"}))
        conv = conv.merge(meta, on=["algorithm", "instance", "run"],
                          how="left", validate="many_to_one")
        if conv["finalBest"].isna().any():
            raise SystemExit("final_conv.csv tem execucoes sem linha em final.csv")
        conv["quality"] = conv["bestFit"] / conv["m"]
        keys = ["algorithm", "instance", "run"]
        auc = conv.groupby(keys)["quality"].mean().rename("auc")
        reached = conv[conv["bestFit"] >= conv["finalBest"]]
        first = reached.groupby(keys)["eval"].min().rename("first_cp_at_best")
        run_metrics = pd.concat([auc, first], axis=1).reset_index()
        run_metrics = run_metrics.merge(meta, on=keys, how="left", validate="one_to_one")
        run_metrics["first_cp_minus_best"] = (run_metrics["first_cp_at_best"]
                                               - run_metrics["evalsAtBest"])
        run_metrics["conv_ok"] = run_metrics["first_cp_minus_best"] >= 0
        run_metrics.to_csv(RESULTS / "run_metrics.csv", index=False)
        conv_check = (run_metrics.groupby("algorithm")
                      .agg(runs=("run", "size"),
                           bad=("conv_ok", lambda s: int((~s).sum())),
                           min_first_cp_minus_best=("first_cp_minus_best", "min"))
                      .reindex(ALGOS))
        conv_check.to_csv(RESULTS / "convergence_check.csv")
        if conv_check["bad"].sum() > 0:
            print("AVISO: curvas de convergencia inconsistentes:")
            print(conv_check[conv_check["bad"] > 0].to_string())

    # ---------- resumo global ----------
    ranks = p_mean.rank(axis=1, ascending=False, method="average")
    g = summary.groupby("algorithm").agg(
        mean_fit=("mean", "mean"),
        mean_gap=("mean_gap", "mean"),
        total_opt=("n_opt", "sum"),
        mean_evals_best=("mean_evals_best", "mean"),
        mean_cpu_best=("mean_cpu_best", "mean"),
        mean_evals=("mean_evals", "mean"),
        mean_budget_pct=("mean_budget_pct", "mean"),
        max_evals=("max_evals", "max"),
        mean_cpu=("mean_cpu", "mean"),
    ).reindex(ALGOS)
    g["mean_rank"] = ranks.mean().reindex(ALGOS)
    ci_lo, ci_hi = [], []
    for a in ALGOS:
        lo, hi = bootstrap_mean_ci(df[df["algorithm"] == a]["gap"].to_numpy())
        ci_lo.append(lo)
        ci_hi.append(hi)
    g["gap_ci_low"] = ci_lo
    g["gap_ci_high"] = ci_hi
    if run_metrics is not None:
        g["auc"] = run_metrics.groupby("algorithm")["auc"].mean().reindex(ALGOS)
        g["conv_bad"] = conv_check["bad"].reindex(ALGOS)
    g.to_csv(RESULTS / "global_summary.csv")
    if g["max_evals"].max() > BUDGET:
        raise SystemExit("orcamento excedido: " + str(g["max_evals"].to_dict()))

    # ---------- Kruskal-Wallis por instancia ----------
    kw_rows = []
    for inst in INSTANCES:
        groups = [df[(df["instance"] == inst) & (df["algorithm"] == a)]["bestFit"].to_numpy()
                  for a in ALGOS]
        try:
            h, p = stats.kruskal(*groups)
        except ValueError:
            h, p = np.nan, np.nan
        n_obs = int(sum(len(x) for x in groups))
        k_groups = len(groups)
        eps2 = (h - k_groups + 1) / (n_obs - k_groups) if np.isfinite(h) else np.nan
        kw_rows.append({"instance": inst, "H": h, "p_value": p, "epsilon2": eps2})
    kw = pd.DataFrame(kw_rows)
    kw.to_csv(RESULTS / "kruskal.csv", index=False)

    # ---------- Mann-Whitney + Holm + Cliff por instancia ----------
    mw_rows = []
    for inst in INSTANCES:
        pairs = []
        for i in range(len(ALGOS)):
            for j in range(i + 1, len(ALGOS)):
                a, b = ALGOS[i], ALGOS[j]
                x = df[(df["instance"] == inst) & (df["algorithm"] == a)]["bestFit"].to_numpy()
                y = df[(df["instance"] == inst) & (df["algorithm"] == b)]["bestFit"].to_numpy()
                try:
                    u, p = stats.mannwhitneyu(x, y, alternative="two-sided")
                except ValueError:
                    u, p = np.nan, np.nan
                pairs.append({"instance": inst, "a": a, "b": b, "U": u, "p_raw": p,
                              "cliffs_delta": cliffs_delta(x, y)})
        p_adj = holm_adjust([r["p_raw"] for r in pairs])
        for r, pa in zip(pairs, p_adj):
            r["p_holm"] = pa
        mw_rows.extend(pairs)
    mw = pd.DataFrame(mw_rows)
    mw.to_csv(RESULTS / "mannwhitney.csv", index=False)

    # ---------- tamanhos de efeito globais (por par) ----------
    effect_rows = []
    for i in range(len(ALGOS)):
        for j in range(i + 1, len(ALGOS)):
            a, b = ALGOS[i], ALGOS[j]
            x = df[df["algorithm"] == a]["bestFit"].to_numpy()
            y = df[df["algorithm"] == b]["bestFit"].to_numpy()
            inst_deltas = []
            for inst in INSTANCES:
                row = mw[(mw["instance"] == inst) &
                         (((mw["a"] == a) & (mw["b"] == b)) |
                          ((mw["a"] == b) & (mw["b"] == a)))].iloc[0]
                d = float(row["cliffs_delta"])
                if row["a"] != a:
                    d = -d
                inst_deltas.append(d)
            inst_deltas = np.asarray(inst_deltas, dtype=float)
            nonzero = inst_deltas[np.abs(inst_deltas) > 1e-12]
            effect_rows.append({
                "a": a, "b": b,
                "pooled_cliffs_delta": cliffs_delta(x, y),
                "median_instance_delta": float(np.median(inst_deltas)),
                "min_instance_delta": float(inst_deltas.min()),
                "max_instance_delta": float(inst_deltas.max()),
                "min_nonzero_delta": float(nonzero.min()) if len(nonzero) else 0.0,
                "max_nonzero_delta": float(nonzero.max()) if len(nonzero) else 0.0,
            })
    effects = pd.DataFrame(effect_rows)
    effects.to_csv(RESULTS / "effect_sizes.csv", index=False)

    # ---------- Friedman + Wilcoxon (medias por instancia) ----------
    data = p_mean.to_numpy()
    try:
        fr_stat, fr_p = stats.friedmanchisquare(*[data[:, j] for j in range(len(ALGOS))])
    except ValueError:
        fr_stat, fr_p = np.nan, np.nan
    kendall_w = fr_stat / (len(INSTANCES) * (len(ALGOS) - 1)) if np.isfinite(fr_stat) else np.nan
    fr = pd.DataFrame({
        "algorithm": ALGOS,
        "mean_rank": ranks.mean().reindex(ALGOS).to_numpy(),
        "statistic": [fr_stat] * len(ALGOS),
        "p_value": [fr_p] * len(ALGOS),
        "kendall_w": [kendall_w] * len(ALGOS),
    })
    fr.to_csv(RESULTS / "friedman.csv", index=False)

    wx_rows = []
    pairs = []
    for i in range(len(ALGOS)):
        for j in range(i + 1, len(ALGOS)):
            a, b = ALGOS[i], ALGOS[j]
            x = p_mean[a].to_numpy()
            y = p_mean[b].to_numpy()
            try:
                stat, p = stats.wilcoxon(x, y)
            except ValueError:
                stat, p = np.nan, 1.0
            pairs.append({"a": a, "b": b, "statistic": stat, "p_raw": p,
                          "rank_biserial": rank_biserial(x, y)})
    p_adj = holm_adjust([r["p_raw"] for r in pairs])
    for r, pa in zip(pairs, p_adj):
        r["p_holm"] = pa
    wx_rows.extend(pairs)
    wx = pd.DataFrame(wx_rows)
    wx.to_csv(RESULTS / "wilcoxon.csv", index=False)

    # ---------- boxplots ----------
    for group, insts in [("uf20", INSTANCES[0:3]),
                         ("uf100", INSTANCES[3:6]),
                         ("uf250", INSTANCES[6:9])]:
        fig, axes = plt.subplots(1, 3, figsize=(12.5, 3.4))
        for ax, inst in zip(axes, insts):
            data_box = [df[(df["instance"] == inst) & (df["algorithm"] == a)]["bestFit"].to_numpy()
                        for a in ALGOS]
            bp = ax.boxplot(data_box, tick_labels=[LABELS[a] for a in ALGOS],
                            patch_artist=True, showmeans=True, widths=0.6)
            for patch, alg in zip(bp["boxes"], ALGOS):
                patch.set_facecolor(COLORS[alg])
                patch.set_alpha(0.55)
            for med in bp["medians"]:
                med.set_color("black")
            ax.set_title(inst, fontsize=10)
            ax.set_ylabel("Fitness", fontsize=9)
            ax.tick_params(axis="x", labelsize=7.5, rotation=35)
            ax.tick_params(axis="y", labelsize=8)
            ax.grid(axis="y", alpha=0.25)
        fig.tight_layout()
        fig.savefig(PLOTS / f"box_{group}.png", dpi=220, bbox_inches="tight")
        plt.close(fig)

    # ---------- curvas de convergencia ----------
    conv_path = RESULTS / "final_conv.csv"
    if conv_path.exists():
        conv = pd.read_csv(conv_path)
        for inst in ["uf100-01", "uf250-01", "uf250-03"]:
            fig, ax = plt.subplots(figsize=(6.4, 3.2))
            for alg in BUDGETED:
                s = conv[(conv["instance"] == inst) & (conv["algorithm"] == alg)]
                if s.empty:
                    continue
                curve = s.groupby("eval")["bestFit"].mean()
                ax.plot(curve.index, curve.values, label=LABELS[alg],
                        color=COLORS[alg], linewidth=1.4)
            ax.set_xscale("log")
            ax.set_xlabel("Avaliações da função objetivo", fontsize=9)
            ax.set_ylabel("Melhor fitness (média)", fontsize=9)
            ax.set_title(inst, fontsize=10)
            ax.grid(alpha=0.25)
            ax.legend(fontsize=7.5, ncol=2, frameon=False)
            fig.tight_layout()
            fig.savefig(PLOTS / f"conv_{inst}.png", dpi=220, bbox_inches="tight")
            plt.close(fig)

    # ---------- relatorio textual ----------
    lines = []
    lines.append("RESUMO GLOBAL")
    lines.append(g.to_string(float_format=lambda x: f"{x:.4f}"))
    lines.append("")
    lines.append("EFEITOS GLOBAIS (Cliff, 270 execucoes e mediana por instancia)")
    lines.append(effects.to_string(index=False, float_format=lambda x: f"{x:.6g}"))
    lines.append("")
    lines.append("KRUSKAL-WALLIS POR INSTANCIA")
    lines.append(kw.to_string(index=False, float_format=lambda x: f"{x:.6g}"))
    lines.append("")
    lines.append("FRIEDMAN (medias por instancia)")
    lines.append(f"statistic={fr_stat:.6g}  p={fr_p:.6g}  kendall_w={kendall_w:.6g}")
    lines.append(fr.to_string(index=False, float_format=lambda x: f"{x:.4f}"))
    lines.append("")
    lines.append("WILCOXON PAREADO (medias por instancia, Holm)")
    lines.append(wx.to_string(index=False, float_format=lambda x: f"{x:.6g}"))
    lines.append("")
    lines.append("MANN-WHITNEY (todas as instancias, Holm)")
    lines.append(mw.to_string(index=False, float_format=lambda x: f"{x:.6g}"))
    if conv_check is not None:
        lines.append("")
        lines.append("CONSISTENCIA DAS CURVAS (primeiro checkpoint que atinge o melhor)")
        lines.append(conv_check.to_string(float_format=lambda x: f"{x:.0f}"))
    (RESULTS / "analysis.txt").write_text("\n".join(lines), encoding="utf-8")
    print("\n".join(lines[:60]))
    print(f"\nFicheiros escritos em {RESULTS}")


if __name__ == "__main__":
    main()
