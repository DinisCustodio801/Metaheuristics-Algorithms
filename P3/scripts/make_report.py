#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Constroi o relatorio do trabalho 3 em DOCX."""

import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.shared import Cm, Pt, RGBColor

sys.path.insert(0, str(Path(__file__).resolve().parent))
from docx_helpers import (  # noqa: E402
    AZUL, CINZA, add_caption, add_figure, add_footer, add_header, add_table,
    bottom_border, bullet, page_break, para, set_table_borders,
    setup_document, shade_cell,
)

BASE = Path(__file__).resolve().parents[1]
RESULTS = BASE / "results"
PLOTS = RESULTS / "plots"
OUT_DIR = BASE / "Assignment_delivery"
OUT_DIR.mkdir(parents=True, exist_ok=True)

ALGOS = ["nahc", "msnahc", "vna", "msvna", "sa", "ga"]
LABELS = {
    "nahc": "NAHC", "msnahc": "MSNAHC", "vna": "VNA",
    "msvna": "MSVNA", "sa": "SA", "ga": "GA mem.",
}
INSTANCES = [
    "uf20-01", "uf20-02", "uf20-03",
    "uf100-01", "uf100-02", "uf100-03",
    "uf250-01", "uf250-02", "uf250-03",
]
SUP = str.maketrans("0123456789-", "⁰¹²³⁴⁵⁶⁷⁸⁹⁻")


# --------------------------------------------------------------------------
# formatacao
# --------------------------------------------------------------------------

def fmt(x, nd=2):
    return f"{float(x):.{nd}f}".replace(".", ",")


def fmt_thousands(x, nd=1):
    s = f"{float(x):,.{nd}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", " ")


def fmt_m(x):
    return "<0,01" if x < 0.01 else fmt(x)


def fmt_p(p):
    if p is None or (isinstance(p, float) and math.isnan(p)):
        return "—"
    if p >= 0.001:
        return f"{p:.3f}".replace(".", ",")
    exp = int(math.floor(math.log10(p)))
    mant = p / (10 ** exp)
    return f"{mant:.1f} × 10{str(exp).translate(SUP)}".replace(".", ",")


def bold_cell(table, row, col):
    for run in table.rows[row].cells[col].paragraphs[0].runs:
        run.bold = True


def shade_column(table, col, fill, start_row=1):
    for row in table.rows[start_row:]:
        shade_cell(row.cells[col], fill)


def keep_table_together(table):
    """Evita que o Word/LibreOffice parta a tabela entre paginas."""
    for row in table.rows[:-1]:
        for cell in row.cells:
            for p in cell.paragraphs:
                p.paragraph_format.keep_with_next = True


# --------------------------------------------------------------------------
# dados
# --------------------------------------------------------------------------

def load_data():
    df = pd.read_csv(RESULTS / "final.csv")
    summary = pd.read_csv(RESULTS / "summary.csv")
    mean = summary.pivot(index="instance", columns="algorithm", values="mean").reindex(INSTANCES)[ALGOS]
    std = summary.pivot(index="instance", columns="algorithm", values="std").reindex(INSTANCES)[ALGOS]
    nopt = summary.pivot(index="instance", columns="algorithm", values="n_opt").reindex(INSTANCES)[ALGOS]
    evals_best = summary.pivot(index="instance", columns="algorithm",
                               values="mean_evals_best").reindex(INSTANCES)[ALGOS]
    cpu_best = summary.pivot(index="instance", columns="algorithm",
                             values="mean_cpu_best").reindex(INSTANCES)[ALGOS]
    global_summary = pd.read_csv(RESULTS / "global_summary.csv", index_col=0).reindex(ALGOS)
    kw = pd.read_csv(RESULTS / "kruskal.csv")
    mw = pd.read_csv(RESULTS / "mannwhitney.csv")
    friedman = pd.read_csv(RESULTS / "friedman.csv")
    wilcoxon = pd.read_csv(RESULTS / "wilcoxon.csv")
    effects = pd.read_csv(RESULTS / "effect_sizes.csv")
    run_metrics = pd.read_csv(RESULTS / "run_metrics.csv")
    conv_check = pd.read_csv(RESULTS / "convergence_check.csv", index_col=0)
    conv = pd.read_csv(RESULTS / "final_conv.csv")
    return dict(summary=summary, mean=mean, std=std, nopt=nopt,
                evals_best=evals_best, cpu_best=cpu_best,
                glob=global_summary, kw=kw, mw=mw, friedman=friedman,
                wilcoxon=wilcoxon, effects=effects, run_metrics=run_metrics,
                conv_check=conv_check, conv=conv, final=df)


def load_sa_tuning():
    rows = []
    for f in sorted(RESULTS.glob("tune_sa_*.csv")):
        if f.name.endswith("_conv.csv"):
            continue
        d = pd.read_csv(f)
        name = f.stem.replace("tune_sa_", "")
        t0 = name.split("_")[0].replace("t0", "")
        length = name.split("_")[1].replace("len", "")
        uf250_03 = d[d["instance"] == "uf250-03"]["bestFit"].mean()
        rows.append({
            "t0": float(t0), "len": length,
            "uf250_03": uf250_03,
            "opt": int((d["bestFit"] == d["m"]).sum()),
            "evals": d["evalsAtBest"].mean() / 1e6,
            "cpu": d["totalCpuMs"].mean(),
        })
    df = pd.DataFrame(rows).sort_values(["t0", "len"]).reset_index(drop=True)
    return df


def load_tuning_ga():
    path = RESULTS / "tuning_ga.csv"
    if not path.exists():
        return None
    return pd.read_csv(path).head(5)


def load_ablation():
    pure = RESULTS / "ablation_pure.csv"
    mem = RESULTS / "ablation_memetic.csv"
    if not pure.exists() or not mem.exists():
        return None
    p = pd.read_csv(pure)
    m = pd.read_csv(mem)
    rows = []
    for inst in ["uf100-01", "uf250-01", "uf250-03"]:
        sp = p[p["instance"] == inst]
        sm = m[m["instance"] == inst]
        if sp.empty or sm.empty:
            continue
        rows.append({
            "instance": inst,
            "pure_mean": sp["bestFit"].mean(), "pure_std": sp["bestFit"].std(ddof=1),
            "mem_mean": sm["bestFit"].mean(), "mem_std": sm["bestFit"].std(ddof=1),
            "pure_opt": int((sp["bestFit"] == sp["m"]).sum()),
            "mem_opt": int((sm["bestFit"] == sm["m"]).sum()),
            "pure_cpu": sp["totalCpuMs"].mean(), "mem_cpu": sm["totalCpuMs"].mean(),
            "pure_evals": sp["evalsAtBest"].mean() / 1e6,
            "mem_evals": sm["evalsAtBest"].mean() / 1e6,
        })
    return pd.DataFrame(rows)


def effect_for(effects, a, b):
    row = effects[((effects["a"] == a) & (effects["b"] == b)) |
                  ((effects["a"] == b) & (effects["b"] == a))].iloc[0]
    sign = 1.0 if row["a"] == a else -1.0
    out = {}
    for col in ("pooled_cliffs_delta", "median_instance_delta",
                "min_instance_delta", "max_instance_delta",
                "min_nonzero_delta", "max_nonzero_delta"):
        out[col] = sign * float(row[col])
    if sign < 0:                       # ao inverter o sinal, os extremos trocam
        out["min_instance_delta"], out["max_instance_delta"] = (
            out["max_instance_delta"], out["min_instance_delta"])
        out["min_nonzero_delta"], out["max_nonzero_delta"] = (
            out["max_nonzero_delta"], out["min_nonzero_delta"])
    return out


def curve_at(conv, inst, alg, ev):
    s = conv[(conv["instance"] == inst) & (conv["algorithm"] == alg) &
             (conv["eval"] == ev)]
    return float(s["bestFit"].mean()) if not s.empty else float("nan")


def significance_counts(mw):
    """Conta, por par, em quantas instancias ha vitoria/empate/derrota significativa."""
    # ordem de apresentacao: SA primeiro, depois GA, depois os restantes
    pairs = [
        ("sa", "ga"), ("sa", "msnahc"), ("sa", "msvna"), ("sa", "vna"), ("sa", "nahc"),
        ("ga", "msnahc"), ("ga", "msvna"), ("ga", "vna"), ("ga", "nahc"),
        ("msnahc", "msvna"), ("msnahc", "vna"), ("msnahc", "nahc"),
        ("msvna", "vna"), ("msvna", "nahc"), ("vna", "nahc"),
    ]
    rows = []
    for a, b in pairs:
        w = t = l = 0
        for inst in INSTANCES:
            row = mw[(mw["instance"] == inst) &
                     (((mw["a"] == a) & (mw["b"] == b)) |
                      ((mw["a"] == b) & (mw["b"] == a)))]
            if row.empty:
                continue
            p = row["p_holm"].iloc[0]
            delta = row["cliffs_delta"].iloc[0]
            if row["a"].iloc[0] != a:      # a linha pode estar na ordem inversa
                delta = -delta
            # delta > 0 significa a > b
            if p <= 0.05 and delta > 0:
                w += 1
            elif p <= 0.05 and delta < 0:
                l += 1
            else:
                t += 1
        rows.append((f"{LABELS[a]} vs {LABELS[b]}", w, t, l))
    return rows


