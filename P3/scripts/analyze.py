#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Analise dos resultados do trabalho 3.

Le results/final.csv e produz:
  - summary.csv e pivot_*.csv      resumo por instancia e algoritmo (colunas do P2)
  - global_summary.csv             resumo por algoritmo sobre as 9 instancias
  - kruskal.csv                    Kruskal-Wallis por instancia, com o rank medio
                                   de cada algoritmo
  - mannwhitney.csv                Mann-Whitney unilateral (H1: A > B) por instancia,
                                   com somas de ranks T, U, z e p

Os empates sao tratados como no SciPy: ranks medios e correcao da variancia de U.
As figuras do relatorio sao geradas por make_figures.py.
"""

from pathlib import Path
import numpy as np
import pandas as pd
from scipy import stats

BASE = Path(__file__).resolve().parents[1]
RESULTS = BASE / "results"

ALGOS = ["nahc", "msnahc", "vna", "msvna", "sa", "ga"]
INSTANCES = [f"uf{s}-0{k}" for s in (20, 100, 250) for k in (1, 2, 3)]
# todos os 15 pares: H1 = o primeiro algoritmo obtem melhores resultados do que o segundo
PAIRS = [("sa", "ga"), ("sa", "msnahc"), ("sa", "msvna"), ("sa", "vna"), ("sa", "nahc"),
         ("ga", "msnahc"), ("ga", "msvna"), ("ga", "vna"), ("ga", "nahc"),
         ("msnahc", "msvna"), ("msnahc", "vna"), ("msnahc", "nahc"),
         ("msvna", "vna"), ("msvna", "nahc"), ("vna", "nahc")]
assert len(PAIRS) == len(ALGOS) * (len(ALGOS) - 1) // 2   # os 15 pares possiveis
ALPHA = 0.05


def mann_whitney(x, y):
    """Mann-Whitney com os passos dos diapositivos (T15), unilateral H1: x > y.

    Devolve T_x, T_y (somas de ranks), U_x, U_y, sigma_U (corrigido para empates),
    z e p = Phi(z), com z = (U_x - n1*n2/2) / sigma_U. U_x conta os confrontos que y
    ganha a x (empates valem 1/2), pelo que U_x pequeno favorece x.
    """
    x = np.asarray(x, float); y = np.asarray(y, float)
    n1, n2 = len(x), len(y); N = n1 + n2
    v = np.r_[x, y]; r = stats.rankdata(v)
    tx, ty = r[:n1].sum(), r[n1:].sum()
    ux = n1 * n2 + n1 * (n1 + 1) / 2 - tx
    uy = n1 * n2 + n2 * (n2 + 1) / 2 - ty
    _, t = np.unique(v, return_counts=True)
    sigma = np.sqrt(n1 * n2 / 12 * ((N + 1) - (t ** 3 - t).sum() / (N * (N - 1))))
    if sigma == 0:                       # amostras identicas: o teste nao se aplica
        return tx, ty, ux, uy, 0.0, np.nan, np.nan
    z = (ux - n1 * n2 / 2) / sigma
    return tx, ty, ux, uy, sigma, z, stats.norm.cdf(z)


def main():
    df = pd.read_csv(RESULTS / "final.csv")
    df["gap"] = df["m"] - df["bestFit"]
    df["opt"] = df["bestFit"] == df["m"]
    grp = lambda i, a: df[(df.instance == i) & (df.algorithm == a)].sort_values("run")

    # ---------- resumo por instancia e algoritmo (colunas do P2) ----------
    rows = []
    for i in INSTANCES:
        for a in ALGOS:
            s = grp(i, a)
            best = s.bestFit.max(); h = s[s.bestFit == best]
            rows.append({"instance": i, "algorithm": a, "m": int(s.m.iloc[0]),
                         "best": int(best), "mean": s.bestFit.mean(), "std": s.bestFit.std(ddof=1),
                         "median": s.bestFit.median(), "worst": int(s.bestFit.min()),
                         "runs_at_best": len(h), "n_opt": int(s.opt.sum()),
                         "evals_at_best": h.evalsAtBest.mean(), "cpu_ms_at_best": h.cpuMsAtBest.mean(),
                         "mean_total_evals": s.totalEvals.mean(), "max_total_evals": int(s.totalEvals.max()),
                         "mean_total_cpu_ms": s.totalCpuMs.mean()})
    summ = pd.DataFrame(rows)
    summ.to_csv(RESULTS / "summary.csv", index=False)
    for col in ["best", "mean", "std", "n_opt", "evals_at_best", "cpu_ms_at_best", "max_total_evals"]:
        summ.pivot(index="instance", columns="algorithm", values=col).loc[INSTANCES, ALGOS] \
            .to_csv(RESULTS / f"pivot_{col}.csv")

    g = df.groupby("algorithm").agg(mean_gap=("gap", "mean"), n_opt=("opt", "sum"),
                                    mean_evals_at_best=("evalsAtBest", "mean"),
                                    mean_total_evals=("totalEvals", "mean"),
                                    max_total_evals=("totalEvals", "max"),
                                    mean_total_cpu_ms=("totalCpuMs", "mean")).loc[ALGOS]
    g["runs_over_budget"] = df[df.totalEvals > 10_000_000].groupby("algorithm").size().reindex(ALGOS).fillna(0).astype(int)
    g.to_csv(RESULTS / "global_summary.csv")

    # ---------- Kruskal-Wallis por instancia ----------
    kw = []
    for i in INSTANCES:
        samples = [grp(i, a).bestFit.to_numpy() for a in ALGOS]
        H, p = stats.kruskal(*samples)
        r = stats.rankdata(np.concatenate(samples))
        row = {"instance": i, "H": H, "p_value": p, "reject_H0": p < ALPHA}
        for k, a in enumerate(ALGOS):
            row[f"mean_rank_{a}"] = r[k * 30:(k + 1) * 30].mean()
        kw.append(row)
    kw = pd.DataFrame(kw); kw.to_csv(RESULTS / "kruskal.csv", index=False)

    # ---------- Mann-Whitney unilateral por instancia ----------
    mw = []
    for i in INSTANCES:
        for a, b in PAIRS:
            x, y = grp(i, a).bestFit.to_numpy(), grp(i, b).bestFit.to_numpy()
            tx, ty, ux, uy, sig, z, p = mann_whitney(x, y)
            ref = np.nan if np.isnan(p) else stats.mannwhitneyu(x, y, alternative="greater", method="asymptotic", use_continuity=False).pvalue
            assert np.isnan(p) or abs(ref - p) < 1e-9 or p < 1e-12   # confirma o SciPy
            mw.append({"instance": i, "A": a, "B": b, "T_A": tx, "T_B": ty, "U_A": ux, "U_B": uy,
                       "sigma_U": sig, "z": z, "p_one_sided": p,
                       "A_better": bool(p < ALPHA) if not np.isnan(p) else False,
                       "identical_samples": bool(np.isnan(p))})
    mw = pd.DataFrame(mw); mw.to_csv(RESULTS / "mannwhitney.csv", index=False)

    lines = ["RESUMO GLOBAL", g.to_string(float_format=lambda v: f"{v:.4f}"), "",
             "KRUSKAL-WALLIS POR INSTANCIA (rank medio: 1 = pior, 180 = melhor)",
             kw.to_string(index=False, float_format=lambda v: f"{v:.4g}"), "",
             "MANN-WHITNEY UNILATERAL (H1: A > B)",
             mw.to_string(index=False, float_format=lambda v: f"{v:.4g}")]
    print("\n".join(lines[:12]))
    print(f"\nFicheiros escritos em {RESULTS}")


if __name__ == "__main__":
    main()
