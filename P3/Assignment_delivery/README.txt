Metaheuristicas 2026/2027 - Trabalho 3
=====================================

Autores:
  Rodrigo Guerreiro, n.o 75739
  Dinis Custodio, n.o 79895

Tema: Simulated Annealing e Algoritmo Genetico Memetico (GA + NAHC) para
MAXSAT, comparados com os quatro algoritmos do trabalho 2 (NAHC, MSNAHC,
VNA e MSVNA) nas mesmas nove instancias DIMACS uf*.

Todos os caminhos abaixo sao relativos a raiz deste pacote.


1. Requisitos
-------------
  - Java 17 ou superior (javac e java).
  - Python 3.10+ com numpy, pandas, scipy e matplotlib
    (scripts/requirements.txt).


2. Estrutura
------------
  src/            Implementacao Java
    MaxSat.java     Leitura DIMACS, avaliacao incremental e estado
    NAHC.java       Next Ascent Hillclimbing
    MSNAHC.java     Multistart NAHC
    VNA.java        Variable Neighbourhood Ascent (k = 1..3)
    MSVNA.java      Multistart VNA
    SA.java         Simulated Annealing
    GA.java         Algoritmo genetico (memetico com --ga-local 1)
    SelfTest.java   Autoteste da avaliacao incremental
    Main.java       Harness experimental e linha de comandos
  instances/      As 9 instancias CNF
  results/        Resultados brutos, tabelas e figuras (ver secao 10)
  scripts/        analyze.py, make_figures.py, reproduce.ps1,
                  run_windows.ps1, requirements.txt
  Report.pdf      Relatorio
  Report.docx     Versao editavel do relatorio


3. Compilacao e autoteste
-------------------------
  javac -encoding UTF-8 -d out src/*.java
  java -cp out Main selftest --dir instances

O autoteste compara setAssignment, delta e flip com uma avaliacao
completa da formula nas nove instancias.


4. Experiencia final (reproduz results/final.csv)
-------------------------------------------------
  java -cp out Main all --dir instances --runs 30 --evals 10000000 --warmup 1 --sa-t0 2.0 --sa-tf 0.01 --sa-len-n 10 --ga-pop 100 --ga-xover uniform --ga-pc 0.9 --ga-pm 0.04 --ga-tour 2 --ga-elite 1 --ga-local 1 --out results/final.csv --conv results/final_conv.csv

Sementes: a execucao r (r = 0..29) usa a semente 12345 + r; o aquecimento
usa 987654. Os tempos de results/final.csv foram medidos num portatil com
Intel Core i7-1165G7 a 2,80 GHz (Windows 11, Java 21.0.2, tres execucoes
em simultaneo), a mesma maquina da ablacao. Com as mesmas sementes obtem-se exatamente os mesmos valores de
fitness e de avaliacoes; so os tempos dependem da maquina.


5. Orcamento de avaliacoes
--------------------------
Conta-se uma avaliacao por cada solucao gerada de raiz e por cada vizinho
examinado, incluindo os da procura local do GA.
  - SA e GA: nao tem recomecos; param ao atingir o otimo global ou
    exatamente nas 10 000 000 avaliacoes.
  - NAHC e VNA: param no primeiro otimo local.
  - MSNAHC e MSVNA: regra do trabalho 2 - param se encontrarem o otimo
    global ou se, no inicio de um recomeco, ja tiverem sido feitas 10
    milhoes de avaliacoes. A subida de um recomeco ja iniciado termina
    sempre; nunca se inicia um recomeco depois do limite.


6. Ablacao (GA sem e com procura local)
---------------------------------------
  java -cp out Main ga --dir instances --instances uf100-01,uf250-01,uf250-03 --runs 30 --evals 10000000 --warmup 1 --ga-local 0 --ga-pop 100 --ga-xover uniform --ga-pc 0.9 --ga-pm 0.04 --ga-tour 2 --ga-elite 1 --out results/ablation_pure.csv --conv results/ablation_pure_conv.csv
  java -cp out Main ga --dir instances --instances uf100-01,uf250-01,uf250-03 --runs 30 --evals 10000000 --warmup 1 --ga-local 1 --ga-pop 100 --ga-xover uniform --ga-pc 0.9 --ga-pm 0.04 --ga-tour 2 --ga-elite 1 --out results/ablation_memetic.csv --conv results/ablation_memetic_conv.csv


7. Analise e figuras
--------------------
  python scripts/analyze.py        tabelas, Kruskal-Wallis e Mann-Whitney
  python scripts/make_figures.py   figuras do relatorio (results/plots/)

scripts/reproduce.ps1 executa toda a sequencia (compilacao, autoteste,
experiencia final, ablacao, analise e figuras) em Windows.


8. Parametros finais
--------------------
  SA: T0 = 2.0, Tf = 0.01, L = 10n avaliacoes por patamar, arrefecimento
      geometrico alpha = (Tf/T0)^(L/B), vizinhanca de 1 bit, criterio de
      Metropolis, sem recomecos.
  GA memetico: populacao 100, torneio 2, crossover uniforme pc = 0.9,
      mutacao bit-flip pm = 0.04 por gene, elitismo 1, NAHC em cada
      individuo (aprendizagem Lamarckiana).
  Afinacao: 10 execucoes por configuracao, 10^7 avaliacoes, sementes a
      partir de 500000 (1.a fase) e 600000 (2.a fase); resultados em
      results/tuning/. Uma configuracao so substitui a inicial se for
      significativamente melhor (Mann-Whitney unilateral, alfa = 0.05).


9. Formato de results/final.csv
-------------------------------
  algorithm,instance,run,seed,bestFit,m,evalsAtBest,cpuMsAtBest,totalEvals,totalCpuMs
  (cpuMsAtBest e totalCpuMs sao tempos de relogio numa unica thread, em ms)


10. Conteudo de results/
------------------------
  final.csv, final_conv.csv    Experiencia final: uma linha por execucao e
                               100 pontos de controlo por execucao.
  summary.csv                  Resumo por instancia e algoritmo (melhor,
                               media, desvio, #runs@melhor, aval@melhor,
                               cpu_ms@melhor).
  pivot_*.csv                  Vistas por instancia x algoritmo de summary.csv.
  global_summary.csv           Resumo por algoritmo nas 9 instancias.
  kruskal.csv                  Kruskal-Wallis por instancia, com o rank medio
                               de cada algoritmo.
  mannwhitney.csv              Mann-Whitney unilateral (H1: A > B), com somas
                               de ranks, U, desvio-padrao de U, z e p.
  tuning/                      Afinacao do SA (sa_*) e do GA memetico (mem_*
                               e p2_*), 10 execucoes por configuracao.
  ablation_*.csv               GA sem (pure) e com (memetic) procura local.
  plots/                       Figuras 1 e 2 do relatorio.

Os ficheiros summary.csv, pivot_*.csv, global_summary.csv, kruskal.csv e
mannwhitney.csv sao gerados por scripts/analyze.py a partir de final.csv, e
as figuras por scripts/make_figures.py.
