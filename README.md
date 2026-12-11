# Análise da relação entre code smells e bugs em projetos open source em Python (pacote de replicação)

Este repositório acompanha o Trabalho de Conclusão de Curso (TCC) de Áquila Costa Medeiros, orientado pela Profa.
Dra. Carla Ilane Moreira Bezerra, no curso de Sistemas de Informação da Universidade Federal do Ceará (UFC), Campus
Quixadá, em 2026. O TCC foi escrito como artigo, *Análise da relação entre code smells e bugs em projetos open source
em Python*. Além do *pipeline* e das análises do estudo, o repositório traz

* duas análises acrescentadas depois que a banca examinadora avaliou o TCC, em dezembro de 2026, a S11 (janelas de
  observação de 6 e de 12 meses) e a S12 (o modelo da QP3 sem o *churn*), na [seção 1.3](#secao-1-3),
* as versões em português das duas figuras, na [seção 1.4](#secao-1-4).

As tabelas, figuras e seções citadas abaixo são as do TCC, em que as questões de pesquisa se chamam QP1, QP2 e QP3.

O repositório reúne tudo o que é preciso para reproduzir o estudo, ou seja, o funil de seleção dos projetos, o
filtro de código de produção, a detecção de *smells* com o DPy, os rótulos de *bugs* do SZZ, o *dataset* no nível de
arquivo, as análises estatísticas planejadas e *post hoc*, a comparação da nossa implementação do SZZ com o PyDriller
e a amostra rotulada usada para estimar a precisão da heurística de identificação de correções.

O estudo fixa um *snapshot* `T` de 76 projetos Python de código aberto, o último *commit* feito até o fim de
16 de setembro de 2024 (UTC menos 3 horas). Ele mede os *code smells* dos 38.727 arquivos de produção existentes em
`T` e os relaciona às alterações introdutoras de *bugs* que o SZZ encontra nos 24 meses seguintes a `T`.

O pacote pode ser usado de três formas, da mais rápida para a mais demorada.

| Objetivo | Tempo | O que é preciso | Seção |
|---|---|---|---|
| Reproduzir todas as tabelas, figuras e números do artigo a partir do *dataset* | cerca de 35 min | R 4.3, Python 3 | [1](#secao-1) |
| Reconstruir o *dataset* a partir das saídas brutas do DPy e do SZZ | cerca de 1 min | Python 3 | [2](#secao-2) |
| Executar todo o *pipeline* de novo (GitHub, DPy, SZZ) | dias | Windows para o DPy, Linux, macOS ou WSL para o SZZ, git, rede | [3](#secao-3) |

Os nomes de arquivos, de colunas e de variáveis e os códigos das categorias estão em português, como nos *scripts*
originais. Os comentários dos *scripts* e as mensagens que eles imprimem estão em inglês. As seções
[5](#secao-5) e [6](#secao-6) explicam os identificadores.

## Organização do repositório

```
scripts/                 todo o código, execute cada comando a partir desta pasta
  analise.R              análises planejadas, QP1 a QP3 e análises de sensibilidade S1 a S7
  analise_posthoc.R      análises post hoc, S1', S8, S9, S10, inclinações aleatórias, modelos de contagem, contraste entre grupos
  figura_qp2.R           Figura 1 (rótulos em inglês)
  figura_rq3_projetos.R  Figura 2 (rótulos em inglês)
  janelas_szz.py         S11, rótulos de bug com janelas de 6 e 12 meses a partir dos pares do SZZ
  analise_banca.R        S11 e S12, análises acrescentadas depois da banca
  figura_qp2_pt.R        Figura 1 (versão em português)
  figura_rq3_projetos_pt.R  Figura 2 (versão em português)
  densidade_extra.R      outras especificações da densidade de bugs (QP1)
  numeros_texto.R        números citados no texto do artigo que não estão em nenhuma tabela
  consolidar_dataset.py  monta data/dataset_arquivos.csv a partir das saídas brutas das ferramentas
  funil_*.py             funil de seleção dos projetos (busca no GitHub, medidas em T, filtros, issues, código gerado)
  preparar_repos.py      clona a amostra, encontra T, aplica o filtro de código de produção, executa o DPy
  run_dpy.bat            executa o DPy em T em todos os projetos da amostra (Windows)
  contar_smells.py       conta os arquivos afetados por cada smell (regra de parada da amostra)
  regra_concentracao.py  regra de parada da ampliação da amostra
  dpy_config.json        limiares do DPy
  szz.py, run_szz.sh     nossa implementação do SZZ básico e o script que a executa em todos os projetos
  resumo_szz.py          junta os resumos do SZZ de todos os projetos em uma tabela
  historico_antes_T.py   correções e autores nos 24 meses anteriores a T (análise post hoc S10)
  valida_pydriller.py    comparação do szz.py com o SZZ básico do PyDriller em uma amostra aleatória de correções
data/
  dataset_arquivos.csv   dataset da análise, uma linha por arquivo de produção existente em T (38.727 linhas)
  historico_antes_T.csv  histórico de cada arquivo antes de T (entrada da S10)
  buggy_janelas.csv      rótulos de bug de cada arquivo com janelas de 6, 12 e 24 meses (entrada da S11)
  fixes_por_janela.csv   correções de cada projeto em cada janela
  selection/             saídas do funil de seleção
  sample/                amostra final (76 projetos), manifesto com T e os diretórios de pacote, listas de revisão
  dpy/                   saídas brutas do DPy, contagem de smells por projeto, comparação das duas execuções do DPy
  szz/                   saídas e resumo do SZZ por projeto
validation/
  amostra_399_fix_commits.csv   amostra aleatória estratificada de 399 correções
  rotulos.csv                   rótulo de cada correção da amostra
  analise_validacao.py          precisão da heurística de identificação de correções
  estimativa_rotulo_arquivo.py  proporção esperada de rótulos de arquivo errados, dada essa precisão
results/                 saídas das análises planejadas e do numeros_texto.R (tabelas, Figura 1, logs, sessionInfo)
results/posthoc/         saídas das análises post hoc (inclusive S11 e S12), Figura 2 e comparação com o PyDriller
results/pt/              versões em português das duas figuras
docs/analysis_plan.md    plano de análise (ver a observação da seção 1.1)
```

## Requisitos

| Software | Versão usada | Necessário para |
|---|---|---|
| R | 4.3.3 | seções 1 e 3 |
| Pacotes do R | `lme4` `1.1-35.1`, `glmmTMB` 1.1.8, `geepack` 1.3.10, `car` `3.1-2`, `data.table` 1.14.10, `ggplot2` 3.4.4, `jsonlite` 1.8.8 | seção 1 |
| Python | 3.10 ou mais recente, só a biblioteca padrão (exceto pelo PyDriller, ver abaixo) e o pandas no `janelas_szz.py` | todas as seções |
| git | 2.30 ou mais recente | seção 3 |
| PyDriller | 2.10 | apenas `valida_pydriller.py` |
| DPy | 0.0.6, o executável `DPy.exe` para Windows do pacote de replicação do DPy no Zenodo (registro 14283946) | apenas a detecção de smells |

No Ubuntu 24.04, os pacotes da distribuição trazem exatamente essas versões do R.

```
sudo apt-get install r-base-core r-cran-lme4 r-cran-data.table r-cran-glmmtmb r-cran-geepack r-cran-car r-cran-ggplot2 r-cran-jsonlite
pip install pydriller==2.10 pandas
```

As figuras usam o dispositivo `cairo_pdf` e a família de fontes Times, então o R precisa do Cairo e de uma fonte
compatível com Times.

<a id="secao-1"></a>
## 1. Reproduzir os resultados a partir do *dataset*

Execute todos os comandos a partir de `scripts/`. Os tempos abaixo foram medidos em uma máquina Linux e dão apenas a
ordem de grandeza.

### 1.1 Análises planejadas (Tabelas 2 a 6 e Figura 1), cerca de 11 min

```
cd scripts
Rscript analise.R ../data/dataset_arquivos.csv ../results
Rscript figura_qp2.R ../results ../results/qp2_forest.pdf
```

O `analise.R` segue o `docs/analysis_plan.md`, cujas seções 1 a 4 e cuja lista de mudanças foram escritas antes de
qualquer associação entre *smells* e *bugs* ser calculada. As últimas seções do plano descrevem as análises *post
hoc*, acrescentadas depois dos primeiros resultados e depois da banca. O *script* ajusta os modelos logísticos de
efeitos mistos com intercepto aleatório por projeto (`glmer` com aproximação de Laplace e otimizador `bobyqa`, com
`glmmTMB` e depois GEE como alternativas), executa o teste de Mann-Whitney, calcula o delta de Cliff com intervalo
por *bootstrap*, aplica a correção de Holm, calcula os fatores de inflação da variância e executa as análises de
sensibilidade S1 a S7. Ele imprime o andamento e o salva em `results/log_analise.txt`.

Todo passo aleatório usa uma semente fixa. Os ajustes dos modelos usam aritmética de ponto flutuante, então as casas
decimais mais distantes de algumas estimativas podem mudar de uma execução ou de um sistema para outro. Na precisão
do artigo, isso muda um valor que conhecemos, o limite superior do intervalo de confiança de Deep Hierarchy na
Tabela 4, que sai como 3,41 ou 3,42 conforme o sistema.

### 1.2 Análises *post hoc* (Figura 2 e os números *post hoc*), cerca de 15 min

```
Rscript analise_posthoc.R ../data ../results/posthoc
Rscript figura_rq3_projetos.R ../data ../results/posthoc/rq3_projects.pdf ../results/posthoc/rs_or_por_projeto_ic.csv
Rscript densidade_extra.R ../data > ../results/posthoc/densidade_extra.txt
```

O R imprime avisos sobre os nós internos das *splines* (`shoving 'interior' knots`). Muitos arquivos têm *churn*
zero, então alguns nós da *spline* do *churn* caem na borda, e o R os desloca um pouco para dentro antes do ajuste.

O `analise_posthoc.R` aceita um terceiro argumento opcional que executa só algumas de suas partes, por exemplo
`Rscript analise_posthoc.R ../data ../results/posthoc strict,count`. As partes são estas.

| Parte | Conteúdo |
|---|---|
| `rs` | inclinação aleatória para *smelly* (e para Long Message Chain e Empty Catch Block), teste de razão de verossimilhança, intervalos de predição |
| `spl` | S9, *splines* naturais para tamanho e *churn* (modelo principal, cortes, modelo conjunto da QP2) |
| `strict` | S8, rótulo de *bug* refeito a partir de um conjunto mais estrito de correções |
| `count` | modelos mistos binomiais negativos do número de *commits* introdutores de *bugs* (QP1) |
| `none` | S1', arquivos com o erro `NoneType` do DPy mantidos e *smelly* definido pelos *smells* de implementação |
| `grp` | contraste de Wald entre *smells* de *design* e de implementação no modelo conjunto |
| `prior` | S10, correções e autores nos 24 meses anteriores a `T` (lê `data/historico_antes_T.csv`) |

<a id="secao-1-3"></a>
### 1.3 Análises acrescentadas depois da banca (S11 e S12), cerca de 3 min

```
python janelas_szz.py ../data/szz ../data
Rscript analise_banca.R ../data ../results/posthoc > ../results/posthoc/log_banca.txt
```

A banca perguntou por que a janela de observação tem 24 meses e se controlar o *churn* remove parte do efeito dos
*smells*. O `janelas_szz.py` responde à primeira pergunta sem executar o SZZ de novo. Ele reaproveita os pares de
correção e *commit* introdutor de `data/szz/`, mantém apenas as correções feitas até 16 de março de 2025 (6 meses) ou
até 16 de setembro de 2025 (12 meses) e marca um arquivo como *buggy* quando uma dessas correções remonta a um
*commit* introdutor que o modificou. Para conferência, ele refaz também o rótulo de 24 meses e para se esse rótulo
for diferente da coluna `buggy` da saída do SZZ. Ele grava `data/buggy_janelas.csv` e `data/fixes_por_janela.csv`,
que já estão no repositório, e imprime a proporção de arquivos com *bug* e o número de projetos com menos de 10
correções em cada janela. Essas proporções são calculadas sobre os 38.727 arquivos existentes em `T` (9,6%, 13,9% e
20,9%). O artigo reporta as proporções na base da QP1 e da QP3, de 32.462 arquivos (9,2%, 13,8% e 21,3%), que o
`analise_banca.R` imprime.

O `analise_banca.R` ajusta o modelo da QP1 sem covariáveis e o modelo principal da QP3 com os rótulos de 6 e de 12
meses (S11), além do modelo principal da QP3 sem o *churn* e com o *churn*, mas sem o tamanho (S12). Ele usa a mesma
base, as mesmas transformações e o mesmo estimador do `analise.R` e grava `results/posthoc/s11_s12_modelos.csv` e
`results/posthoc/sessionInfo_banca.txt`. A razão de chances de *smelly* no modelo principal da QP3 é 1,37 com 6
meses, 1,27 com 12 meses e 1,30 com 24 meses, e 1,31 sem o *churn*.

<a id="secao-1-4"></a>
### 1.4 Figuras em português, poucos minutos

```
mkdir ../results/pt
Rscript figura_qp2_pt.R ../results ../results/pt/qp2_forest_pt.pdf
Rscript figura_rq3_projetos_pt.R ../data ../results/pt/rq3_projects_pt.pdf ../results/pt/rs_or_por_projeto_ic.csv
```

São o `figura_qp2.R` e o `figura_rq3_projetos.R` com os rótulos em português. Eles leem as saídas da seção 1.1, que
já estão no repositório, e o *dataset*. O R precisa rodar em uma *locale* UTF-8 para escrever os acentos, o que é o
padrão do R 4.2 ou mais recente no Windows e das *locales* usuais do macOS e do Linux. Em uma *locale* `C` simples, o
R imprime um aviso sobre `n<U+00E3>o significativo` e os acentos saem errados. No Windows, o `mkdir ../results/pt`
falha se a pasta já existir, o que não causa problema.

### 1.5 Números do texto, poucos segundos

```
Rscript numeros_texto.R ../data > ../results/numeros_texto.txt
```

Este comando imprime os números que o texto das Seções 3 a 6 cita e que não estão em nenhuma tabela ou outra saída.
Entre eles estão os totais da execução do SZZ, a proporção de *ghost commits*, as linhas da Tabela 3 sobre tamanho,
*churn* e densidade, a proporção das detecções dos quatro *smells* mais comuns, o modelo com efeito fixo da Seção 4.3
e o resultado da comparação entre as duas execuções do DPy. Os blocos da saída usam a numeração dos *scripts*,
como "III-A" e "Table II" (ver a correspondência na seção 1.8).

### 1.6 Precisão da heurística de identificação de correções, poucos segundos

```
cd ../validation
python analise_validacao.py amostra_399_fix_commits.csv rotulos.csv .
python estimativa_rotulo_arquivo.py ../data 0.75
cd ../scripts
```

O primeiro comando grava `amostra_399_rotulada.csv` e `resultados_validacao.txt`. O arquivo de texto traz a precisão
geral, a precisão das correções que a S8 mantém e das que ela remove, a precisão com e sem os termos fortes `fix` e
`bug`, as categorias dos falsos positivos e o que acontece com a precisão quando os rótulos marcados como de baixa
confiança são invertidos. O segundo comando converte a precisão dos *commits* na proporção esperada de rótulos de
arquivo com *bug* que dependem apenas de *commits* que não são correções.

### 1.7 De onde vem cada resultado do artigo

| Artigo | Arquivo |
|---|---|
| Tabela 2 (*smells*, limiares, prevalência) | `results/prevalencia_smells.csv`, com os limiares em `scripts/dpy_config.json` |
| Tabela 3 (QP1) | `results/qp1_principal.csv` e o bloco da QP1 em `results/numeros_texto.txt`, com os modelos de contagem em `results/posthoc/rq1_contagem.csv` |
| Tabela 4 e Figura 1 (QP2) | `results/qp2_univariado.csv`, `results/qp2_ajustado.csv`, `results/pt/qp2_forest_pt.pdf` (versão com rótulos em inglês em `results/qp2_forest.pdf`) |
| Tabela 5 (QP3) | `results/qp3_principal.csv` |
| Tabela 6 (sensibilidade) | linhas planejadas em `results/sens_qp1.csv`, `results/sens_qp2.csv` e `results/sens_qp3.csv`, linhas *post hoc* em `results/posthoc/modelos_*.csv`, `results/posthoc/s11_s12_modelos.csv` e `results/posthoc/rs_resumo.csv` |
| S11 e S12 (duração da janela, modelo sem *churn*) | `results/posthoc/s11_s12_modelos.csv`, `results/posthoc/log_banca.txt`, com as correções por janela em `data/fixes_por_janela.csv` |
| S3 (um projeto deixado de fora por vez) | `results/sens_s3_lopo.csv`, `results/sens_s3_lopo_resumo.csv` |
| Figura 2 e as diferenças entre projetos | `results/pt/rq3_projects_pt.pdf` (versão com rótulos em inglês em `results/posthoc/rq3_projects.pdf`), `results/posthoc/rs_resumo.csv`, `results/posthoc/rs_smells.csv`, `results/posthoc/rs_or_por_projeto_ic.csv` |
| Contraste entre *design* e implementação | `results/posthoc/rq2_grupos_ajustado.csv` |
| Modelos conjuntos da S8, da S9 e da S10 | `results/posthoc/s8_rq2_conjunto_*.csv`, `results/posthoc/s9_rq2_conjunto_splines.csv`, `results/posthoc/s10_rq2_conjunto_prior.csv` |
| Correções removidas pela S8, correções anteriores na S10 | `results/posthoc/log_posthoc_*.txt`, `results/posthoc/s8_descritiva.csv` |
| Especificações da densidade | `results/posthoc/rq1_contagem.csv`, `results/posthoc/densidade_extra.txt` |
| SZZ comparado com o PyDriller (133 correções) | `results/posthoc/comparacao_pydriller.csv` |
| Precisão da heurística de correção | `validation/resultados_validacao.txt` e a saída do `estimativa_rotulo_arquivo.py` |
| Contagens do funil da Seção 3.2 | saída do `funil_filtros.py` (seção 3.1 deste README), que roda sem rede sobre os arquivos de `data/selection/` |
| Outras contagens das Seções 3 a 6 | `results/numeros_texto.txt` |
| Versões dos pacotes | `results/sessionInfo.txt`, `results/posthoc/sessionInfo_posthoc.txt`, `results/posthoc/sessionInfo_banca.txt` |

<a id="secao-1-8"></a>
### 1.8 Correspondência com a numeração usada nos *scripts*

Os comentários dos *scripts* e algumas saídas, como o `numeros_texto.txt`, usam uma numeração própria, em inglês,
para as seções, tabelas e figuras. A tabela abaixo dá a correspondência com o TCC. A Tabela 1 do TCC, com as
definições dos *smells*, não vem de nenhum *script*.

| Numeração dos *scripts* | TCC |
|---|---|
| Section III, A (project selection) | Seção 3.2 |
| Section III, B (snapshot and window) | Seção 3.3 |
| Section III, C (smell detection) | Seção 3.4 |
| Section III, D (bug identification) | Seção 3.5 |
| Section III, E (dataset and variables) | Seção 3.6 |
| Section III, F (statistical analysis) | Seção 3.7 |
| Section IV, A to D (RQ1, RQ2, RQ3, sensitivity) | Seções 4.1 a 4.4 (QP1, QP2, QP3, sensibilidade) |
| Sections V and VI (discussion, threats to validity) | Seções 5 e 6 |
| Table I, II, III, IV, V | Tabela 2, 3, 4, 5, 6 |
| Fig. 1, Fig. 2 | Figura 1, Figura 2 |
| RQ1, RQ2, RQ3 | QP1, QP2, QP3 |

<a id="secao-2"></a>
## 2. Reconstruir o *dataset* a partir das saídas brutas das ferramentas

```
cd ../data/dpy
tar -xJf dpy_raw.tar.xz          # cria data/dpy/raw/<projeto>/
cd ../../scripts
python consolidar_dataset.py ../data
```

O `consolidar_dataset.py` junta as saídas do DPy em `data/dpy/raw/` e as do SZZ em `data/szz/` em uma linha por
arquivo de produção e grava `data/dataset_arquivos.csv`. No fim, ele compara suas contagens de *smells* com
`data/dpy/contagem_smells_final.csv` e imprime `OK, identical` quando elas coincidem. O arquivo novo é idêntico, byte
a byte, ao do repositório.

Os dois comandos abaixo conferem de novo a regra de parada da amostra a partir das mesmas saídas brutas. O segundo
imprime `RULE MET at batch 9`.

```
python contar_smells.py --manifesto ../data/sample/manifesto_amostra_final.csv --resultados ../data/dpy/raw --saida contagem.csv
python regra_concentracao.py --contagem contagem.csv --ordem ../data/selection/ordem_ampliacao_v3.csv --ate-lote 9
```

<a id="secao-3"></a>
## 3. Executar todo o *pipeline* de novo

O GitHub muda com o tempo, então a busca da seção 3.1 não vai devolver hoje os mesmos candidatos. Os arquivos de
`data/` são os usados no estudo, e cada etapa seguinte pode partir deles. As seções 3.2 a 3.6 trabalham sobre
*commits* fixos, porque `T` é o fim de 16 de setembro de 2024 e a janela de observação termina no fim de 16 de
setembro de 2026 (ambos em UTC menos 3 horas). Elas dão os mesmos resultados enquanto os projetos mantiverem seu
histórico no GitHub.

### 3.1 Funil de seleção

```
python funil_busca.py 3600 funnel
python funil_medir.py dono/nome <pasta_de_trabalho> >> funil_medidas_em_T.jsonl
python funil_filtros.py funnel/busca.jsonl funil_medidas_em_T.jsonl funnel
python funil_issues.py repos_sorteados.txt
python funil_gerado.py dono/nome <pasta_de_trabalho> >> funil_gerado.jsonl
```

O `funil_busca.py` busca no GitHub repositórios Python com pelo menos 1.000 estrelas que não são *forks*, não estão
arquivados, foram criados até `T` e receberam *push* depois de `T`. A API limita cada consulta a 1.000 resultados,
então o *script* divide a busca por faixas de estrelas. Ele para depois do número de segundos indicado e continua de
onde parou quando é executado de novo, até esvaziar sua fila. Ele grava `funnel/busca.jsonl`, o arquivo que o estudo
guarda como `data/selection/funil_busca_github.jsonl` (5.810 candidatos).

O `funil_medir.py` clona um candidato e imprime uma linha com seus *commits*, autores, pacotes e arquivos de produção
em `T`. Execute-o uma vez para cada candidato. O arquivo do estudo é `data/selection/funil_medidas_em_T.jsonl`.

Em seguida, o `funil_filtros.py` aplica o critério (f), pelo menos um *commit* nos 24 meses anteriores a `T`, o
critério (b), pelo menos 500 *commits* até `T`, e o critério (c), pelo menos cinco autores até `T`. Ele também remove
tutoriais, *templates* e listas, projetos sem um pacote Python detectável e projetos com mais de 1.000 arquivos de
produção. Ele imprime quantos candidatos cada filtro remove e quantos restam, 2.123 dos 5.810. Para obter os números
do artigo, execute-o sobre os arquivos do estudo.

```
python funil_filtros.py ../data/selection/funil_busca_github.jsonl ../data/selection/funil_medidas_em_T.jsonl funnel
```

Duas verificações adicionais foram feitas apenas nos projetos sorteados do que restou. O `funil_issues.py` conta as
*issues* fechadas no GitHub de cada projeto criadas até `T`, e o critério (d) exige pelo menos 100. Ele para depois de
cerca de três minutos por causa do limite de requisições da API, então execute-o de novo até que todos os projetos
sejam contados. Ele grava `issues.jsonl`, guardado como `data/selection/funil_issues_fechadas.jsonl`. O
`funil_gerado.py` procura um cabeçalho de código gerado em 40 arquivos de produção aleatórios, e um projeto fica de
fora quando 20 ou mais deles têm esse cabeçalho. O arquivo do estudo é `data/selection/funil_gerado.jsonl`.

Os 28 primeiros projetos da amostra vêm de uma lista de projetos conhecidos. Os outros 48 foram sorteados do funil
em lotes de oito, alternando os quatro domínios e tomando, em cada domínio, primeiro o projeto elegível com mais
arquivos de produção. O `data/selection/ordem_ampliacao_v3.csv` lista a ordem do sorteio, o lote e o desfecho de cada
projeto sorteado. Um projeto era substituído pelo seguinte do mesmo domínio quando o DPy não concluía a análise,
quando a revisão manual encontrava código majoritariamente gerado ou copiado ou quando ele passava do limite de
arquivos. O Sphinx, da lista inicial, também foi substituído porque o DPy não concluiu a análise nele. O Django
registra seus *bugs* no Trac e não tem *issues* no GitHub, e foi mantido da lista inicial como exceção ao critério
(d).

### 3.2 Amostra, filtro de código de produção e revisão manual

O `repos.txt` lista os projetos, um `dono/nome` por linha.

```
python preparar_repos.py inventario --repos repos.txt --t "2024-09-16 23:59:59 -0300" --manifesto manifest.csv
```

Este comando clona cada projeto em `repos/`, encontra `T`, detecta os diretórios de pacote, grava o manifesto e lista
os arquivos com cabeçalho de código gerado em `revisao/<projeto>_suspeitos.txt`. Depois, revise cada projeto à mão.
Confira `pacotes_detectados`, acrescente os caminhos de código gerado ou copiado em `excluir_extra` (separados por
`|`), execute o comando de novo e escreva `ok` em `CONFERIDO`. O manifesto revisado do estudo é
`data/sample/manifesto_amostra_final.csv`, e as listas de revisão estão em `data/sample/review/`.

Para partir do manifesto já revisado, copie-o e execute o inventário sobre a cópia. O comando clona os 76 projetos em
`scripts/repos/` e mantém a revisão de cada projeto cujo `T` e cujo número de arquivos de produção não mudam.

```
python -c "import csv; print('\n'.join(r['repo'] for r in csv.DictReader(open('../data/sample/manifesto_amostra_final.csv', encoding='utf-8-sig'))))" > repos.txt
python -c "import shutil; shutil.copy('../data/sample/manifesto_amostra_final.csv', 'manifest.csv')"
python preparar_repos.py inventario --repos repos.txt --t "2024-09-16 23:59:59 -0300" --manifesto manifest.csv
```

### 3.3 Detecção de *smells* (Windows)

O DPy lê os arquivos com a página de código do sistema, então o Windows precisa usar UTF-8. Em Configurações, abra
Hora e idioma, depois Idioma e região, depois Configurações de idioma administrativas, depois Alterar localidade do
sistema, ative `Beta: Usar Unicode UTF-8 para suporte de linguagem mundial` e reinicie. Coloque o `DPy.exe` em uma
pasta do `PATH`. Depois, execute o DPy nos projetos clonados na seção 3.2.

```
python preparar_repos.py dpy --manifesto manifest.csv --config dpy_config.json --saida dpy_out
```

Para cada projeto revisado, o comando faz o *checkout* de `T`, executa
`DPy.exe analyze -i <projeto> -o <saida> -c dpy_config.json -f csv` e grava os arquivos CSV e o *log* em
`dpy_out/<projeto>/`. Ele pula os projetos que já têm resultados ali, então uma execução interrompida pode ser
retomada com o mesmo comando. O `run_dpy.bat` faz o mesmo sobre `data/sample/manifesto_amostra_final.csv`, depois de
verificar que a página de código é UTF-8, e grava em `data/dpy/raw/`. Como ele pula os projetos que já têm
resultados, execute-o só quando `data/dpy/raw/` ainda não existir.

Os limiares em `dpy_config.json` são as regras de detecção descritas para o DPy. Long Message Chain dispara em
cadeias de dois ou mais acessos e Broken Modularization a partir de cinco campos, enquanto os demais *smells*
numéricos disparam acima do limiar.

No estudo, o DPy rodou primeiro com a página de código padrão do Windows e não conseguiu decodificar 1.725 arquivos
em 54 projetos. Esses 54 projetos foram executados de novo com UTF-8, e as saídas em `data/dpy/raw/` vêm dessa
segunda execução para eles e da primeira para os outros 22. O `data/dpy/comparacao_v1_v2_utf8.jsonl` compara as duas
execuções projeto a projeto.

### 3.4 Regra de parada

```
python contar_smells.py --manifesto manifest.csv --resultados dpy_out
python regra_concentracao.py --contagem contagem_smells.csv --ordem ../data/selection/ordem_ampliacao_v3.csv --ate-lote 9
```

A amostra é fechada quando Deep Hierarchy, Rebellious Hierarchy e Long Lambda Function afetam, cada um, pelo menos
30 arquivos e os dois projetos com mais arquivos afetados têm no máximo 50% dos arquivos de cada um desses *smells*.
A regra usa apenas dados de *smells* e é cumprida no lote 9, com 76 projetos.

### 3.5 Rótulos de *bugs* (Linux, macOS ou WSL)

```
bash run_szz.sh ../data/sample/manifesto_amostra_final.csv szz_out /tmp/szz_clones
python resumo_szz.py szz_out ../data/sample/amostra_final.csv
```

O `run_szz.sh` executa o `szz.py` em dois projetos por vez e apaga cada clone depois do uso. Ele pula todo projeto
cujo resumo já está na pasta de saída, então use uma pasta nova, como `szz_out`, e não `data/szz`. O trabalho do SZZ
em si levou cerca de 66 minutos no total (coluna `segundos` do resumo), e a clonagem acrescenta um tempo que depende
da rede. Em seguida, o `resumo_szz.py` junta os resumos em `szz_out/szz_resumo_projetos.csv`. Todo arquivo de
`szz_out` deve ser idêntico ao arquivo de mesmo nome em `data/szz`, exceto pelo tempo de execução no campo `segundos`
e nos *logs*. Para montar o *dataset* a partir dos novos rótulos, copie os arquivos de `szz_out` por cima de
`data/szz` e siga a seção 2.

O `szz.py` toma os *commits* depois de `T`, até o fim da janela, que não são de *merge*. Um *commit* é uma correção
quando a primeira linha de sua mensagem contém, como palavra inteira, `fix`, `bug`, `error`, `defect`, `patch`,
`issue`, `fault` ou `resolve` (ou uma de suas flexões), não contém nenhum termo cosmético ou de versão e modifica pelo
menos um arquivo de produção existente em `T`. Para cada correção, o *script* executa `git blame -w` no *commit* pai
para as linhas removidas, como faz o SZZ básico do PyDriller, segue as renomeações de volta até o nome de cada arquivo
em `T` e calcula as LOC em `T` e o *churn* nos 24 meses anteriores a `T`.

O comando abaixo compara o `szz.py` com o PyDriller 2.10 em todas as 13 correções do falcon, em 40 correções
aleatórias do django e em 20 correções aleatórias de cada um de outros quatro projetos (semente 2027).

```
python valida_pydriller.py . ../data ../results/posthoc/comparacao_pydriller.csv /tmp/val falconry/falcon:all django/django:40 Qiskit/qiskit:20 wagtail/wagtail:20 jesse-ai/jesse:20 PrefectHQ/prefect:20
```

As duas implementações dão o mesmo conjunto de pares de *commit* introdutor e arquivo em `T` para todas as 133
correções, das quais 115 têm pelo menos um *commit* introdutor.

### 3.6 Histórico antes de `T` (entrada da S10)

```
python historico_antes_T.py ../data/sample/manifesto_amostra_final.csv ../data/dataset_arquivos.csv hist /tmp/hist_clones
python -c "import csv,glob; rows=[r for f in sorted(glob.glob('hist/*_hist.csv')) for r in csv.DictReader(open(f,encoding='utf-8'))]; w=csv.DictWriter(open('../data/historico_antes_T.csv','w',newline='',encoding='utf-8'),fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)"
```

O `historico_antes_T.py` lê o mesmo `git log` do cálculo do *churn* no `szz.py`. Para cada arquivo, ele conta as
correções, encontradas com as mesmas regras de mensagem, e os autores distintos nos 24 meses anteriores a `T`. Sua
coluna `churn_rep` repete o *churn* do *dataset*, e os dois coincidem em 38.724 dos 38.727 arquivos. O segundo
comando junta os arquivos de todos os projetos em `data/historico_antes_T.csv`.

### 3.7 *Dataset* e análises

Continue pela [seção 2](#secao-2) e depois pela [seção 1](#secao-1).

## 4. Amostra de validação da heurística de identificação de correções

O `validation/amostra_399_fix_commits.csv` é uma amostra aleatória de 399 das 16.157 correções, estratificada por
projeto, com alocação proporcional e pelo menos duas correções por projeto (semente 2027). A coluna `peso` é o peso
do estrato. Cada correção foi rotulada a partir da mensagem completa do *commit* e do seu *diff*. Quando isso não
bastava, o *pull request*, a *issue* ou o *ticket* vinculado também foi lido. Os rótulos seguem o protocolo abaixo.
Os valores dos rótulos ficaram em inglês, como nos arquivos.

| Rótulo | Significado |
|---|---|
| `fix` | O código de produção fazia algo errado em relação ao que pretendia. Isso inclui falha, exceção ou saída errada, regressão, falha de segurança ou de privacidade, quebra causada por mudança em um site, API ou dependência externa, mensagem ou aviso mostrado ao usuário quando não deveria e código que nunca era executado. |
| `not_fix` | Nova funcionalidade, refatoração, trabalho de desempenho ou otimização sem falha descrita, mudança intencional de comportamento, documentação, tipagem, estilo e *lint*, testes, *build* e CI, mudança que só evita um aviso de depreciação, "melhorar mensagem de erro", versão ou *release*, instrumentação e *logging* e *commits* automáticos. |
| `undecidable` | Nem a mensagem, nem o *diff*, nem a discussão vinculada resolvem o caso. |

Um *commit* que mistura várias mudanças recebe o rótulo do seu propósito principal. `baixa_confianca = 1` marca
rótulos dos quais um segundo avaliador poderia razoavelmente discordar, e o `analise_validacao.py` informa a precisão
quando todos eles são invertidos.

<a id="secao-5"></a>
## 5. Dicionário de dados

### `data/dataset_arquivos.csv` (uma linha por arquivo de produção existente em `T`)

| Coluna | Significado |
|---|---|
| `repo`, `arquivo` | projeto (`dono/nome`) e caminho do arquivo em `T` |
| `dominio` | domínio do projeto, que é `dados`, `web`, `cli` (linha de comando) ou `geral` (biblioteca de uso geral) |
| `origem` | como o projeto entrou na amostra, `original`, `v2-1`, `v2-2` ou `v2-3` para a lista inicial de 28 projetos e `4` a `9` para o lote do funil |
| `amostra_funil` | 1 se o projeto veio do funil (S7) |
| `poucas_correcoes` | 1 se o projeto tem menos de 10 correções na janela (S6) |
| `loc_T` | linhas em `T` que não estão em branco nem são comentários |
| `churn_24m_antes_T` | *commits* que modificaram o arquivo nos 24 meses anteriores a `T`, seguindo renomeações |
| `n_fix_commits` | correções da janela que modificaram o arquivo |
| `n_introdutores` | *commits* introdutores de *bugs* distintos do arquivo, feitos em qualquer data |
| `n_introdutores_ate_T` | *commits* introdutores de *bugs* distintos feitos até `T` (*bugs* latentes) |
| `buggy` | 1 se `n_introdutores > 0` (desfecho) |
| `buggy_ate_T` | 1 se `n_introdutores_ate_T > 0` (S5) |
| `densidade_kloc` | `n_introdutores` por mil linhas de código |
| `dpy_erro` | erro do DPy no arquivo, `nenhum`, `nonetype` (erro de módulo, então os *smells* de *design* ficam ausentes) ou `sintaxe` (erro de sintaxe, então todos os *smells* ficam ausentes) |
| `fora_recorte` | motivo da correção do filtro de produção, se houver, `teste_nome_plural` (nome de arquivo de teste no plural), `benchmark_no_pacote` (*benchmark* dentro do pacote) ou `dados_de_teste` |
| `incluido` | 1 se o arquivo é analisado (LOC acima de 0, sem erro de sintaxe, fora da correção) |
| `n_<smell>` | número de detecções de cada *smell*, vazio quando o *smell* não pôde ser medido |
| `n_det` | detecções dos 17 *smells* analisados (sem Hub-like Modularization e Broken Hierarchy) |
| `smelly_gt0`, `smelly_gt5`, `smelly_gt10`, `smelly_gt20` | 1 se `n_det` está acima do corte (10 é o principal) |
| `s_<smell>` | 1 se o arquivo tem pelo menos uma detecção do *smell* |

A QP1, a QP3 e os *smells* de *design* da QP2 usam os arquivos com `incluido == 1 & dpy_erro == "nenhum"` (32.462
arquivos). Os *smells* de implementação da QP2 usam os arquivos com `incluido == 1` (35.160 arquivos).

### `data/historico_antes_T.csv`

| Coluna | Significado |
|---|---|
| `churn_rep`, `churn_dataset` | *churn* recalculado pelo `historico_antes_T.py` e *churn* do *dataset* |
| `fix_antes_T` | correções (com as mesmas regras de mensagem da janela) que modificaram o arquivo nos 24 meses anteriores a `T` |
| `fix_forte_antes_T` | o mesmo, contando só mensagens com `fix`, `bug` ou `bugfix` |
| `autores_24m` | endereços de e-mail distintos dos autores dos *commits* que modificaram o arquivo nesse período |
| `top_autor_share` | proporção desses *commits* feita pelo autor mais frequente |

### `data/buggy_janelas.csv` e `data/fixes_por_janela.csv` (S11)

| Coluna | Significado |
|---|---|
| `repo`, `arquivo` | projeto e caminho do arquivo em `T`, como em `data/dataset_arquivos.csv` |
| `buggy_6m`, `buggy_12m`, `buggy_24m` | 1 se uma correção feita até 16 de março de 2025, 16 de setembro de 2025 ou 16 de setembro de 2026 remonta a um *commit* introdutor que modificou o arquivo. `buggy_24m` é igual ao `buggy` do *dataset* |
| `fixes_6m`, `fixes_12m`, `fixes_24m` | em `fixes_por_janela.csv`, correções do projeto feitas até o fim de cada janela |

### `data/szz/`

| Arquivo | Conteúdo |
|---|---|
| `<projeto>_fix_commits.csv` | uma linha por correção com o *hash* (`fix`), o horário Unix (`data`), o assunto (`assunto`), os arquivos de produção modificados (`arquivos_producao`), as linhas removidas que contam (`linhas_removidas_uteis`), o número de *commits* introdutores (`introdutores`) e `ghost` = 1 se nenhum pôde ser rastreado |
| `<projeto>_pares.csv` | uma linha por correção, *commit* introdutor e arquivo em `T`, com `introdutor_ate_T` = 1 se esse *commit* não é posterior a `T` |
| `<projeto>_arquivos.csv` | uma linha por arquivo de produção em `T`, com LOC, *churn* e as contagens do SZZ |
| `<projeto>_resumo.json`, `szz_resumo_projetos.csv` | totais por projeto, os *commits* da janela (`commits_na_janela`), os assuntos com termo de correção (`assunto_com_termo`), os *commits* cosméticos e de versão deixados de fora (`excluidos_cosmeticos`), as correções, os *ghost commits* e sua taxa, os pares, os arquivos em `T`, os arquivos com *bug*, o último *commit* da janela (`sha_fim`) e o tempo de execução em segundos (`segundos`) |

### `data/sample/` e `data/selection/`

| Arquivo | Conteúdo |
|---|---|
| `sample/amostra_final.csv` | os 76 projetos com domínio, origem, `T` e número de arquivos de produção |
| `sample/manifesto_amostra_final.csv` | manifesto com o caminho local, `sha_T`, os diretórios de pacote (`pacotes_detectados`), os diretórios descartados por não serem código (`descartados_como_nao_codigo`), as exclusões manuais (`excluir_extra`), os arquivos `.py` em `T`, os arquivos de produção, os arquivos mantidos por exceção nomeada (`producao_por_excecao`), as *migrations* e os arquivos incorporados deixados de fora, os arquivos suspeitos de serem gerados, `acima_do_teto` (`sim` significa acima do limite) e `CONFERIDO` (`ok` significa revisado) |
| `sample/review/<projeto>_suspeitos.txt` | arquivos com cabeçalho de código gerado, listados para a revisão manual |
| `selection/funil_busca_github.jsonl` | resultados da busca no GitHub |
| `selection/funil_medidas_em_T.jsonl` | para cada candidato, `sha_T`, os *commits* até `T`, nos 24 meses anteriores a `T` e depois de `T`, os autores, os pacotes e os arquivos de produção |
| `selection/funil_issues_fechadas.jsonl` | *issues* fechadas no GitHub criadas até `T` (critério d) |
| `selection/funil_gerado.jsonl` | verificação de código gerado, com os arquivos sorteados (`amostra`) e os arquivos com cabeçalho de código gerado (`gerados`) |
| `selection/ordem_ampliacao_v3.csv` | ordem do sorteio com o domínio, o lote (`lote`), o desfecho (`situacao`) e as medidas em `T` |

### `data/dpy/`

| Arquivo | Conteúdo |
|---|---|
| `dpy_raw.tar.xz` | para cada projeto, os arquivos CSV do DPy (`*_design_smells.csv`, `*_implementation_smells.csv` e as métricas) e os *logs* |
| `contagem_smells_final.csv` | número de arquivos de produção afetados por cada *smell* em cada projeto e número de arquivos com erro de módulo do DPy (`erros_modulo`) |
| `comparacao_v1_v2_utf8.jsonl` | uma linha para cada um dos 54 projetos executados duas vezes, com os arquivos que o DPy não conseguiu decodificar na primeira execução (`charmap_v1`) e na segunda (`charmap_v2`), os arquivos legíveis na primeira (`sem_erro_v1`), quantos deles tiveram relatório diferente (`arqs_dif`) e em quais *smells* (`por_smell`), os arquivos que passaram de erro de decodificação para o erro `NoneType` (`charmap_recup_none`) e outros erros da segunda execução (`outro_v2`) |

<a id="secao-6"></a>
## 6. Glossário de identificadores

Os identificadores estão em português. A tabela abaixo explica os que não são óbvios.

| Identificador | Significado |
|---|---|
| `ajustado`, `univariado` | modelo conjunto (ajustado) e modelo com um *smell* por vez |
| `analise` | rótulo da análise em uma linha de resultados |
| `banca` | banca examinadora do TCC |
| `base13` | base de análise da QP1 e da QP3 (arquivos sem erros do DPy) |
| `conjunto` | modelo conjunto |
| `corte` | corte de `n_det` para *smelly* |
| `com`, `sem` (como em `n_com`, `pct_buggy_sem`) | com e sem o *smell* |
| `desfecho` | variável de desfecho de um modelo |
| `funil` | funil de seleção |
| `grupo` | grupo do *smell* (`design` ou `implementation`) |
| `introdutor`, `introdutores` | *commit* ou *commits* introdutores de *bugs* |
| `janela`, `janelas` | janela ou janelas de observação |
| `lote` | lote do sorteio |
| `mw_W`, `mw_p` | estatística e valor p do teste de Mann-Whitney |
| `cliff`, `cliff_inf`, `cliff_sup`, `cliff_mag` | delta de Cliff, seu IC 95% por *bootstrap* e sua magnitude |
| `OR_misto` | razão de chances do modelo de efeitos mistos |
| `projetos_comparaveis` | projetos com arquivos com *smells* e arquivos limpos |
| `projetos_mediana_s_maior`, `projetos_media_s_maior` | projetos em que a mediana ou a média da densidade dos arquivos com *smells* é maior |
| `metodo` | modelo ajustado (`glmer`, `glmmTMB` ou `gee`) |
| `modelo` | especificação do modelo |
| `pares` | pares de correção, *commit* introdutor e arquivo |
| `peso` | peso do estrato |
| `qp1`, `qp2`, `qp3` | QP1, QP2, QP3 (nos *scripts*, RQ1 a RQ3) |
| `sens` | análise de sensibilidade |
| `termo` | termo do modelo |
| `IC95_inf`, `IC95_sup` | limites inferior e superior do intervalo de confiança de 95% |
| `p_holm` | valor p ajustado pelo procedimento de Holm |

## Licença

O código está sob a licença MIT (`LICENSE`) e os dados sob a licença CC BY 4.0 (`LICENSE-DATA`). Os projetos
analisados mantêm suas próprias licenças.
