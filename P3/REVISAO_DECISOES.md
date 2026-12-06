# Trabalho 3 — Decisões, revisão e preparação para a discussão

> **Nota (06/12/2026):** este documento descreve uma revisão intermédia de
> 28/11/2026. A versão final foi além dela: corrigiu efetivamente o limite de
> avaliações no VNA/MSVNA/NAHC/MSNAHC e reexecutou as 1620 experiências. Por
> isso, a “convenção de orçamento” da Secção 3 e os números antigos foram
> substituídos. Ver `HANDOVER.md`, `REVIEW.md` e `Report.pdf` para o estado
> final. O `Report_novo.docx` referido na Secção 11 é uma versão antiga e não
> deve ser submetido.

> Documento de apoio elaborado a 28/11/2026, depois de uma revisão completa do
> trabalho (`P3/`), do enunciado (`Labs/Assignment-3/p03.pdf`), dos trabalhos
> anteriores (`P1`, `P2`) e dos diapositivos das aulas (`Teóricas/`).
>
> Nada foi commitado ao repositório; as alterações referidas abaixo estão apenas
> no working tree.

---

## 1. Requisitos do enunciado

O enunciado pede, sobre as mesmas instâncias DIMACS do trabalho 2:

1. Os 4 algoritmos do P2: **NAHC, MSNAHC, VNA, MSVNA** (reutilizados);
2. **2 outras metaheurísticas à escolha**, entre as lecionadas nas aulas;
3. **Pelo menos uma das novas tem de ser multi-state** (o conceito das duas deve
   ser diferente — não podem ser, p. ex., ambas de estado único);
4. 30 execuções independentes por algoritmo/configuração, com seeds diferentes;
5. Orçamento aproximadamente igual por execução — sugestão de **10 milhões de
   avaliações** (o mesmo do P2);
6. Estudo de *performance assessment* e relatório com **máximo de 10 páginas**.

O trabalho entregue cumpre todos os pontos: relatório de 7 páginas, 1620
execuções finais (6 algoritmos × 9 instâncias × 30 runs), 10⁷ avaliações por
run, análise estatística completa.

---

## 2. Porquê Simulated Annealing + GA memético (e não outros)

### O que as aulas cobriam (candidatos possíveis)

| Categoria | Métodos lecionados | Slides |
|---|---|---|
| Estado único (trajetória) | Hillclimbing (usado no P2), VNA (P2), **Simulated Annealing**, **Tabu Search**, **ILS** | T04, T05–06 |
| Multi-estado (populacionais) | **Algoritmos genéticos**, ES, parameterless GA, **EDAs (UMDA, …)** | T09–T12, T13–14, T19, T20–21 |
| Construtivos | GRASP, ACO | T17 |

### Escolha: **SA (estado único)** + **GA memético (multi-estado)**

- **Cumpre o requisito do enunciado**: o SA é um método de trajetória (uma
  solução) e o GA é populacional (μ = 100 soluções). São conceitos diferentes e
  pelo menos um é multi-state. ✔
- **Ambos pertencem à matéria dada**: SA em T05–06, GA em T09–T12. A variante
  memética é o GA das aulas mais a procura local NAHC do P2 — uma hibridização
  clássica, e a ablação (secção 8 do relatório) implementa também o GA puro, o
  que mostra que o algoritmo-base das aulas foi de facto implementado.
- **São bons para MAXSAT**: a vizinhança de 1 bit é barata (avaliação
  incremental O(ocorrências da variável)) e adequada à paisagem do problema; o
  SA usa aceitação de Metropolis para escapar a ótimos locais; o GA recombina
  blocos de variáveis e, com NAHC, aproveita o que o P2 já tinha validado.

### Porque não os outros candidatos

