# Como o trabalho foi feito

Os comandos deste guia partem da pasta extraída do [pacote completo](OAT4_NATAL_Repositorio.zip), com a estrutura de diretórios do projeto.

## 1. Executar a API da atividade

O inicializador sobe a API Django em `127.0.0.1:8000`, verifica `/health/` e aguarda o alvo ficar acessível para o Prometheus. O gerador de tráfego faz chamadas a `/api/manutencoes/` com uma intensidade que varia ao longo do dia. Cada resposta incrementa um contador conforme o status HTTP. As séries são medições dessa execução local. A API, a instrumentação e o gerador vieram do [projeto do professor](https://github.com/mecaniQA/app-monitoring).

## 2. Monitorar o ambiente e montar dois painéis

O Prometheus lê `/metrics` a cada cinco segundos. O Grafana consulta essa fonte usando o identificador `mecaniqa-prom`. Um painel acompanha os sucessos 2xx. O outro acompanha o total de erros e sua divisão entre 4xx e 5xx. Cada dashboard tem uma visualização horária e outra de curto prazo. O provisionamento acontece em [natal_dashboards.py](natal_dashboards.py). As configurações exportadas estão em [config/grafana](OAT4_NATAL_Repositorio.zip).

A verificação usada no slide 3 registrou o alvo como `UP` em 02/12 às 14h44. Os gráficos dos slides 4 e 5 foram gerados a partir das consultas dos dashboards. Os links locais dos slides abrem os serviços no computador que hospeda a coleta.

## 3. Construir e qualificar a série horária

Para sucessos e erros, a consulta aplica `increase(contador[1h])` a cada série de status e soma os resultados. As janelas terminam no minuto 13. A função corrige reinícios do contador e estima o incremento nas bordas entre raspagens. Esse cálculo pode gerar valores decimais.

Para aceitar uma medição, o código exige pelo menos 684 das 720 raspagens esperadas, disponibilidade mínima igual a 1 nas observações de `up` e um valor finito e não negativo para o alvo. Uma hora com medição válida igual a zero conserva o zero. Uma hora sem cobertura suficiente fica em branco. As nove lacunas foram preservadas na grade horária, sem interpolação. [Implementação da coleta](natal_analysis.py) · [Cobertura por hora](horas.csv)

## 4. Prever usando apenas o passado

Cada previsão estima a próxima hora. Os quatro lags usam o valor observado exatamente 1, 3, 12 ou 24 horas antes. As três médias móveis usam janelas completas de 3, 12 ou 24 horas. Quando uma entrada necessária está ausente, aquela previsão fica indisponível.

Há uma árvore de regressão para cada alvo. Os atributos são hora local em seno e cosseno, valores de 1 e 3 horas atrás, média e desvio padrão das últimas três horas e diferença entre as duas últimas observações. O algoritmo escolhe divisões por redução do erro quadrático. A profundidade máxima é 3, cada folha precisa de pelo menos 3 exemplos e o treino começa com 8 exemplos completos. A cada previsão entram no treino somente exemplos anteriores. A implementação da árvore está em Python no próprio projeto. [Preditores e avaliação](natal_analysis.py)

## 5. Avaliar nas mesmas condições

O plano prevê quatro partições cumulativas de 18, 36, 54 e 72 horas. Cada modelo elegível é comparado nos horários em que todos os modelos elegíveis daquela partição têm previsão e há valor observado. Na primeira partição o conjunto candidato começa na 13ª hora. Nas demais, começa na 25ª. Essa regra deixa tempo para formar os históricos.

O MAE é a média de `|previsto − observado|`, na unidade do alvo. O MSE é a média de `(previsto − observado)²` e penaliza mais os desvios grandes. O CSV de previsões permite refazer as contas, linha por linha. [Previsões avaliadas](previsoes-avaliadas.csv) · [Métricas por partição](metricas-slides.csv)

## 6. Conferir os dados apresentados

Execute `python -B work/verificar_dados.py` na raiz do repositório. A auditoria percorre os contadores brutos, recompõe os incrementos horários, aplica a regra de cobertura e compara cada linha com o CSV congelado dos slides. Em seguida, roda os preditores e compara as métricas com o JSON que alimentou a apresentação. A exportação de 30 horas fornece uma segunda leitura do período mais antigo e acrescenta medições posteriores.

## 7. Iniciar uma nova coleta no Windows

Na pasta principal, com Git e Python instalados, execute no PowerShell:

```powershell
git clone https://github.com/mecaniQA/app-monitoring work/oat4-src/app-monitoring-main
Copy-Item config/prometheus/prometheus-windows.yml work/oat4-src/app-monitoring-main/prometheus/
python -m pip install --target work/oat4-native/pydeps -r work/oat4-src/app-monitoring-main/api/requirements.txt tzdata
```

Extraia as distribuições Windows do Prometheus e do Grafana de modo que os executáveis fiquem em `work/oat4-native/prometheus-3.16.0.windows-amd64/prometheus.exe` e `work/oat4-native/grafana-13.3.2/bin/grafana.exe`. Execute `python work/natal_launcher.py`. O inicializador abre os serviços nas portas 8000, 9090 e 3000 e gera as credenciais do Grafana na própria máquina. O gerador usa aleatoriedade, por isso outra execução produz outra série.

Com o Prometheus original acessível, é possível repetir a exportação dos dados com o comando abaixo. Use um diretório de saída novo. Para consultar uma coleta de outra máquina, informe o início e o fim correspondentes àquela execução.

```sh
python work/exportar_evidencias.py --inicio 2026-12-01T10:13:00-03:00 --fim 2026-12-02T16:43:56-03:00 --saida dados/nova-exportacao
```

## 8. Preparar a apresentação

O PowerPoint editável e o PDF estão em [outputs](OAT4_NATAL_Repositorio.zip). Os gráficos dos slides 4 e 5 foram gerados com `python work/natal-telemetry-plot.py` no Windows, usando Pillow e as fontes Segoe UI. O arquivo `work/build-oat.mjs` aplica o modelo da disciplina e exporta os slides usando o pacote de autoria `@oai/artifact-tool`; recebe o diretório de módulos, o nome da equipe e os nomes dos integrantes como argumentos. O script também gera as imagens `work/check-01.png` a `work/check-12.png`.

Após a renderização, `python work/export-oat-pdf.py mecaniQA_oat4_NATAL` reúne as páginas e adiciona links. O roteiro é gerado por `python work/roteiro_natal_pdf.py`. As duas exportações em PDF usam ReportLab. É possível editar a apresentação diretamente no PowerPoint e exportá-la novamente.

