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
    return dict(summary=summary, mean=mean, std=std, nopt=nopt,
                evals_best=evals_best, cpu_best=cpu_best,
                glob=global_summary, kw=kw, mw=mw, friedman=friedman,
                wilcoxon=wilcoxon)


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
    r = p.add_run("4 de dezembro de 2026")
    r.font.size = Pt(9)
    r.font.color.rgb = CINZA
    bottom_border(p, color="1F3864", size=6, space=3)


def abstract(doc):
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
        "independentes e um orçamento de 10 milhões de avaliações por execução, no mesmo "
        "harness e com os mesmos seeds. O SA obteve a melhor qualidade global (213/270 ótimos, gap médio de "
        "0,23 cláusulas e rank médio 1,50), seguido do GA memético (127/270, gap 0,88, rank "
        "2,17). Nas instâncias uf100 e uf250, ambos superam significativamente os quatro "
        "algoritmos do trabalho 2. A ablação mostra que a procura local é decisiva: sem ela, "
        "o GA estagna e é muito mais lento."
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
         "de avaliação de desempenho. Escolheram-se o SA (T05–06) e um GA memético (T10–12). "
         "O SA é um método de trajetória que aceita movimentos de piora com probabilidade "
         "controlada pela temperatura, o que lhe permite escapar a ótimos locais; o GA é uma "
         "metaheurística populacional, cumprindo o requisito multi-estado, e a hibridização "
         "com a procura local NAHC do trabalho 2 transforma-o num método memético, adequado "
         "a paisagens rugged como o MAXSAT. São, portanto, duas metaheurísticas de conceitos "
         "diferentes — uma de estado único, outra populacional — como pede o enunciado.")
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
         "reavaliar a fórmula completa. Esta otimização assume que nenhuma cláusula contém a "
         "mesma variável mais do que uma vez, o que se verifica nas instâncias uf*.")
    para(doc,
         "A complexidade de uma avaliação é O(ocorrências da variável invertida) para um flip "
         "e O(total de literais) para uma avaliação de raiz; a memória é O(n + total de "
         "literais). O SA realiza B avaliações; o GA realiza B avaliações mais o custo O(μ) por "
         "geração de seleção, elitismo e cópia. Com B = 10⁷, o custo de avaliação domina. O GA "
         "puro é penalizado por avaliar cada descendente de raiz, enquanto o SA, o NAHC e o GA "
         "memético usam flips incrementais.")
    para(doc,
         "Cada execução tem um orçamento de 10⁷ avaliações da função objetivo; qualquer "
         "atribuição candidata avaliada conta como uma avaliação, incluindo cada passo da "
         "procura local. O NAHC e o VNA terminam no primeiro ótimo local e, por isso, usam "
         "menos do que o orçamento; o MSNAHC, o MSVNA, o SA e o GA usam o orçamento completo, "
         "exceto quando atingem m. Nas variantes multistart, um novo reinício só é iniciado "
         "enquanto o orçamento ainda não foi esgotado; a procura local em curso conclui-se "
         "sempre, pelo que uma execução pode exceder os 10⁷ avaliações apenas para terminar a "
         "última iteração — nunca é iniciada uma nova iteração depois de ultrapassar o "
         "orçamento. Usaram-se 30 execuções independentes por algoritmo e instância, com "
         "seeds 12345 + r (r = 0, …, 29). Antes das execuções contabilizadas fez-se uma execução "
         "de aquecimento (seed 987654), não incluída nos resultados, para estabilizar a JVM. "
         "Os quatro algoritmos do trabalho 2 foram reexecutados com exatamente o mesmo protocolo.")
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
         "variável v ao acaso e calcula d = f(x′) − f(x), em que x′ difere de x apenas no bit v. "
         "Se d ≥ 0, aceita o movimento; se d < 0, aceita-o com probabilidade exp(d/T), onde T é "
         "a temperatura corrente (critério de Metropolis para maximização). O vizinho é sempre "
         "de distância de Hamming 1, pelo que cada passo é uma inversão de um bit.")
    para(doc,
         "A temperatura decresce geometricamente, T ← αT, a cada L avaliações. O número de "
         "patamares é B/L e escolhe-se α = (Tf/T0)^(L/B), de modo que a temperatura atinja Tf "
         "exatamente no fim do orçamento B; o arrefecimento acompanha, assim, o orçamento "
         "disponível. A procura termina quando atinge o ótimo m ou esgota B. Não há reinícios: "
         "o método é de estado único e a diversificação vem da aceitação estocástica.")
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


