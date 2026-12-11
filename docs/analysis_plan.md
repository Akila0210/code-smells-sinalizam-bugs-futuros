# Plano de análise

Escrito antes de calcular qualquer associação entre *smells* e *bugs*. As mudanças estão listadas no fim. Nos
*scripts*, as questões de pesquisa se chamam RQ1 a RQ3. No TCC, QP1 a QP3.

## 1. Unidade e bases de análise

* A unidade é o arquivo `.py` de produção existente em T (38.727 arquivos, 76 projetos).
* Ficam fora de todas as análises os arquivos com LOC = 0 em T (3.481), os da correção do filtro de produção (78) e
  os arquivos com erro de sintaxe no DPy (19). Restam 35.160 arquivos.
* Com o erro `NoneType` do DPy, os *smells* de *design*, `n_det` e `smelly` ficam ausentes, e os *smells* de
  implementação são mantidos.
* A QP1, a QP3 e os *smells* de *design* da QP2 usam os 32.462 arquivos sem erros do DPy. Os *smells* de implementação
  da QP2 usam os 35.160 arquivos.

## 2. Variáveis

* `buggy` indica pelo menos um *commit* introdutor de *bug* (correções em (T, 16 de setembro de 2026], introdutor de
  qualquer data).
* `n_det` conta as detecções dos 17 *smells* analisados (sem Hub-like Modularization e Broken Hierarchy).
* `smelly` indica `n_det` > 10 (sensibilidade com > 0, > 5 e > 20).
* Tamanho e *churn* entram como `log1p`, padronizados.

## 3. Modelos (R, `glmer` do lme4, binomial, Laplace, bobyqa, com glmmTMB e depois GEE como alternativas)

* A QP1 usa o teste U de Mann-Whitney sobre *bugs* por KLOC, o delta de Cliff com IC por *bootstrap*, o modelo
  `buggy ~ smelly + (1|projeto)` e a comparação da mediana e da média da densidade em cada projeto.
* A QP2 ajusta `buggy ~ s_k + (1|projeto)` para cada um dos 16 *smells* (sem Missing Default), com correção de Holm, e
  um modelo conjunto com os 16 *smells* mais tamanho e *churn*, com correção de Holm sobre os termos de *smell* e VIF.
* A QP3 ajusta `buggy ~ smelly + tamanho + churn + (1|projeto)` e um modelo secundário com `log1p(n_det)`.

## 4. Análises de sensibilidade

A S1 descarta os arquivos com erros do DPy. A S2 descarta networkx e Flexget. A S3 deixa de fora um projeto por vez
para Deep Hierarchy, Rebellious Hierarchy e Long Lambda Function. A S4 usa os cortes 0, 5 e 20. A S5 conta apenas os
introdutores feitos até T. A S6 descarta os 8 projetos com menos de 10 correções. A S7 mantém apenas os 48 projetos
sorteados do funil.

## Mudanças (todas antes de qualquer análise de *smells* e *bugs*)

* Correção do filtro de produção. Os 78 arquivos que o filtro deixou passar (testes com nome no plural, diretórios de
  *benchmarks* e de dados de teste dentro dos pacotes) são marcados em `fora_recorte` e excluídos.
* A S6 lista 8 projetos. A regra é ter menos de 10 correções, e uma nota anterior listava 6.
* O IC do delta de Cliff usa *bootstrap* de percentis, porque o pacote `effsize` não estava disponível.

## Análises *post hoc* (acrescentadas depois dos primeiros resultados)

Nenhuma delas substitui uma estimativa planejada, e o artigo as marca como *post hoc*.

* A S1' mantém os arquivos com o erro `NoneType` do DPy e define `smelly` apenas pelos *smells* de implementação (mais
  de 10 detecções).