| Método | Razão para não ter sido escolhido (decisão justificável na discussão) |
|---|---|
| **Tabu Search** | Alternativa igualmente válida (também T05–06), mas exige gerir a tabu list e o *tenure* (mais um parâmetro para afinar) sem vantagem esperada clara sobre o SA neste problema. O SA tem menos parâmetros e arrefecimento mais previsível. |
| **ILS** | Conceito muito próximo do MSNAHC/MSVNA do P2 (reinícios com perturbação + procura local). Escolhê-lo daria menos contraste "novo" em relação ao trabalho anterior. |
| **EDAs / UMDA** | Alternativa multi-state válida (T20–21), mas a seleção por truncamento e a aprendizagem do modelo univariado são menos intuitivas de defender oralmente e mais suscetíveis de convergência prematura em paisagens rugosas. |
| **Parameterless GA** | Cobre o mesmo conceito (populacional) que o GA; a implementação correta da regra de remoção é mais delicada e mais difícil de explicar. Não traria um segundo conceito. |
| **ES / CMA-ES** | Orientados a domínios contínuos (mutação gaussiana, adaptação de covariância). MAXSAT é binário; aplicar ES exigiria adaptações pouco naturais. |
| **GRASP** | Construtivo e — como os slides notam — *single-state*. Não cumpriria o requisito multi-state e sobrepor-se-ia ao conceito de trajetória do SA. |
| **ACO** | É populacional e construtivo, mas exigiria modelar MAXSAT como construção com feromonas; mais complexo, e o segundo conceito já estava coberto pelo GA. |

**Conclusão da escolha**: SA + GA é a combinação que (i) cumpre os requisitos,
(ii) usa apenas matéria lecionada, (iii) contrasta os dois conceitos
(trajetória vs. população) e (iv) se defende facilmente na discussão.

---

## 3. Decisões de desenho dos algoritmos

### Simulated Annealing (SA)

- **Vizinhança**: distância de Hamming 1; 1 avaliação por vizinho proposto.
- **Critério de aceitação**: Metropolis para maximização — aceita sempre se
  `d ≥ 0`; se `d < 0`, aceita com probabilidade `exp(d/T)`.
- **Parâmetros**: `T0 = 2,0`, `Tf = 0,01`, `L = 10n` avaliações por patamar.
  - `T0 = 2,0` ⇒ piora de 1 cláusula aceite com ≈ 0,61 e de 2 com ≈ 0,37
    (forte diversificação inicial); `Tf = 0,01` ⇒ final essencialmente greedy.
  - `L = 10n` escala com o problema (200/1000/2500 avaliações por patamar em
    uf20/uf100/uf250).
  - **Decisão de tuning** (Tabela 1 do relatório): testaram-se `T0 ∈ {0,5; 1;
    2; 4}` × `L ∈ {1; 10n}`; `T0 = 4` arrefece devagar de mais, `T0 = 0,5`
    converge prematuramente; `T0 = 2,0` + `L = 10n` deu a melhor média em
    uf250-03 (1064,33) e 7/9 ótimos.
- **Arrefecimento**: geométrico `T ← αT` com `α = (Tf/T0)^(L/B)` — a
  temperatura chega a `Tf` exatamente no fim do orçamento `B`, o que faz o
  balanço exploração/explotação acompanhar o orçamento disponível.

### GA memético (GA + NAHC)

- **Codificação**: binária, um gene por variável.
- **Operadores**: população μ = 100; torneio de tamanho 2; crossover **uniforme**
  com `pc = 0,9`; mutação bit-flip `pm = 1/n` (≈ 1 mutação por descendente em
  esperança); elitismo 1.
- **Hibridização**: NAHC aplicado a cada descendente e a cada indivíduo da
  população inicial, com **herança lamarckiana** (o descendente recebe a versão
  localmente otimizada). Todos os passos da procura local contam para o
  orçamento.
- **Tuning em duas fases**: triagem de 36 combinações (pop × crossover × pm) a
  10⁶ avaliações em uf250-01 — mostrou que `pm ≥ 0,02` degrada muito a
  qualidade e que crossover uniforme + `pm ≈ 1/n` são o melhor; segunda fase a
  10⁷ avaliações em 3 instâncias confirmou a configuração base (diferenças
  < 0,3 cláusulas), escolhida por ser a mais simples e menos suscetível de
  sobreajuste.
- **Ablação** (secção 8): GA puro vs. GA memético mostra que a procura local é
  o componente decisivo — o GA puro nunca atinge o ótimo e é ~60–75× mais lento
  (cada descendente avaliado de raiz, vs. avaliação incremental da LS).

### Convenção de orçamento (igual à do P2 — importante na discussão)

- **Regra**: um reinício só é iniciado se o orçamento **ainda não foi
  esgotado nesse momento**; a procura local **em curso conclui-se sempre**,
  mesmo que isso ultrapasse os 10⁷.
