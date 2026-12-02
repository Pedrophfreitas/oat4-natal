# Revisão para a banca

| O que revisar | Como demonstrar |
| --- | --- |
| Origem do tráfego | Mostrar o gerador de requisições do professor e explicar que a equipe mediu sua execução com o Prometheus. |
| Ambiente e painéis | No computador da coleta, abrir o alvo do Prometheus e os dois dashboards. Ter capturas de tela da própria interface como alternativa. Os gráficos já incluídos nos slides vieram das consultas. |
| Ausências | Abrir duas linhas do CSV, uma preenchida e uma em branco. Mostrar a coluna de cobertura e explicar o limite de 684 raspagens por hora. |
| Comparação justa | Mostrar uma mesma hora para o Lag 1h e a árvore na tabela de previsões. Explicar por que só três horários entram na comparação inicial. |
| Limites da conclusão | O Lag 1h liderou nos três horários observados. Uma série mais longa pode mudar a classificação. Antes de atualizar números, fechar a partição, recalcular e manter slides e roteiro na mesma versão. |
| Participação | O roteiro organiza duas falas. O enunciado prevê participação ativa de todos os integrantes. Confirmar com o professor como os demais participarão se somente duas pessoas conduzirem a exposição. |

**Exemplo para explicar um valor decimal.** Na primeira hora do CSV, o Prometheus estimou 7.689,68 sucessos. O contador da aplicação cresce em números inteiros. O decimal aparece quando a consulta estima o aumento no intervalo de uma hora a partir das amostras disponíveis nas bordas.

**Exemplo para explicar o resultado.** No recorte comparável, repetir o valor da hora anterior produziu um erro absoluto médio de 296,7 sucessos por hora e 60,8 erros por hora. Para a árvore, os erros médios foram 1.153,3 e 330,2 respectivamente. Há três observações por alvo. As tabelas completas trazem os outros modelos e o MSE.

