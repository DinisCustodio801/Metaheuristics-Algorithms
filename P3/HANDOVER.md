# Handover — Trabalho 3 (MAXSAT)

**Última atualização:** 28/11/2026
**Estado:** trabalho concluído, com revisão final aplicada (relatório atualizado). O código,
as experiências, a análise estatística, o relatório e o ZIP de submissão estão feitos. O que
resta é operacional: revisão humana final, submissão e discussões obrigatórias.

**Autores:** Rodrigo Guerreiro (n.º 75739) e Dinis Custódio (n.º 79895)

---

## 1. O que foi feito

- Duas metaheurísticas novas para MAXSAT:
  - **Simulated Annealing (SA)**, de estado único;
  - **Algoritmo genético memético (GA + NAHC)**, multi-estado.
- Reexecução dos quatro algoritmos do P2 (NAHC, MSNAHC, VNA e MSVNA) no mesmo
  harness, com os mesmos seeds, orçamento e instrumentação.
- Tuning de parâmetros do SA e do GA.
- Experiência final: 6 algoritmos × 9 instâncias × 30 execuções × 10⁷ avaliações
  (1620 execuções), com 100 pontos de convergência por execução.
- Ablação do GA puro vs GA memético (10⁶ avaliações, 10 execuções, 3 instâncias).
- Análise estatística:
  - Kruskal-Wallis + Mann-Whitney por instância (Holm e delta de Cliff);
  - Friedman + Wilcoxon sobre as médias por instância (Holm e rank-biserial).
- Relatório em português, 7 páginas (limite: 10), em DOCX e PDF.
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

O ZIP tem 188 entradas e cerca de 2,4 MB. A raiz do ZIP corresponde à raiz do
projeto P3: contém `src/`, `instances/`, `scripts/`, `results/`, `README.txt`,
`Report.docx` e `Report.pdf`.

Por convenção do repositório (a mesma usada no P2), só o ZIP de submissão é
versionado em `Assignment_delivery/`; o PDF, o DOCX e o README soltos ficam
locais e dentro do ZIP. Se for preciso, podem ser adicionados ao Git mais tarde.

---

## 3. Resultados principais

Médias sobre as 9 instâncias (270 execuções por algoritmo):

| Algoritmo | Ótimos/270 | Gap médio | Rank médio |
|---|---:|---:|---:|
| SA | 213 | 0,23 | 1,50 |
| GA memético | 127 | 0,88 | 2,17 |
| MSNAHC | 95 | 3,76 | 3,06 |
| MSVNA | 96 | 3,83 | 3,28 |
| VNA | 36 | 6,43 | 5,00 |
| NAHC | 13 | 13,25 | 6,00 |

- O SA é o melhor em qualidade, robustez e número de ótimos. Atinge 30/30 ótimos
  em uf20, uf100-01, uf100-03 e uf250-01; fica a 0,07, 0,93 e 1,03 cláusulas do
  ótimo em uf100-02, uf250-02 e uf250-03.
- O GA memético é segundo e é o que atinge o melhor valor mais cedo (0,58 M
  avaliações em média), mas estagna.
- Kruskal-Wallis significativo nas 9 instâncias (H entre 96,6 e 166,3; p < 10⁻¹⁸).
- Friedman significativo (H = 41,28; p = 8,23 × 10⁻⁸).
- Mann-Whitney por instância: o SA vence os quatro algoritmos do P2 nas 6
  instâncias uf100/uf250; o GA também. Em uf20, o SA e o GA empatam com o
  MSNAHC e o MSVNA no ótimo.
- Wilcoxon: nenhum par sobrevive à correção de Holm, porque com 9 blocos o menor
  p bicaudal possível é 0,0039 e o limiar de Holm é 0,0033. O relatório explica
  que é uma limitação de potência, não evidência de equivalência; os testes por
  instância são a evidência principal.

### Ablação (10⁶ avaliações, 10 execuções)

| Instância | GA puro | GA memético | CPU puro | CPU memético |
|---|---:|---:|---:|---:|
| uf100-01 | 427,70 ± 1,34 | 429,40 ± 0,52 | 4 965 ms | 65 ms |
| uf250-01 | 1059,40 ± 2,07 | 1063,30 ± 0,48 | 11 040 ms | 133 ms |
| uf250-03 | 1057,80 ± 1,75 | 1060,90 ± 1,10 | 11 088 ms | 186 ms |