- Consequência prática: o MSNAHC e o MSVNA podem exceder os 10⁷ avaliações
  **apenas na última iteração** (nunca iniciam uma iteração nova depois de
  ultrapassar o orçamento). É esta a convenção que foi aceite no P2 (20/20) e
  que o relatório agora documenta explicitamente na Secção 2.
- Nota de transparência: durante a revisão, a primeira leitura interpretou o
  orçamento como um teto rígido e propôs truncar a procura local a meio da
  vizinhança. Depois de clarificada a convenção do P2, essa alteração foi
  **revertida** — o código e os resultados são exatamente os originais do
  colega, validados com esta regra. Nada foi alterado nos resultados.

---

## 4. Decisões do protocolo experimental

- **30 execuções independentes** por algoritmo e instância; seed fixa
  `12345 + r` (r = 0..29) — reprodutível e comum a todos os algoritmos.
- **1 execução de aquecimento** (seed 987654) por algoritmo, não contabilizada,
  para estabilizar a JVM (JIT).
- **Orçamento de 10⁷ avaliações** por execução; cada atribuição candidata
  avaliada conta 1 avaliação, incluindo passos de procura local e avaliações da
  população do GA. NAHC e VNA param no primeiro ótimo local (usam menos que o
  orçamento); MSNAHC, MSVNA, SA e GA usam o orçamento completo salvo quando
  atingem `m`.
- **Instrumentação**: melhor fitness, média/desvio-padrão, nº de ótimos,
  avaliações e CPU até ao melhor valor, tempo total; 100 pontos de convergência
  por run.
- **Justiça da comparação**: os 4 algoritmos do P2 foram reexecutados no mesmo
  harness, com as mesmas seeds e o mesmo orçamento (as tabelas do P2 tinham
  sido obtidas com outra instrumentação).
- **Avaliação incremental** validada contra a avaliação completa (validade
  interna do relatório).

---

## 5. Decisões estatísticas (performance assessment)

> **Nota (05/12/2026):** esta secção descreve a análise do relatório antigo
> (`Report.docx`). No relatório novo (`Report_novo.pdf`) os testes de pares
> passaram a ser **unilaterais**; ver a secção 11.

- **Por instância**: Kruskal-Wallis (6 grupos × 30 obs.) para rejeitar
  equivalência global; depois Mann-Whitney nos 15 pares com **correção de Holm**
  e **delta de Cliff** como tamanho de efeito (dá o sentido da diferença).
- **Global**: Friedman sobre as médias por instância (9 blocos × 6 algoritmos)
  e Wilcoxon signed-rank nos pares, também com Holm e rank-biserial.