* A S8 refaz o rótulo de *bug* a partir de um conjunto mais estrito de correções. Ela descarta os *commits*
  automáticos (`pre-commit.ci`, `[bot]`, dependabot, renovate), os *commits* cujo assunto declara um tipo que não é
  correção (Conventional Commits `feat|refactor|docs|chore|test|ci|perf|build|style`, ou as marcas `[ENH]`, `DOC:`,
  `MNT`, `MAINT`, `TST`, `BLD`, `PERF`, `STY`, `TYP`, `DEP`, `CI`) e as correções que tocam mais de 10 arquivos de
  produção (15.045 das 16.157 correções mantidas). Uma variante também exige `fix`, `bug` ou `bugfix` (14.129
  mantidas).
* A S9 usa *splines* naturais (df = 5) para log1p(LOC) e log1p(churn) no lugar dos termos log-lineares, no modelo
  principal da QP3, nos cortes da S4 e no modelo conjunto da QP2.
* A S10 acrescenta as correções anteriores (com as mesmas regras de termos de correção e de termos cosméticos) que
  tocaram o arquivo nos 24 meses anteriores a T e o número de autores distintos nesse período. As duas vêm do
  `historico_antes_T.py`, que reproduz o `churn_24m_antes_T` com o mesmo percurso do git do `szz.py`.
* A heterogeneidade é medida com uma inclinação aleatória para `smelly` (e, uma de cada vez, para Long Message Chain e
  Empty Catch Block), um teste de razão de verossimilhança contra o modelo com intercepto aleatório e o intervalo de
  predição de 95% exp(b ± 1,96 dp).
* Os modelos de contagem da QP1 são GLMMs binomiais negativos (glmmTMB, nbinom2) de `n_introdutores` sem termo de
  tamanho, com *offset* log(LOC) e com uma *spline* para o tamanho. Eles também dão a elasticidade dos introdutores em
  relação às LOC no geral e em cada grupo.
* Os grupos da QP2 são comparados com um contraste de Wald entre a média do log da OR dos 6 *smells* de *design* e a
  dos 10 *smells* de implementação no modelo conjunto.
* A validação do SZZ foi executada de novo. O `valida_pydriller.py` compara com o PyDriller 2.10 todas as 13 correções
  do falcon, 40 correções aleatórias do django e 20 correções aleatórias de quatro projetos sorteados (semente 2027),
  como conjuntos de pares de *commit* introdutor e arquivo em T.
* A precisão da heurística de correção é estimada em uma amostra aleatória estratificada de 399 das 16.157 correções
  (semente 2027, alocação proporcional por projeto, pelo menos 2 por projeto). Cada correção é rotulada como `fix`,
  `not_fix` ou `undecidable` a partir da mensagem completa e do *diff*, e o *pull request*, a *issue* ou o *ticket*
  vinculado é consultado nos casos em aberto. A precisão é reportada com IC de Wilson e, ponderada pelo estrato, com
  *bootstrap* estratificado, no geral e nas correções que a S8 mantém e remove, com e sem os termos fortes. A amostra
  tem um único avaliador, então a concordância entre avaliadores não é reportada. Os arquivos estão em `validation/`.

## Análises acrescentadas depois da banca (dezembro de 2026)

A banca examinadora do TCC avaliou o trabalho em 2 de dezembro de 2026. Duas outras análises respondem às suas
perguntas. Nenhuma delas substitui uma estimativa planejada, e o TCC as marca como *post hoc*.

* A S11 refaz os rótulos dos arquivos com janelas de observação de 6 e de 12 meses depois de T. Ela mantém apenas as
  correções feitas até 16 de março de 2025 e até 16 de setembro de 2025 e reaproveita os pares da execução do SZZ de
  24 meses (`janelas_szz.py`), de modo que um arquivo tem *bug* quando uma dessas correções remonta a um introdutor
  que o modificou. Ela reajusta com esses rótulos o modelo da QP1 sem covariáveis e o modelo principal da QP3.
* A S12 retira o *churn* do modelo principal da QP3. O *churn* anterior a T pode resultar em parte de *smells* que já
  estavam presentes, o que o colocaria no caminho entre *smells* e *bugs*. Um modelo com o *churn* e sem o tamanho
  também é ajustado, para comparação. As duas usam a mesma base, as mesmas transformações e o mesmo estimador do
  modelo principal (`analise_banca.R`).