# --------------------------------------------------------------------------
# seccoes
# --------------------------------------------------------------------------

def title_block(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(1)
    r = p.add_run("Metaheurísticas · 2026/2027")
    r.font.size = Pt(9)
    r.font.color.rgb = CINZA

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    r = p.add_run("Trabalho 3 — Metaheurísticas para MAXSAT")
    r.font.size = Pt(10)
    r.bold = True
    r.font.color.rgb = AZUL

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(3)
    r = p.add_run("Simulated Annealing e Algoritmo Genético Memético")
    r.font.size = Pt(17)
    r.bold = True
    r.font.color.rgb = AZUL

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(1)
    r = p.add_run("Rodrigo Guerreiro · nº 75739     |     Dinis Custódio · nº 79895")
    r.font.size = Pt(10.5)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run("5 de dezembro de 2026")
    r.font.size = Pt(9)
    r.font.color.rgb = CINZA
    bottom_border(p, color="1F3864", size=6, space=3)


def abstract(doc, data):
    g = data["glob"]
    sa, ga = g.loc["sa"], g.loc["ga"]
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(6)
    p.paragraph_format.left_indent = Cm(0.5)
    p.paragraph_format.right_indent = Cm(0.5)
    r = p.add_run("Resumo. ")
    r.bold = True
    r.font.size = Pt(9.2)
    text = (
        "Este trabalho implementa e compara duas novas metaheurísticas para MAXSAT — "
        "Simulated Annealing (SA), de estado único, e um algoritmo genético memético "
        "(GA + NAHC), multi-estado — com os quatro algoritmos de hillclimbing do trabalho "
        "anterior. As nove instâncias uf20/uf100/uf250 foram resolvidas com 30 execuções "
        "independentes e um orçamento rígido de 10 milhões de avaliações por execução, no "
        "mesmo harness e com os mesmos seeds. O SA obteve a melhor qualidade global "
        f"({int(sa['total_opt'])}/270 ótimos, gap médio de {fmt(sa['mean_gap'])} cláusulas "
        f"e rank médio {fmt(sa['mean_rank'])}), seguido do GA memético "
        f"({int(ga['total_opt'])}/270, gap {fmt(ga['mean_gap'])}, rank {fmt(ga['mean_rank'])}). "
        "Nas instâncias uf100 e uf250, ambos superam significativamente os quatro algoritmos "
        "do trabalho 2. A ablação mostra que a procura local é decisiva: sem ela, o GA "
        "estagna e é muito mais lento."
    )
    r = p.add_run(text)
    r.font.size = Pt(9.2)


def section_intro(doc):
    doc.add_heading("1. Introdução", level=1)
    para(doc,
         "O problema MAXSAT consiste em, dada uma fórmula em forma normal conjuntiva (CNF) "
         "com m cláusulas sobre n variáveis booleanas, encontrar uma atribuição que maximize "
         "o número de cláusulas satisfeitas. As instâncias uf* utilizadas neste trabalho são "
         "satisfazíveis, pelo que o valor ótimo é conhecido e igual a m; o objetivo prático é "
         "atingi-lo, ou aproximá-lo o mais possível, dentro de um orçamento fixo de avaliações.")
    para(doc,
         "O enunciado do trabalho 3 pede duas novas metaheurísticas — pelo menos uma "
         "multi-estado — aplicadas às mesmas instâncias do trabalho 2, com 30 execuções "
         "independentes e aproximadamente 10 milhões de avaliações por execução, e um estudo "
         "de avaliação de desempenho. Escolheram-se o SA e um GA memético. O SA é um método "
         "de trajetória que aceita movimentos de piora com probabilidade controlada pela "
         "temperatura, o que lhe permite escapar a ótimos locais; o GA é uma metaheurística "
         "populacional, cumprindo o requisito multi-estado, e a hibridização com procura local "
         "NAHC transforma-o num método memético, adequado a paisagens rugged como o MAXSAT.")
    para(doc,
         "Para além dos dois novos algoritmos, os quatro algoritmos do trabalho 2 (NAHC, "
         "MSNAHC, VNA e MSVNA) foram reexecutados no mesmo harness, com os mesmos seeds, "
         "orçamento e instrumentação. Isto garante uma comparação justa: as tabelas do "
         "trabalho 2 foram obtidas com outra implementação e não incluem curvas de convergência "
         "nem os mesmos pontos de medição. O estudo inclui tuning de parâmetros, análise "
         "estatística com testes não paramétricos e uma ablação do GA puro versus GA memético.")


def section_protocol(doc):
    doc.add_heading("2. Representação e protocolo experimental", level=1)
    para(doc,
         "Todas as soluções são representadas por um array booleano com um gene por variável. "
         "A qualidade (fitness) é o número de cláusulas satisfeitas. A avaliação é incremental: "
         "para cada variável mantém-se o número de literais verdadeiros por cláusula e, ao "
         "inverter uma variável v, calcula-se a variação de fitness em O(ocorrências de v), sem "
         "reavaliar a fórmula completa. O leitor DIMACS normaliza cláusulas com literais "
         "repetidos e remove tautologias, pelo que a avaliação incremental não depende de "
         "suposições sobre duplicados. Um autoteste compara fit, cnt, delta e flip com uma "
         "avaliação completa em todas as instâncias (Secção 10).")
    para(doc,
         "Uma avaliação de raiz é O(L), onde L é o total de literais, e um flip é "
         "O(|occ(v)|); a memória é O(n + L) para os métodos de trajetória e O(n + L + μn) para "
         "o GA, que guarda μ atribuições. O SA faz B avaliações e o GA faz B avaliações de "
         "descendentes, mais O(μ) por geração para seleção, elitismo e cópia. Com B = 10⁷, o "
         "custo de avaliação domina. Todos os algoritmos usam a mesma avaliação incremental, "
         "mas o custo por avaliação depende de quantos bits mudam. No GA puro, cada descendente "
         "difere em cerca de n/2 genes da atribuição corrente, pelo que a sua reposição custa "
         "O(L); como há B descendentes, o custo total é O(BL). No SA, no NAHC e no GA memético, "
         "a maioria das avaliações corresponde a flips simples de O(|occ(v)|), pelo que o custo "
         "por avaliação é muito menor.")
    para(doc,
         "Cada execução tem um orçamento rígido de 10⁷ avaliações da função objetivo; "
         "qualquer atribuição candidata avaliada conta, incluindo cada passo da procura local. "
         "O NAHC e o VNA terminam no primeiro ótimo local e podem usar menos do que o "
         "orçamento; o MSNAHC, o MSVNA, o SA e o GA usam-no até atingirem m. O limite é "
         "verificado dentro de cada algoritmo, e não apenas entre reinícios. Usaram-se 30 "
         "execuções independentes por algoritmo e instância, com seeds 12345 + r "
         "(r = 0, …, 29). Antes das execuções contabilizadas fez-se uma execução de "
         "aquecimento (seed 987654), não incluída nos resultados, para estabilizar a JVM. "
         "Os quatro algoritmos do trabalho 2 foram reexecutados no mesmo harness, com o "
         "limite de avaliações corrigido; por isso, os valores podem diferir ligeiramente do "
         "relatório do P2, que não impunha esse limite dentro do VNA e do MSVNA.")
    para(doc,
         "Mediu-se o melhor fitness, a média e o desvio-padrão, o número de execuções que "
         "atingiram o ótimo, as avaliações e o tempo até ao melhor valor, e o tempo total. Os "
         "tempos são de relógio monotónico (System.nanoTime), numa única thread. A máquina é um "
         "Intel Core i7-13650HX (14 núcleos, 20 threads), com 31,7 GB de RAM, Windows 11 e Java "
         "17.0.12. As instâncias são uf20-01..03 (n = 20, m = 91), uf100-01..03 (n = 100, "
         "m = 430) e uf250-01..03 (n = 250, m = 1065).")


def section_sa(doc):
    doc.add_heading("3. Simulated Annealing", level=1)
    para(doc,
         "O SA começa numa atribuição uniformemente aleatória. Em cada iteração escolhe uma "
         "variável v ao acaso e calcula d = f(x ⊕ e_v) − f(x). Se d ≥ 0, aceita o movimento; "
         "se d < 0, aceita-o com probabilidade exp(d/T), onde T é a temperatura corrente "
         "(critério de Metropolis para maximização). O vizinho é sempre de distância de Hamming "
         "1, pelo que cada passo é uma inversão de um bit.")
    para(doc,
         "A temperatura decresce geometricamente, T ← αT, a cada L avaliações. O número de "
         "patamares é aproximadamente B/L e escolhe-se α = (Tf/T0)^(L/B), de modo que a "
         "temperatura atinja aproximadamente Tf no fim do orçamento B; a avaliação inicial e o "
         "número inteiro de patamares introduzem um desvio residual. O arrefecimento acompanha, "
         "assim, o orçamento disponível. A procura termina quando atinge o ótimo m ou esgota B. "
         "Não há reinícios: o método é de estado único e a diversificação vem da aceitação "
         "estocástica.")
    para(doc,
         "Usou-se L = 10n, T0 = 2,0 e Tf = 0,01. Com T0 = 2,0, uma piora de uma cláusula é "
         "aceite com probabilidade exp(−1/2) ≈ 0,61 e uma piora de duas com exp(−1) ≈ 0,37, o "
         "que garante forte diversificação inicial; com Tf = 0,01, a probabilidade de aceitar "
         "uma piora de uma cláusula é exp(−100) ≈ 3,7 × 10⁻⁴⁴, pelo que o final é essencialmente "
         "greedy. O valor L = 10n corresponde a 200, 1000 e 2500 avaliações por patamar em "
         "uf20, uf100 e uf250, respetivamente, ou seja, 50 000, 10 000 e 4000 patamares ao "
         "longo do orçamento, o que permite equilibrar exploração e explotação em cada escala. "
         "Como o arrefecimento é geométrico no número de avaliações, a temperatura num ponto "
         "com fração f do orçamento é T = T0(Tf/T0)^f; vale ≈ 0,14 a meio e ≈ 0,017 a 90% do "
         "orçamento, pelo que a passagem de exploração para explotação é gradual.")


def section_ga(doc):
    doc.add_heading("4. Algoritmo genético memético", level=1)
    para(doc,
         "A codificação é binária, com um gene por variável, e a população tem μ = 100 "
         "indivíduos. A população inicial é uniformemente aleatória; o primeiro indivíduo é "
         "gerado pelo mesmo mecanismo dos restantes algoritmos e os restantes por amostragem "
         "independente. Cada indivíduo é avaliado e, na variante memética, refinado por NAHC "
         "antes de entrar na população.")
    para(doc,
         "Em cada geração, o melhor indivíduo é copiado sem alterações (elitismo 1). Os "
         "restantes μ − 1 descendentes são produzidos por seleção por torneio de tamanho 2, "
         "crossover uniforme com probabilidade pc = 0,9 (se não houver crossover, o filho é uma "
         "cópia do primeiro progenitor) e mutação bit-flip com probabilidade pm = 1/n por gene, "
         "o que corresponde, em esperança, a uma mutação por descendente.")
    para(doc,
         "A procura local NAHC é aplicada a cada descendente (e a cada indivíduo da população "
         "inicial): percorre a vizinhança de 1 bit em ordem aleatória e aceita a primeira "
         "melhoria estrita, até atingir um ótimo local ou o orçamento. A atribuição melhorada "
         "substitui a do descendente (herança lamarckiana), pelo que o material genético "
         "transmitido já está localmente otimizado. Todos os passos da procura local contam "
         "para o orçamento de avaliações. Se o orçamento terminar a meio de uma geração, as "
         "posições restantes são preenchidas com cópias da população anterior; a execução "
         "termina quando atinge m ou esgota B.")
    para(doc,
         "A variante sem procura local (GA puro) é usada apenas na ablação da secção 8. A "
         "população de 100 indivíduos é o elemento multi-estado exigido pelo enunciado; a "
         "procura local é o elemento que transforma o GA num método memético.")


def section_tuning(doc, sa_tune, ga_tune):
    doc.add_heading("5. Tuning de parâmetros", level=1)
    para(doc,
         "O tuning foi feito em duas fases, com orçamentos reduzidos para limitar o custo e "
         "evitar sobreajuste; os valores escolhidos foram depois validados nas 30 execuções "
         "completas. Para o SA, testaram-se T0 ∈ {0,5; 1; 2; 4} e L ∈ {1; 10n}, com Tf = 0,01, "
         "em uf100-01, uf250-01 e uf250-03 (3 execuções por instância, 10⁷ avaliações). A "
         "Tabela 1 resume o piloto. Todas as configurações atingem 430 em uf100-01 e 1065 em "
         "uf250-01; as diferenças concentram-se em uf250-03. T0 = 2,0 com L = 10n obteve a "
         "melhor média (1064,33 em uf250-03) e 7/9 ótimos; T0 = 0,5 também atingiu 7/9, mas "
         "com média 1064,0. T0 = 4 não melhorou a qualidade e foi a configuração mais cara. "
         "Adotou-se T0 = 2,0 e L = 10n por aliar a melhor média a um arrefecimento mais "
         "gradual, validado depois nas 30 execuções finais.")

    add_caption(doc, "Tabela 1: piloto do SA (3 execuções por instância, 10⁷ avaliações). "
                     "As duas primeiras instâncias atingem sempre o ótimo; a média apresentada "
                     "é a de uf250-03.", keep_with_next=True, space_after=2)
    rows = []
    for _, r in sa_tune.iterrows():
        t0 = fmt(r["t0"], 1)
        length = "10n" if r["len"] == "10" else "1"
        rows.append([t0, length, fmt(r["uf250_03"]), f"{int(r['opt'])}/9",
                     fmt(r["evals"]), fmt(r["cpu"], 0)])
    t = add_table(doc,
                  ["T0", "L", "Média uf250-03", "Ótimos/9", "Aval.@melhor (M)", "CPU (ms)"],
                  rows, [1.5, 1.4, 3.4, 2.0, 3.4, 2.4], font_size=8,
                  aligns=["c", "c", "c", "c", "c", "c"])
    bold_cell(t, 6, 0)  # linha T0=2, L=10n (indice 6 na tabela, incluindo cabecalho)
    add_caption(doc, "Fonte: results/tune_sa_*.csv. Média de 3 execuções; CPU médio por execução.",
                space_before=1, space_after=5)

    para(doc,
         "Para o GA, uma triagem a 10⁶ avaliações em uf250-01 com 36 combinações — população "
         "{50, 100, 200} × crossover {um ponto, dois pontos, uniforme} × pm {0,004; 0,008; "
         "0,02; 0,04} — mostrou que pm ≥ 0,02 degrada a qualidade (até cerca de 40 "
         "cláusulas), enquanto pm ≈ 1/n e crossover uniforme produzem os melhores resultados; "
         "populações de 100 e 200 empatam, pelo que se escolheu 100 por custo. A Tabela 2 "
         "lista as melhores combinações desta grelha. Numa segunda fase, com o GA memético a "
         "10⁷ avaliações e 5 execuções por instância em uf100-01, uf100-02 e uf250-03, "
         "compararam-se variantes de pc, torneio, pm e população; as diferenças foram pequenas "
         "(no máximo 0,4 cláusulas em uf100 e 1,2 em uf250-03) e adotou-se a configuração base "
         "(pc = 0,9, torneio 2, elitismo 1, pm = 1/n), mais simples e menos suscetível de "
         "sobreajuste. A configuração final é: SA com T0 = 2,0, Tf = 0,01 e L = 10n; GA com "
         "μ = 100, torneio 2, pc = 0,9 uniforme, pm = 1/n, elitismo 1 e NAHC em cada "
         "descendente.")

    if ga_tune is not None and not ga_tune.empty:
        add_caption(doc, "Tabela 2: melhores combinações da grelha GA puro (1 execução por "
                         "combinação, uf250-01, 10⁶ avaliações). A grelha completa tem 36 "
                         "combinações.", keep_with_next=True, space_after=2)
        xover_label = {"one": "1 ponto", "two": "2 pontos", "uniform": "uniforme"}
        rows = []
        for _, r in ga_tune.iterrows():
            rows.append([str(int(r["pop"])), xover_label.get(r["xover"], r["xover"]),
                         fmt(r["pm"], 3), f"{int(r['bestFit'])}/{int(r['m'])}",
                         fmt(r["evalsAtBest"] / 1e6), fmt_thousands(r["totalCpuMs"], 0)])
        add_table(doc, ["μ", "Crossover", "pm", "Fitness", "Aval.@melhor (M)", "CPU (ms)"],
                  rows, [1.2, 2.4, 1.8, 2.2, 3.4, 2.8], font_size=7.8,
                  aligns=["c", "c", "c", "c", "c", "c"])
        add_caption(doc, "Fonte: results/tuning_ga.csv. Ordenado por fitness, avaliações até "
                         "ao melhor e CPU.", space_before=1, space_after=5)


def section_results(doc, data):
    doc.add_heading("6. Resultados", level=1)
    mean, std, nopt = data["mean"], data["std"], data["nopt"]
    g = data["glob"]
    sa, ga = g.loc["sa"], g.loc["ga"]
    ga_uf100 = ", ".join(f"{int(nopt.loc[i, 'ga'])}/30" for i in INSTANCES[3:6])
    ga_uf250 = ", ".join(f"{int(nopt.loc[i, 'ga'])}/30" for i in INSTANCES[6:9])
    m_by_inst = data["final"].groupby("instance")["m"].first()
    sa_other_gaps = [float(m_by_inst[i] - mean.loc[i, "sa"]) for i in INSTANCES[4:]]

    para(doc,
         "A Tabela 3 apresenta a média e o desvio-padrão do melhor fitness das 30 execuções. "
         "O SA foi o único algoritmo que atingiu 430 em todas as execuções em duas das três "
         "instâncias uf100 (uf100-01 e uf100-03) e 1065 em todas as 30 execuções em uf250-01. "
         "Nas restantes, o gap médio do SA variou entre "
         f"{fmt(min(sa_other_gaps))} e {fmt(max(sa_other_gaps))} cláusulas. O GA memético foi "
         f"segundo: 91 em todas as execuções em uf20, médias de "
         f"{fmt(mean.loc[INSTANCES[3:6], 'ga'].min())}–"
         f"{fmt(mean.loc[INSTANCES[3:6], 'ga'].max())} em uf100 e "
         f"{fmt(mean.loc[INSTANCES[6:9], 'ga'].min())}–"
         f"{fmt(mean.loc[INSTANCES[6:9], 'ga'].max())} em uf250. Os algoritmos do trabalho 2 "
         "ficaram claramente abaixo: o "
         f"melhor deles (MSNAHC/MSVNA) tem gap médio de {fmt(g.loc['msnahc','mean_gap'])} e "
         f"{fmt(g.loc['msvna','mean_gap'])} cláusulas, o VNA de "
         f"{fmt(g.loc['vna','mean_gap'])} e o NAHC de {fmt(g.loc['nahc','mean_gap'])}.")

    add_caption(doc, "Tabela 3: melhor fitness (média ± desvio-padrão) ao longo de 30 execuções "
                     "independentes, por instância e algoritmo. A negrito, o melhor valor médio "
                     "de cada linha; as colunas do SA e do GA memético estão realçadas.",
                     keep_with_next=True, space_after=2)
    rows = []
    best_cells = []
    for i, inst in enumerate(INSTANCES):
        vals = {a: mean.loc[inst, a] for a in ALGOS}
        best = max(vals.values())
        row = [inst]
        for j, a in enumerate(ALGOS):
            row.append(f"{fmt(vals[a])} ± {fmt(std.loc[inst, a])}")
            if abs(vals[a] - best) < 1e-9:
                best_cells.append((i, j + 1))
        rows.append(row)
    t = add_table(doc, ["Instância", "NAHC", "MSNAHC", "VNA", "MSVNA", "SA", "GA mem."],
                  rows, [1.9, 2.55, 2.55, 2.55, 2.55, 2.55, 2.55], font_size=7.6)
    for r, c in best_cells:
        bold_cell(t, r + 1, c)
    shade_column(t, 5, "DEEBF7")
    shade_column(t, 6, "E2EFDA")
    add_caption(doc, "Fonte: results/final.csv. Cada linha resume 30 execuções; m = 91, 430 e "
                     "1065 para uf20, uf100 e uf250, respetivamente.", space_before=1, space_after=5)

    para(doc,
         "A Tabela 4 mostra o número de execuções que atingiram o ótimo. O SA atinge 30/30 em "
         "uf20, uf100-01, uf100-03 e uf250-01, 28/30 em uf100-02 e ainda 2–3/30 em uf250-02/03. "
         f"O GA atinge 30/30 em uf20, {ga_uf100} nas três instâncias uf100 (uf100-01, "
         f"uf100-02 e uf100-03, respetivamente) e {ga_uf250} em uf250-01, uf250-02 e "
         "uf250-03. Os algoritmos do trabalho 2 nunca atingem o ótimo em uf250: MSNAHC, MSVNA, "
         "VNA e NAHC ficam todos em 0/30 nas três instâncias. Em uf20, todos exceto o NAHC e o "
         "VNA atingem o ótimo em todas as execuções.")

    add_caption(doc, "Tabela 4: número de execuções (de 30) que atingiram o ótimo m. A negrito, o "
                     "melhor valor de cada linha; as colunas do SA e do GA memético estão "
                     "realçadas.", keep_with_next=True, space_after=2)
    rows = []
    for i, inst in enumerate(INSTANCES):
        vals = [int(nopt.loc[inst, a]) for a in ALGOS]
        mx = max(vals)
        rows.append([inst] + [f"{v}" for v in vals])
    t = add_table(doc, ["Instância", "NAHC", "MSNAHC", "VNA", "MSVNA", "SA", "GA mem."],
                  rows, [2.2, 2.4, 2.4, 2.4, 2.4, 2.4, 2.4], font_size=8)
    for i, inst in enumerate(INSTANCES):
        vals = [int(nopt.loc[inst, a]) for a in ALGOS]
        mx = max(vals)
        for j, v in enumerate(vals):
            if v == mx:
                bold_cell(t, i + 1, j + 1)
    shade_column(t, 5, "DEEBF7")
    shade_column(t, 6, "E2EFDA")
    add_caption(doc, "Fonte: results/final.csv.", space_before=1, space_after=5)

    add_figure(doc, PLOTS / "box_main.png", 17.0,
               "Figura 1: distribuição do melhor fitness nas instâncias uf100 (topo) e uf250 "
               "(base), ao longo de 30 execuções. A linha central é a mediana, o triângulo é a "
               "média, a caixa é o intervalo interquartil e os bigodes vão até 1,5×IQR.")

    para(doc,
         "A Figura 1 confirma a separação: nas uf100, o SA está praticamente colado a 430 e o "
         "GA logo abaixo; nas uf250, o SA e o GA formam um grupo claramente acima do MSNAHC e "
         "do MSVNA, que por sua vez estão acima do VNA e do NAHC. A dispersão do SA é muito "
         f"pequena (desvio-padrão {fmt(std['sa'].min())}–{fmt(std['sa'].max())}), enquanto o "
         "NAHC e o VNA apresentam caixas largas e bigodes longos.")

    sa_best_means = data["evals_best"]["sa"] / 1e6
    sa_max_best = (data["final"][data["final"]["algorithm"] == "sa"]["evalsAtBest"].max()
                   / 1e6)
    para(doc,
         "A Tabela 5 resume o desempenho global. O SA tem o menor gap médio "
         f"({fmt(sa['mean_gap'])} cláusulas; IC 95% [{fmt(sa['gap_ci_low'])}; "
         f"{fmt(sa['gap_ci_high'])}]), o maior número de ótimos ({int(sa['total_opt'])}/270) "
         f"e o melhor rank médio ({fmt(sa['mean_rank'])}); o GA é segundo "
         f"({fmt(ga['mean_gap'])}, {int(ga['total_opt'])}/270, {fmt(ga['mean_rank'])}). O "
         f"MSNAHC e o MSVNA têm ranks {fmt(g.loc['msnahc','mean_rank'])} e "
         f"{fmt(g.loc['msvna','mean_rank'])} e gaps de {fmt(g.loc['msnahc','mean_gap'])} e "
         f"{fmt(g.loc['msvna','mean_gap'])}; o VNA ({fmt(g.loc['vna','mean_rank'])}; "
         f"{fmt(g.loc['vna','mean_gap'])}) e o NAHC ({fmt(g.loc['nahc','mean_rank'])}; "
         f"{fmt(g.loc['nahc','mean_gap'])}) fecham a tabela. Em tempo total, o SA "
         f"({fmt_thousands(sa['mean_cpu'], 0)} ms) e o GA "
         f"({fmt_thousands(ga['mean_cpu'], 0)} ms) são mais rápidos do que o MSNAHC "
         f"({fmt_thousands(g.loc['msnahc','mean_cpu'], 0)} ms) e comparáveis ao MSVNA "
         f"({fmt_thousands(g.loc['msvna','mean_cpu'], 0)} ms); o NAHC e o VNA são mais rápidos, "
         "mas com qualidade muito inferior. Entre os algoritmos competitivos, o GA é o que "
         f"atinge o seu melhor valor mais cedo ({fmt_m(ga['mean_evals_best'] / 1e6)} M "
         "avaliações em média), mas depois estagna; o "
         f"SA continua a melhorar, em média, até {fmt(sa_best_means.loc[INSTANCES[3:]].min())}–"
         f"{fmt(sa_best_means.max())} M avaliações em uf100/uf250 (máximo individual "
         f"{fmt(sa_max_best)} M).")

    add_caption(doc, "Tabela 5: resumo global por algoritmo (médias sobre as 9 instâncias). "
                     "Gap = m − fitness, com IC bootstrap a 95%; rank médio = rank de Friedman; "
                     "uso do orçamento = avaliações totais / 10⁷; AUC = fração média de "
                     "cláusulas satisfeitas nos 100 pontos de controlo. A negrito, os melhores "
                     "valores de qualidade; a AUC mais alta está também realçada.",
                     keep_with_next=True, space_after=2)
    rows = []
    for a in ALGOS:
        gg = data["glob"].loc[a]
        rows.append([
            LABELS[a],
            f"{fmt(gg['mean_gap'])} [{fmt(gg['gap_ci_low'])}; {fmt(gg['gap_ci_high'])}]",
            f"{int(gg['total_opt'])}/270", fmt(gg["mean_rank"]),
            fmt_m(gg["mean_evals_best"] / 1e6),
            fmt_thousands(gg["mean_cpu"], 1),
            fmt(gg["mean_budget_pct"]),
            fmt(gg["auc"], 4),
        ])
    t = add_table(doc,
                  ["Algoritmo", "Gap médio [IC 95%]", "Ótimos/270", "Rank médio",
                   "Aval.@melhor (M)", "CPU total (ms)", "Uso orç. (%)", "AUC"],
                  rows, [2.0, 3.4, 1.5, 1.3, 2.2, 2.4, 1.8, 1.4], font_size=7.8)
    for j in range(1, 4):
        bold_cell(t, 5, j)  # linha do SA: gap, otimos, rank
    best_auc = data["glob"]["auc"].idxmax()
    bold_cell(t, ALGOS.index(best_auc) + 1, 7)
    add_caption(doc, "Fonte: results/summary.csv, results/global_summary.csv e "
                     "results/run_metrics.csv. Tempos numa única thread; a comparação "
                     "principal é feita em avaliações.", space_before=1, space_after=5)

    n_runs = len(data["final"])
    n_bad = int(data["conv_check"]["bad"].sum())
    para(doc,
         f"Nenhuma das {n_runs} execuções excedeu o orçamento de 10⁷ avaliações. A "
         f"consistência das curvas foi verificada executação a execução: o primeiro ponto de "
         f"controlo que atinge o melhor final nunca é anterior a evalsAtBest; o número de "
         f"violações é {n_bad}. A AUC da Tabela 5 usa os 100 pontos de controlo e permite "
         "comparar o comportamento anytime sem depender do valor final.")

    add_figure(doc, PLOTS / "conv_main.png", 17.0,
               "Figura 2: melhor fitness médio ao longo das avaliações (escala logarítmica) em "
               "uf100-01, uf250-01 e uf250-03. A média é calculada sobre as 30 execuções; cada "
               "curva mostra o melhor valor encontrado até cada ponto de controlo.")

    conv = data["conv"]
    ga_250_01_1e6 = curve_at(conv, "uf250-01", "ga", 1_000_000)
    sa_250_01_1e6 = curve_at(conv, "uf250-01", "sa", 1_000_000)
    sa_250_01_3e6 = curve_at(conv, "uf250-01", "sa", 3_000_000)
    ga_250_01_3e6 = curve_at(conv, "uf250-01", "ga", 3_000_000)
    sa_250_01_end = curve_at(conv, "uf250-01", "sa", 10_000_000)
    ga_250_01_end = curve_at(conv, "uf250-01", "ga", 10_000_000)
    ga_250_03_3e6 = curve_at(conv, "uf250-03", "ga", 3_000_000)
    sa_250_03_3e6 = curve_at(conv, "uf250-03", "sa", 3_000_000)
    sa_250_03_end = curve_at(conv, "uf250-03", "sa", 10_000_000)
    ga_250_03_end = curve_at(conv, "uf250-03", "ga", 10_000_000)
    ga_100_01_1e6 = curve_at(conv, "uf100-01", "ga", 1_000_000)
    sa_100_01_best = data["evals_best"].loc["uf100-01", "sa"] / 1e6
    para(doc,
         "A dinâmica é bem visível nos pontos de controlo. Em uf250-01, a 10⁶ avaliações o GA "
         f"está em {fmt(ga_250_01_1e6)} e o SA em {fmt(sa_250_01_1e6)}; a 3×10⁶, o SA sobe "
         f"para {fmt(sa_250_01_3e6)} e o GA está em {fmt(ga_250_01_3e6)}; a 10⁷, o SA atinge "
         f"{fmt(sa_250_01_end)} e o GA fica em {fmt(ga_250_01_end)}. Em uf250-03 o padrão "
         f"repete-se: a 3×10⁶ o GA tem {fmt(ga_250_03_3e6)} contra {fmt(sa_250_03_3e6)} do SA, "
         f"mas termina em {fmt(ga_250_03_end)} contra {fmt(sa_250_03_end)}. O SA paga o custo "
         "de explorar no início e recupera no fim; o GA converge depressa e estagna. Em "
         f"uf100-01, o GA chega a {fmt(ga_100_01_1e6)} em 10⁶ avaliações e aí fica, enquanto o "
         f"SA atinge 430,0 em média aos {fmt(sa_100_01_best)} M de avaliações.")


def section_stats(doc, data):
    doc.add_heading("7. Avaliação estatística", level=1)
    para(doc,
         "Para cada instância aplicou-se o teste de Kruskal-Wallis (6 grupos, 30 observações) "
         "e, quando significativo, o teste de Mann-Whitney para os 15 pares, com correção de "
         "Holm e delta de Cliff como tamanho de efeito. Globalmente, aplicou-se o teste de "
         "Friedman (9 blocos = instâncias, 6 algoritmos) e o teste de Wilcoxon signed-rank para "
         "os pares, também com correção de Holm e rank-biserial. O nível de significância foi "
         "α = 0,05.")
    kw = data["kw"]
    fr = data["friedman"].iloc[0]
    h_min, h_max = float(kw["H"].min()), float(kw["H"].max())
    eps_min, eps_max = float(kw["epsilon2"].min()), float(kw["epsilon2"].max())
    p_max = float(kw["p_value"].max())
    p_claim = "p < 10⁻¹⁸" if p_max < 1e-18 else f"p ≤ {fmt_p(p_max)}"
    g = data["glob"]
    para(doc,
         f"O Kruskal-Wallis rejeitou a hipótese nula em todas as instâncias (H entre "
         f"{fmt(h_min)} e {fmt(h_max)}; {p_claim}), com ε² entre {fmt(eps_min)} e "
         f"{fmt(eps_max)}. O Friedman também rejeitou a hipótese nula (H = {fmt(fr['statistic'])}; "
         f"p = {fmt_p(fr['p_value'])}; W de Kendall = {fmt(fr['kendall_w'], 3)}), com os ranks "
         f"médios da Tabela 5: SA {fmt(g.loc['sa','mean_rank'])}, "
         f"GA {fmt(g.loc['ga','mean_rank'])}, MSNAHC {fmt(g.loc['msnahc','mean_rank'])}, "
         f"MSVNA {fmt(g.loc['msvna','mean_rank'])}, VNA {fmt(g.loc['vna','mean_rank'])} e "
         f"NAHC {fmt(g.loc['nahc','mean_rank'])}. Estes resultados confirmam que os seis "
         "algoritmos não são equivalentes.")

    add_caption(doc, "Tabela 6: teste de Kruskal-Wallis por instância (6 grupos, 30 observações "
                     "por grupo), com ε² como tamanho de efeito. Fonte: results/kruskal.csv.",
                keep_with_next=True, space_after=2)
    rows = [[r["instance"], fmt(r["H"]), fmt_p(r["p_value"]), fmt(r["epsilon2"], 3)]
            for _, r in kw.iterrows()]
    t = add_table(doc, ["Instância", "H", "p", "ε²"], rows, [3.0, 2.3, 2.8, 2.0], font_size=8)
    keep_table_together(t)

    sig_rows = significance_counts(data["mw"])
    sig = {a: (w, tt, l) for a, w, tt, l in sig_rows}
    para(doc,
         "A Tabela 7 quantifica as comparações por instância: para cada par, conta em quantas "
         "das 9 instâncias a diferença é significativa (p Holm ≤ 0,05) e em que sentido. O SA "
         "vence significativamente todos os adversários nas 6 instâncias uf100/uf250; em uf20, "
         "empata com o GA, o MSNAHC e o MSVNA (todos no ótimo) e vence o VNA e o NAHC. O GA "
         "vence significativamente os quatro algoritmos do trabalho 2 nas 6 instâncias "
         "uf100/uf250; em uf20, empata com o MSNAHC e o MSVNA e vence o VNA e o NAHC. O MSNAHC "
         f"e o MSVNA não se distinguem em {sig['MSNAHC vs MSVNA'][1]} das 9 instâncias (o "
         f"MSNAHC vence apenas em uf250-02), mas ambos vencem o VNA e o NAHC em "
         f"{sig['MSNAHC vs VNA'][0]} e {sig['MSNAHC vs NAHC'][0]} instâncias; o VNA é "
         f"significativamente melhor do que o NAHC em {sig['VNA vs NAHC'][0]} instâncias.",
         space_before=4)

    add_caption(doc, "Tabela 7: número de instâncias (de 9) em que o primeiro algoritmo vence, "
                     "empata ou perde, com base no Mann-Whitney por instância e Holm "
                     "(α = 0,05). A negrito, as vitórias do SA e do GA memético.",
                     keep_with_next=True, space_after=2)
    rows = sig_rows
    t = add_table(doc, ["Comparação", "Vence", "Empate / n.s.", "Perde"],
                  [[a, str(w), str(tt), str(l)] for a, w, tt, l in rows],
                  [5.2, 1.8, 2.4, 1.8], font_size=7.8)
    for i, (a, w, tt, l) in enumerate(rows):
        if a.startswith("SA vs") or a.startswith("GA vs"):
            bold_cell(t, i + 1, 1)
    keep_table_together(t)
    add_caption(doc, "Fonte: results/mannwhitney.csv. 'n.s.' = não significativo após Holm.",
                space_before=1, space_after=5)

    eff_ga = effect_for(data["effects"], "sa", "ga")
    eff_ms = [effect_for(data["effects"], "sa", b) for b in ("msnahc", "msvna")]
    eff_old = [effect_for(data["effects"], "sa", b) for b in ("vna", "nahc")]
    def signed(x):
        return f"{x:+.2f}".replace(".", ",")
    med_ms = [e["median_instance_delta"] for e in eff_ms]
    med_p2 = [eff_old[0]["median_instance_delta"], eff_old[1]["median_instance_delta"]]
    med_p2_txt = (f"{signed(med_p2[0])}" if abs(med_p2[0] - med_p2[1]) < 1e-9
                  else f"{signed(min(med_p2))} a {signed(max(med_p2))}")
    med_ms_txt = (f"{signed(med_ms[0])}" if abs(med_ms[0] - med_ms[1]) < 1e-9
                  else f"{signed(min(med_ms))} a {signed(max(med_ms))}")
    txt = (
        "A Tabela 8 quantifica a magnitude das diferenças. Quando se agrupam as 270 "
        "execuções, o δ de Cliff do SA é "
        f"{signed(eff_old[0]['pooled_cliffs_delta'])} contra o VNA e "
        f"{signed(eff_old[1]['pooled_cliffs_delta'])} contra o NAHC, "
        f"{signed(min(e['pooled_cliffs_delta'] for e in eff_ms))} a "
        f"{signed(max(e['pooled_cliffs_delta'] for e in eff_ms))} contra o MSNAHC/MSVNA e "
        f"{signed(eff_ga['pooled_cliffs_delta'])} contra o GA. Estes valores agrupados são "
        "atenuados pelos empates de uf20, onde as execuções que atingem o ótimo contribuem "
        "com δ = 0. A mediana por instância é "
        f"{med_p2_txt} contra o VNA e o NAHC, {med_ms_txt} contra o MSNAHC/MSVNA e "
        f"{signed(eff_ga['median_instance_delta'])} contra o GA. Nas seis instâncias "
        "decisivas (uf100/uf250), o δ do SA contra o GA varia entre "
        f"{fmt(eff_ga['min_nonzero_delta'])} e {fmt(eff_ga['max_nonzero_delta'])}, e contra "
        "os quatro algoritmos do P2 entre "
        f"{fmt(min(e['min_nonzero_delta'] for e in eff_ms + eff_old))} e "
        f"{fmt(max(e['max_nonzero_delta'] for e in eff_ms + eff_old))}. As diferenças são, "
        "por isso, grandes precisamente nas instâncias que separam os algoritmos."
    )
    para(doc, txt)

    add_caption(doc, "Tabela 8: tamanho de efeito do SA face a cada adversário. δ agrupado usa "
                     "as 270 execuções; a mediana e o intervalo são calculados sobre as 9 "
                     "instâncias (excluindo δ = 0 no intervalo não nulo). δ > 0 favorece o SA.",
                     keep_with_next=True, space_after=2)
    rows = []
    for b in ["ga", "msnahc", "msvna", "vna", "nahc"]:
        e = effect_for(data["effects"], "sa", b)
        if abs(e["min_nonzero_delta"] - e["max_nonzero_delta"]) < 1e-12:
            rng = fmt(e["min_nonzero_delta"])
        else:
            rng = f"{fmt(e['min_nonzero_delta'])}–{fmt(e['max_nonzero_delta'])}"
        rows.append([f"SA vs {LABELS[b]}", f"{e['pooled_cliffs_delta']:+.2f}".replace(".", ","),
                     f"{e['median_instance_delta']:+.2f}".replace(".", ","), rng])
    add_table(doc, ["Comparação", "δ agrupado", "δ mediano", "δ não nulo (min–max)"],
              rows, [3.6, 2.2, 2.2, 3.6], font_size=8,
              aligns=["l", "c", "c", "c"])
    add_caption(doc, "Fonte: results/effect_sizes.csv.", space_before=1, space_after=5)

    wx = data["wilcoxon"]
    sa_counts = {}
    for b in ["ga", "msnahc", "msvna", "vna", "nahc"]:
        dif = data["mean"]["sa"] - data["mean"][b]
        sa_counts[b] = (int((dif > 0).sum()), int((dif == 0).sum()), int((dif < 0).sum()))
    no_pair_holm = bool((wx["p_holm"] > 0.05).all())
    raw_sa = {}
    for b in ["ga", "msnahc", "msvna", "vna", "nahc"]:
        row = wx[((wx["a"] == "sa") & (wx["b"] == b)) |
                 ((wx["a"] == b) & (wx["b"] == "sa"))].iloc[0]
        raw_sa[b] = float(row["p_raw"])
    para(doc,
         "A Tabela 9 apresenta o teste de Wilcoxon sobre as médias por instância. O SA nunca "
         "foi pior do que qualquer adversário (rank-biserial = +1 em todas as comparações): "
         f"venceu o VNA e o NAHC em {sa_counts['vna'][0]}/9 e {sa_counts['nahc'][0]}/9 "
         f"instâncias, e o GA, o MSNAHC e o MSVNA em {sa_counts['ga'][0]}/9, "
         f"{sa_counts['msnahc'][0]}/9 e {sa_counts['msvna'][0]}/9, com "
         f"{sa_counts['ga'][1]} empates. "
         + ("Ainda assim, nenhum par atinge 0,05 depois de Holm. " if no_pair_holm else
            "Alguns pares sobrevivem a Holm. ") +
         "Com N = 9 blocos, o menor p bicaudal possível é 0,0039 e a correção de Holm para 15 "
         "comparações exige p < 0,0033; quando há empates, o teste descarta os zeros e reduz N "
         "para 6, pelo que o mínimo sobe para 0,031. O teste global tem, por isso, pouca "
         "potência. Este resultado não contraria os testes por instância: é uma limitação do "
         "número de instâncias, não evidência de equivalência. Sem correção de Holm, o SA vs "
         f"GA e o SA vs MSNAHC/MSVNA têm p = {fmt_p(max(raw_sa['ga'], raw_sa['msnahc'], raw_sa['msvna']))}, "
         f"e o SA vs NAHC/VNA tem p = {fmt_p(min(raw_sa['nahc'], raw_sa['vna']))}. Os testes "
         "por instância, com 30 observações por grupo, são a evidência mais granular e são "
         "consistentes com o Friedman.")

    add_caption(doc, "Tabela 9: teste de Wilcoxon signed-rank sobre as médias por instância "
                     "(9 blocos), com correção de Holm. r = rank-biserial (positivo favorece o "
                     "primeiro algoritmo).", keep_with_next=True, space_after=2)
    wx = data["wilcoxon"]
    order = [("sa", "ga"), ("sa", "msnahc"), ("sa", "msvna"), ("sa", "vna"), ("sa", "nahc"),
             ("ga", "msnahc"), ("ga", "msvna"), ("ga", "vna"), ("ga", "nahc"),
             ("msnahc", "msvna"), ("msnahc", "vna"), ("msnahc", "nahc"),
             ("msvna", "vna"), ("msvna", "nahc"), ("vna", "nahc")]
    rows = []
    for a, b in order:
        row = wx[((wx["a"] == a) & (wx["b"] == b)) | ((wx["a"] == b) & (wx["b"] == a))].iloc[0]
        r = row["rank_biserial"]
        if row["a"] != a:
            r = -r
        rows.append([f"{LABELS[a]} vs {LABELS[b]}", fmt(row["statistic"], 1),
                     fmt_p(row["p_raw"]), fmt_p(row["p_holm"]), f"{r:+.2f}".replace(".", ",")])
    t = add_table(doc, ["Par", "W", "p (bruto)", "p (Holm)", "r"], rows,
                  [4.8, 1.8, 2.4, 2.4, 1.8], font_size=7.8)
    keep_table_together(t)
    add_caption(doc, "Fonte: results/wilcoxon.csv.", space_before=1, space_after=5)


def section_ablation(doc, abl):
    doc.add_heading("8. Ablação: GA puro versus GA memético", level=1)
    if abl is None or abl.empty:
        para(doc, "A ablação não foi executada.", italic=True)
        return
    para(doc,
         "Para isolar o contributo da procura local, comparou-se o GA puro (sem NAHC) com o GA "
         "memético (com NAHC em cada descendente), com o mesmo orçamento de 10⁶ avaliações, 30 "
         "execuções por instância e os mesmos operadores genéticos. As instâncias foram "
         "uf100-01, uf250-01 e uf250-03. A Tabela 10 mostra os resultados.")
    add_caption(doc, "Tabela 10: ablação do GA puro versus GA memético (10⁶ avaliações, 30 "
                     "execuções por instância).", keep_with_next=True, space_after=2)
    rows = []
    for _, r in abl.iterrows():
        rows.append([r["instance"],
                     f"{fmt(r['pure_mean'])} ± {fmt(r['pure_std'])}",
                     f"{fmt(r['mem_mean'])} ± {fmt(r['mem_std'])}",
                     f"{int(r['pure_opt'])}/30", f"{int(r['mem_opt'])}/30",
                     fmt_thousands(r["pure_cpu"], 0), fmt_thousands(r["mem_cpu"], 0)])
    t = add_table(doc,
                  ["Instância", "GA puro", "GA memético", "Ótimos puro", "Ótimos mem.",
                   "CPU puro (ms)", "CPU mem. (ms)"],
                  rows, [2.0, 3.3, 3.3, 1.9, 1.9, 2.4, 2.4], font_size=7.6)
    for i in range(len(rows)):
        bold_cell(t, i + 1, 2)
    keep_table_together(t)
    add_caption(doc, "Fonte: results/ablation_pure.csv e results/ablation_memetic.csv.",
                space_before=1, space_after=5)
    pure_opt = int(abl["pure_opt"].sum())
    mem_opt = int(abl["mem_opt"].sum())
    ratios = (abl["pure_cpu"] / abl["mem_cpu"]).to_numpy()
    diffs = (abl["mem_mean"] - abl["pure_mean"]).to_numpy()
    para(doc,
         f"O GA puro fica abaixo do memético em todas as instâncias e atinge "
         f"{pure_opt}/90 ótimos, contra {mem_opt}/90 do memético. A diferença de qualidade "
         f"é de {fmt(diffs.min())}–{fmt(diffs.max())} cláusulas, sendo maior nas duas "
         "instâncias uf250. O GA puro é também muito mais lento "
         f"({fmt(ratios.min(), 0)}–{fmt(ratios.max(), 0)}× nesta ablação): ambos usam "
         "reposição incremental, mas os descendentes do GA puro estão muito afastados da "
         "atribuição corrente, pelo que cada avaliação repõe cerca de n/2 bits; no memético, "
         "a procura local consome o orçamento em flips simples e, em uf100-01, termina cedo "
         "ao atingir o ótimo. O tempo mistura, por isso, custo por avaliação e número de "
         "avaliações efetivamente realizadas; a ablação confirma que o desempenho do GA "
         "memético se deve sobretudo à procura local.")


def section_discussion(doc, data):
    doc.add_heading("9. Discussão", level=1)
    g = data["glob"]
    sa, ga = g.loc["sa"], g.loc["ga"]
    mean = data["mean"]
    sa_gap_250 = [float(data["final"].groupby("instance")["m"].first()[i] - mean.loc[i, "sa"])
                  for i in INSTANCES[6:]]
    p2_gap_250 = (mean.loc[INSTANCES[6:], "sa"] - mean.loc[INSTANCES[6:], "msnahc"]).mean()
    para(doc,
         "O SA foi o melhor algoritmo em qualidade, robustez e número de ótimos. A explicação "
         "está na combinação de três fatores: a vizinhança de 1 bit é barata e adequada ao "
         "MAXSAT; a aceitação de Metropolis permite abandonar ótimos locais no início; e o "
         "arrefecimento lento, com 10n avaliações por patamar, dá tempo para a procura "
         "equilibrar em cada temperatura. O resultado mais notável é uf250-01, onde o SA atinge "
         "1065 em todas as 30 execuções; em uf250-02/03 fica a "
         f"{fmt(min(sa_gap_250))}–{fmt(max(sa_gap_250))} cláusulas do ótimo. O SA também é "
         f"competitivo em tempo: {fmt_thousands(sa['mean_cpu'], 0)} ms em média, contra "
         f"{fmt_thousands(g.loc['msnahc','mean_cpu'], 0)} ms do MSNAHC, com qualidade muito "
         "superior.")
    para(doc,
         "O GA memético foi segundo. A procura local dá-lhe uma convergência inicial muito "
         "rápida — atinge o seu melhor valor cedo, em média — mas depois estagna; a partir de "
         "cerca de 1 M avaliações, as curvas da Figura 2 ficam quase planas. O padrão é "
         "consistente com perda de diversidade da população, embora essa perda não tenha sido "
         "medida diretamente. Em uf250, o GA comporta-se como um multistart NAHC com "
         "recombinação: é melhor do que o MSNAHC e o MSVNA, mas raramente chega a 1065. O "
         "crossover uniforme e a mutação pm = 1/n preservam alguma diversidade, mas não "
         "suficiente para explorar as bacias mais profundas nas 10⁷ avaliações.")
    para(doc,
         "Os algoritmos do trabalho 2 confirmam a hierarquia esperada. O MSNAHC e o MSVNA são "
         "os melhores do lote, mas reiniciam sempre de uma solução aleatória e desperdiçam "
         "avaliações; o VNA explora vizinhanças de 2 e 3 bits, que são caras e não compensam; o "
         "NAHC é o mais fraco. O SA melhora o melhor valor médio do trabalho 2 em uf250 em "
         f"cerca de {fmt(p2_gap_250)} cláusulas, uma diferença grande para instâncias deste "
         "tamanho.")
    para(doc,
         "Em termos de compromisso qualidade/tempo, o SA é Pareto-dominante face ao MSNAHC e ao "
         "MSVNA: tem melhor qualidade, menos tempo e menos avaliações totais. O GA tem melhor "
         "qualidade e é mais rápido do que o MSNAHC, mas usa mais avaliações do que o SA e o "
         "seu tempo é semelhante ao do MSVNA; não é, por isso, Pareto-dominante face a este "
         "último. O NAHC e o VNA são mais rápidos, mas a diferença de qualidade é demasiado "
         "grande para os tornar competitivos. A comparação principal é feita em avaliações, "
         "como pede o enunciado; os tempos dependem da implementação e favorecem os métodos "
         "que fazem poucos flips por avaliação (SA, NAHC e GA memético) face ao GA puro, cujos "
         "descendentes obrigam a repor muitos bits de cada vez.")
    doc.add_heading("9.1 Ameaças à validade", level=2)
    bullet(doc,
           " o fitness é o número de cláusulas satisfeitas e o orçamento é em avaliações da "
           "função objetivo; ambas são as métricas pedidas. Os tempos dependem da implementação "
           "e da máquina, pelo que não são usados como critério principal.",
           bold_prefix="Validade de constructo:")
    bullet(doc,
           " os seeds iniciais são comuns a todos os algoritmos, mas cada algoritmo consome o "
           "gerador de números aleatórios de forma diferente; as trajetórias não são "
           "emparelhadas e os testes tratam os grupos como independentes. A avaliação "
           "incremental foi validada por um autoteste que compara fit, cnt, delta e flip com "
           "uma avaliação completa em todas as instâncias (270 reposições de atribuição e "
           "5550 flips).",
           bold_prefix="Validade interna:")
    bullet(doc,
           " as conclusões referem-se a nove instâncias uf* satisfazíveis com n ≤ 250; não "
           "devem ser extrapoladas sem validação para instâncias maiores, insatisfazíveis ou "
           "de outras famílias. O tuning foi feito num subconjunto de instâncias e com "
           "orçamentos reduzidos, pelo que pode haver sobreajuste.",
           bold_prefix="Validade externa:")
    bullet(doc,
           " usaram-se testes não paramétricos adequados a distribuições discretas, correção "
           "de Holm para comparações múltiplas, tamanhos de efeito e intervalos de confiança "
           "bootstrap. A baixa potência do Wilcoxon com 9 blocos foi explicitamente discutida; "
           "as conclusões assentam também nos testes por instância. Os tempos foram medidos "
           "numa única máquina e numa única thread, com ruído de JIT e de sistema.",
           bold_prefix="Validade de conclusão:")


def code_block(doc, lines):
    t = doc.add_table(rows=1, cols=1)
    t.alignment = 1  # centrado
    set_table_borders(t, color="D0D0D0", size=4)
    cell = t.rows[0].cells[0]
    shade_cell(cell, "F5F5F5")
    cell.width = Cm(16.6)
    for i, line in enumerate(lines):
        p = cell.paragraphs[0] if i == 0 else cell.add_paragraph()
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(line)
        r.font.name = "Consolas"
        r.font.size = Pt(7.2)


def section_reproducibility(doc):
    doc.add_heading("10. Reprodutibilidade", level=1)
    para(doc,
         "O código-fonte está em src/ (Java 17) e as instâncias em instances/. A compilação e "
         "a execução completa do estudo são:")
    code_block(doc, [
        "javac -encoding UTF-8 -d out src/*.java",
        "java -cp out Main selftest --dir instances",
        "java -cp out Main all --dir instances --runs 30 --evals 10000000 --warmup 1 \\",
        "  --sa-t0 2.0 --sa-tf 0.01 --sa-len-n 10 \\",
        "  --ga-pop 100 --ga-xover uniform --ga-pc 0.9 --ga-pm 0 --ga-tour 2 \\",
        "  --ga-elite 1 --ga-local 1 --out results/final.csv --conv results/final_conv.csv",
        "python scripts/analyze.py",
    ])
    para(doc,
         "O comando de autoteste verifica a avaliação incremental em todas as instâncias. O "
         "script scripts/reproduce.ps1 executa a compilação, o autoteste, a experiência final, "
         "a ablação, a análise, as figuras e a conversão para PDF; as dependências Python "
         "estão em scripts/requirements.txt. A ablação usa --ga-local 0 e --ga-local 1, com "
         "--evals 1000000 --runs 30 --instances uf100-01,uf250-01,uf250-03. Os seeds são "
         "12345 + r (r = 0, …, 29) e o aquecimento usa 987654.", space_before=3)


def section_conclusion(doc, data):
    doc.add_heading("11. Conclusão", level=1)
    g = data["glob"]
    sa, ga = g.loc["sa"], g.loc["ga"]
    para(doc,
         "O SA e o GA memético cumpriram o objetivo do trabalho 3 e superaram claramente os "
         "quatro algoritmos do trabalho 2 nas instâncias uf100 e uf250. O SA foi o melhor "
         f"algoritmo: {int(sa['total_opt'])}/270 ótimos, gap médio de {fmt(sa['mean_gap'])} "
         f"cláusulas e rank médio {fmt(sa['mean_rank'])}, com 30/30 ótimos em uf20, uf100-01, "
         "uf100-03 e uf250-01. O GA memético foi segundo "
         f"({int(ga['total_opt'])}/270, gap {fmt(ga['mean_gap'])}, rank "
         f"{fmt(ga['mean_rank'])}) e, entre os algoritmos competitivos, é o que atinge o "
         "melhor valor mais cedo. Em uf20, o SA, "
         "o GA, o MSNAHC e o MSVNA empatam no ótimo; nas restantes, o SA é o único algoritmo "
         "significativamente no topo. A correção do limite de avaliações do VNA/MSVNA não "
         "alterou as conclusões: o gap médio do MSVNA passou de 3,83 para "
         f"{fmt(g.loc['msvna','mean_gap'])} e nenhum ótimo foi perdido; todas as execuções "
         "respeitam agora o orçamento de 10⁷ avaliações.")
    para(doc,
         "A ablação mostrou que a procura local é essencial: o GA puro é pior e muito mais "
         "lento do que o GA memético. Como trabalho futuro, faz sentido explorar arrefecimentos "
         "adaptativos, métodos híbridos com tabu ou ILS, portfólios paralelos e instâncias "
         "maiores e insatisfazíveis, para testar a generalidade das conclusões.")


def section_refs(doc):
    doc.add_heading("Referências", level=1)
    refs = [
        "F. Lobo. Metaheurísticas, 2026/2027 — diapositivos das aulas (T05–06: simulated "
        "annealing, tabu search e ILS; T10–12: algoritmos genéticos; T15: avaliação de "
        "desempenho). Universidade do Algarve.",
        "S. Kirkpatrick, C. D. Gelatt e M. P. Vecchi. Optimization by simulated annealing. "
        "Science, 220(4598):671–680, 1983.",
        "D. E. Goldberg. Genetic Algorithms in Search, Optimization, and Machine Learning. "
        "Addison-Wesley, 1989.",
        "J. H. Holland. Adaptation in Natural and Artificial Systems. University of Michigan "
        "Press, 1975.",
        "P. Moscato. On evolution, search, optimization, genetic algorithms and martial arts: "
        "towards memetic algorithms. Caltech C3P Report 826, 1989.",
        "H. H. Hoos e T. Stützle. Stochastic Local Search: Foundations and Applications. "
        "Morgan Kaufmann, 2004.",
        "H. H. Hoos e T. Stützle. SATLIB: An online resource for research on SAT. In "
        "I. Gent et al., editors, SAT 2000, pages 283–292. IOS Press, 2000.",
        "M. Friedman. The use of ranks to avoid the assumption of normality implicit in the "
        "analysis of variance. Journal of the American Statistical Association, 32(200):675–701, 1937.",
        "W. H. Kruskal e W. A. Wallis. Use of ranks in one-criterion variance analysis. "
        "Journal of the American Statistical Association, 47(260):583–621, 1952.",
        "H. B. Mann e D. R. Whitney. On a test of whether one of two random variables is "
        "stochastically larger than the other. Annals of Mathematical Statistics, "
        "18(1):50–60, 1947.",
        "F. Wilcoxon. Individual comparisons by ranking methods. Biometrics Bulletin, "
        "1(6):80–83, 1945.",
        "S. Holm. A simple sequentially rejective multiple test procedure. Scandinavian "
        "Journal of Statistics, 6(2):65–70, 1979.",
        "N. Cliff. Dominance statistics: ordinal analyses to answer ordinal questions. "
        "Psychological Bulletin, 114(3):494–509, 1993.",
        "B. Efron. Bootstrap methods: another look at the jackknife. Annals of Statistics, "
        "7(1):1–26, 1979.",
    ]
    for i, ref in enumerate(refs, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Cm(0.55)
        p.paragraph_format.first_line_indent = Cm(-0.55)
        p.paragraph_format.space_after = Pt(1.5)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(f"[{i}] ")
        r.font.size = Pt(8.2)
        r.bold = True
        r = p.add_run(ref)
        r.font.size = Pt(8.2)


# --------------------------------------------------------------------------
# main
# --------------------------------------------------------------------------

def main():
    data = load_data()
    sa_tune = load_sa_tuning()
    ga_tune = load_tuning_ga()
    abl = load_ablation()

    doc = setup_document()
    add_header(doc, "Metaheurísticas 2026/2027 · Trabalho 3")
    add_footer(doc, "Rodrigo Guerreiro · Dinis Custódio")

    title_block(doc)
    abstract(doc, data)
    section_intro(doc)
    section_protocol(doc)
    section_sa(doc)
    section_ga(doc)
    section_tuning(doc, sa_tune, ga_tune)
    section_results(doc, data)
    section_stats(doc, data)
    section_ablation(doc, abl)
    section_discussion(doc, data)
    section_reproducibility(doc)
    section_conclusion(doc, data)
    section_refs(doc)

    out = OUT_DIR / "Report.docx"
    doc.save(out)
    print(out)


if __name__ == "__main__":
    main()