def section_tuning(doc, sa_tune):
    doc.add_heading("5. Tuning de parâmetros", level=1)
    para(doc,
         "O tuning foi feito em duas fases, com orçamentos reduzidos para limitar o custo e "
         "evitar sobreajuste; os valores escolhidos foram depois validados nas 30 execuções "
         "completas. Para o SA, testaram-se T0 ∈ {0,5; 1; 2; 4} e L ∈ {1; 10n}, com Tf = 0,01, "
         "em uf100-01, uf250-01 e uf250-03 (3 execuções por instância, 10⁷ avaliações). A "
         "Tabela 1 resume o piloto. Todas as configurações atingem 430 em uf100-01 e 1065 em "
         "uf250-01; as diferenças concentram-se em uf250-03. T0 = 2,0 e L = 10n obtiveram a "
         "melhor média (1064,33 em uf250-03) e 7/9 ótimos, com um custo ainda moderado. T0 = 4 "
         "arrefece demasiado devagar e T0 = 0,5 converge prematuramente; adotou-se T0 = 2,0 e "
         "L = 10n por equilibrar diversificação e convergência.")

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
         "0,02; 0,04} — mostrou que pm ≥ 0,02 degrada substancialmente a qualidade (até cerca "
         "de 70 cláusulas), enquanto pm ≈ 1/n e crossover uniforme produzem os melhores "
         "resultados (1061); populações de 100 e 200 empatam, pelo que se escolheu 100 por "
         "custo. Numa segunda fase, com o GA memético a 10⁷ avaliações e 5 execuções por "
         "instância em uf100-01, uf100-02 e uf250-03, compararam-se variantes de pc, torneio, "
         "elitismo e população; as diferenças foram inferiores a 0,3 cláusulas e adotou-se a "
         "configuração base (pc = 0,9, torneio 2, elitismo 1, pm = 1/n), mais simples e menos "
         "suscetível de sobreajuste. A configuração final é: SA com T0 = 2,0, Tf = 0,01 e "
         "L = 10n; GA com μ = 100, torneio 2, pc = 0,9 uniforme, pm = 1/n, elitismo 1 e NAHC "
         "em cada descendente.")


