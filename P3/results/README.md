# Resultados

Todos os CSVs são produzidos pelo harness Java (`src/Main.java`) ou pelos
scripts em `../scripts/`.

## Experiência principal

- `final.csv` — uma linha por execução (6 algoritmos × 9 instâncias × 30 runs).
  Colunas: algoritmo, instância, run, seed, melhor fitness, m, avaliações e CPU
  até ao melhor, avaliações totais e CPU total.
- `final_conv.csv` — 100 pontos de controlo por execução.
- `final_log.txt` — log da experiência final.
- `summary.csv` — agregados por instância e algoritmo.
- `pivot_*.csv` — vistas pivot de `summary.csv`.
- `global_summary.csv` — agregados globais, IC bootstrap do gap e AUC.

## Estatística

- `kruskal.csv` — Kruskal-Wallis por instância (H, p, ε²).
- `mannwhitney.csv` — 15 pares por instância, p bruto/Holm e δ de Cliff.
- `friedman.csv` — Friedman global e W de Kendall.
- `wilcoxon.csv` — Wilcoxon sobre as 9 médias por instância, com Holm.
- `effect_sizes.csv` — δ de Cliff agrupado e por instância.
- `run_metrics.csv` — AUC e primeiro checkpoint que atinge o melhor final.
- `convergence_check.csv` — verificação de consistência das curvas.
- `analysis.txt` — resumo textual de todos os testes.

## Tuning e ablação

- `tune_sa_*.csv`, `tune_ga_*.csv` — ensaios de tuning.
- `tuning_ga.csv` — grelha GA ordenada.
- `ablation_pure.csv`, `ablation_memetic.csv` — ablação com 30 runs por
  instância; os `_conv.csv` correspondentes têm as curvas.

## Figuras

`plots/box_main.png` e `plots/conv_main.png` são usadas no relatório. As
restantes figuras em `plots/` são geradas por `scripts/analyze.py`.