O GA puro nunca atinge o ótimo e é cerca de 60–75× mais lento. A procura local
é o componente decisivo do GA memético.

---

## 4. Estrutura do código

| Ficheiro | Responsabilidade |
|---|---|
| `src/MaxSat.java` | Leitura DIMACS, avaliação incremental, estado e cópia de atribuições |
| `src/NAHC.java` | Next Ascent Hill Climbing, com orçamento de avaliações |
| `src/MSNAHC.java` | Multi-start NAHC |
| `src/VNA.java` | Variable Neighbourhood Ascent |
| `src/MSVNA.java` | Multi-start VNA |
| `src/SA.java` | Simulated Annealing |
| `src/GA.java` | GA com crossover uniforme/um ponto/dois pontos e NAHC opcional |
| `src/Main.java` | Harness experimental, CLI, seeds, CSV e checkpoints |

A avaliação é incremental: ao inverter uma variável, a variação de fitness é
calculada em O(ocorrências da variável), sem reavaliar a fórmula completa.
Todas as avaliações da procura local contam para o orçamento.

---

## 5. Como reproduzir

A partir de `P3/`:

```powershell
javac -encoding UTF-8 -d out src/*.java
```

Experiência final (uma linha):

```powershell
java -cp out Main all --dir instances --runs 30 --evals 10000000 --warmup 1 --sa-t0 2.0 --sa-tf 0.01 --sa-len-n 10 --ga-pop 100 --ga-xover uniform --ga-pc 0.9 --ga-pm 0 --ga-tour 2 --ga-elite 1 --ga-local 1 --out results/final.csv --conv results/final_conv.csv
```

Ablação:

```powershell
java -cp out Main ga --dir instances --instances uf100-01,uf250-01,uf250-03 --runs 10 --evals 1000000 --warmup 1 --ga-local 0 --out results/ablation_pure.csv --conv results/ablation_pure_conv.csv
java -cp out Main ga --dir instances --instances uf100-01,uf250-01,uf250-03 --runs 10 --evals 1000000 --warmup 1 --ga-local 1 --out results/ablation_memetic.csv --conv results/ablation_memetic_conv.csv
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

### Seeds e parâmetros

- Execução `r` (0..29): seed `12345 + r`; aquecimento: seed `987654`.
- SA: `T0 = 2,0`, `Tf = 0,01`, `L = 10n`, arrefecimento geométrico,
  vizinhança de Hamming 1, sem reinícios.
- GA memético: população 100, torneio 2, crossover uniforme `pc = 0,9`,
  mutação `pm = 1/n`, elitismo 1, NAHC em cada indivíduo.
- Orçamento: 10⁷ avaliações por execução.

O comando completo demora cerca de 23 minutos de CPU na máquina de referência
(Intel Core i7-13650HX, 31,7 GB RAM, Windows 11, Java 17.0.12).

---

## 6. Limitações e notas

- Os tempos são de uma única máquina e de uma única thread; a comparação
  principal é feita em avaliações, como pede o enunciado.
- Convenção de orçamento (a mesma do P2): um reinício só é iniciado se o
  orçamento ainda não foi esgotado; a procura local em curso conclui-se
  sempre. Por isso, o MSNAHC e o MSVNA podem exceder os 10⁷ avaliações
  apenas na última iteração (nunca iniciam uma nova iteração depois de
  ultrapassar o orçamento).
- O tuning foi feito num subconjunto de instâncias e com orçamentos reduzidos;
  pode haver algum sobreajuste.
- As conclusões referem-se a 9 instâncias uf* satisfazíveis com n ≤ 250.
- O relatório está datado de 04/12/2026 (data prevista de submissão).
- `Aulas T/` (diapositivos das aulas) não foi commitado; é material de apoio.

---

## 7. Pendentes

- [ ] Revisão humana final do PDF (nomes, números e formatação).
- [ ] Submeter `P3/Assignment_delivery/P3_submission.zip` até **05/12/2026 23:59**.
- [ ] Comparecer às discussões obrigatórias: **10/12**, **15/12** e **17/12**.

---

## 8. Git

- Branch local: `Main`
- Remote: `origin` → `https://github.com/DinisCustodio801/Metaheuristics-Algorithms`
- O trabalho do P3 foi commitado e enviado para `origin/main`.
- Para confirmar: `git log --oneline -3` e `git status`.