def section_results(doc, data):
    doc.add_heading("6. Resultados", level=1)
    mean, std, nopt = data["mean"], data["std"], data["nopt"]

    para(doc,
         "A Tabela 2 apresenta a média e o desvio-padrão do melhor fitness das 30 execuções. "
         "O SA foi o único algoritmo que atingiu 430 em todas as execuções em duas das três "
         "instâncias uf100 (uf100-01 e uf100-03) e 1065 em todas as 30 execuções em uf250-01. "
         "Em uf100-02, uf250-02 e uf250-03 ficou a 0,07, 0,93 e 1,03 cláusulas do ótimo, em "
         "média. O GA memético foi segundo: 91 em todas as execuções em uf20, 429,0–429,7 em "
         "uf100 e 1062,0–1063,5 em uf250. Os algoritmos do trabalho 2 ficaram claramente "
         "abaixo: o melhor deles (MSNAHC/MSVNA) tem gap médio de cerca de 3,8 cláusulas, o VNA "
         "de 6,4 e o NAHC de 13,2.")

    add_caption(doc, "Tabela 2: melhor fitness (média ± desvio-padrão) ao longo de 30 execuções "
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
         "A Tabela 3 mostra o número de execuções que atingiram o ótimo. O SA atinge 30/30 em "
         "uf20, uf100-01, uf100-03 e uf250-01, 28/30 em uf100-02 e ainda 2–3/30 em uf250-02/03. "
         "O GA atinge 30/30 em uf20, 11–24/30 em uf100 e apenas 0–1/30 em uf250. Os algoritmos "
         "do trabalho 2 nunca atingem o ótimo em uf250: MSNAHC, MSVNA, VNA e NAHC ficam todos "
         "em 0/30 nas três instâncias. Em uf20, todos exceto o NAHC e o VNA atingem o ótimo em "
         "todas as execuções.")

    add_caption(doc, "Tabela 3: número de execuções (de 30) que atingiram o ótimo m. A negrito, o "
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
         "pequena (desvio-padrão 0,00–0,49), enquanto o NAHC e o VNA apresentam caixas largas "
         "e bigodes longos.")

    para(doc,
         "A Tabela 4 resume o desempenho global. O SA tem o menor gap médio (0,23 cláusulas), "
         "o maior número de ótimos (213/270) e o melhor rank médio (1,50); o GA é segundo "
         "(0,88, 127/270, 2,17). O MSNAHC e o MSVNA têm ranks 3,06 e 3,28 e gaps de 3,76 e "
         "3,83; o VNA (5,00; 6,43) e o NAHC (6,00; 13,25) fecham a tabela. Em tempo total, o "
         "SA (731 ms) e o GA (928 ms) são comparáveis ao MSVNA (929 ms) e mais rápidos do que "
         "o MSNAHC (2228 ms); o NAHC (155 ms) e o VNA (201 ms) são mais rápidos, mas com "
         "qualidade muito inferior. O GA é o que atinge o seu melhor valor mais cedo (0,58 M "
         "avaliações em média, 134 ms), mas depois estagna; o SA continua a melhorar até cerca "
         "de 2,5–4 M avaliações.")

    add_caption(doc, "Tabela 4: resumo global por algoritmo (médias sobre as 9 instâncias). "
                     "Gap = m − fitness; rank médio = rank de Friedman; avaliações e CPU até ao "
                     "melhor valor. A negrito, os melhores valores de qualidade e o menor número "
                     "de avaliações até ao melhor valor.", keep_with_next=True, space_after=2)
    rows = []
    for a in ALGOS:
        g = data["glob"].loc[a]
        rows.append([LABELS[a], fmt(g["mean_fit"]), fmt(g["mean_gap"]),
                     f"{int(g['total_opt'])}/270", fmt(g["mean_rank"]),
                     fmt_m(g["mean_evals_best"] / 1e6), fmt_thousands(g["mean_cpu"], 1)])
    t = add_table(doc,
                  ["Algoritmo", "Fitness médio", "Gap médio", "Ótimos/270", "Rank médio",
                   "Aval.@melhor (M)", "CPU total (ms)"],
                  rows, [2.4, 2.5, 2.0, 2.0, 1.9, 2.8, 3.0], font_size=8)
    for j in range(1, 5):
        bold_cell(t, 5, j)  # linha do SA
    bold_cell(t, 6, 5)      # GA, avaliações ate ao melhor
    add_caption(doc, "Fonte: results/summary.csv e results/global_summary.csv. Tempos numa "
                     "única thread; a comparação principal é feita em avaliações.", space_before=1, space_after=5)

    add_figure(doc, PLOTS / "conv_main.png", 17.0,
               "Figura 2: melhor fitness médio ao longo das avaliações (escala logarítmica) em "
               "uf100-01, uf250-01 e uf250-03. A média é calculada sobre as 30 execuções; cada "
               "curva mostra o melhor valor encontrado até cada ponto de controlo.")

    para(doc,
         "A dinâmica é bem visível nos pontos de controlo. Em uf250-01, a 10⁵ avaliações o GA "
         "está em 1051,1 e o SA em 1015,1; a 10⁶, o GA está em 1063,2 e o SA em 1030,9; a "
         "3×10⁶, o SA sobe para 1060,6 e o GA estagna em 1063,5; a 10⁷, o SA atinge 1065,0 e o "
         "GA fica em 1063,5. Em uf250-03 o padrão repete-se: o GA lidera até cerca de 3×10⁶ "
         "(1061,9 contra 1058,7), mas o SA termina em 1064,0 contra 1062,0. O SA paga o custo "
         "de explorar no início e recupera no fim; o GA converge depressa e estagna. Em "
         "uf100-01, o GA chega a 429,3 em 10⁶ avaliações e aí fica, enquanto o SA só atinge "
         "430,0 no fim do orçamento.")


