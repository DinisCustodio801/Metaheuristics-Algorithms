# Handover — Trabalho 3 (MAXSAT)

**Última atualização:** 06/12/2026
**Estado:** trabalho concluído e pronto a submeter. O código, as experiências corrigidas,
a análise estatística, o relatório e o ZIP de submissão estão feitos. O que resta é
operacional: revisão humana final, submissão e discussões obrigatórias.

**Autores:** Rodrigo Guerreiro (n.º 75739) e Dinis Custódio (n.º 79895)

---

## 1. O que foi feito

- Duas metaheurísticas novas para MAXSAT:
  - **Simulated Annealing (SA)**, de estado único;
  - **Algoritmo genético memético (GA + NAHC)**, multi-estado.
- Reexecução dos quatro algoritmos do P2 (NAHC, MSNAHC, VNA e MSVNA) no mesmo
  harness, com os mesmos seeds, orçamento e instrumentação.
- Correção do limite de avaliações no VNA, MSVNA, NAHC e MSNAHC. O limite passou
  a ser verificado dentro de cada algoritmo; o VNA desfaz os flips pendentes
  quando aborta a meio de uma vizinhança.
- Instrumentação das curvas de convergência corrigida: o checkpoint é
  atualizado após cada avaliação, e não apenas quando há melhoria.
- Autoteste da avaliação incremental (`Main selftest`): 270 reposições de
  atribuição, 5550 chamadas a `delta` e 5550 flips comparados com avaliação
  completa nas 9 instâncias.
- Tuning de parâmetros do SA e do GA.
- Experiência final: 6 algoritmos × 9 instâncias × 30 execuções × 10⁷ avaliações
  (1620 execuções), com 100 pontos de convergência por execução.
- Ablação do GA puro vs GA memético (10⁶ avaliações, 30 execuções, 3 instâncias).
- Análise estatística:
  - Kruskal-Wallis + Mann-Whitney por instância (Holm e delta de Cliff);
  - intervalos de confiança bootstrap, ε², AUC, uso do orçamento e verificação
    de consistência das curvas; ranks médios descritivos.
  - Friedman e Wilcoxon foram calculados numa fase inicial, mas removidos por
    conduzirem às mesmas conclusões do Kruskal-Wallis e do Mann-Whitney.
- Relatório em português, 8 páginas (limite: 10), em DOCX e PDF.
- ZIP de submissão com código, instâncias, scripts, resultados e relatório.

---

## 2. Entregáveis

| Item | Caminho |
|---|---|
| ZIP de submissão (contém relatório, código, instâncias, scripts e resultados) | `P3/Assignment_delivery/P3_submission.zip` |
| Relatório PDF (local; também dentro do ZIP) | `P3/Assignment_delivery/Report.pdf` |
| Relatório DOCX (local; também dentro do ZIP) | `P3/Assignment_delivery/Report.docx` |
| README do pacote (local; também dentro do ZIP) | `P3/Assignment_delivery/README.txt` |
| Código-fonte | `P3/src/` |
| Instâncias | `P3/instances/` |
| Scripts de análise/relatório | `P3/scripts/` |
| Resultados e tabelas | `P3/results/` |
| Este handover | `P3/HANDOVER.md` |

A raiz do ZIP corresponde à raiz do projeto P3: contém `src/`, `instances/`,
`scripts/`, `results/`, `README.txt`, `Report.docx` e `Report.pdf`.

O ZIP final tem **194 entradas** e **2 428 739 bytes** (cerca de 2,4 MB). Foi
extraído para uma pasta limpa, compilado com
`javac -encoding UTF-8 -d out src/*.java`, validado com `Main selftest`
(9/9 instâncias, 270 `setAssignment`, 5550 `delta` e 5550 flips) e sujeito a
uma execução curta de 100 000 avaliações por algoritmo em `uf20-01`; todos os
seis algoritmos terminaram dentro do orçamento. O pacote não inclui `out/`,
`__pycache__`, `pdf_pages/`, `Report_novo.docx`, `REVISAO_DECISOES.md`,
`REVIEW.md` nem as figuras alternativas `fig1_*`/`fig2_*`; os CSVs
`friedman.csv` e `wilcoxon.csv` foram removidos com os testes homónimos.

