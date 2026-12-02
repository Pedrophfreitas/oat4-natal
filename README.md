# OAT 4 · Observabilidade e predição de requisições

**Equipe NATAL · Sistemas de Informação · Itabuna, BA · dezembro de 2026**

Monitoramos a API didática da MecâniQA e comparamos oito maneiras de prever o volume de sucessos e de erros na hora seguinte. O gerador fornecido pelo professor envia requisições HTTP à API local e varia a carga com a hora do dia. A API sorteia respostas e incrementa contadores. O Prometheus mediu essas requisições durante a execução. Assim, a origem dos dados é um experimento com tráfego simulado. As contagens horárias são estimativas derivadas das medições.

**Para apresentar**, abra os [slides em PDF](mecaniQA_oat4_NATAL.pdf), o [PowerPoint editável](mecaniQA_oat4_NATAL.pptx) e o [roteiro de duas pessoas](Roteiro_OAT4_NATAL.pdf).

**Para revisar**, comece pelo [passo a passo](metodo.md), pelo [CSV dos slides](natal-telemetria-entrega.csv) e pelo [guia para a banca](revisao.md). Os dados permitem seguir uma previsão desde os contadores até o erro mostrado na apresentação.

| Evidência | O que contém |
| --- | --- |
| [Amostras originais](amostras.csv.gz) | 339.528 medições das séries de contadores e de disponibilidade do alvo, com o instante original de cada amostra |
| [Origem e limites da exportação](origem.json) | Janela, instante da extração, consulta das amostras, alvo e intervalo de raspagem |
| [Consultas e respostas do Prometheus](consultas-prometheus.json) | Expressões e resultados horários de sucessos, erros, classes de erro e cobertura |
| [Cobertura por hora](horas.csv) | 30 horas completas, incluindo as duas horas posteriores ao recorte dos slides |
| [Dados que alimentaram a apresentação](natal-entrega.json) | Séries usadas nos gráficos, status do alvo, configuração consultada dos dashboards e métricas |
| [Métricas dos slides](metricas-slides.csv) | MAE, MSE, tamanho da amostra e estado de cada modelo, alvo e partição |
| [Previsões comparadas com os valores observados](previsoes-avaliadas.csv) | Valores previstos e observados em cada horário usado na avaliação |
| [Configuração](OAT4_NATAL_Repositorio.zip) | Painéis do Grafana e configuração do Prometheus |
| [Código da equipe](OAT4_NATAL_Repositorio.zip) | Inicializador, preparação, preditores, avaliação, exportação, auditoria e geração do material da banca |

## Reproduzir a conferência

Baixe e extraia o [pacote completo](OAT4_NATAL_Repositorio.zip), que mantém as pastas originais e os caminhos usados pelo código. Na pasta extraída, com Python 3.10 ou posterior, execute:

```sh
python -B work/verificar_dados.py
```

O comando usa a biblioteca padrão e os arquivos incluídos. Ele recalcula os incrementos usando as amostras brutas, verifica as lacunas e compara o CSV e as métricas com as entradas dos slides. A opção `--gravar-tabelas` também regenera as tabelas de métricas e de previsões.

## Recorte da apresentação

A janela planejada começou em **01/12 às 10h13** e terminaria em **04/12 às 10h13**, no horário da Bahia. O material da banca foi fechado em **02/12 às 14h13**. Haviam decorrido **28 horas**. Cada alvo teve **19 horas válidas e 9 lacunas**. A exportação para revisão preserva as amostras disponíveis até **02/12 às 16h43min56s**, com a última hora completa encerrada às **16h13**.

Nas primeiras 18 horas, seis dos oito modelos puderam ser comparados nos mesmos três horários. Os métodos com histórico de 24 horas ficaram sem avaliação. O Lag 1h teve o menor MAE nas duas séries. A árvore de regressão teve MAE de 1.153,3 para os sucessos e 330,2 para os erros.

| Alvo | MAE do Lag 1h (requisições/h) | MSE do Lag 1h ((requisições/h)²) |
| --- | ---: | ---: |
| Sucessos HTTP 2xx | 296,7 | 101.188 |
| Erros HTTP 4xx e 5xx | 60,8 | 4.483 |

Os resultados se referem aos três horários comparáveis da primeira partição. Os intervalos de 36, 54 e 72 horas ainda estavam em coleta no fechamento. A API e o gerador utilizados são materiais do professor. [Repositório de origem](https://github.com/mecaniQA/app-monitoring)