def section_stats(doc, data):
    doc.add_heading("7. Avaliação estatística", level=1)
    para(doc,
         "Para cada instância aplicou-se o teste de Kruskal-Wallis (6 grupos, 30 observações) "
         "e, quando significativo, o teste de Mann-Whitney para os 15 pares, com correção de "
         "Holm e delta de Cliff como tamanho de efeito. Usaram-se testes bilaterais, mais "
         "conservadores do que os unilaterais; o sentido de cada diferença é dado pelo delta de "
         "Cliff, o que evita multiplicar a taxa de erro do tipo I por duas hipóteses "
         "direcionais. Globalmente, aplicou-se o teste de "
         "Friedman (9 blocos = instâncias, 6 algoritmos) e o teste de Wilcoxon signed-rank para "
         "os pares, também com correção de Holm e rank-biserial. O nível de significância foi "
         "α = 0,05.")
    para(doc,
         "O Kruskal-Wallis rejeitou a hipótese nula em todas as instâncias (H entre 96,6 e "
         "166,3; p < 10⁻¹⁸). O Friedman também rejeitou a hipótese nula (H = 41,28; "
         "p = 8,2 × 10⁻⁸), com os ranks médios da Tabela 4: SA 1,50, GA 2,17, MSNAHC 3,06, "
         "MSVNA 3,28, VNA 5,00 e NAHC 6,00. Estes resultados confirmam que os seis algoritmos "
         "não são equivalentes.")

    add_caption(doc, "Tabela 5: teste de Kruskal-Wallis por instância (6 grupos, 30 observações "
                     "por grupo). Fonte: results/kruskal.csv.",
                keep_with_next=True, space_after=2)
    rows = [[r["instance"], fmt(r["H"]), fmt_p(r["p_value"])] for _, r in data["kw"].iterrows()]
    t = add_table(doc, ["Instância", "H", "p"], rows, [3.0, 2.5, 3.0], font_size=8)
    keep_table_together(t)

    para(doc,
         "A Tabela 6 quantifica as comparações por instância: para cada par, conta em quantas "
         "das 9 instâncias a diferença é significativa (p Holm ≤ 0,05) e em que sentido. O SA "
         "vence significativamente todos os adversários nas 6 instâncias uf100/uf250; em uf20, "
         "empata com o GA, o MSNAHC e o MSVNA (todos no ótimo) e vence o VNA e o NAHC. O GA "
         "vence significativamente os quatro algoritmos do trabalho 2 nas 6 instâncias "
         "uf100/uf250; em uf20, empata com o MSNAHC e o MSVNA e vence o VNA e o NAHC. O MSNAHC "
         "e o MSVNA não se distinguem entre si (9 empates), mas ambos vencem o VNA e o NAHC em "
         "8–9 instâncias; o VNA é significativamente melhor do que o NAHC em todas as 9 "
         "instâncias.", space_before=4)

    add_caption(doc, "Tabela 6: número de instâncias (de 9) em que o primeiro algoritmo vence, "
                     "empata ou perde, com base no Mann-Whitney por instância e Holm "
                     "(α = 0,05). A negrito, as vitórias do SA e do GA memético.",
                     keep_with_next=True, space_after=2)
    rows = significance_counts(data["mw"])
    t = add_table(doc, ["Comparação", "Vence", "Empate / n.s.", "Perde"],
                  [[a, str(w), str(tt), str(l)] for a, w, tt, l in rows],
                  [5.2, 1.8, 2.4, 1.8], font_size=7.8)
    for i, (a, w, tt, l) in enumerate(rows):
        if a.startswith("SA vs") or a.startswith("GA vs"):
            bold_cell(t, i + 1, 1)
    keep_table_together(t)
    add_caption(doc, "Fonte: results/mannwhitney.csv. 'n.s.' = não significativo após Holm.",
                space_before=1, space_after=5)

    para(doc,
         "A Tabela 7 apresenta o teste de Wilcoxon sobre as médias por instância. O SA nunca "
         "foi pior do que qualquer adversário (rank-biserial = +1 em todas as comparações): "
         "venceu o VNA e o NAHC nas 9 instâncias e o GA, o MSNAHC e o MSVNA em 6, com 3 "
         "empates. Ainda assim, nenhum par atinge 0,05 depois de Holm. Com N = 9 blocos, o "
         "menor p bicaudal possível é 0,0039 e a correção de Holm para 15 comparações exige "
         "p < 0,0033; quando há empates, o teste descarta os zeros e reduz N para 6, pelo que "
         "o mínimo sobe para 0,031. O teste global tem, por isso, pouca potência. Este "
         "resultado não contraria os testes por instância: é uma limitação do número de "
         "instâncias, não evidência de equivalência. Sem correção de Holm, o SA vs GA e o SA "
         "vs MSNAHC/MSVNA têm p = 0,031, e o SA vs NAHC/VNA tem p = 0,0039. Os testes por "
         "instância, com 30 observações por grupo, são a evidência mais granular e são "
         "consistentes com o Friedman.")

    add_caption(doc, "Tabela 7: teste de Wilcoxon signed-rank sobre as médias por instância "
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
         "memético (com NAHC em cada descendente), com o mesmo orçamento de 10⁶ avaliações, 10 "
         "execuções por instância e os mesmos operadores genéticos. As instâncias foram "
         "uf100-01, uf250-01 e uf250-03. A Tabela 8 mostra os resultados.")
    add_caption(doc, "Tabela 8: ablação do GA puro versus GA memético (10⁶ avaliações, 10 "
                     "execuções por instância).", keep_with_next=True, space_after=2)
    rows = []
    for _, r in abl.iterrows():
        rows.append([r["instance"],
                     f"{fmt(r['pure_mean'])} ± {fmt(r['pure_std'])}",
                     f"{fmt(r['mem_mean'])} ± {fmt(r['mem_std'])}",
                     f"{int(r['pure_opt'])}/10", f"{int(r['mem_opt'])}/10",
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
    para(doc,
         "O GA puro fica claramente abaixo do memético em todas as instâncias e nunca atinge o "
         "ótimo, enquanto o memético atinge 4/10 ótimos em uf100-01 e fica muito próximo nas "
         "restantes. A diferença é particularmente grande em uf250-03, onde o GA puro estagna "
         "num patamar semelhante ao das melhores variantes multistart do trabalho 2. O GA puro "
         "é também muito mais lento: cada descendente é avaliado de raiz, enquanto a procura "
         "local usa avaliação incremental. A ablação confirma que o desempenho do GA memético "
         "se deve sobretudo à procura local; sem ela, o GA não é competitivo.")


def section_discussion(doc):
    doc.add_heading("9. Discussão", level=1)
    para(doc,
         "O SA foi o melhor algoritmo em qualidade, robustez e número de ótimos. A explicação "
         "está na combinação de três fatores: a vizinhança de 1 bit é barata e adequada ao "
         "MAXSAT; a aceitação de Metropolis permite abandonar ótimos locais no início; e o "
         "arrefecimento lento, com 10n avaliações por patamar, dá tempo para a procura "
         "equilibrar em cada temperatura. O resultado mais notável é uf250-01, onde o SA atinge "
         "1065 em todas as 30 execuções; em uf250-02/03 fica a menos de 1,1 cláusulas do ótimo. "
         "O SA também é competitivo em tempo: 731 ms em média, contra 2228 ms do MSNAHC, com "
         "qualidade muito superior.")
    para(doc,
         "O GA memético foi segundo. A procura local dá-lhe uma convergência inicial muito "
         "rápida — atinge o seu melhor valor em 0,58 M avaliações em média, o menor de todos — "
         "mas a população perde diversidade e o GA estagna; a partir de ~1 M avaliações, as "
         "curvas da Figura 2 ficam planas. Em uf250, o GA comporta-se como um multistart NAHC "
         "com recombinação: é melhor do que o MSNAHC e o MSVNA, mas raramente chega a 1065. O "
         "crossover uniforme e a mutação pm = 1/n preservam alguma diversidade, mas não "
         "suficiente para explorar as bacias mais profundas nas 10⁷ avaliações.")
    para(doc,
         "Os algoritmos do trabalho 2 confirmam a hierarquia esperada. O MSNAHC e o MSVNA são "
         "os melhores do lote, mas reiniciam sempre de uma solução aleatória e desperdiçam "
         "avaliações; o VNA explora vizinhanças de 2 e 3 bits, que são caras e não compensam; o "
         "NAHC é o mais fraco. O SA e o GA melhoram os melhores valores do trabalho 2 em cerca "
         "de 7–10 cláusulas em uf250, uma diferença grande para instâncias deste tamanho.")
    para(doc,
         "Em termos de compromisso qualidade/tempo, o SA e o GA são Pareto-dominantes face ao "
         "MSNAHC e ao MSVNA: têm melhor qualidade e tempo total semelhante ou inferior. O NAHC "
         "e o VNA são mais rápidos, mas a diferença de qualidade é demasiado grande para os "
         "tornar competitivos. A comparação principal é feita em avaliações, como pede o "
         "enunciado; os tempos dependem da implementação e favorecem os métodos baseados em "
         "flips incrementais (SA, NAHC e GA memético) face à avaliação de raiz do GA puro.")
    doc.add_heading("9.1 Ameaças à validade", level=2)
    bullet(doc,
           " o fitness é o número de cláusulas satisfeitas e o orçamento é em avaliações da "
           "função objetivo; ambas são as métricas pedidas. Os tempos dependem da implementação "
           "e da máquina, pelo que não são usados como critério principal.",
           bold_prefix="Validade de constructo:")
    bullet(doc,
           " os seeds são fixos e comuns a todos os algoritmos, e há uma execução de "
           "aquecimento; a única diferença entre execuções é o algoritmo. A avaliação "
           "incremental foi validada contra a avaliação completa.",
           bold_prefix="Validade interna:")
    bullet(doc,
           " as conclusões referem-se a nove instâncias uf* satisfazíveis com n ≤ 250; não "
           "devem ser extrapoladas sem validação para instâncias maiores, insatisfazíveis ou "
           "de outras famílias. O tuning foi feito num subconjunto de instâncias e com "
           "orçamentos reduzidos, pelo que pode haver sobreajuste.",
           bold_prefix="Validade externa:")
    bullet(doc,
           " usaram-se testes não paramétricos adequados a distribuições discretas, correção "
           "de Holm para comparações múltiplas e tamanhos de efeito. A baixa potência do "
           "Wilcoxon com 9 blocos foi explicitamente discutida; as conclusões assentam também "
           "nos testes por instância. Os tempos foram medidos numa única máquina e numa única "
           "thread, com ruído de JIT e de sistema.",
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
         "O código-fonte está em src/ (Java 17 ou superior) e as instâncias em instances/. A "
         "compilação e a execução completa do estudo são:")
    code_block(doc, [
        "javac -encoding UTF-8 -d out src/*.java",
        "java -cp out Main all --dir instances --runs 30 --evals 10000000 --warmup 1 \\",
        "  --sa-t0 2.0 --sa-tf 0.01 --sa-len-n 10 \\",
        "  --ga-pop 100 --ga-xover uniform --ga-pc 0.9 --ga-pm 0 --ga-tour 2 \\",
        "  --ga-elite 1 --ga-local 1 --out results/final.csv --conv results/final_conv.csv",
        "python scripts/analyze.py",
    ])
    para(doc,
         "Os resultados brutos, as tabelas e as figuras estão em results/; o script "
         "scripts/make_report.py reconstrói este documento. A ablação usa --ga-local 0 e "
         "--ga-local 1, com --evals 1000000 --runs 10 --instances "
         "uf100-01,uf250-01,uf250-03. Os seeds são 12345 + r (r = 0, …, 29) e o aquecimento "
         "usa 987654.", space_before=3)


def section_conclusion(doc):
    doc.add_heading("11. Conclusão", level=1)
    para(doc,
         "O SA e o GA memético cumpriram o objetivo do trabalho 3 e superaram claramente os "
         "quatro algoritmos do trabalho 2 nas instâncias uf100 e uf250. O SA foi o melhor "
         "algoritmo: 213/270 ótimos, gap médio de 0,23 cláusulas e rank médio 1,50, com 30/30 "
         "ótimos em uf20, uf100-01, uf100-03 e uf250-01. O GA memético foi segundo (127/270, "
         "gap 0,88, rank 2,17) e é o que atinge o melhor valor mais cedo. Em uf20, o SA, o GA, "
         "o MSNAHC e o MSVNA empatam no ótimo; nas restantes, o SA é o único algoritmo "
         "significativamente no topo.")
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
        "M. Friedman. The use of ranks to avoid the assumption of normality implicit in the "
        "analysis of variance. Journal of the American Statistical Association, 32(200):675–701, 1937.",
        "F. Wilcoxon. Individual comparisons by ranking methods. Biometrics Bulletin, "
        "1(6):80–83, 1945.",
        "S. Holm. A simple sequentially rejective multiple test procedure. Scandinavian "
        "Journal of Statistics, 6(2):65–70, 1979.",
        "N. Cliff. Dominance statistics: ordinal analyses to answer ordinal questions. "
        "Psychological Bulletin, 114(3):494–509, 1993.",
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
    abl = load_ablation()

    doc = setup_document()
    add_header(doc, "Metaheurísticas 2026/2027 · Trabalho 3")
    add_footer(doc, "Rodrigo Guerreiro · Dinis Custódio")

    title_block(doc)
    abstract(doc)
    section_intro(doc)
    section_protocol(doc)
    section_sa(doc)
    section_ga(doc)
    section_tuning(doc, sa_tune)
    section_results(doc, data)
    section_stats(doc, data)
    section_ablation(doc, abl)
    section_discussion(doc)
    section_reproducibility(doc)
    section_conclusion(doc)
    section_refs(doc)

    out = OUT_DIR / "Report.docx"
    doc.save(out)
    print(out)


if __name__ == "__main__":
    main()