Por convenção do repositório (a mesma usada no P2), só o ZIP de submissão é
versionado em `Assignment_delivery/`; o PDF, o DOCX e o README soltos ficam
locais e dentro do ZIP. O ficheiro `Report_novo.docx`, que veio do commit do
colega, é uma versão alternativa antiga e **não** é o relatório final.

---

## 3. Resultados principais

Médias sobre as 9 instâncias (270 execuções por algoritmo):

| Algoritmo | Ótimos/270 | Gap médio | Rank médio |
|---|---:|---:|---:|
| SA | 213 | 0,23 | 1,50 |
| GA memético | 127 | 0,88 | 2,17 |
| MSNAHC | 95 | 3,76 | 3,00 |
| MSVNA | 96 | 3,94 | 3,33 |
| VNA | 36 | 6,43 | 5,00 |
| NAHC | 13 | 13,25 | 6,00 |

- O SA é o melhor em qualidade, robustez e número de ótimos. Atinge 30/30 ótimos
  em uf20, uf100-01, uf100-03 e uf250-01; fica a 0,07, 0,93 e 1,03 cláusulas do
  ótimo em uf100-02, uf250-02 e uf250-03.
- O GA memético é segundo e, entre os algoritmos competitivos, é o que atinge o
  melhor valor mais cedo (0,58 M avaliações em média), mas depois estagna.
- Kruskal-Wallis significativo nas 9 instâncias (H entre 96,61 e 166,32;
  p < 10⁻¹⁸), com ε² entre 0,53 e 0,93.
- Mann-Whitney por instância: o SA vence os quatro algoritmos do P2 nas 6
  instâncias uf100/uf250; o GA também. Em uf20, o SA e o GA empatam com o
  MSNAHC e o MSVNA no ótimo.
- Os testes globais de Friedman e Wilcoxon foram removidos do relatório: com
  apenas 9 blocos tinham pouca potência e conduziam às mesmas conclusões do
  Kruskal-Wallis e do Mann-Whitney. Os ranks médios da Tabela 5 mantêm-se como
  resumo descritivo.
- Nenhuma das 1620 execuções excedeu 10⁷ avaliações; a consistência das curvas
  tem 0 violações.

### Ablação (10⁶ avaliações, 30 execuções)

| Instância | GA puro | GA memético | CPU puro | CPU memético |
|---|---:|---:|---:|---:|
| uf100-01 | 427,27 ± 1,39 | 429,33 ± 0,55 | 8 133 ms | 69 ms |
| uf250-01 | 1059,80 ± 2,19 | 1063,20 ± 0,48 | 16 037 ms | 232 ms |
| uf250-03 | 1057,40 ± 1,90 | 1060,90 ± 0,99 | 10 953 ms | 258 ms |

O GA puro atinge 1/90 ótimos, contra 11/90 do memético, e é 43–118× mais lento
nesta ablação. A procura local é o componente decisivo do GA memético.

---

## 4. Estrutura do código

| Ficheiro | Responsabilidade |
|---|---|
| `src/MaxSat.java` | Leitura DIMACS, avaliação incremental, estado e cópia de atribuições |
| `src/NAHC.java` | Next Ascent Hill Climbing, com orçamento de avaliações |
| `src/MSNAHC.java` | Multi-start NAHC |
| `src/VNA.java` | Variable Neighbourhood Ascent, com orçamento e rollback |
| `src/MSVNA.java` | Multi-start VNA |
| `src/SA.java` | Simulated Annealing |
| `src/GA.java` | GA com crossover uniforme/um ponto/dois pontos e NAHC opcional |
| `src/SelfTest.java` | Autoteste da avaliação incremental |
| `src/Main.java` | Harness experimental, CLI, seeds, CSV e checkpoints |

A avaliação é incremental: ao inverter uma variável, a variação de fitness é
calculada em O(ocorrências da variável), sem reavaliar a fórmula completa.
Todas as avaliações da procura local contam para o orçamento.

---

## 5. Como reproduzir

A partir de `P3/`:

```powershell
javac -encoding UTF-8 -d out src/*.java
java -cp out Main selftest --dir instances
```

Experiência final (uma linha):

