# Nota de alinhamento — Trabalho 3 (MAXSAT)

**Para:** Rodrigo Guerreiro  
**De:** Dinis Custódio  
**Data:** 06/12/2026  
**Assunto:** Merge do commit `48632b2`, correção do orçamento e versão final do P3

## 1. O que fiz

Fiz pull do teu commit `48632b2` (“Update relatorio, imagens e scripts”) e integrei-o
no branch `Main` com o merge `8484ef4`. A tua revisão e o `REVISAO_DECISOES.md`
são úteis e ficam no repositório como material de apoio à discussão.

O `Report_novo.docx` não foi adotado como relatório final. Não é uma questão de
preferência de estilo: ele foi construído sobre os resultados antigos e mantém
uma decisão de orçamento que, depois de rever o enunciado e os dados, me parece
demasiado arriscada para a submissão.

## 2. O problema principal: orçamento do MSVNA/MSNAHC

O enunciado pede “approximately the same total number of objective function
evaluations to each independent run”, com a sugestão de 10⁷ avaliações.

No teu relatório, o MSVNA excede os 10⁷ em **174 das 180 execuções** de
uf100/uf250, com máximo de **20 626 563** avaliações. O MSNAHC chega a
**10 001 605**. A convenção que documentaste — “um novo reinício só começa se o
orçamento ainda não estiver esgotado; a subida em curso termina sempre” — é
compreensível e transparente, mas não garante um orçamento aproximadamente igual:
20,6M é mais do dobro de 10M. O facto de o P2 ter tido 20/20 com a mesma convenção
não é uma garantia para o P3; é precisamente o tipo de ponto que pode ser
questionado na discussão.

Por isso, optei por corrigir o limite no código e reexecutar, em vez de o
documentar como aceite.

## 3. O segundo problema: curvas de convergência

No VNA/MSVNA, o checkpoint só era preenchido quando havia melhoria. No fim, os
pontos em falta eram preenchidos com o melhor final, o que fazia a curva mostrar
o melhor valor antes de ele ter sido encontrado. Corrigi a instrumentação para
atualizar o checkpoint após cada avaliação. A verificação final tem **0
violações em 1620 execuções**.

## 4. O que foi alterado

- `VNA.java`, `MSVNA.java`, `NAHC.java`, `MSNAHC.java`: limite de avaliações
  imposto dentro de cada algoritmo; o VNA desfaz os flips pendentes quando
  aborta a meio de uma vizinhança.
- `SelfTest.java` + `Main selftest`: 270 `setAssignment`, 5550 `delta` e 5550
  flips comparados com avaliação completa nas 9 instâncias.
- Rerun completo: 6 algoritmos × 9 instâncias × 30 execuções × 10⁷ avaliações
  = **1620 execuções**; máximo `totalEvals` = **10 000 000**; **0 overruns**.
- Análise atualizada com IC bootstrap, AUC, ε², delta de Cliff, ranks médios
  descritivos, verificação das curvas e uso do orçamento. O Friedman e o
  Wilcoxon foram removidos por conduzirem às mesmas conclusões do
  Kruskal-Wallis e do Mann-Whitney; o Holm mantém-se nas comparações pairwise.
- Relatório final: **8 páginas**, DOCX + PDF, datado de 5/12/2026.
- ZIP final: **194 entradas**, **2 428 739 bytes** (cerca de 2,4 MB), testado a
  partir de uma extração limpa (compilação, `Main selftest` e execução curta).

## 5. O que mudou nos números

| Métrica | Versão antiga (`Report_novo`) | Versão corrigida |
|---|---:|---:|
| Gap médio do MSVNA | 3,83 | 3,94 |
| Rank médio do MSVNA | 3,28 | 3,33 |
| Rank médio do MSNAHC | 3,06 | 3,00 |
| Execuções acima de 10⁷ | 174/180 (MSVNA, uf100/uf250) | 0/1620 |
| Ótimos do MSVNA | 96/270 | 96/270 |

As conclusões principais mantêm-se: o SA é o melhor (213 ótimos, gap 0,23,
rank 1,50), o GA memético é segundo (127, 0,88, 2,17), e ambos batem os quatro
algoritmos do P2 nas instâncias uf100/uf250. O MSVNA mantém os 96 ótimos; perde
apenas uma pequena fração de gap/rank com o limite corrigido.

## 6. O que fica do teu commit

- `REVISAO_DECISOES.md`: fica como documento histórico e de apoio à discussão,
  com uma nota no topo a dizer que a convenção de orçamento foi substituída.
- `Report_novo.docx`: fica local e no histórico do Git, mas **não** vai no ZIP
  nem deve ser submetido.
- `fig1_boxplot_uf250.png` e `fig2_convergencia.png`: não são usadas no
  relatório final; o relatório usa `box_main.png` e `conv_main.png`.
- As tuas melhorias textuais (referências às aulas, testes bilaterais, Java 17+)
  foram lidas e algumas já estavam/também estão na versão final; o relatório
  final é gerado por `make_report.py` a partir dos resultados corrigidos.

## 7. O que preciso de ti

1. Lê o `Report.pdf` final (8 páginas) e o `README.txt` do ZIP.
2. Diz-me se concordas com a versão corrigida ou se vês algum problema antes de
   eu fazer push.
3. Se concordares, faço push do `Main` (está 4 commits à frente do
   `origin/main`) e o ZIP fica pronto a submeter.

Para a discussão, a resposta atualizada à pergunta “O MSVNA não ultrapassa os
10⁷?” é: **não ultrapassa**; o limite passou a ser verificado dentro do
algoritmo, o VNA desfaz os flips pendentes e nenhuma das 1620 execuções excedeu
10⁷. O P2 tinha o mesmo bug no VNA/MSVNA; o P3 foi reexecutado com a correção e
os valores podem diferir ligeiramente do relatório do P2.

Obrigado,  
Dinis