- **Porquê testes bilaterais** (a aula T15 ensina unilaterais para "A é melhor
  que B"): os bilaterais são mais conservadores e o sentido de cada diferença é
  dado pelo delta de Cliff — evita multiplicar a taxa de erro tipo I por duas
  hipóteses direcionais. O relatório documenta esta justificação (Secção 7).
- **Limitação conhecida e declarada**: com 9 blocos, o Wilcoxon tem pouca
  potência (menor p bicaudal possível = 0,0039; Holm exige < 0,0033). O
  relatório explica que isto é uma limitação de potência e não evidência de
  equivalência, e apoia as conclusões nos testes por instância (30 obs./grupo).

---

## 6. Revisão efetuada — o que foi verificado e está correto

- **Código** (MaxSat, NAHC, MSNAHC, VNA, MSVNA, SA, GA, Main): sem erros
  funcionais. A avaliação incremental (flip com contadores de literais
  verdadeiros por cláusula) está correta; o VNA explora vizinhanças de k bits
  sem corromper o estado (flips desfeitos na subida da recursão); o GA trata
  corretamente o elitismo, o fim do orçamento a meio de geração e a contagem de
  avaliações; os checkpoints de convergência estão corretos.
- **Instâncias**: idênticas às do P2 (mesmas cláusulas, mesma ordem; apenas
  formatação/line-endings difere no hash).
- **Dados vs. relatório**: todas as tabelas e números do relatório (médias ±
  dp, ótimos por instância, gaps, ranks, H de Kruskal-Wallis, Friedman,
  Wilcoxon, contagens da Tabela 6) batem exatamente certo com os CSVs.
- **Determinismo/reprodutibilidade**: o harness é determinístico dado o seed;
  reexecuções produzem os mesmos bestFit/avaliações.
- **Trabalhos anteriores**: protocolo (seeds, budget, K_MAX=3) consistente com
  o P2.
- **Erros encontrados e corrigidos no relatório**:
  1. **Unidade errada na narrativa**: dizia "NAHC (155 ms)" quando o valor real
     é 0,155 ms (a Tabela 4 estava correta: 0,2 ms). Corrigido na narrativa.
  2. **Símbolo "⊕"** em `f(x ⊕ e_v)` com risco de renderização defeituosa em
     alguns conversores → substituído por "f(x′), em que x′ difere de x apenas
     no bit v".

---

## 7. Melhorias aplicadas ao relatório (e porquê)

1. **Data**: 20/11/2026 → **04/12/2026** (data prevista de submissão; o prazo
   é 05/12 às 23:59).
2. **Convenção de restart documentada** (Secção 2): uma frase explícita sobre a
   regra do orçamento — antecipa a pergunta provável do professor na discussão.
3. **Justificação dos testes bilaterais** (Secção 7): responde diretamente ao
   que a aula T15 ensina (testes unilaterais para claims direcionais).
4. **Referências explícitas às aulas** na Introdução: "(T05–06)" para o SA e
   "(T10–12)" para o GA, mais uma frase a sublinhar que os dois são conceitos
   diferentes (estado único vs. populacional) — é exatamente o requisito do
   enunciado.
5. **"Java 17" → "Java 17 ou superior"** na Secção 10 (o código compila e corre
   em Java 17+).
6. **HANDOVER.md** atualizado (data, convenção de orçamento documentada,
   pendentes revistos).

Estas alterações estão em `P3/scripts/make_report.py` (a fonte do relatório) e
no `P3/Assignment_delivery/Report.docx` já regenerado. **O PDF deve ser
regenerado manualmente a partir do DOCX no Word** (não foi possível converter
automaticamente nesta máquina).

---

## 8. Riscos e pontos fracos conhecidos

- **"Memético" não está nos slides**: o nome memetic não aparece nas aulas. A
  defesa é: o algoritmo de base é o GA das aulas (T09–T12) + NAHC do P2; a
  ablação implementa o GA puro, mostrando o componente de aula; há referência
  bibliográfica ao trabalho de Moscato. Se o professor preferir, a mesma
  experiência poderia ser defendida como "GA com procura local".
- **Tuning com orçamentos/pilotos reduzidos**: possível sobreajuste (declarado
  na Secção 9.1 do relatório).
- **Wilcoxon global sem potência** (9 blocos): limitação declarada e explicada;
  a evidência principal são os testes por instância.
- **Só instâncias satisfazíveis uf*** (n ≤ 250): validade externa limitada
  (declarada).
- **O GA estagna** a partir de ~1 M avaliações (perda de diversidade): é a
  explicação central da discussão do relatório; o SA é o vencedor claro.

---

## 9. Preparação para a discussão oral (perguntas prováveis)

| Pergunta provável | Resposta preparada |
|---|---|
| Que 2 metaheurísticas escolheram e porquê? | SA (T05–06, trajetória) e GA memético (T10–12, populacional + NAHC do P2). Uma de cada conceito; pelo menos uma multi-state, como o enunciado exige. |
| O GA "memético" foi dado nas aulas? | O GA sim (T09–T12). O memético é esse GA mais a procura local NAHC do P2; a ablação mostra o GA puro implementado. |
| Porque não Tabu Search / ILS / UMDA? | Ver secção 2: Tabu tem mais parâmetros sem ganho esperado; ILS sobrepõe-se ao MSNAHC/MSVNA; UMDA é menos defensável em paisagens rugosas; ES é contínuo; GRASP é single-state e construtivo. |
| O MSVNA não ultrapassa os 10⁷? | A convenção (igual à do P2): um reinício só começa se o orçamento ainda não foi esgotado; a procura local em curso conclui-se sempre. Excede apenas para terminar a última iteração; nunca inicia iteração nova depois do orçamento. (Documentado na Secção 2.) |
| (Relatório antigo) Porque testes bilaterais se a aula T15 fala de unilaterais? | Bilaterais são mais conservadores; a direção vem do delta de Cliff (e do rank-biserial no Wilcoxon). Evita duplicar a taxa de erro tipo I com duas hipóteses direcionais. |
| Como garantiram comparação justa? | Mesmo harness, mesmas seeds, mesmo orçamento e aquecimento para os 6 algoritmos; avaliação incremental validada contra a completa. |
| Porque pm = 1/n e crossover uniforme? | Resultado do tuning (triagem de 36 combinações + fase 2 a 10⁷); pm ≥ 0,02 degrada muito; uniforme + 1/n foram os melhores. |
| Porque é que o GA estagna? | Perda de diversidade: com LS em cada descendente a população converge para ótimos locais e a recombinação deixa de gerar saltos; a ablação mostra que a LS domina o desempenho. |
| Qual é a métrica principal? | Avaliações da função objetivo (como o enunciado pede); os tempos de CPU são secundários e dependem da máquina/implementação. |

---

## 10. Passos finais

1. **Abrir `P3/Assignment_delivery/Report.docx` no Word** e exportar/salvar
   como PDF (`Report.pdf`) — fazer manualmente (a conversão automática não
   funcionou nesta máquina).
2. Atualizar o `P3_submission.zip` com o novo `Report.pdf` (e o `Report.docx`
   se quiserem) antes de submeter. **O ZIP atual ainda contém o relatório
   antigo (datado de 20/11).**
3. Submeter o ZIP na Tutoria até **05/12/2026, 23:59**.
4. Comparecer às discussões: **10/12, 15/12 e 17/12**.
5. Revisão humana final: conferir nomes, números e paginação no PDF regenerado.
6. (Decisão do grupo) nada foi commitado; se quiserem versionar as alterações
   (`make_report.py`, `HANDOVER.md`, `Report.docx`), façam commit depois da
   revisão final.

---

## 11. Friedman, Wilcoxon e Holm: justificação (relatório novo, 05/12/2026)

O professor autorizou estes testes extra. Ficam no relatório novo
(`Report_novo.pdf`, Secção 5) como **análise complementar**; a evidência
principal continua a ser o Kruskal-Wallis e o Mann-Whitney por instância.

### Não são testes para os empates

Nenhum dos três serve para tratar empates. Os empates são tratados **dentro**
de cada teste:

- os valores empatados recebem a média das posições que ocupam (KW, MW e
  Friedman);
- a variância da estatística é corrigida para empates (o SciPy faz isto por
  omissão, como o professor aceitou);
- no Wilcoxon, as diferenças nulas são excluídas.

### Os dois níveis de análise

| Nível | Dados | "Há diferenças?" | "Qual é melhor?" |
|---|---|---|---|
| Por instância | 30 execuções independentes por algoritmo | Kruskal-Wallis | Mann-Whitney (unilateral) |
| Sobre as 9 instâncias | 1 média por algoritmo e instância, emparelhadas pela instância | **Friedman** | **Wilcoxon** (unilateral) |

Os dois níveis respondem a perguntas diferentes:

- **Por instância:** *nesta instância, o SA é melhor do que o GA?*
- **Global:** *no conjunto das instâncias, a ordem dos algoritmos mantém-se?*

Um algoritmo podia ganhar por muito numa instância e perder em todas as outras;
os testes por instância mostram isso caso a caso, o Friedman e o Wilcoxon
resumem-no numa conclusão global. Neste trabalho as duas análises concordam,
o que reforça a conclusão.

### O que faz cada teste

- **Friedman**: equivalente ao Kruskal-Wallis para dados emparelhados. Em cada
  instância (bloco) ordenam-se os 6 algoritmos pela média, de 1 (melhor) a 6
  (pior). H₀: todos têm o mesmo desempenho, logo as somas de ranks Rⱼ seriam
  semelhantes.
  `χ²_F = 12/(Nk(k+1)) · ΣRⱼ² − 3N(k+1)`, com N = 9 e k = 6, dá 37,35;
  com a correção de empates `1 − Σ(t³−t)/(N(k³−k)) = 1 − 180/1890 = 0,905`
  dá **χ²_F = 41,28**, p = 8,2×10⁻⁸ (valor crítico χ²₀,₀₅(5) = 11,07).
  Ranks médios: SA 1,50; GA 2,17; MSNAHC 3,06; MSVNA 3,28; VNA 5,00; NAHC 6,00.
- **Wilcoxon de postos sinalizados**: equivalente ao Mann-Whitney para dados
  emparelhados. Para cada par, d = média(A) − média(B) em cada instância;
  excluem-se os d = 0, ordenam-se os |d| e somam-se os ranks das diferenças
  positivas (W⁺) e negativas (W⁻). Exemplo SA vs GA: d = 0 nas três uf20, as
  outras 6 diferenças são todas positivas, W⁺ = 21, W⁻ = 0, p exato = 1/2⁶ =
  0,0156.
- **Holm**: não é um teste, é uma correção para comparações múltiplas. Com 15
  testes a α = 0,05, a probabilidade de pelo menos um falso positivo chegaria
  a 1 − 0,95¹⁵ ≈ 54 %. Ordenam-se os m valores p e compara-se o i-ésimo menor
  com α/(m − i + 1); pára-se no primeiro que não é rejeitado.

Faz sentido ter os três juntos porque se complementam: o Friedman diz **se** há
diferenças, o Wilcoxon diz **quais**, e o Holm torna válidas as muitas
comparações do Wilcoxon (e do Mann-Whitney). Só um deles não faria sentido.

### Resultados e como os interpretar

- **Friedman**: rejeita H₀; a ordem global é SA, GA, MSNAHC, MSVNA, VNA, NAHC.
- **Wilcoxon + Holm (15 pares)**: os 9 pares com p = 1/512 = 0,0020 passam
  (limiares 0,05/15 = 0,0033 a 0,05/7 = 0,0071). Conclusão: SA, GA, MSNAHC
  e MSVNA > VNA > NAHC.
- **Não separa SA de GA, nem SA/GA de MSNAHC/MSVNA**: nas uf20 a diferença é 0
  (todos no ótimo), essas instâncias são excluídas e sobram n = 6; o menor p
  possível é 1/64 = 0,0156, que nunca passa 0,05/6 = 0,0083. É **falta de
  dados, não evidência de equivalência**. Nesses pares, quem decide é o
  Mann-Whitney por instância (30 execuções), que mostra diferenças
  significativas nas seis uf100/uf250.
- **Holm no Mann-Whitney**: não altera nenhuma conclusão; o caso mais próximo
  (SA vs GA em uf100-03, p = 0,0053) fica abaixo do limiar 0,05/2 = 0,025.

### Diferenças em relação à versão anterior

- **Wilcoxon unilateral** (antes bilateral), coerente com o Mann-Whitney
  unilateral e com a aula T15 ("A é melhor do que B"). Com o bilateral,
  nenhum par passava o Holm (menor p = 0,0039 > 0,0033).
- O relatório mostra as **contas com os ranks** para o Friedman e o Wilcoxon,
  como faz para o Mann-Whitney.
- **Atenção:** `scripts/analyze.py` ainda calcula o Mann-Whitney e o Wilcoxon
  bilaterais, por isso `results/mannwhitney.csv` e `results/wilcoxon.csv` não
  coincidem com as Tabelas 8 e 10 do relatório novo.

### Respostas para a discussão

| Pergunta provável | Resposta preparada |
|---|---|
| Porque têm Friedman e Wilcoxon além do KW e MW? | Os testes por instância comparam os algoritmos em cada problema; o Friedman e o Wilcoxon verificam se a ordem se mantém no conjunto das instâncias. As duas análises concordam. |
| O que é o Friedman? | O Kruskal-Wallis aplicado aos ranks dentro de cada instância (dados emparelhados). |
| O que é o Wilcoxon? | O Mann-Whitney para dados emparelhados: usa os sinais e os ranks das diferenças por instância. |
| Para que serve o Holm? | Para controlar os falsos positivos quando se fazem muitos testes; compara o i-ésimo menor p com α/(m − i + 1). |
| Porque é que o Wilcoxon não separa o SA do GA? | Nas uf20 a diferença é zero e essas instâncias saem; com 6 instâncias o menor p possível é 1/64, acima do limiar de Holm. É falta de dados; o Mann-Whitney por instância mostra que o SA é melhor. |
| Como tratam os empates? | Ranks médios para valores empatados e correção da variância (o SciPy faz por omissão); no Wilcoxon excluem-se as diferenças nulas. |