```powershell
java -cp out Main all --dir instances --runs 30 --evals 10000000 --warmup 1 --sa-t0 2.0 --sa-tf 0.01 --sa-len-n 10 --ga-pop 100 --ga-xover uniform --ga-pc 0.9 --ga-pm 0 --ga-tour 2 --ga-elite 1 --ga-local 1 --out results/final.csv --conv results/final_conv.csv
```

Ablação (30 execuções por instância, mesmos operadores do GA final):

```powershell
java -cp out Main ga --dir instances --instances uf100-01,uf250-01,uf250-03 --runs 30 --evals 1000000 --warmup 1 --ga-local 0 --ga-pop 100 --ga-xover uniform --ga-pc 0.9 --ga-pm 0 --ga-tour 2 --ga-elite 1 --out results/ablation_pure.csv --conv results/ablation_pure_conv.csv
java -cp out Main ga --dir instances --instances uf100-01,uf250-01,uf250-03 --runs 30 --evals 1000000 --warmup 1 --ga-local 1 --ga-pop 100 --ga-xover uniform --ga-pc 0.9 --ga-pm 0 --ga-tour 2 --ga-elite 1 --out results/ablation_memetic.csv --conv results/ablation_memetic_conv.csv
```

Análise e relatório:

```powershell
python scripts/analyze.py
python scripts/make_figures.py
python scripts/make_report.py
```

Conversão para PDF (LibreOffice):

```powershell
soffice --headless --convert-to pdf:writer_pdf_Export --outdir Assignment_delivery Assignment_delivery/Report.docx
```

O script `scripts/reproduce.ps1` executa toda a sequência, incluindo a ablação.

### Seeds e parâmetros

- Execução `r` (0..29): seed `12345 + r`; aquecimento: seed `987654`.
- SA: `T0 = 2,0`, `Tf = 0,01`, `L = 10n`, arrefecimento geométrico,
  vizinhança de Hamming 1, sem reinícios.
- GA memético: população 100, torneio 2, crossover uniforme `pc = 0,9`,
  mutação `pm = 1/n`, elitismo 1, NAHC em cada indivíduo.
- Orçamento: 10⁷ avaliações por execução.

O comando completo demora cerca de 35 minutos de parede na máquina de
referência (Intel Core i7-13650HX, 31,7 GB RAM, Windows 11, Java 17.0.12).

---

## 6. Limitações e notas

- Os tempos são de uma única máquina e de uma única thread; a comparação
  principal é feita em avaliações, como pede o enunciado.
- O tuning foi feito num subconjunto de instâncias e com orçamentos reduzidos;
  pode haver algum sobreajuste.
- As conclusões referem-se a 9 instâncias uf* satisfazíveis com n ≤ 250.
- O relatório está datado de 05/12/2026.
- O P2 tinha o mesmo bug de orçamento no VNA/MSVNA. O P3 foi reexecutado com o
  limite corrigido; por isso, os valores do P2 podem diferir ligeiramente. O gap
  médio do MSVNA passou de 3,83 para 3,94 e nenhum dos 96 ótimos foi perdido.
- `REVISAO_DECISOES.md` (commit do colega) descreve uma revisão anterior que
  aceitava os excessos de orçamento do P2. Essa convenção foi substituída pela
  correção efetiva do limite; o documento fica apenas como registo histórico.
- `Report_novo.docx` (commit do colega) é uma versão alternativa antiga, com os
  dados antes da correção; não deve ser submetido.
- `Aulas T/` (diapositivos das aulas) não foi commitado; é material de apoio.

---

## 7. Pendentes

- [ ] Revisão humana final do PDF (nomes, números e formatação).
- [ ] Submeter `P3/Assignment_delivery/P3_submission.zip`.
- [ ] Comparecer às discussões obrigatórias: **10/12**, **15/12** e **17/12**.

---

## 8. Git

- Branch local: `Main`
- Remote: `origin` → `https://github.com/DinisCustodio801/Metaheuristics-Algorithms`
- O commit do colega (`48632b2`, relatório/imagens alternativas) foi integrado
  com um merge que preserva a correção do orçamento e os resultados finais.
- Para confirmar: `git log --oneline -5` e `git status`.
